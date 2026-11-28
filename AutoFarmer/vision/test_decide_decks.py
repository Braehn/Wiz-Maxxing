"""test_decide_decks.py - "Prefer decks with a set" (2026-11-28) and the review of it. Standard library only:
python -m unittest test_decide_decks  (from AutoFarmer\\vision)

  - At the same priority a deck from the game with its Equipment Set wins over one with no set (DeckBetter's set rule).
  - Not for a boss: the boss deck keeps its own rules (Large stays, the simulator decides).
  - In a battle only while its set is on record as the one put on last: DeckHeldOn(d, true) - none on record is no.
  - Only on the character it was read from: char| in the deck's file, set by DeckLearnOne, read by DeckLoad, written by
    DeckSave, checked by DeckMine."""
import os
import re
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))


def read(*parts):
    with open(os.path.join(HERE, *parts), encoding="utf-8-sig") as f:
        return f.read().replace("\r\n", "\n")


def func(src, name):
    m = re.search(r"^" + name + r"\(.*?\n\t\}\n", src, re.M | re.S)
    assert m, name + " not found"
    return m.group(0)


class SetRule(unittest.TestCase):
    def setUp(self):
        self.c = read("..", "Decks.ahk")

    def test_rule_skips_bosses_and_checks_character_and_record(self):
        f = func(self.c, "DeckBetter")
        self.assertIn('use != "boss" && d.priority = best.priority && d.game != "" && d.eqset && !best.eqset && DeckMine(d)', f)
        self.assertIn("(!inBattle || DeckHeldOn(d, true))", f)
        self.assertNotIn("DeckHeldOn(d))", f)

    def test_held_on_known_needs_a_record(self):
        f = func(self.c, "DeckHeldOn")
        self.assertIn("DeckHeldOn(d, known := false)", f)
        self.assertIn('return dhoSet = "" ? !known : dhoSet = d.eqset', f)

    def test_deck_mine(self):
        f = func(self.c, "DeckMine")
        self.assertIn('if (d.char = "")', f)
        self.assertIn('return dmWho != "" && dmWho = d.char', f)

    def test_boss_by_name_loop_as_before(self):
        f = func(self.c, "DeckPick")
        self.assertIn('DeckBetter(d, best, "boss"))\n\t\t\t\t\tbest := d, dpNamed := 1', f)
        self.assertIn("DeckBetter(d, best, use[1], &dpHow, inBattle)", f)

    def test_char_kept_in_the_file(self):
        self.assertIn('else if (m[1] = "char")', func(self.c, "DeckLoad"))
        self.assertIn('"char|" d.char', func(self.c, "DeckSave"))
        f = func(self.c, "DeckLearnOne")
        self.assertIn('dloWho := V1IsFunc("StatsCharID") ? StatsCharID.Call() : ""', f)
        self.assertIn("char: dloWho", f)
        self.assertIn("dloD.char := dloWho", f)
        self.assertIn('DeckD.char := ""', func(self.c, "DeckAddCopy"))

    def test_zone_skip_by_the_reason_not_a_deck_name(self):
        # (the tie's why ends with the losing deck's name - "over Dungeon run at the same priority": DeckForZone goes by
        # how why begins, DeckPick's reason)
        f = func(self.c, "DeckForZone")
        m = re.search(r'if \(RegExMatch\(p\.why, "([^"]+)"\)\)\s*return p', f)
        self.assertIsNotNone(m)
        self.assertNotIn('InStr(p.why', f)
        skip = re.compile(m.group(1))
        for why in ("pinned on the Cards tab", "the dungeon run Darkmoor's", "the dungeon run Darkmoor's for Malistaire",
                    "a dungeon run", "a dungeon run - from the game with its Equipment Set 2, over Small deck at the same priority"):
            self.assertTrue(skip.search(why), why)
        for why in ("farming - from the game with its Equipment Set 1, over Dungeon run at the same priority",
                    "anything else - from the game with its Equipment Set 1, over pinned deck at the same priority",
                    "a collect goal", "farming"):
            self.assertFalse(skip.search(why), why)
        # (each reason DeckPick gives the skipped picks still begins so)
        p = func(self.c, "DeckPick")
        self.assertIn('why: "pinned on the Cards tab"', p)
        self.assertIn('why: "the dungeon run " DgRun.name "\'s"', p)
        self.assertIn('["dungeon", IsObject(DgRun), "a dungeon run"]', p)


if __name__ == "__main__":
    unittest.main()
