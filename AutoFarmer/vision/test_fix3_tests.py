"""test_fix3_tests.py - the updater's and Setup's keep-your-data code RUN by AutoHotkey on folders of fake files, not
read off its source (x-tests-5, 2026-11-28). python -m unittest test_fix3_tests  (from AutoFarmer\\vision)

Every case runs the real functions - Updater.ahk and V1Compat.ahk #Included as they are, Setup.ahk's SuCopyMine taken
out of it word for word (Setup.ahk itself can't be #Included: its start would run) - in one small script this test
writes into a new folder in %TEMP%, on fake installs made there. Nothing else is touched: the script stops before it
calls anything on a path outside that folder, and the folder goes when the test is done.

- UpLearnedSlots: the slots learned\\cards.txt says cards went into - from your catalog and the release's - and the
  pictures learned\\slots_written.txt says the bot moved there; the catalog's own header (it has eight fields too) and a
  catalog that isn't there count for nothing;
- UpCopy: the release over your install - your settings, learned cards, learned slot pictures (in any picture set,
  their .raw too), dashboard and walker memory kept; a slot picture the bot took away itself not put back; every file
  it replaces copied aside first; version.txt left for the update to set;
- UpCopy failing partway (a file held open with no sharing - a running program's - can't be written or moved) and
  UpRollback: the folder exactly as it was, the new files gone, a file that was moved out of the way (read-only: copied
  over it fails, renamed it goes) back under its own name, no .old left behind;
- UpMergeStats: only the new release's settings you don't have yet (any case) added at the end with their comment, under
  a line that says so; yours as they were, byte for byte; a second run adds nothing; your file not there - none made;
- SuCopyMine: your settings, learned cards, slot pictures, routes, dungeons, decks and walker memory copied across - not
  the backups, the made pictures, the logs, the bot's own files - over what's there, and the count it says is the files
  it copied.

Not run here: SuInstallHome's choice between UpCopy (an install already there) and DirCopy (a new one) - it closes the
bots and the watcher and shows MsgBoxes on its way, so only its source order is checked (test_fix2_setup_release.py).

AutoHotkey v2 is looked for in WIZ_AHK (its path), then the Wiz-Maxxing-tools folder beside the repository, then the
usual install and the PATH; none there - every case here is skipped."""
import ctypes
import os
import re
import shutil
import stat
import subprocess
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
AF = os.path.dirname(HERE)              # the AutoFarmer folder
ROOT = os.path.dirname(AF)              # the repository
SETUP_AHK = os.path.join(ROOT, 'Setup.ahk')
UPDATER_AHK = os.path.join(ROOT, 'Updater.ahk')
V1COMPAT_AHK = os.path.join(ROOT, 'V1Compat.ahk')


def find_ahk():
    """AutoHotkey64.exe (v2) - None when it isn't on this computer"""
    cands = [os.environ.get('WIZ_AHK', ''),
             os.path.join(os.path.dirname(ROOT), 'Wiz-Maxxing-tools', 'AutoHotkey64.exe'),
             os.path.join(os.environ.get('ProgramFiles', r'C:\Program Files'), 'AutoHotkey', 'v2', 'AutoHotkey64.exe'),
             shutil.which('AutoHotkey64.exe') or '']
    for c in cands:
        if c and os.path.isfile(c):
            return c
    return None


AHK = find_ahk() if sys.platform == 'win32' else None


def su_copy_mine_source():
    """Setup.ahk's SuCopyMine as it is there - from its first line to the tab-indented brace that ends it"""
    with open(SETUP_AHK, 'rb') as f:
        text = f.read().decode('utf-8-sig')
    m = re.search(r'^SuCopyMine\(from, to\)\r?\n\t\{.*?^\t\}\r?$', text, re.M | re.S)
    return m.group(0) if m else None


# ---- the fake installs (rel path -> bytes) ----

HEADER = (b'; Cards AutoFarmer learned by itself (CardLearn.ahk), one per line:\r\n'
          b"; id|school it was learned for|type|pips|pips guessed (1)|number on the card|single target (1)|slot it's "
          b'used as|UI scale|picture set|when|text read off it\r\n')
