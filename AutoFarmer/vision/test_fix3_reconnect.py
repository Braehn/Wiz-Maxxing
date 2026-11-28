"""test_fix3_reconnect.py - the 2026-11-28 re-check's Reconnect fix (gap5-4; the AHK source read, not run - the rule it
follows mirrored here and run on the cases seen). Standard library only:
python -m unittest test_fix3_reconnect  (from AutoFarmer\\vision)

Pins: a message box in the game's log while logging in, with another Wizard101 open beside it (both write the one
WizardClient.log, its lines saying nothing of which client wrote them) and the game's memory not read (the helper off, an
older one, its GUI root not the game area's shape): taken as this login's answer - RcFail closing the game, RcMarkBad -
only when the box's own words are read on this game's window (RcBoxOnGame: its three longest words of 5 letters or more,
not the login box's labels - and only when the client picked, GamePid, is the one being logged in, RcPid); otherwise logged
and left to RcLoginStep, a maintenance box still setting RcMaintAt (the 4-try stop not counting meanwhile)."""
import os
import re
import unittest

from test_fix2_reconnect import read, function, code, ahk_rx


def box_words(msg):
    """RcBoxOnGame's words, mirrored: letters-only runs of 5+, lower-cased, first seen kept, the login box's labels left
    out, the three longest (AHK Sort "N R" on "len<tab>word" lines: longest first)"""
    seen, lines = set(), []
    for m in re.finditer(r'[A-Za-z]{5,}', msg):
        w = m.group(0).lower()
        if w in seen or re.match(r'^(account|password|username|login|logging|remember|create|forgot|upgrade)$', w):
            continue
        seen.add(w)
        lines.append((len(w), w))
    lines.sort(key=lambda t: -t[0])
    return [w for _, w in lines[:3]]


