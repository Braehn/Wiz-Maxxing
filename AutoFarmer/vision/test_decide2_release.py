"""test_decide2_release.py - signed releases and pinned build tools (x-security-1, x-security-8; the user's decisions,
2026-11-29). python -m unittest test_decide2_release  (from AutoFarmer\\vision)

- Updater.ahk UpSignKey: an RSA-3072 public key (exponent 65537) - the one release.yml checks each signature with;
- UpFetch checks the signature (UpCheckSig) after the download and before anything is unpacked;
- release.yml: "Sign the zip" right after "Zip the release", the secret RELEASE_SIGNING_KEY in that step alone, a real
  run stopping without it, the signature checked with Updater.ahk's key; the .sig published with the zip in the draft
  (both checked before it's published) and kept with a dry run's zip; AutoHotkey and Ahk2Exe pinned by tag and SHA-256,
  never "latest";
- RUN by AutoHotkey (skipped when it isn't on this computer): UpVerifySig on a zip signed with a key made for the test
  (good, the zip changed, a signature that isn't base64, the updater's own key - which didn't sign it), UpSigAsset on
  GitHub's JSON, UpSigNeeded on tags, and UpCheckSig against a small local server standing in for GitHub (127.0.0.1
  only): a signature that doesn't match, a release with none, one from before signing (put in unsigned), a signature
  that can't be downloaded, GitHub not answering; the latest release (an update) refused without a signature whatever
  its tag, and why a signature couldn't be checked (.NET's message) in the reason;
- RUN: UpFetch itself, in a %TEMP% of its own (FetchRun): an update with no signature never unpacked; an old one from
  Setup's Version list put in unsigned; with WIZ_MAXXING_SIGNING_KEY_FILE (the release key's private XML, never in the
  repository) a signed zip put in under its own tag only - its version.txt has to be the tag.
Everything in a new folder in %TEMP%, deleted with it.

AutoHotkey v2 is looked for as test_fix3_tests.py does (WIZ_AHK, Wiz-Maxxing-tools beside the repository, the usual
install, the PATH). Its script sends every warning to its output (#Warn ..., StdOut): no message box."""
import base64
import http.server
import os
import re
import shutil
import subprocess
import sys
import tempfile
import threading
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
UPDATER_AHK = os.path.join(ROOT, 'Updater.ahk')
V1COMPAT_AHK = os.path.join(ROOT, 'V1Compat.ahk')
RELEASE_YML = os.path.join(ROOT, '.github', 'workflows', 'release.yml')


def read(path):
    with open(path, 'rb') as f:
        return f.read().decode('utf-8-sig').replace('\r\n', '\n')


def fn(text, name):
    """an AutoHotkey function's body (its braces on lines of their own, indented as Updater.ahk has them)"""
    m = re.search(r'(?m)^' + re.escape(name) + r'\([^\n]*\)\n\t\{\n(.*?)\n\t\}\n', text, re.S)
    return m.group(1) if m else None


def find_ahk():
    cands = [os.environ.get('WIZ_AHK', ''),
             os.path.join(os.path.dirname(ROOT), 'Wiz-Maxxing-tools', 'AutoHotkey64.exe'),
             os.path.join(os.environ.get('ProgramFiles', r'C:\Program Files'), 'AutoHotkey', 'v2', 'AutoHotkey64.exe'),
             shutil.which('AutoHotkey64.exe') or '']
    for c in cands:
        if c and os.path.isfile(c):
            return c
    return None


AHK = find_ahk() if sys.platform == 'win32' else None
PS = shutil.which('powershell.exe') if sys.platform == 'win32' else None


def sign_key():
    m = re.search(r'(?m)^UpSignKey\(\)\n\t\{\n\treturn "(<RSAKeyValue>.*?</RSAKeyValue>)"\n\t\}', read(UPDATER_AHK))
    return m.group(1) if m else None