#(your catalog: one card in balance\hit2 - written Balance\Hit2, slots are any case - one with too few fields, one
#with no slot)
MY_CARDS = HEADER + (b'c1|balance|damage|2|0|160|1|Balance\\Hit2|1.144|ui1.144|20261017102906|160-200 (Scorpion)\r\n'
                     b'c2|balance|ward|0|0|50|0\r\n'
                     b'c3|balance|ward|0|0|50|0||1.144|ui1.144|20261017102906|-50%\r\n')
#(the bot moved these slot pictures itself - one with spaces around it, a blank line)
MY_WRITTEN = b'ui1.144\\balance\\hit3.png\r\n\r\n  balance\\trap.png  \r\n'
#(the release's catalog: a card in ice\aoe1)
REL_CARDS = HEADER + b'r1|ice|aoe|3|0|200|0|ice\\aoe1|1.144|ui1.144|20261101000000|200 to all\r\n'

YOUR_INSTALL = {
    'version.txt': b'v1.14.5\r\n',
    'AutoFarmer\\PlayerStats.txt': b'damage:160\r\nmine:1\r\n',
    'AutoFarmer\\dashboard.ini': b'[Dash]\r\nx=10\r\n',
    'AutoFarmer\\resources\\characters.txt': b'my wizards\r\n',
    'AutoFarmer\\learned\\cards.txt': MY_CARDS,
    'AutoFarmer\\learned\\slots_written.txt': MY_WRITTEN,
    'AutoFarmer\\balance\\hit2.png': b'MY LEARNED HIT2',
    'AutoFarmer\\ui1.144\\balance\\hit2.raw.png': b'MY LEARNED HIT2 RAW',
    'AutoFarmer\\ui1.144\\balance\\hit3.png': b'MY MOVED HIT3',
    'AutoFarmer\\ice\\aoe1.png': b'MY ICE AOE1',
    'AutoFarmer\\balance\\hit1.png': b'old hit1',
    'AutoFarmer\\Spells.ahk': b'old spells',
    'AutoFarmer\\Draw.ahk': b'old draw',
    'AutoQuester\\resources\\walk_memory.txt': b'my walk memory\r\n',
    'AutoFarmer\\debug.log': b'my log\r\n',
}

RELEASE = {
    'version.txt': b'v1.14.8\r\n',
    'AutoFarmer\\PlayerStats.txt': b'damage:100\r\nnewone:5\r\n',
    'AutoFarmer\\dashboard.ini': b'[Dash]\r\nx=0\r\n',
    'AutoFarmer\\resources\\characters.txt': b'shipped\r\n',
    'AutoFarmer\\learned\\cards.txt': REL_CARDS,
    'AutoFarmer\\balance\\hit2.png': b'NEW hit2',
    'AutoFarmer\\ui1.144\\balance\\hit2.raw.png': b'NEW hit2 raw',
    'AutoFarmer\\ui1.144\\balance\\hit3.png': b'NEW hit3',
    'AutoFarmer\\ice\\aoe1.png': b'NEW aoe1',
    'AutoFarmer\\balance\\trap.png': b'NEW trap',
    'AutoFarmer\\balance\\hit1.png': b'NEW hit1',
    'AutoFarmer\\Spells.ahk': b'NEW spells',
    'AutoFarmer\\Draw.ahk': b'NEW draw',
    'AutoFarmer\\NewThing.ahk': b'NEW thing',
    'AutoFarmer\\ice\\hit1.png': b'NEW ice hit1',
    'AutoQuester\\resources\\walk_memory.txt': b'shipped walk memory\r\n',
}

#(what UpCopy does with each of the release's files over your install)
KEPT = {'AutoFarmer\\PlayerStats.txt', 'AutoFarmer\\dashboard.ini', 'AutoFarmer\\resources\\characters.txt',
        'AutoFarmer\\learned\\cards.txt', 'AutoFarmer\\balance\\hit2.png', 'AutoFarmer\\ui1.144\\balance\\hit2.raw.png',
        'AutoFarmer\\ui1.144\\balance\\hit3.png', 'AutoFarmer\\ice\\aoe1.png', 'AutoFarmer\\balance\\trap.png',
        'AutoQuester\\resources\\walk_memory.txt'}
REPLACED = {'AutoFarmer\\balance\\hit1.png', 'AutoFarmer\\Spells.ahk', 'AutoFarmer\\Draw.ahk'}
CREATED = {'AutoFarmer\\NewThing.ahk', 'AutoFarmer\\ice\\hit1.png'}

