"""test_no_game.py - no Wizard101 running at all: the bot doesn't try to do anything (the user asked, 2026-11-30). The
AutoHotkey side read, not run. Standard library only:  python -m unittest test_no_game  (from AutoFarmer\\vision)

Before: with no game, the battle loop went on as ever - the game area fell back to the whole screen, so the round's
Pass button and the spellbook were looked for over other programs' windows each pass (a match there would have been
clicked), and the walker, potions and the deck step ran. Now BattleLoop asks once a pass whether any Wizard101 client
runs (ProcessExist(GameExe)); with none it lets go of keys and mouse, says so once, lets auto-reconnect's restart of a
game that closed while it played go on (ReconnectCheck), and waits - before carry mode, the game's rectangle, the
"Watching for a round" line, your playing, the game's log, the Pass and spellbook searches and the walker. The deck step
waits for a game too; the dashboard says "Waiting for Wizard101"."""
import os
import re
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
AF = os.path.dirname(HERE)


def read(name):
    with open(os.path.join(AF, name), encoding='utf-8-sig') as f:
        return f.read().replace('\r\n', '\n')


def code(text):
    """the text without its ;comment lines"""
    return '\n'.join(ln for ln in text.split('\n') if not ln.lstrip().startswith(';'))


class NoGame(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.af = read('Autofarmer.ahk')
        a = cls.af.index('\nBattleLoop() {\n')
        cls.loop = code(cls.af[a:cls.af.index('\n}\n', a)])
        cls.dash = code(read('Dashboard.ahk'))

    def at(self, s):
        i = self.loop.find(s)
        self.assertGreaterEqual(i, 0, s)
        return i

    def test_asked_once_a_pass(self):
        self.assertIn('local loopGame', self.loop)
        self.assertEqual(self.loop.count('loopGame := ProcessExist(GameExe)'), 1)
        # (any client - not the picked one's pid: a gone main with another client up is MainTick's to sort out)
        self.assertNotRegex(self.loop, r'loopGame := (?!ProcessExist\(GameExe\))')

    def test_the_gate(self):
        gate = self.at('if (!loopGame)\n')
        body = self.loop[gate:self.loop.index('continue', gate)]
        for s in ('ReleaseKeys()', 'MouseLockRelease("Wizard101 isn\'t running")', 'ReconnectCheck()', 'Sleep('):
            self.assertIn(s, body)
        self.assertRegex(body, r'if \(!BotNoGame\)\s*BotNoGame := 1, DebugLog\("Wizard101 isn\'t running')
        self.assertRegex(self.loop[gate:], r'if \(BotNoGame\)\s*BotNoGame := 0, DebugLog\("Wizard101 is running')
        # (after the bot-off wait - off, it waits as before - and before everything that plays, reads or clicks)
        self.assertLess(self.at('if (!BotOn)\n'), gate)
        self.assertLess(self.at('loopGame := ProcessExist(GameExe)'), gate)
        for later in ('CarryTick()', 'UpdateGameRect()', 'DebugLog("Watching for a round.', 'if (PlayerActing())',
                      'BattleLogRead()', 'PassButtonAt(&startX, &startY)', 'PicOpt("resources\\roundfinish.png")',
                      'WalkStep()', 'PotionCheck()', 'GameToFront('):
            self.assertLess(gate, self.at(later), later)

    def test_deck_step_waits_for_a_game(self):
        self.assertRegex(self.loop, r'if \(loopGame\)\s*DeckTick\(\)')
        self.assertEqual(len(re.findall(r'(?<![\w.])DeckTick\(\)', self.loop)), 1)

    def test_the_global(self):
        self.assertRegex(self.af, r'(?m)^global BotNoGame := 0$')
        blank = self.af[self.af.index('\nAutofarmerBlank()\n'):]
        blank = blank[:blank.index('\n\t}\n')]
        self.assertIn('BotNoGame := ""', blank)

    def test_a_closed_games_last_disconnect_not_a_box(self):
        """2026-12-01 10:38: the game closed with "disconnected due to inactivity" as its log's last words - read just after
        it went, they set the disconnect box's state and RECONNECT was looked for 40 s on a screen with no game. A disconnect
        read with the game gone (state "gone", or no game running) is only noted - it stays closed for RcGone; a maintenance
        box still counted for it - and it comes before anything the box sets"""
        rc = read('Reconnect.ahk')
        a = rc.index('\nRcLogLine(logLine)\n')
        fn = code(rc[a:rc.index('\n\t}\n', a)])
        gate = fn.find('if (RcState = "gone" || !GameRunning())')
        self.assertGreaterEqual(gate, 0)
        body = fn[gate:fn.index('return', gate)]
        self.assertIn('RcMaintAt := RcMaintAt ? RcMaintAt : A_TickCount', body)
        self.assertIn('RcLogMsg("(the game was disconnected before it closed:', body)
        self.assertNotIn('RcSet(', body)
        # (the disconnect's own steps after it: RcMsg is set in other branches too - the one after the gate is this one's)
        for later in ('retry := (RcState = "wait"', 'RcMsg := boxMsg'):
            self.assertGreater(fn.find(later, gate), gate, later)
        for later in ('RcSet("box", "disconnected:', 'TrayTip("Disconnected: "'):
            self.assertLess(gate, fn.index(later), later)
        # (after the words are known to be a disconnect's - a game message isn't one, whatever's running)
        self.assertLess(fn.index('(a game message, not a disconnect:'), gate)

    def test_dashboard_says_so(self):
        m = re.search(r'else if \(!BotOn\)\n[^\n]*\n\s*else if \(BotNoGame\)\s*doing := "Waiting for Wizard101 - it isn\'t running"',
                      self.dash)
        self.assertIsNotNone(m, 'the status after the bot-off one')


if __name__ == '__main__':
    unittest.main()
