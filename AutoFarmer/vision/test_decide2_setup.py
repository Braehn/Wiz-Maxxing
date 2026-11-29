"""test_decide2_setup.py - Setup's two installers after the 2026-11-29 decisions. python -m unittest test_decide2_setup
(from AutoFarmer\\vision)

- AutoHotkey v2: nothing downloaded or run - ticking it opens autohotkey.com, and Setup's log says it's installed by
  hand from there (AutoHotkey doesn't sign its installers; Setup runs no unsigned one as admin);
- Cheat Engine: its downloaded installer opens only when its signature is valid and its signer's subject CN is
  Cheat Engine EZ (its publisher, as on the Cheat Engine installed here) - else cheatengine.org opens, and why is logged.
  Still a fresh name, still held from before its signature is checked until it has run, still your Yes first;
- SuSigner's PowerShell command, run as Setup builds it, on this PC's files: 7 for Cheat Engine's publisher, 8 for
  someone else's valid signature, else not valid."""
import os
import re
import shutil
import subprocess
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import test_fix2_setup_release as t2    # noqa: E402  (its function finder, fn_body)

SETUP_AHK = t2.SETUP_AHK
CE_DIR = os.path.join(os.environ.get('ProgramFiles', r'C:\Program Files'), 'Cheat Engine')


def read(path, encoding='utf-8'):
    with open(path, encoding=encoding, errors='replace') as h:
        return h.read()


def raw(name):
    _, r = t2.fn_body(SETUP_AHK, name)
    if r is None:
        raise AssertionError(name + ' not found in Setup.ahk')
    return r


def code(name):
    c, _ = t2.fn_body(SETUP_AHK, name)
    if c is None:
        raise AssertionError(name + ' not found in Setup.ahk')
    return c


class AutoHotkeyByHand(unittest.TestCase):
    def test_only_opens_its_site(self):
        r, c = raw('SuInstallAhk'), code('SuInstallAhk')
        self.assertIn('V1Run("https://www.autohotkey.com/")', r)
        for gone in ('Download', 'SuSigner', 'FileOpen', 'V1RunWait', 'RunAs', 'MsgBox', 'FileDelete', 'held'):
            self.assertNotRegex(c, r'\b' + gone + r'\b', 'nothing downloaded, held, checked or run: ' + gone)
        self.assertNotIn('ahk-v2', r)
        log = [ln for ln in r.splitlines() if 'SuLogLine(' in ln]
        self.assertTrue(any('installed by hand from there' in ln and 'rebuild' in ln for ln in log),
                        "the log says it's installed by hand, only to rebuild the exes")

    def test_box_and_status_say_so(self):
        text = read(SETUP_AHK)
        box = next(ln for ln in text.splitlines() if 'vSuAh"' in ln)
        self.assertIn('opens autohotkey.com', box)
        status = next(ln for ln in text.splitlines() if 'SuShow("SuAh"' in ln)
        self.assertIn('opens autohotkey.com', status)
        self.assertNotIn('may', status)
        self.assertRegex(status, r', tick, false\)$', 'still never ticked by itself')

    def test_no_dead_code_left(self):
        text = read(SETUP_AHK)
        self.assertNotIn('ahk-v2', text)
        self.assertNotIn('/installto', text)
        self.assertEqual(len(re.findall(r'\bSuSigner\(', text)), 2, "SuSigner: its definition and Cheat Engine's call")


class CheatEngineByItsPublisher(unittest.TestCase):
    def test_its_publisher_required(self):
        r = raw('SuGetCheatEngine')
        lines = r.splitlines()
        at = lambda pat: next(i for i, ln in enumerate(lines) if re.search(pat, ln))
        call = at(r'signer := SuSigner\(file, "Cheat Engine EZ", &mine\)')
        self.assertLess(at(r'^\s*mine := false$'), call)
        self.assertLess(at(r'held := FileOpen\(file, "r -wd"\)'), call, 'held before its signature is checked')
        nope = at(r'^\s*if \(!mine\)$')
        self.assertEqual(nope, call + 1, 'decided by mine - not by whether a name came back')
        block = '\n'.join(lines[nope:nope + 6])
        self.assertRegex(block, r'held\.Close\(\)\s+V1Do\(FileDelete, file\)\s+return SuCeByHand\(page, ')
        self.assertIn("not Cheat Engine's publisher's signature (CN=Cheat Engine EZ)", block)
        self.assertIn('no valid signature', block)
        ask, run = at(r'MsgBox\("Cheat Engine\'s installer is downloaded'), at(r'V1RunWait\(')
        self.assertLess(nope, ask, 'refused before it asks you')
        self.assertLess(ask, run, 'still your Yes before it opens')
        self.assertRegex(r, r'file := A_Temp "\\CheatEngineSetup-" A_TickCount "-" Random\(', 'still a fresh name')
        closes = [i for i, ln in enumerate(lines) if 'held.Close()' in ln]
        self.assertGreater(max(closes), at(r'Press OK once'), 'still held until its installer has finished')
        # every return after it's held, before it runs, lets go of it first
        hold = at(r'held := FileOpen\(file, "r -wd"\)')
        notheld = at(r'if \(!IsObject\(held\)\)')
        for i, ln in enumerate(lines[hold + 1:run], hold + 1):
            if re.search(r'\breturn\b', ln) and not notheld < i <= notheld + 4:
                self.assertTrue(any(i - 3 <= c < i for c in closes), 'released on the way out (line %d)' % i)

    def test_signer_by_exit_code(self):
        r = raw('SuSigner')
        self.assertRegex(r, r'^SuSigner\(file, cn, &mine\)')
        self.assertIn("if ($s.Status -ne 'Valid') { exit 1 }", r)
        self.assertIn('{ exit 7 }; exit 8', r)
        self.assertIn('mine := (ErrorLevel = 7)', r)
        self.assertIn('valid := (ErrorLevel = 7) || (ErrorLevel = 8)', r)
        self.assertRegex(r, r'tmp := A_Temp "\\su_signer_" A_TickCount')
        # the CN exactly (case too), among its subject's parts one per line - not a match in the one-line subject
        self.assertIn('$n -ceq " UpPsQuote(cn) "', r)
        self.assertIn("($c.SubjectName.Decode('UseNewLines') -split '\\r?\\n') -ccontains ('CN=' + \" UpPsQuote(cn) \")", r)
        self.assertNotIn('.Subject ', r)