#(SuCopyMine's folder: yours, and what isn't)
COPY_FROM = {
    'version.txt': b'v1.14.5\r\n',
    'updater.ini': b'[u]\r\n',
    'AutoFarmer\\PlayerStats.txt': b'damage:170\r\n',
    'AutoFarmer\\dashboard.ini': b'[Dash]\r\n',
    'AutoFarmer\\learned\\cards.txt': MY_CARDS,
    'AutoFarmer\\learned\\c1.card.png': b'card',
    'AutoFarmer\\balance\\hit2.png': b'MY LEARNED HIT2',
    'AutoFarmer\\balance\\hit1.png': b'shipped hit1',
    'AutoFarmer\\Spells.ahk': b'spells',
    'AutoFarmer\\routes\\r1.txt': b'route',
    'AutoFarmer\\dungeons\\d1.txt': b'dungeon',
    'AutoFarmer\\decks\\k1.txt': b'deck',
    'AutoFarmer\\backups\\PlayerStats (before 1.14).txt': b'backup',
    'AutoFarmer\\generated\\g.png': b'made',
    'AutoFarmer\\debug.log': b'log',
    'AutoFarmer\\vision\\vision.log': b'log',
    'AutoQuester\\resources\\walk_memory.txt': b'walk',
    'AutoQuester\\resources\\known_zones.txt': b'zones',
}
COPIED_MINE = {'updater.ini', 'AutoFarmer\\PlayerStats.txt', 'AutoFarmer\\dashboard.ini', 'AutoFarmer\\learned\\cards.txt',
               'AutoFarmer\\learned\\c1.card.png', 'AutoFarmer\\balance\\hit2.png', 'AutoFarmer\\routes\\r1.txt',
               'AutoFarmer\\dungeons\\d1.txt', 'AutoFarmer\\decks\\k1.txt', 'AutoQuester\\resources\\walk_memory.txt',
               'AutoQuester\\resources\\known_zones.txt'}

#(UpMergeStats: yours, and the new release's)
STATS_MINE = (b'damage:160\r\n; my own note\r\npierce:7\r\nKillMargin:20\r\n')
STATS_MINE_NO_END = b'damage:160\r\npierce:7'
STATS_NEW = (b'damage:100\r\n'
             b'; pierce: your pierce %\r\npierce:0\r\n'
             b'\r\n'
             b'; newsetting: what it does\r\n; (its second comment line)\r\nnewsetting:5\r\n'
             b'; a comment the blank line below ends\r\n'
             b'\r\n'
             b'killmargin:15\r\n'
             b'; other.key: spaces around the colon\r\nother.key : 3\r\n')
STATS_ADDED = (b'\r\n; ---- Added by the update to v9.9 (new settings; yours above are kept) ----\r\n'
               b'; newsetting: what it does\r\n; (its second comment line)\r\nnewsetting:5\r\n'
               b'; other.key: spaces around the colon\r\nother.key : 3\r\n')

