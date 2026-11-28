"""test_fix3_setup.py - Setup's two installers it runs (AutoHotkey v2's, as admin; Cheat Engine's, which asks for admin
itself) after the 2026-11-28 re-check. python -m unittest test_fix3_setup  (from AutoFarmer\\vision)

- each downloads to a fresh name in %TEMP% (not a fixed one another program of yours could put there or swap);
- each holds the file (FileOpen "r -wd") from before SuSigner until it has run, and closes it on every way out before
  deleting it - so the file whose signature you're shown is the one that runs;
- SuSigner: valid only by PowerShell's exit code, its output file a fresh name too."""
import os
import re
import sys
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import test_fix2_setup_release as t2    # noqa: E402  (its function finder, fn_body)

SETUP_AHK = t2.SETUP_AHK


def raw(name):
    _, r = t2.fn_body(SETUP_AHK, name)
    if r is None:
        raise AssertionError(name + ' not found in Setup.ahk')
    return r


class HeldInstallers(unittest.TestCase):
    def check(self, name, fixed):
        r = raw(name)
        lines = r.splitlines()
        self.assertNotIn(fixed, r, 'no fixed name in %TEMP%')
        self.assertRegex(r, r'file := A_Temp "\\[A-Za-z0-9-]+-" A_TickCount "-" Random\(', 'a fresh name each time')
        at = lambda pat: next(i for i, l in enumerate(lines) if re.search(pat, l))
        hold, signer, run = at(r'held := FileOpen\(file, "r -wd"\)'), at(r'SuSigner\(file\)'), at(r'V1RunWait\(')
        self.assertLess(hold, signer, 'held before its signature is checked')
        self.assertLess(signer, run)
        # every FileDelete of the installer after it's held comes right after held.Close() (but the one where it
        # couldn't be held: nothing to close)
        notheld = at(r'if \(!IsObject\(held\)\)')
        for i, l in enumerate(lines):
            if i > notheld + 3 and 'V1Do(FileDelete, file)' in l:
                self.assertIn('held.Close()', '\n'.join(lines[i - 3:i]), name + ': closed before deleting (line %d)' % i)
        closes = [i for i, l in enumerate(lines) if 'held.Close()' in l]
        self.assertTrue(any(i > run for i in closes), 'held until it has run')
        # every return after it's held, before the run, closes it first
        for i, l in enumerate(lines[hold + 1:run], hold + 1):
            if re.search(r'\breturn\b', l) and not re.search(r'if \(!IsObject\(held\)\)', '\n'.join(lines[i - 3:i])):
                self.assertTrue(any(i - 3 <= c < i for c in closes), name + ': released on the way out (line %d)' % i)

    def test_autohotkey(self):
        self.check('SuInstallAhk', 'ahk-v2-install.exe"')

    def test_cheat_engine(self):
        self.check('SuGetCheatEngine', '\\CheatEngineSetup.exe"')
        r = raw('SuGetCheatEngine')
        lines = r.splitlines()
        ok = next(i for i, l in enumerate(lines) if 'Press OK once' in l)
        close = max(i for i, l in enumerate(lines) if 'held.Close()' in l)
        self.assertGreater(close, ok, "still held while its installer's second part may run it again")

    def test_signer(self):
        r = raw('SuSigner')
        self.assertIn('valid := (ErrorLevel = 7)', r)
        self.assertIn('exit 7', r)
        self.assertRegex(r, r'tmp := A_Temp "\\su_signer_" A_TickCount')


if __name__ == '__main__':
    unittest.main()
