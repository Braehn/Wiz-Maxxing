"""test_settings_tried.py - the Settings window marks the settings seen working in the game with a * (Settings.ahk
CfgTried) and no longer says "untried" / "not tried yet" on any setting (the user asked, 2026-11-28).

    python -m unittest test_settings_tried   (from AutoFarmer\\vision)"""
import os
import re
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
SETTINGS = os.path.join(HERE, '..', 'Settings.ahk')


def read():
    with open(SETTINGS, encoding='utf-8-sig') as f:
        return f.read().replace('\r\n', '\n')


def func(src, name):
    m = re.search(r'\n%s\([^)]*\)\n\t\{\n(.*?)\n\t\}\n' % re.escape(name), src, re.S)
    assert m, name + ' not found'
    return m.group(1)


class Tried(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.src = read()
        cls.keys = set(re.findall(r'list\.Push\(V1Obj\(\{key: "([a-z0-9.]+)"', cls.src))
        body = func(cls.src, 'CfgTried')
        cls.tried = re.findall(r'"([a-z0-9.]+)"', body)

    def test_every_starred_key_is_a_setting(self):
        self.assertGreater(len(self.tried), 30)
        self.assertEqual(len(self.tried), len(set(self.tried)), 'a key listed twice')
        for k in self.tried:
            self.assertIn(k, self.keys, k + ' is in CfgTried but not a setting in CfgList')

    def test_not_starred_without_evidence(self):
        # (seen running but not doing its job well, or never seen running - 2026-11-28's evidence)
        for k in ('gamefront', 'mousereturn', 'fleeon', 'quicksell', 'speedhack', 'traybot', 'traygame', 'defendat',
                  'gearswap', 'mobwall', 'duelavoid', 'puzzlestate', 'puzzlelevers', 'sigilhome', 'deckzone',
                  'discardspent', 'partytp', 'partyride', 'partyhitround', 'partyorders'):
            self.assertNotIn(k, self.tried, k)

    def test_no_untried_notes_in_the_window(self):
        for m in re.finditer(r'label: "([^"]*)"', self.src):
            self.assertNotRegex(m.group(1), r'(?i)untried|not tried', m.group(1))
        self.assertNotIn('New, not tried in the game yet', self.src)

    def test_star_drawn_and_explained(self):
        show = func(self.src, 'CfgShow')
        self.assertIn('(CfgTried().Has(cfgS.key) ? "* " : "") cfgS.label', show)
        self.assertIn('"* = seen working in the game. Point at a setting', show)


if __name__ == '__main__':
    unittest.main()
