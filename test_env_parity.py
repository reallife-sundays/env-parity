import json
import subprocess
import sys
import tempfile
from pathlib import Path
import unittest

import env_parity as e

ROOT = Path(__file__).resolve().parent


class EnvParity(unittest.TestCase):
    def call(self, *args):
        return subprocess.run([sys.executable, str(ROOT/"env_parity.py"), *argmap(args)],
                              capture_output=True, text=True)

    def test_scanner_counts_crlf_and_export(self):
        self.assertEqual(e.scan(" # hi\r\nexport A=1\r\nB = two\r\n", "a"), {"A":2,"B":3})

    def test_multiline_payload_is_not_processed_as_assignments(self):
        self.assertEqual(e.scan("A=\"start\nBAD=1\nEND\" # comment\nB=x\n", "a"), {"A":1,"B":4})

    def test_quote_escape(self):
        self.assertEqual(e.scan('A="a\\"b" # accepted\nB=2\n', "x"), {"A":1,"B":2})

    def test_single_quote_and_comments(self):
        self.assertEqual(e.scan("A='a#b'\n#SECRET=not-a-key\n_C=\n","x"),{"A":1,"_C":3})

    def test_bad_input_excludes_values(self):
        for text in ['secret text abc','A="abc','A="abc" garbage','A=something\nA=abc','A=abc\0']:
            with self.subTest(text=text), self.assertRaises(e.EnvError) as err:
                e.scan(text,"case")
            self.assertNotIn("abc",str(err.exception))

    def test_diff_keys_are_stable_and_line_numbers_correct(self):
        self.assertEqual(e.diff({"B":2,"A":1},{"C":8,"B":3,"R":9},{"R"}),{
            "missing":[{"key":"A","line":1}],"extra":[{"key":"C","line":8}],
            "allowed_extra":[{"key":"R","line":9}],"matching":1,
        })

    def test_read_utf8_bom(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/"file";p.write_bytes(b"\xef\xbb\xbfX=abc")
            self.assertEqual(e.read_template(p),"X=abc")

    def test_cli_expected_drift(self):
        r=self.call(ROOT/"baseline.env.example","--against",f"ci={ROOT/'ci.env.example'}",
                    "--allow-extra","CI_JOB","--format","json")
        self.assertEqual(r.returncode,1,r.stderr)
        self.assertNotIn("us-east",r.stdout)
        self.assertEqual(json.loads(r.stdout)["samples"]["ci"]["missing"],[{"key":"APP_REGION","line":3}])

    def test_cli_matching_and_bad_label(self):
        p=ROOT/"baseline.env.example"
        self.assertEqual(self.call(p,"--against",f"dev={p}").returncode,0)
        self.assertEqual(self.call(p,"--against",f"weird label={p}").returncode,2)

    def test_cli_multiple_samples_and_no_partial_output(self):
        p=ROOT/"baseline.env.example"
        ok=self.call(p,"--against",f"first={p}","--against",f"second={p}","--format","json")
        self.assertEqual(list(json.loads(ok.stdout)["samples"]),["first","second"])
        bad=self.call(p,"--against",f"first={p}","--against",f"first={p}")
        self.assertEqual(bad.returncode,2)
        self.assertEqual(bad.stdout,"")

    def test_allow_extra_does_not_hide_missing(self):
        self.assertEqual(e.diff({"REQ":1},{},{"REQ"})["missing"],[{"key":"REQ","line":1}])


def argmap(args):
    return [str(x) for x in args]


if __name__=="__main__":
    unittest.main()
