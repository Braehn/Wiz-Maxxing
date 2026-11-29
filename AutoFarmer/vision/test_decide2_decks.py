"""test_decide2_decks.py - "Only decks with a set" (2026-11-29, the review's decks-collect-6). Standard library only:
python -m unittest test_decide2_decks  (from AutoFarmer\\vision)

  - The 30-minute learn (DeckLearnOne, manual false) makes a deck only for an in-game deck in an Equipment Set: the worn
    one in no set gets none ("noset"), so the decks you wear don't fill the six.
  - The From game button (manual) still makes one for any deck.
  - A deck made or linked before is still found by its link and kept up to date - the check is only before a new one.
  - Logged once a deck while the bot runs (DeckLearnGame's static list), and said in the read's summary."""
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


class OnlyDecksWithASet(unittest.TestCase):
    def setUp(self):
        self.d = read("..", "Decks.ahk")

    def test_learn_one_makes_none_for_no_set(self):
        f = func(self.d, "DeckLearnOne")
        # ("noset" only when the sets were read whole - DeckLearnGame passes none else - and list it in none; else
        # "setunknown": not made either, but not said to be in no Equipment Set)
        rule = ('if (!manual && !L.eqset)\n\t\t\treturn (IsObject(sets) && sets.Has(L.gid) && sets[L.gid] = ",,")'
                ' ? "noset" : "setunknown"')
        self.assertIn(rule, f)
        self.assertEqual(f.count('"noset" : "setunknown"'), 1)
        # (only when a new one is needed: after the link look-ups, inside the "none found" branch, before the six check
        # and the making)
        at = f.index(rule)
        self.assertLess(f.index("if (dloX.game = L.gid)"), at)
        self.assertLess(f.index("if (!IsObject(dloD))\n"), at)
        self.assertLess(f.index('return "gone"'), at)
        self.assertLess(at, f.index("if (DeckList.Length >= 6)"))
        self.assertLess(at, f.index("dloId := DeckNewId()"))

    def test_learn_game_logs_it_once_a_deck(self):
        f = func(self.d, "DeckLearnGame")
        self.assertIn("static dlgNoSetSaid := V1Obj()", f)
        self.assertIn('if (dlgSaid = "noset" || dlgSaid = "setunknown")', f)
        # (once a deck and reason: a read that couldn't tell doesn't stop the real reason being said after a good one)
        self.assertIn('if (!dlgNoSetSaid.Has(dlgSaid "|" dlgL.gid))', f)
        self.assertIn('dlgNoSetSaid[dlgSaid "|" dlgL.gid] := 1', f)
        self.assertIn('" not made: " dlgWhy " - From game makes it")', f)
        self.assertIn('dlgWhy := dlgSaid = "noset" ? "in no Equipment Set" : dlgSets.Has(dlgL.gid) ?', f)
        self.assertIn(': "its Equipment Sets couldn\'t be read"', f)
        # (not counted as made or changed: it goes on before those)
        b = f[f.index('if (dlgSaid = "noset" || dlgSaid = "setunknown")'):]
        self.assertLess(b.index("continue"), b.index("if (dlgNew)"))
        # (declared before it's used, and the summary's list initialised)
        self.assertIn('dlgGone := "", dlgNoSet := ""', f)
        self.assertIn("(dlgNoSet != \"\" ?", f)

    def test_from_game_button_still_manual(self):
        self.assertIn("DeckLearnGame(true)", func(self.d, "DeckGameClick"))
        self.assertIn("DeckLearnGame(false)", func(self.d, "DeckLearnTick"))
        self.assertIn("DeckLearnOne(dlgL, &dlgNew, dlgSets, manual)", func(self.d, "DeckLearnGame"))

    def test_answers_without_set_data(self):
        # (the /decks answer as the helper makes it, read the way DeckLearnGame reads it and put to DeckLearnOne's rule)
        import battlesim
        import deckmem

        def answer(decks, note=""):
            r = {"decks": decks, "equipped": decks[0]["gid"], "why": note}
            return deckmem.deck_lines(r) + battlesim.learn_lines(battlesim.learn_decks(r))

        def rule(lines):
            sets, ok = {}, False
            for ln in lines:
                f = ln.split("|")
                if f[0] == "deck" and len(f) >= 5 and re.match(r"(?i)^[0-9a-f]{1,16}$", f[1].strip()):
                    sets[f[1].strip().lower()] = "," + f[4].strip() + ","
                    ok = ok or f[4].strip() != ""
            if not ok or any("couldn't be read whole" in ln for ln in lines):
                sets = {}
            out = {}
            for ln in lines:
                f = ln.split("|")
                if f[0] != "learn" or len(f) < 8:
                    continue
                eq = int(f[4].strip()) if re.match(r"^[1-9]$", f[4].strip()) else 0
                gid = f[1].strip().lower()
                out[gid] = eq if eq else ("noset" if sets.get(gid) == ",," else "setunknown")
            return out

        def deck(gid, sets, worn):
            return {"gid": gid, "where": "equipped" if worn else "backpack", "equipped": worn, "sets": sets,
                    "display": "Deck %x" % gid, "cards": []}

        # (a patch moved the Equipment Sets: every deck read in none, no deck| set data - only the worn one learned, with
        # eqset 0; not said to be in no Equipment Set)
        a = answer([deck(0xa1, [], True), deck(0xa2, [], False)])
        self.assertTrue(any(ln.startswith("learn|a1|Deck a1|any|0|") for ln in a), a)
        self.assertEqual(rule(a), {"a1": "setunknown"})
        # (the sets read whole, the worn one in none: in no Equipment Set)
        self.assertEqual(rule(answer([deck(0xa1, [], True), deck(0xa2, [2], False)])), {"a1": "noset", "a2": 2})
        # (the sets read whole, the worn one's only set past 9: not one the bot puts on - not said to be in none)
        self.assertEqual(rule(answer([deck(0xa1, [12], True), deck(0xa2, [2], False)])), {"a1": "setunknown", "a2": 2})
        # (a set couldn't be read whole: none trusted)
        a = answer([deck(0xa1, [], True), deck(0xa2, [2], False)], "an Equipment Set couldn't be read whole")
        self.assertEqual(rule(a), {"a1": "setunknown", "a2": 2})

    def test_line_endings_kept(self):
        with open(os.path.join(HERE, "..", "Decks.ahk"), "rb") as fh:
            self.assertNotIn(b"\r\n", fh.read())


if __name__ == "__main__":
    unittest.main()