HARNESS = r'''#Requires AutoHotkey v2.0
#NoTrayIcon
#SingleInstance Off
;(test_fix3_tests.py's - made by it in a folder of its own in %TEMP%, deleted with it)
V1Start()
UpdaterBlank()
OnError(HarnessError)
global root := "@ROOT@"
Out("start|" A_AhkVersion)

slots := UpLearnedSlots(G(root "\mine\AutoFarmer\learned\cards.txt"), G(root "\release\AutoFarmer\learned\cards.txt"), G(root "\nowhere\AutoFarmer\learned\cards.txt"))
for k, v in slots
	Out("slot|" k)

OutRes("copy", UpCopy(G(root "\release"), G(root "\mine"), G(root "\rollback1")))

res := UpCopy(G(root "\release"), G(root "\fail"), G(root "\rollback2"))
OutRes("fail", res)
Out("fail|afterCopy|" FileRead(G(root "\fail\AutoFarmer\NewThing.ahk")))
UpRollback(res, G(root "\fail"), G(root "\rollback2"))
Out("rolledBack|1")

UpMergeStats(G(root "\stats\new.txt"), G(root "\stats\mine.txt"), "v9.9")
first := FileRead(G(root "\stats\mine.txt"))
UpMergeStats(G(root "\stats\new.txt"), G(root "\stats\mine.txt"), "v9.9")
Out("mergeAgainSame|" (FileRead(G(root "\stats\mine.txt")) == first ? 1 : 0))
UpMergeStats(G(root "\stats\new.txt"), G(root "\stats\mine_no_end.txt"), "v9.9")
UpMergeStats(G(root "\stats\new.txt"), G(root "\stats\none.txt"), "v9.9")
Out("mergeNoneMade|" (FileExist(G(root "\stats\none.txt")) = "" ? 1 : 0))
UpMergeStats(G(root "\stats\missing_new.txt"), G(root "\stats\mine_alone.txt"), "v9.9")

Out("suCopyMine|" SuCopyMine(G(root "\from"), G(root "\to")))
Out("done|1")
ExitApp(0)

;(the test's own folder or nothing: a path outside it stops the script before anything is done with it)
G(p)
	{
	global root
	if (InStr(p "\", root "\") != 1 || InStr(p, ".."))
		{
		Out("ERROR|outside the test's folder: " p)
		ExitApp(3)
		}
	return p
	}

Out(text)
	{
	FileAppend(text "`n", "*")
	}

OutRes(tag, res)
	{
	Out(tag "|copied|" res.copied)
	Out(tag "|kept|" res.kept)
	for i, rel in res.failed
		Out(tag "|failed|" rel)
	for i, rel in res.backups
		Out(tag "|backup|" rel)
	for i, rel in res.created
		Out(tag "|created|" rel)
	for i, r in res.renamed
		Out(tag "|renamed|" r.rel)
	}

HarnessError(e, mode)
	{
	Out("ERROR|" e.Message " (" e.What ", line " e.Line ")")
	ExitApp(2)
	}

#Include @SUCOPYMINE@
#Include @UPDATER@
#Include @V1COMPAT@
'''


def write_tree(base, files):
    for rel, data in files.items():
        p = os.path.join(base, *rel.split('\\'))
        os.makedirs(os.path.dirname(p), exist_ok=True)
        with open(p, 'wb') as f:
            f.write(data)


def read_tree(base):
    """rel path -> bytes of every file under base"""
    out = {}
    for d, _, names in os.walk(base):
        for n in names:
            p = os.path.join(d, n)
            with open(p, 'rb') as f:
                out[os.path.relpath(p, base).replace('/', '\\')] = f.read()
    return out


def hold_open(path):
    """path opened the way a running program has its file: others may read it - not write it, nor move or delete it"""
    k32 = ctypes.WinDLL('kernel32', use_last_error=True)
    k32.CreateFileW.restype = ctypes.c_void_p
    k32.CreateFileW.argtypes = [ctypes.c_wchar_p, ctypes.c_uint32, ctypes.c_uint32, ctypes.c_void_p, ctypes.c_uint32,
                                ctypes.c_uint32, ctypes.c_void_p]
    h = k32.CreateFileW(path, 0x80000000, 0x1, None, 3, 0x80, None)   # GENERIC_READ, FILE_SHARE_READ, OPEN_EXISTING
    if h in (None, ctypes.c_void_p(-1).value):
        raise OSError(ctypes.get_last_error(), 'could not hold ' + path)
    return h


def let_go(h):
    k32 = ctypes.WinDLL('kernel32')
    k32.CloseHandle.argtypes = [ctypes.c_void_p]
    k32.CloseHandle(h)


def inside(path, base):
    """path is base or under it - on another drive it isn't (commonpath throws there: "don't have the same drive")"""
    path, base = os.path.normcase(os.path.abspath(path)), os.path.normcase(os.path.abspath(base))
    try:
        return os.path.commonpath([path, base]) == base
    except ValueError:
        return False


def rm_tree(path):
    def writable(fn, p, _exc):
        os.chmod(p, stat.S_IWRITE)
        fn(p)
    if os.path.isdir(path):
        shutil.rmtree(path, onerror=writable)


