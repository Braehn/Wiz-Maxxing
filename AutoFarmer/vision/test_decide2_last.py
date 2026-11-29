"""test_decide2_last.py - the last repair pass's checks (2026-11-29). python -m unittest test_decide2_last  (from
AutoFarmer\\vision)

- a learned in-game deck's Equipment Set: its first of 1-9, not just its first (a deck in sets 12 and 3 is set 3's);
- Setup's Version list reads each release's signature beside its zip, and a signed pre-release is checked before it's
  unpacked into Downloads;
- UpVerifySig keeps Windows' error from the run, before the .sigerr file work changes A_LastError."""
import os
import re
import sys
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, HERE)
import battlesim    # noqa: E402


def fn(path, name):
    with open(os.path.join(ROOT, path), encoding='utf-8') as f:
        text = f.read()
    m = re.search(r'\n' + re.escape(name) + r'\([^\n]*\)\r?\n\t\{\r?\n(.*?)\r?\n\t\}', text, re.S)
    if not m:
        raise AssertionError(name + ' not found in ' + path)
    return m.group(1)


class LearnedDeckSet(unittest.TestCase):
    def eq(self, sets):
        return battlesim.learn_deck({'gid': 1, 'sets': sets, 'cards': []})['eqset']

    def test_first_of_one_to_nine(self):
        self.assertEqual(self.eq([12, 3]), 3)
        self.assertEqual(self.eq([3, 12]), 3)
        self.assertEqual(self.eq([4, 2]), 4)

    def test_none_of_one_to_nine(self):
        self.assertEqual(self.eq([12]), 0)
        self.assertEqual(self.eq([]), 0)
        self.assertEqual(self.eq(None), 0)
        self.assertEqual(self.eq([True]), 0)


class SetupSignatures(unittest.TestCase):
    def test_version_list_reads_the_signature(self):
        self.assertIn('rel.sigUrl := UpSigAsset(one, rel.zipName)', fn('Setup.ahk', 'SuParseReleases'))

    def test_download_only_checked_before_unpacking(self):
        r = fn('Setup.ahk', 'SuDownloadOnly')
        check = r.index('UpCheckSig(rel, zip, &why)')
        self.assertLess(check, r.index('Expand-Archive'))
        self.assertIn('(rel.sigUrl != "" || UpSigNeeded(rel.tag))', r)


class VerifySigError(unittest.TestCase):
    def test_run_error_kept_before_file_work(self):
        r = fn('Updater.ahk', 'UpVerifySig')
        self.assertIn('res := ErrorLevel, runErr := A_LastError', r)
        self.assertLess(r.index('runErr := A_LastError'), r.index('V1FileRead(errFile)'))
        self.assertIn('(Windows error " runErr ")', r)
        self.assertNotIn('A_LastError ")"', r)


if __name__ == '__main__':
    unittest.main()