def ps_quote(s):
    """Updater.ahk UpPsQuote: in '...', each ' (and its curly kin) doubled"""
    return "'" + re.sub('[\'\u2018-\u201b]', lambda m: m.group(0) * 2, s) + "'"


def ahk_concat(expr, env):
    """an AutoHotkey string expression of "..." pieces, names and UpPsQuote(name) - as Setup's SuSigner line has"""
    out, i = '', 0
    while i < len(expr):
        ch = expr[i]
        if ch == '"':
            j, s = i + 1, ''
            while expr[j] != '"':
                if expr[j] == '`':
                    s += {'"': '"', 'n': '\n', 't': '\t', '`': '`'}[expr[j + 1]]
                    j += 2
                else:
                    s += expr[j]
                    j += 1
            out, i = out + s, j + 1
        elif ch == ' ':
            i += 1
        else:
            m = re.match(r'UpPsQuote\((\w+)\)|(\w+)', expr[i:])
            out += ps_quote(env[m.group(1)]) if m.group(1) else env[m.group(2)]
            i += m.end()
    return out


@unittest.skipUnless(sys.platform == 'win32', "Windows' Authenticode check")
class SignerOnThisPC(unittest.TestCase):
    """SuSigner's command line, built from Setup.ahk as it builds it, run through cmd as V1RunWait runs it"""

    @classmethod
    def setUpClass(cls):
        r = raw('SuSigner')
        ln = next(x.strip() for x in r.splitlines() if 'Get-AuthenticodeSignature' in x)
        cls.expr = ln[len('V1RunWait('):ln.rindex(', , "Hide")')]
        cls.dir = tempfile.mkdtemp(prefix='su_signer_test_')

    @classmethod
    def tearDownClass(cls):
        shutil.rmtree(cls.dir, ignore_errors=True)

    def signer(self, path, cn='Cheat Engine EZ'):
        tmp = os.path.join(self.dir, 'out.txt')
        cmd = ahk_concat(self.expr, {'A_ComSpec': os.environ.get('ComSpec', 'cmd.exe'), 'file': path, 'cn': cn, 'tmp': tmp})
        rc = subprocess.run(cmd, timeout=60).returncode
        out = read(tmp, 'mbcs').strip() if os.path.exists(tmp) else ''
        if os.path.exists(tmp):
            os.remove(tmp)
        return rc, out

    def test_unsigned(self):
        f = os.path.join(self.dir, "it's not signed.exe")
        with open(f, 'wb') as h:
            h.write(b'MZ not an installer')
        self.assertEqual(self.signer(f), (1, ''))

    def test_someone_elses(self):
        f = os.path.join(os.environ.get('SystemRoot', r'C:\Windows'), 'System32', 'cmd.exe')
        # (it needs a file whose signature Windows reads as Valid here: on GitHub's Windows Server runner cmd.exe's isn't
        # - the v1.14.9 release run, 2026-11-29 - so the premise is looked at first, and the test skipped without it)
        st = subprocess.run(['powershell', '-NoProfile', '-Command', "(Get-AuthenticodeSignature -LiteralPath '%s').Status" % f],
                            capture_output=True, text=True, timeout=60).stdout.strip()
        if st != 'Valid':
            self.skipTest("this PC's cmd.exe signature reads %r, not Valid" % st)
        rc, out = self.signer(f)
        self.assertEqual(rc, 8, "Microsoft's valid signature: not Cheat Engine's publisher")
        self.assertTrue(out)

    def test_cheat_engines_own(self):
        exe = os.path.join(CE_DIR, 'Cheat Engine.exe')
        if not os.path.exists(exe):
            self.skipTest('no Cheat Engine installed here')
        self.assertEqual(self.signer(exe), (7, 'Cheat Engine EZ'))
        self.assertEqual(self.signer(exe, 'cheat engine ez')[0], 8, 'the CN exactly')
        self.assertEqual(self.signer(exe, 'Cheat Engine')[0], 8, 'the whole CN, not a part of it')


if __name__ == '__main__':
    unittest.main()