@unittest.skipUnless(AHK, 'AutoHotkey64.exe (v2) not found - set WIZ_AHK to its path')
class KeepYourData(unittest.TestCase):
    """one run of the script over the fake installs; each test checks a part of what it did"""

    @classmethod
    def setUpClass(cls):
        src = su_copy_mine_source()
        assert src, 'Setup.ahk: SuCopyMine(from, to) not found'
        tmp = os.path.realpath(tempfile.mkdtemp(prefix='wizmx-keepdata-'))
        #(the folder goes whatever happens from here - a class cleanup runs even when setUpClass throws, which
        #tearDownClass doesn't: a hung AutoHotkey past its 120 s, a file that can't be held, an assert below)
        cls.addClassCleanup(rm_tree, tmp)
        #(never a real folder: the system's temp, not the repository or an install)
        assert inside(tmp, os.path.realpath(tempfile.gettempdir())), tmp
        assert not inside(tmp, ROOT), tmp
        cls.tmp = tmp
        p = lambda *parts: os.path.join(tmp, *parts)
        write_tree(p('mine'), YOUR_INSTALL)
        write_tree(p('fail'), YOUR_INSTALL)
        write_tree(p('release'), RELEASE)
        write_tree(p('from'), COPY_FROM)
        write_tree(p('to'), {'AutoFarmer\\PlayerStats.txt': b'damage:1\r\n', 'AutoFarmer\\Spells.ahk': b'to spells'})
        write_tree(p('stats'), {'mine.txt': STATS_MINE, 'new.txt': STATS_NEW, 'mine_no_end.txt': STATS_MINE_NO_END,
                                'mine_alone.txt': STATS_MINE})
        cls.fail_before = read_tree(p('fail'))
        #(SuCopyMine needs a file of its own: it's #Included as it is in Setup.ahk)
        with open(p('sucopymine.ahk'), 'w', encoding='utf-8', newline='') as f:
            f.write(src + '\r\n')
        harness = (HARNESS.replace('@ROOT@', tmp).replace('@SUCOPYMINE@', p('sucopymine.ahk'))
                   .replace('@UPDATER@', UPDATER_AHK).replace('@V1COMPAT@', V1COMPAT_AHK))
        with open(p('harness.ahk'), 'w', encoding='utf-8', newline='') as f:
            # (warnings to stdout first: a #Warn warning is a MessageBox on the user's desktop by default, even with
            # /ErrorStdOut and no window - 2026-11-28, the user's screenshot)
            f.write(('#Warn VarUnset, StdOut\n#Warn Unreachable, StdOut\n' + harness).replace('\n', '\r\n'))
        #(the update that fails partway: Spells.ahk held open by "a running program", Draw.ahk read-only - copying
        #over it fails, so it's moved out of the way)
        draw = p('fail', 'AutoFarmer', 'Draw.ahk')
        os.chmod(draw, stat.S_IREAD)
        held = hold_open(p('fail', 'AutoFarmer', 'Spells.ahk'))
        try:
            r = subprocess.run([AHK, '/ErrorStdOut', p('harness.ahk')], cwd=tmp, capture_output=True, timeout=120,
                               creationflags=getattr(subprocess, 'CREATE_NO_WINDOW', 0))
        finally:
            let_go(held)
        cls.stdout = r.stdout.decode('utf-8', 'replace')
        cls.stderr = r.stderr.decode('utf-8', 'replace')
        cls.code = r.returncode
        cls.lines = [ln.rstrip('\r').split('|') for ln in cls.stdout.splitlines() if ln.strip()]
        cls.trees = {name: read_tree(p(name)) for name in ('mine', 'fail', 'rollback1', 'to', 'stats')}
        cls.draw_readonly = not os.access(draw, os.W_OK)

    def got(self, *head):
        """the output lines that start with head - their remaining fields"""
        n = len(head)
        return [ln[n:] for ln in self.lines if ln[:n] == list(head)]

    def one(self, *head):
        v = self.got(*head)
        self.assertEqual(len(v), 1, (head, self.stdout))
        return v[0][0]

    def test_ran_to_the_end(self):
        self.assertEqual(self.code, 0, self.stdout + self.stderr)
        self.assertEqual(self.got('ERROR'), [], self.stdout + self.stderr)
        self.assertTrue(self.one('start').startswith('2.'), 'AutoHotkey v2')
        self.assertEqual(self.one('done'), '1')

    # ---- UpLearnedSlots ----

    def test_learned_slots(self):
        self.assertEqual(sorted(v[0] for v in self.got('slot')),
                         sorted(['balance\\hit2', 'ice\\aoe1', 'file:ui1.144\\balance\\hit3.png',
                                 'file:balance\\trap.png']),
                         "both catalogs' slots (any case), slots_written.txt's pictures trimmed - not the header's "
                         "\"slot it's used as\", a line with too few fields or no slot, a catalog that isn't there")

    # ---- UpCopy over your install ----

    def test_copy_counts(self):
        self.assertEqual(self.got('copy', 'failed'), [])
        self.assertEqual(int(self.one('copy', 'kept')), len(KEPT))
        self.assertEqual(int(self.one('copy', 'copied')), len(REPLACED) + len(CREATED))
        self.assertEqual({v[0] for v in self.got('copy', 'backup')}, REPLACED)
        self.assertEqual({v[0] for v in self.got('copy', 'created')}, CREATED)
        self.assertEqual(self.got('copy', 'renamed'), [])

    def test_copy_keeps_yours(self):
        mine = self.trees['mine']
        for rel in KEPT - {'AutoFarmer\\balance\\trap.png'}:
            self.assertEqual(mine[rel], YOUR_INSTALL[rel], rel + ' is yours - kept')
        self.assertNotIn('AutoFarmer\\balance\\trap.png', mine,
                         'a slot picture the bot took away itself (slots_written.txt) is not put back')
        for rel in ('AutoFarmer\\learned\\slots_written.txt', 'AutoFarmer\\debug.log'):
            self.assertEqual(mine[rel], YOUR_INSTALL[rel], rel)

    def test_copy_puts_the_new_files_in(self):
        mine = self.trees['mine']
        for rel in REPLACED | CREATED:
            self.assertEqual(mine[rel], RELEASE[rel], rel)
        self.assertEqual(mine['version.txt'], YOUR_INSTALL['version.txt'],
                         "version.txt is the update's to set, once everything's in")
        self.assertEqual(set(mine), set(YOUR_INSTALL) | CREATED)

    def test_copy_sets_the_old_ones_aside(self):
        back = self.trees['rollback1']
        self.assertEqual(set(back), REPLACED)
        for rel in REPLACED:
            self.assertEqual(back[rel], YOUR_INSTALL[rel], rel)

    # ---- UpCopy failing partway, UpRollback ----

    def test_fail_found(self):
        self.assertEqual([v[0] for v in self.got('fail', 'failed')], ['AutoFarmer\\Spells.ahk'],
                         'the file held open can be neither written nor moved')
        self.assertEqual([v[0] for v in self.got('fail', 'renamed')], ['AutoFarmer\\Draw.ahk'],
                         'the read-only one is moved out of the way and the new one put in')
        self.assertEqual({v[0] for v in self.got('fail', 'created')}, CREATED)
        self.assertEqual(self.one('fail', 'afterCopy'), 'NEW thing', 'the new files were in before the roll back')
        self.assertEqual(self.one('rolledBack'), '1')

    def test_rollback_puts_everything_back(self):
        after = self.trees['fail']
        self.assertEqual(sorted(after), sorted(self.fail_before), 'no new file left, no .old left, none missing')
        for rel, data in self.fail_before.items():
            self.assertEqual(after[rel], data, rel + ' as it was')
        self.assertTrue(self.draw_readonly, 'Draw.ahk back is the one that was there (read-only), not a copy')

    # ---- UpMergeStats ----

    def test_merge_adds_only_new_settings(self):
        self.assertEqual(self.trees['stats']['mine.txt'], STATS_MINE + STATS_ADDED)

    def test_merge_twice_adds_nothing_more(self):
        self.assertEqual(self.one('mergeAgainSame'), '1')

    def test_merge_without_a_last_line_end(self):
        got = self.trees['stats']['mine_no_end.txt']
        self.assertTrue(got.startswith(STATS_MINE_NO_END + b'\r\n; ---- Added by'), got)
        self.assertIn(b'\r\nkillmargin:15\r\n', got, 'a setting you lack is added')
        self.assertNotIn(b'pierce:0', got)

    def test_merge_needs_both_files(self):
        self.assertEqual(self.one('mergeNoneMade'), '1', 'no PlayerStats.txt of yours - none made')
        self.assertEqual(self.trees['stats']['mine_alone.txt'], STATS_MINE, 'no new one - yours as it was')

    # ---- SuCopyMine ----

    def test_setup_copies_yours(self):
        to = self.trees['to']
        self.assertEqual(int(self.one('suCopyMine')), len(COPIED_MINE))
        self.assertEqual(set(to), COPIED_MINE | {'AutoFarmer\\Spells.ahk'})
        for rel in COPIED_MINE:
            self.assertEqual(to[rel], COPY_FROM[rel], rel + ' copied over what was there')
        self.assertEqual(to['AutoFarmer\\Spells.ahk'], b'to spells', "the bot's own file there left alone")


if __name__ == '__main__':
    unittest.main()