class SignKey(unittest.TestCase):
    def test_rsa_3072_public_only(self):
        key = sign_key()
        self.assertTrue(key, 'Updater.ahk: UpSignKey() returning an <RSAKeyValue>')
        mod = re.search(r'<Modulus>([A-Za-z0-9+/=]+)</Modulus>', key)
        exp = re.search(r'<Exponent>([A-Za-z0-9+/=]+)</Exponent>', key)
        self.assertTrue(mod and exp)
        n = int.from_bytes(base64.b64decode(mod.group(1)), 'big')
        self.assertEqual(n.bit_length(), 3072)
        self.assertEqual(int.from_bytes(base64.b64decode(exp.group(1)), 'big'), 65537)
        # (the public half only - never a private part in the repository)
        for part in ('<D>', '<P>', '<Q>', '<DP>', '<DQ>', '<InverseQ>'):
            self.assertNotIn(part, key)
        self.assertRegex(key, r'^[<>/+=A-Za-z0-9]+$', 'what UpVerifySig puts in the command as it is')

    def test_no_private_key_anywhere_in_the_updater(self):
        self.assertNotIn('<InverseQ>', read(UPDATER_AHK))
        self.assertNotIn('<InverseQ>', read(RELEASE_YML))


class Updater(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.text = read(UPDATER_AHK)

    def test_checked_before_unpacking(self):
        body = fn(self.text, 'UpFetch')
        self.assertTrue(body)
        check, unpack = body.find('UpCheckSig(rel, zip, &why, &signed)'), body.find('Expand-Archive')
        self.assertGreater(check, body.find('UpDownload(rel.zipUrl'))
        self.assertGreater(unpack, check, 'the signature before anything is unpacked')
        refused = body[check:unpack]
        self.assertIn('return false', refused)
        self.assertIn('V1Do(DirDelete, tmp, 1)', refused)

    def test_latest_reads_the_signature(self):
        self.assertIn('rel.sigUrl := UpSigAsset(resp, rel.zipName), rel.latest := true', fn(self.text, 'UpLatest'))

    def test_zip_is_the_tag_it_is_under(self):
        body = fn(self.text, 'UpFetch')
        self.assertIn('UpCheckSig(rel, zip, &why, &signed)', body)
        check = body.find('if (signed || UpSigNeeded(rel.tag))')
        self.assertGreater(check, body.find('Expand-Archive'))
        self.assertLess(check, body.rfind('return true'))
        self.assertIn(r'Trim(V1FileRead(src "\version.txt"), " `t`r`n")', body)
        self.assertIn('if (inZip !== rel.tag)', body)
        refused = body[check:body.rfind('return true')]
        self.assertIn('V1Do(DirDelete, tmp, 1)', refused)
        self.assertIn('return false', refused)

    def test_signed_since_v1_14_9(self):
        self.assertIn('UpCompare(tag, "v1.14.8") > 0', fn(self.text, 'UpSigNeeded'))

    def test_signature_download_small(self):
        self.assertRegex(self.text, r'(?m)^UpDownload\(assetUrl, token, file, &err, minSize := 100000\)$')
        self.assertIn('UpDownload(sigUrl, token, sig, &err, 100)', fn(self.text, 'UpCheckSig'))


class ReleaseYml(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.text = read(RELEASE_YML)
        cls.steps = re.split(r'\n(?=      - )', cls.text.split('\n    steps:\n', 1)[1])
        cls.names = [re.search(r'name: (.*)', s).group(1).strip() if re.search(r'^      - name: ', s, re.M) else s.strip()
                     for s in cls.steps]

    def step(self, name):
        hits = [s for s in self.steps if re.search(r'^      - name: ' + re.escape(name) + r'\s*$', s, re.M)]
        self.assertEqual(len(hits), 1, name)
        return hits[0]

    def test_sign_right_after_zip(self):
        i = self.names.index('Zip the release')
        self.assertEqual(self.names[i + 1], 'Sign the zip')
        self.assertLess(i + 1, self.names.index('Keep the zip (dry run)'))
        self.assertLess(i + 1, self.names.index('Publish the release'))

    def test_secret_only_in_the_sign_step(self):
        self.assertEqual(self.text.count('secrets.'), 1)
        sign = self.step('Sign the zip')
        self.assertIn('\n        env:\n          RELEASE_SIGNING_KEY: ${{ secrets.RELEASE_SIGNING_KEY }}\n        run: |', sign)
        self.assertNotIn('GH_TOKEN', sign)

    def test_sign_step(self):
        sign = self.step('Sign the zip')
        self.assertIn('throw "Set the repository secret RELEASE_SIGNING_KEY - see', sign)
        self.assertRegex(sign, r"if \(\$env:DRYRUN -eq 'true'\) \{ Write-Host \"::warning::[^\n]*; exit 0 \}")
        self.assertIn('SignData($bytes, [Security.Cryptography.HashAlgorithmName]::SHA256, '
                      '[Security.Cryptography.RSASignaturePadding]::Pkcs1)', sign)
        self.assertIn('"$zip.sig"', sign)
        # (checked with the updater's own key, read from Updater.ahk - by .NET here and by Windows PowerShell 5.1)
        self.assertIn("Get-Content -Raw -LiteralPath 'Updater.ahk'", sign)
        self.assertIn('$pub.VerifyData($bytes', sign)
        self.assertIn('[System.Security.Cryptography.RSACryptoServiceProvider]::new()', sign)
        self.assertIn('powershell -NoProfile -ExecutionPolicy Bypass -EncodedCommand', sign)
        # (the regex it reads the key with finds it in Updater.ahk)
        m = re.search(r"\$updater -notmatch '([^']+)'", sign)
        self.assertTrue(m)
        pat = m.group(1).replace('(?m)', '')
        got = re.search(pat, read(UPDATER_AHK), re.M)
        self.assertTrue(got)
        self.assertEqual(got.group(1), sign_key())

    def test_published_with_its_signature(self):
        pub = self.step('Publish the release')
        self.assertIn("$ghArgs = @($env:VERSION, $zip, $sig, '--repo'", pub)
        self.assertIn("'--draft'", pub)
        self.assertIn('foreach ($want in $zip, $sig)', pub)
        self.assertLess(pub.find('foreach ($want in $zip, $sig)'), pub.find('-F draft=false'), 'both there before it is published')
        keep = self.step('Keep the zip (dry run)')
        self.assertIn('Wiz-Maxxing-${{ inputs.version }}.zip.sig', keep)

    def test_tools_pinned(self):
        get = self.step('Get AutoHotkey v2 and Ahk2Exe')
        self.assertNotIn('releases/latest', get)
        self.assertIn('gh api "repos/$repo/releases/tags/$tag"', get)
        calls = re.findall(r"^          Get-Release '([^']+)' '([^']+)' '([^']+)' '([0-9A-F]{64})' '([^']+)'", get, re.M)
        self.assertEqual([(c[0], c[1], c[2], c[4]) for c in calls],
                         [('AutoHotkey/AutoHotkey', 'v2.0.32', 'AutoHotkey_2.0.32.zip', 'AutoHotkey64.exe'),
                          ('AutoHotkey/Ahk2Exe', 'Ahk2Exe1.1.37.02a2', 'Ahk2Exe1.1.37.02a2.zip', 'Ahk2Exe.exe')])
        self.assertIn('if ($got -ne $sha256) { throw', get)
        self.assertIn('To move to a newer one', get)


HARNESS = r'''#Requires AutoHotkey v2.0
#Warn VarUnset, StdOut
#Warn Unreachable, StdOut
#NoTrayIcon
#SingleInstance Off
;(test_decide2_release.py's - made by it in a folder of its own in %TEMP%, deleted with it)
V1Start()
UpdaterBlank()
OnError(HarnessError)
global root := "@ROOT@"
global UpTestApi, UpTestToken
UpTestToken := "test-token"

Out("verify|good|" UpVerifySig(root "\Wiz-Maxxing-v1.14.9.zip", root "\good.sig", FileRead(root "\pub.xml")))
Out("verify|changed|" UpVerifySig(root "\changed.zip", root "\good.sig", FileRead(root "\pub.xml")))
Out("verify|notbase64|" UpVerifySig(root "\Wiz-Maxxing-v1.14.9.zip", root "\notbase64.sig", FileRead(root "\pub.xml")))
Out("verify|updaterkey|" UpVerifySig(root "\Wiz-Maxxing-v1.14.9.zip", root "\good.sig"))
Out("verify|badkey|" UpVerifySig(root "\Wiz-Maxxing-v1.14.9.zip", root "\good.sig", "<RSAKeyValue>'x'</RSAKeyValue>"))
UpVerifySig(root "\Wiz-Maxxing-v1.14.9.zip", root "\notbase64.sig", FileRead(root "\pub.xml"), &err)
Out("verifyerr|notbase64|" err "|" (FileExist(root "\Wiz-Maxxing-v1.14.9.zip.sigerr") ? 1 : 0))
UpVerifySig(root "\Wiz-Maxxing-v1.14.9.zip", root "\good.sig", "<RSAKeyValue>'x'</RSAKeyValue>", &err)
Out("verifyerr|badkey|" err)

json := FileRead(root "\release.json")
Out("asset|sig|" UpSigAsset(json, "Wiz-Maxxing-v1.14.9.zip"))
Out("asset|other|" UpSigAsset(json, "Wiz-Maxxing-v1.14.8.zip"))
Out("asset|blank|" UpSigAsset(json, ""))
for i, tag in ["v1.14.8", "v1.14.9", "v1.15.0", "v1.14.5", "v0.99", "v1.14.10", "nonsense"]
	Out("needed|" tag "|" (UpSigNeeded(tag) ? 1 : 0))

UpTestApi := "@API@"
Check("nomatch", "v1.14.9", "")
Check("nosig", "v1.14.10", "")
Check("old", "v1.14.5", "")
Check("latestold", "v1.14.5", "", true)
Check("gone", "v1.14.9", "@API@/repos/Braehn/Wiz-Maxxing/releases/assets/404")
UpTestApi := "http://127.0.0.1:@DEADPORT@"
Check("offline", "v1.14.9", "")
Check("offlineold", "v1.14.6", "")
Out("done|1")
ExitApp(0)

Check(name, tag, sigUrl, latest := false)
	{
	global root
	rel := V1Obj({tag: tag, zipName: "Wiz-Maxxing-v1.14.9.zip", sigUrl: sigUrl})
	if (latest)
		rel.latest := true
	ok := UpCheckSig(rel, root "\Wiz-Maxxing-v1.14.9.zip", &why, &signed)
	Out("check|" name "|" (ok ? 1 : 0) "|" why "|" (signed ? 1 : 0))
	}

Out(text)
	{
	FileAppend(text "`n", "*", "UTF-8")
	}

HarnessError(e, mode)
	{
	Out("ERROR|" e.Message " (" e.What ", line " e.Line ")")
	ExitApp(2)
	}

#Include @UPDATER@
#Include @V1COMPAT@
'''


def asset(base, n, name):
    return ('    {\n      "url": "%s/repos/Braehn/Wiz-Maxxing/releases/assets/%d",\n      "id": %d,\n'
            '      "node_id": "RA_%d",\n      "name": "%s",\n      "label": "",\n      "size": 1\n    }' % (base, n, n, n, name))


def release_json(base, tag, names):
    return ('{\n  "url": "%s/repos/Braehn/Wiz-Maxxing/releases/1",\n  "tag_name": "%s",\n  "name": "%s",\n'
            '  "assets": [\n%s\n  ],\n  "body": "notes"\n}' % (base, tag, tag, ',\n'.join(
                asset(base, 100 + i, n) for i, n in enumerate(names))))


class FakeGitHub(http.server.BaseHTTPRequestHandler):
    routes = {}
    asked = []

    def do_GET(self):
        FakeGitHub.asked.append(self.path)
        body = FakeGitHub.routes.get(self.path)
        if body is None:
            self.send_response(404)
            self.end_headers()
            return
        self.send_response(200)
        self.send_header('Content-Length', str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def log_message(self, *args):
        pass


def powershell(script):
    r = subprocess.run([PS, '-NoProfile', '-ExecutionPolicy', 'Bypass', '-EncodedCommand',
                        base64.b64encode(script.encode('utf-16-le')).decode('ascii')],
                       capture_output=True, timeout=120, creationflags=getattr(subprocess, 'CREATE_NO_WINDOW', 0))
    if r.returncode != 0:
        raise AssertionError('powershell: ' + r.stderr.decode('utf-8', 'replace'))


@unittest.skipUnless(AHK and PS, 'AutoHotkey64.exe (v2) or Windows PowerShell not found')
class SignatureRun(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        tmp = os.path.realpath(tempfile.mkdtemp(prefix='wizmx-sig-'))
        cls.addClassCleanup(shutil.rmtree, tmp, True)
        cls.tmp = tmp
        p = lambda *parts: os.path.join(tmp, *parts)
        zip_bytes = b'PK\x03\x04' + os.urandom(300000)
        with open(p('Wiz-Maxxing-v1.14.9.zip'), 'wb') as f:
            f.write(zip_bytes)
        with open(p('changed.zip'), 'wb') as f:
            f.write(zip_bytes[:-1] + bytes([zip_bytes[-1] ^ 1]))
        with open(p('notbase64.sig'), 'w') as f:
            f.write('this is not base64 !!!')
        # (a key made for the test - .NET Framework, as the updater checks - and the zip signed with it)
        q = lambda s: "'" + s.replace("'", "''") + "'"
        powershell("$ErrorActionPreference = 'Stop'; $k = New-Object System.Security.Cryptography.RSACryptoServiceProvider 3072; "
                   "[IO.File]::WriteAllText(%s, $k.ToXmlString($false)); "
                   "$s = $k.SignData([IO.File]::ReadAllBytes(%s), 'SHA256'); "
                   "[IO.File]::WriteAllText(%s, [Convert]::ToBase64String($s))"
                   % (q(p('pub.xml')), q(p('Wiz-Maxxing-v1.14.9.zip')), q(p('good.sig'))))
        with open(p('good.sig'), 'rb') as f:
            good_sig = f.read()
        srv = http.server.ThreadingHTTPServer(('127.0.0.1', 0), FakeGitHub)
        cls.addClassCleanup(srv.server_close)
        cls.addClassCleanup(srv.shutdown)
        threading.Thread(target=srv.serve_forever, daemon=True).start()
        base = 'http://127.0.0.1:%d' % srv.server_address[1]
        # (a port nothing listens on: GitHub not answering)
        dead = http.server.HTTPServer(('127.0.0.1', 0), FakeGitHub)
        dead_port = dead.server_address[1]
        dead.server_close()
        FakeGitHub.routes = {
            '/repos/Braehn/Wiz-Maxxing/releases/tags/v1.14.9': release_json(
                base, 'v1.14.9', ['Wiz-Maxxing-v1.14.9.zip', 'Wiz-Maxxing-v1.14.9.zip.sig']).encode(),
            '/repos/Braehn/Wiz-Maxxing/releases/tags/v1.14.10': release_json(
                base, 'v1.14.10', ['Wiz-Maxxing-v1.14.9.zip']).encode(),
            '/repos/Braehn/Wiz-Maxxing/releases/assets/101': good_sig,
        }
        FakeGitHub.asked = []
        with open(p('release.json'), 'w', newline='\n') as f:
            f.write(release_json('https://api.github.com', 'v1.14.9',
                                 ['Wiz-Maxxing-v1.14.9.zip', 'Wiz-Maxxing-v1.14.9.zip.sig', 'Wiz-Maxxing-v1.14.8.zip']))
        harness = (HARNESS.replace('@ROOT@', tmp).replace('@API@', base).replace('@DEADPORT@', str(dead_port))
                   .replace('@UPDATER@', UPDATER_AHK).replace('@V1COMPAT@', V1COMPAT_AHK))
        with open(p('harness.ahk'), 'w', encoding='utf-8', newline='') as f:
            f.write(harness.replace('\n', '\r\n'))
        r = subprocess.run([AHK, '/ErrorStdOut', p('harness.ahk')], cwd=tmp, capture_output=True, timeout=180,
                           creationflags=getattr(subprocess, 'CREATE_NO_WINDOW', 0))
        cls.stdout = r.stdout.decode('utf-8', 'replace')
        cls.stderr = r.stderr.decode('utf-8', 'replace')
        cls.code = r.returncode
        cls.lines = [ln.rstrip('\r').split('|') for ln in cls.stdout.splitlines() if ln.strip()]
        try:
            with open(p('updater.log'), encoding='utf-8', errors='replace') as f:
                cls.log = f.read()
        except OSError:
            cls.log = ''
        cls.asked = list(FakeGitHub.asked)

    def got(self, *head):
        n = len(head)
        v = [ln[n:] for ln in self.lines if ln[:n] == list(head)]
        self.assertEqual(len(v), 1, (head, self.stdout, self.stderr))
        return v[0]

    def test_ran_clean(self):
        self.assertEqual(self.code, 0, (self.stdout, self.stderr))
        self.assertEqual(self.got('done'), ['1'])
        self.assertFalse([ln for ln in self.lines if ln[0] == 'ERROR'], self.stdout)
        self.assertNotIn('Warning', self.stdout + self.stderr)

    def test_verify(self):
        self.assertEqual(self.got('verify', 'good'), ['0'])
        self.assertEqual(self.got('verify', 'changed'), ['2'])
        self.assertEqual(self.got('verify', 'notbase64'), ['1'])
        self.assertEqual(self.got('verify', 'updaterkey'), ['2'], "the updater's key didn't sign it")
        self.assertEqual(self.got('verify', 'badkey'), ['1'], 'a key with a quote never goes in the command')

    def test_asset(self):
        self.assertEqual(self.got('asset', 'sig'), ['https://api.github.com/repos/Braehn/Wiz-Maxxing/releases/assets/101'])
        self.assertEqual(self.got('asset', 'other'), [''])
        self.assertEqual(self.got('asset', 'blank'), [''])

    def test_needed(self):
        want = {'v1.14.8': '0', 'v1.14.9': '1', 'v1.15.0': '1', 'v1.14.5': '0', 'v0.99': '0', 'v1.14.10': '1',
                'nonsense': '1'}
        for tag, v in want.items():
            self.assertEqual(self.got('needed', tag), [v], tag)

    def test_check(self):
        ok, why, signed = self.got('check', 'nomatch')
        self.assertEqual((ok, signed), ('0', '0'))
        self.assertIn("doesn't match the zip", why)
        self.assertIn('/repos/Braehn/Wiz-Maxxing/releases/assets/101', self.asked, 'the signature downloaded')
        ok, why, signed = self.got('check', 'nosig')
        self.assertEqual((ok, why), ('0', 'v1.14.10 has no signature (Wiz-Maxxing-v1.14.9.zip.sig) - every release since '
                                           'v1.14.9 is signed'))
        self.assertEqual(self.got('check', 'old'), ['1', '', '0'])
        self.assertIn('v1.14.5 is from before releases were signed (v1.14.9) - put in unsigned', self.log)
        ok, why, signed = self.got('check', 'gone')
        self.assertEqual(ok, '0')
        self.assertIn("its signature couldn't be downloaded (GitHub answered 404)", why)
        ok, why, signed = self.got('check', 'offline')
        self.assertEqual((ok, why), ('0', "its signature couldn't be looked up (no answer from GitHub (offline?))"))
        self.assertEqual(self.got('check', 'offlineold'), ['1', '', '0'])

    def test_latest_always_signed(self):
        # (an update - UpLatest's release - with no signature is refused whatever its tag: an old-looking one too, and
        # GitHub isn't asked for one by its tag)
        self.assertEqual(self.got('check', 'latestold'),
                         ['0', 'v1.14.5 has no signature (Wiz-Maxxing-v1.14.9.zip.sig) - an update is put in only signed', '0'])
        self.assertEqual(self.asked.count('/repos/Braehn/Wiz-Maxxing/releases/tags/v1.14.5'), 1,
                         "looked up for the Version list's old one only")

    def test_why_it_couldnt_be_checked(self):
        err, kept = self.got('verifyerr', 'notbase64')
        self.assertRegex(err, r'(?i)base-?64.* - exit 1$', ".NET's message and the exit code")
        self.assertEqual(kept, '0', 'the .sigerr file deleted once read')
        self.assertEqual(self.got('verifyerr', 'badkey'), ["the key isn't an <RSAKeyValue>"])


FETCH_HARNESS = r'''#Requires AutoHotkey v2.0
#Warn VarUnset, StdOut
#Warn Unreachable, StdOut
#NoTrayIcon
#SingleInstance Off
;(test_decide2_release.py's - its %TEMP% a folder of its own: UpFetch's wiz-maxxing-update is made in there)
V1Start()
UpdaterBlank()
OnError(HarnessError)
global UpTestApi, UpTestToken, UpQuiet
UpTestToken := "test-token", UpQuiet := true, UpTestApi := "@API@"
Out("temp|" A_Temp)
Fetch("latestunsigned", "v1.14.8", "", true)
Fetch("oldsetup", "v1.14.5", "", false)
if (@SIGNED@)
	{
	Fetch("good", "v1.14.9", "201", true)
	Fetch("retagged", "v9.9.9", "201", true)
	Fetch("retaggedold", "v1.14.5", "201", false)
	}
Out("done|1")
ExitApp(0)

Fetch(name, tag, sigId, latest)
	{
	base := UpTestApi "/repos/Braehn/Wiz-Maxxing/releases/assets/"
	rel := V1Obj({tag: tag, name: tag, zipName: "Wiz-Maxxing-v1.14.9.zip", zipUrl: base "200", sigUrl: sigId = "" ? "" : base sigId})
	if (latest)
		rel.latest := true
	ok := UpFetch(rel, &tmp, &src)
	Out("fetch|" name "|" (ok ? 1 : 0) "|" (ok ? Trim(FileRead(src "\version.txt"), " `t`r`n") : DirExist(A_Temp "\wiz-maxxing-update") ? "left" : "gone"))
	}

Out(text)
	{
	FileAppend(text "`n", "*", "UTF-8")
	}

HarnessError(e, mode)
	{
	Out("ERROR|" e.Message " (" e.What ", line " e.Line ")")
	ExitApp(2)
	}

#Include @UPDATER@
#Include @V1COMPAT@
'''


@unittest.skipUnless(AHK and PS, 'AutoHotkey64.exe (v2) or Windows PowerShell not found')
class FetchRun(unittest.TestCase):
    """UpFetch itself, the zip served by a small local server (127.0.0.1): an update with no signature is never unpacked,
    whatever its tag; an old one from Setup's Version list goes in unsigned. With the release key's private half
    (WIZ_MAXXING_SIGNING_KEY_FILE: its XML file - never in the repository) a zip signed with it is put in under its own
    tag only: under another (a newer-looking v9.9.9, or an old v1.14.5) it's refused after unpacking"""

    @classmethod
    def setUpClass(cls):
        tmp = os.path.realpath(tempfile.mkdtemp(prefix='wizmx-fetch-'))
        cls.addClassCleanup(shutil.rmtree, tmp, True)
        p = lambda *parts: os.path.join(tmp, *parts)
        os.makedirs(p('temp'))
        # (a release's zip as release.yml makes it: one top folder, the exes UpFetch looks for, version.txt v1.14.9)
        import zipfile
        zpath = p('Wiz-Maxxing-v1.14.9.zip')
        with zipfile.ZipFile(zpath, 'w') as z:
            for name in ('AutoFarmer/Autofarmer.ahk', 'Wiz-Maxxing.exe', 'Setup.exe', 'AutoFarmer/Autofarmer.exe',
                         'AutoFarmer/StatsReader.exe', 'AutoQuester/AutoQuester.exe'):
                z.writestr('Wiz-Maxxing/' + name, 'test')
            z.writestr('Wiz-Maxxing/version.txt', 'v1.14.9\r\n')
            z.writestr('Wiz-Maxxing/pad.bin', os.urandom(200000))
        with open(zpath, 'rb') as f:
            zip_bytes = f.read()
        routes = {'/repos/Braehn/Wiz-Maxxing/releases/assets/200': zip_bytes}
        keyfile = os.environ.get('WIZ_MAXXING_SIGNING_KEY_FILE', '')
        cls.signed = bool(keyfile and os.path.isfile(keyfile))
        if cls.signed:
            q = lambda s: "'" + s.replace("'", "''") + "'"
            powershell("$ErrorActionPreference = 'Stop'; $k = [System.Security.Cryptography.RSACryptoServiceProvider]::new(); "
                       "$k.FromXmlString([IO.File]::ReadAllText(%s)); "
                       "[IO.File]::WriteAllText(%s, [Convert]::ToBase64String($k.SignData([IO.File]::ReadAllBytes(%s), 'SHA256')))"
                       % (q(keyfile), q(p('zip.sig')), q(zpath)))
            with open(p('zip.sig'), 'rb') as f:
                routes['/repos/Braehn/Wiz-Maxxing/releases/assets/201'] = f.read()
        srv = http.server.ThreadingHTTPServer(('127.0.0.1', 0), FakeGitHub)
        cls.addClassCleanup(srv.server_close)
        cls.addClassCleanup(srv.shutdown)
        threading.Thread(target=srv.serve_forever, daemon=True).start()
        FakeGitHub.routes = routes
        FakeGitHub.asked = []
        harness = (FETCH_HARNESS.replace('@API@', 'http://127.0.0.1:%d' % srv.server_address[1])
                   .replace('@SIGNED@', 'true' if cls.signed else 'false')
                   .replace('@UPDATER@', UPDATER_AHK).replace('@V1COMPAT@', V1COMPAT_AHK))
        with open(p('harness.ahk'), 'w', encoding='utf-8', newline='') as f:
            f.write(harness.replace('\n', '\r\n'))
        env = dict(os.environ, TMP=p('temp'), TEMP=p('temp'))
        r = subprocess.run([AHK, '/ErrorStdOut', p('harness.ahk')], cwd=tmp, capture_output=True, timeout=240, env=env,
                           creationflags=getattr(subprocess, 'CREATE_NO_WINDOW', 0))
        cls.tmp = tmp
        cls.stdout = r.stdout.decode('utf-8', 'replace')
        cls.stderr = r.stderr.decode('utf-8', 'replace')
        cls.code = r.returncode
        cls.lines = [ln.rstrip('\r').split('|') for ln in cls.stdout.splitlines() if ln.strip()]
        try:
            with open(p('updater.log'), encoding='utf-8', errors='replace') as f:
                cls.log = f.read()
        except OSError:
            cls.log = ''
        cls.asked = list(FakeGitHub.asked)

    got = SignatureRun.got

    def test_ran_clean(self):
        self.assertEqual(self.code, 0, (self.stdout, self.stderr))
        self.assertEqual(self.got('done'), ['1'])
        self.assertFalse([ln for ln in self.lines if ln[0] == 'ERROR'], self.stdout)
        self.assertNotIn('Warning', self.stdout + self.stderr)
        # (its own %TEMP% - never the running bot's wiz-maxxing-update)
        self.assertEqual(os.path.normcase(os.path.realpath(self.got('temp')[0])),
                         os.path.normcase(os.path.join(self.tmp, 'temp')))

    def test_update_never_unsigned(self):
        self.assertEqual(self.got('fetch', 'latestunsigned'), ['0', 'gone'])
        self.assertIn('the update to v1.14.8 was refused: v1.14.8 has no signature (Wiz-Maxxing-v1.14.9.zip.sig) - an '
                      'update is put in only signed - nothing was changed', self.log)
        self.assertNotIn('/repos/Braehn/Wiz-Maxxing/releases/tags/v1.14.8', self.asked)

    def test_old_one_from_setup_unsigned(self):
        self.assertEqual(self.got('fetch', 'oldsetup'), ['1', 'v1.14.9'])
        self.assertIn('v1.14.5 is from before releases were signed (v1.14.9) - put in unsigned', self.log)

    def test_signed_zip_only_under_its_tag(self):
        if not self.signed:
            self.skipTest('WIZ_MAXXING_SIGNING_KEY_FILE (the release key\'s private XML) not set')
        self.assertEqual(self.got('fetch', 'good'), ['1', 'v1.14.9'])
        self.assertEqual(self.got('fetch', 'retagged'), ['0', 'gone'])
        self.assertIn('the update to v9.9.9 was refused: its zip is v1.14.9, not v9.9.9 - it isn\'t the release as it '
                      'was signed - nothing was changed', self.log)
        self.assertEqual(self.got('fetch', 'retaggedold'), ['0', 'gone'])
        self.assertIn('its zip is v1.14.9, not v1.14.5', self.log)


if __name__ == '__main__':
    unittest.main()