class OtherClientsBox(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.rc = read('Reconnect.ahk')
        lg = code(function(cls.rc, 'RcLogLine'))
        cls.login = lg[lg.index('if (RcState = "login")'):]

    def test_no_memory_box_not_on_this_game_ignored(self):
        login = self.login
        other = login.index('if (RcOtherClients())')
        mem = login.index('if (rcBoxPinned && rcBoxMemOk && !rcBoxUp)')
        nomem = login.index('if ((!rcBoxMemOk || !rcBoxPinned) && !RcBoxOnGame(boxMsg))')
        # (inside the other-clients block, after the memory check, before anything that closes the game or marks the
        # login bad - the maintenance RcFail included)
        self.assertLess(other, mem)
        self.assertLess(mem, nomem)
        for later in ('Shutdown|maintenance', 'RcMarkBad()', 'RcFail("logging in: the game says `"" boxMsg "`"")'):
            self.assertLess(nomem, login.index(later), later)
        self.assertRegex(login[nomem:], r'^if \(\(!rcBoxMemOk \|\| !rcBoxPinned\) && !RcBoxOnGame\(boxMsg\)\)\s*\{\s*'
                         r'if \(RegExMatch\(boxKey "\|" boxMsg, "i\)Shutdown\|maintenance"\)\)\s*'
                         r'RcMaintAt := RcMaintAt \? RcMaintAt : A_TickCount\s*RcLogMsg\([^\n]*\)\s*return\s*\}\s*\}')

    def test_unseen_maintenance_box_still_counts_as_maintenance(self):
        # (2026-11-28 review: the gate skipped the only login-time RcMaintAt - OCR missing this game's own maintenance box,
        # each minute's timeout counted, the 4-try stop after 10 minutes. Set there, no RcFail - the box maybe the other's)
        login = self.login
        nomem = login.index('if ((!rcBoxMemOk || !rcBoxPinned) && !RcBoxOnGame(boxMsg))')
        block = login[nomem:login.index('return', nomem)]
        self.assertIn('RcMaintAt := RcMaintAt ? RcMaintAt : A_TickCount', block)
        self.assertNotIn('RcFail(', block)
        self.assertNotIn('try again later', block)
        # (RcLogLine assigns RcMaintAt: declared global there; RcStep's 4-try stop skips while it's set)
        self.assertRegex(function(self.rc, 'RcLogLine'), r'global [^\n]*\bRcMaintAt\b')
        self.assertIn('if (RcTries >= 4 && !RcMaintAt)', self.rc)
        rx = ahk_rx('i)Shutdown|maintenance')
        self.assertTrue(rx.search('|The servers are down for maintenance. Please try again later.'))
        self.assertTrue(rx.search('GUI_ServerShutdown|'))
        self.assertFalse(rx.search('|That feature is unavailable. Please try again later.'))

    def test_box_on_game_only_for_the_picked_client_being_logged_in(self):
        # (2026-11-28 review: GamePid 0 - no Alt+M, carry off after a restart of carry's main - GameWT any Wizard101's,
        # the topmost: the other's box read on the other's window passed. 0 first, before any measuring or OCR)
        f = code(function(self.rc, 'RcBoxOnGame'))
        guard = 'if (!RcPid || GamePid() != RcPid)'
        self.assertRegex(f, r'\{\s*if \(!RcPid \|\| GamePid\(\) != RcPid\)\s*return 0\s')
        self.assertLess(f.index(guard), f.index('RcFindWord('))
        self.assertLess(f.index(guard), f.index('UpdateGameRect'))

        def passes(rc_pid, game_pid):
            return not (not rc_pid or game_pid != rc_pid)
        self.assertFalse(passes(4321, 0))      # (nothing picked: GameWT any window)
        self.assertFalse(passes(4321, 1234))   # (the picked main gone, this one the bot's own - RcOwnGame)
        self.assertFalse(passes(0, 0))
        self.assertTrue(passes(4321, 4321))

    def test_memory_only_the_picked_clients(self):
        # (2026-11-28 re-check: with no client picked the helper reads the foreground client's memory, with another picked
        # that one's - its box, or its none, no more this login's answer than the screen's: the same rule as RcBoxOnGame)
        login = self.login
        pin = login.index('rcBoxPinned := RcPid && GamePid() = RcPid')
        self.assertLess(login.index('RcLoginMem(&rcBoxWhy'), pin)
        self.assertLess(pin, login.index('if (rcBoxPinned && rcBoxMemOk && !rcBoxUp)'))

        def answer(rc_pid, game_pid, mem_ok, up, on_game):
            pinned = bool(rc_pid) and game_pid == rc_pid
            if pinned and mem_ok and not up:
                return 'not this box'
            if (not mem_ok or not pinned) and not (on_game and pinned):
                return 'left to RcLoginStep'
            return 'taken'
        self.assertEqual(answer(4321, 4321, 1, 1, 0), 'taken')                  # (the memory, pinned: its box)
        self.assertEqual(answer(4321, 4321, 1, 0, 1), 'not this box')
        self.assertEqual(answer(4321, 0, 1, 1, 1), 'left to RcLoginStep')       # (unpinned: the foreground's box)
        self.assertEqual(answer(4321, 1234, 1, 0, 0), 'left to RcLoginStep')    # (another picked: its none)
        self.assertEqual(answer(4321, 4321, 0, 0, 1), 'taken')                  # (no memory: the screen's, pinned)

    def test_box_on_game_reads_this_games_window(self):
        f = code(function(self.rc, 'RcBoxOnGame'))
        self.assertIn('RcFindWord("i)^\\W*(" rcPat ")\\W*$", "box")', f)
        self.assertIn('Sort(rcLines, "N R")', f)
        self.assertIn('if (A_Index > 3)', f)
        self.assertIn('return 0', f)
        # (RcFindWord: only a word on the game's own window - not a window over it)
        self.assertIn('RcOnGame(wx, wy, gameWin)', code(function(self.rc, 'RcFindWord')))

    def test_words_picked(self):
        self.assertEqual(box_words('You have been disconnected due to inactivity.'), ['disconnected', 'inactivity'])
        # (the login box's own labels never the proof - "PASSWORD:" is on it under any box)
        self.assertEqual(box_words('Invalid username or password.'), ['invalid'])
        # (ties in length in any order - AHK's Sort isn't said to keep them: the longest first, three at most)
        w = box_words('Unable to connect to the server. Please try again later.')
        self.assertEqual(w[0], 'connect')
        self.assertEqual(len(w), 3)
        self.assertTrue(set(w[1:]) <= {'unable', 'server', 'please'})
        self.assertEqual(box_words('OK'), [])
        # (the pattern built from them matches OCR's word with its punctuation, not a longer word)
        rx = ahk_rx('i)^\\W*(' + '|'.join(box_words('You have been disconnected due to inactivity.')) + ')\\W*$')
        self.assertTrue(rx.search('inactivity.'))
        self.assertTrue(rx.search('DISCONNECTED'))
        self.assertFalse(rx.search('reconnected'))

    def test_globals_and_helpers(self):
        f = function(self.rc, 'RcBoxOnGame')
        # (only locals assigned - no global needed; UpdateGameRect reached only through V1IsFunc as RcLoginStep does)
        self.assertNotIn('global', code(f))
        self.assertIn('if (V1IsFunc("UpdateGameRect"))', f)


if __name__ == '__main__':
    unittest.main()
