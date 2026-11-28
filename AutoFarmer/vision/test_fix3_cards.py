"""test_fix3_cards.py - a learned card the game never named (no flag game=) isn't rewritten as another card on its picture
alone: CardLearn.ahk LearnMemHand holds what the record holds (LearnMemAgainst) to the game's card before pairing them.
Standard library only: python -m unittest test_fix3_cards  (from AutoFarmer\\vision)

Review 2026-11-28 (cardlearn-5): the two-sighting wait (LearnSeenAgain, LearnMemWait) let a look-alike picture that matched
the same wrong card two rounds running rewrite an OCR-learned record (its kind, numbers, game=, maybe its slot). The
AutoHotkey side is read, not run; the decision is also ported below to pin the cases it's for."""
import re
import unittest

from test_blades import func, read

SCHOOLS = r"\b(fire|ice|storm|myth|life|death|balance|sun|star|moon|shadow)\b"


def marks(s, schools=False):
    out = []
    for m in re.finditer(SCHOOLS if schools else r"\d{2,}", s, re.I if schools else 0):
        w = m.group(0).lower() if schools else str(int(m.group(0)))
        if w not in out:
            out.append(w)
    return out


def near(a, b):
    if not a or not b:
        return False
    if a == b or (len(b) >= 3 and b in a) or (len(a) >= 3 and a in b):
        return True
    # (optimal string alignment: two letters side by side swapped one edit)
    prev, prev2, was = list(range(len(b) + 1)), None, ""
    for i, ca in enumerate(a, 1):
        cur = [i]
        for j, cb in enumerate(b, 1):
            d = min(prev[j] + 1, cur[j - 1] + 1, prev[j - 1] + (ca != cb))
            if prev2 is not None and j > 1 and ca == b[j - 2] and was == cb:
                d = min(d, prev2[j - 2] + 1)
            cur.append(d)
        prev2, prev, was = prev, cur, ca
    return prev[-1] <= max(1, min(len(a), len(b)) // 6)


def against(c, r):
    """LearnMemAgainst's decision, ported: True when what record c holds says the game's card r is another card"""
    key = lambda s: re.sub(r"[^a-z0-9]", "", (s or "").lower())
    nm = key(c.get("name"))
    if nm and (key(r.get("name")) or key(r.get("game"))) and not near(nm, key(r.get("name"))) and not near(nm, key(r.get("game"))):
        return True
    if "user" in c.get("flags", ()):
        return False
    copy = r.get("item") or r.get("tc") or r.get("ench") or {"tc", "item"} & set(c.get("flags", ()))
    cn, gn = marks(c.get("text", "") + " " + str(c.get("value", ""))), marks(r.get("text", "") + " " + str(r.get("value", "")))
    if cn and gn and set(cn) & set(gn):
        return False
    off = 0
    num_off = not copy and bool(cn) and bool(gn)
    off += num_off
    cs, gs = marks(c.get("text", ""), True), marks(r.get("text", ""), True)
    off += bool(cs and gs and not set(cs) & set(gs))
    off += bool(c.get("type") not in ("", "keep") and r.get("kind") not in ("", "keep") and c.get("type") != r.get("kind"))
    off += bool(not copy and not c.get("guess") and c.get("pips", "") != "" and r.get("pips", "") != "" and c["pips"] != r["pips"])
    return off >= 2 or (num_off and "two" in c.get("flags", ()))


class Decision(unittest.TestCase):
    def test_holds_nothing_waits_as_before(self):
        # (an OCR record with no text and guessed pips: the picture is all there is - the game's card names it, a round later)
        self.assertFalse(against({"type": "", "pips": 8, "guess": 1}, {"kind": "aoe", "name": "Ra", "game": "Ra", "text": "420 damage to all enemies", "value": 420, "pips": 7}))

    def test_misread_kind_put_right(self):
        # (Hex read as a blade, 2026-10-24: one number alike - the same card, its kind put right)
        self.assertFalse(against({"type": "blade", "text": "+30% to next Death spell", "value": 30, "pips": 1},
                                 {"kind": "trap", "name": "Hex", "game": "Hex", "text": "+30% to next Death spell", "value": 30, "pips": 2}))

    def test_look_alike_blade(self):
        # (Balanceblade's picture on a Bladestorm: other numbers and pips read)
        self.assertTrue(against({"type": "blade", "text": "+25% to next Balance spell", "value": 25, "pips": 0},
                                {"kind": "blade", "name": "Bladestorm", "game": "Bladestorm", "text": "+20% to next Storm, Fire, Balance spell (all of you)", "value": 20, "pips": 1}))
        # (the numbers alone, two reads agreeing on them)
        self.assertTrue(against({"type": "blade", "text": "+25% to next Balance spell", "value": 25, "pips": 0, "guess": 1, "flags": ("two",)},
                                {"kind": "blade", "name": "Bladestorm", "game": "Bladestorm", "text": "+20% to next Balance spell", "value": 20, "pips": 1}))
        # (the numbers alone, one read: the wait, as before)
        self.assertFalse(against({"type": "blade", "text": "+25% to next Balance spell", "value": 25, "guess": 1},
                                 {"kind": "blade", "name": "Bladestorm", "game": "Bladestorm", "text": "+20% to next Balance spell", "value": 20, "pips": 1}))

    def test_names(self):
        sandstorm = {"kind": "aoe", "name": "Sandstorm", "game": "Sandstorm", "text": "200-240 Balance damage to all enemies", "value": 200}
        self.assertTrue(against({"name": "Scorpion", "type": "aoe"}, sandstorm))
        self.assertFalse(against({"name": "Sand storm", "type": "aoe"}, sandstorm))
        self.assertTrue(near("towrshield", "towershield"))
        self.assertTrue(near("towershield", "tower"))
        self.assertFalse(near("firecat", "fireelf"))
        # (a typo: two letters swapped is one edit - review 2026-11-28; a letter in six)
        self.assertTrue(near("sandstrom", "sandstorm"))
        self.assertTrue(near("scoprion", "scorpion"))
        self.assertFalse(against({"name": "Sandstrom", "type": "aoe"}, sandstorm))
        self.assertFalse(against({"name": "Sandstrom", "flags": ("user",)}, sandstorm))
        self.assertTrue(near("stormlrod", "stormlord"))
        self.assertTrue(near("elementalblde", "elementalblade"))
        self.assertFalse(near("scorpion", "sandstorm"))
        self.assertFalse(near("lifeblade", "fireblade"))
        self.assertFalse(near("deathblade", "deathtrap"))
        # (two letters off in ten: two cards - a letter in five took them for one, 2026-11-28 re-check)
        self.assertFalse(near("fireshield", "lifeshield"))
        self.assertFalse(near("lifeshield", "fireshield"))
        # (a name you typed counts even on a card you set; its kind and pips don't)
        self.assertTrue(against({"name": "Scorpion", "flags": ("user",)}, sandstorm))
        self.assertFalse(against({"type": "ward", "pips": 0, "flags": ("user",)}, sandstorm))

    def test_copies_own_numbers(self):
        # (a treasure or item copy's numbers and pips are its own: kind and schools only)
        self.assertFalse(against({"type": "damage", "text": "65-105 Fire damage", "value": 65, "pips": 2},
                                 {"kind": "damage", "name": "Fire Cat", "game": "Fire Cat", "text": "85-125 Fire damage", "value": 85, "pips": 1, "item": 1}))


class Code(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.cl = read("CardLearn.ahk")
        cls.lm = func(cls.cl, "LearnMemHand")
        cls.ma = func(cls.cl, "LearnMemAgainst")

    def test_mem_hand_holds_a_record_to_the_game(self):
        lm = self.lm
        self.assertRegex(lm, r'lmhWas := IsObject\(lmhC\) \? LearnFlag\(lmhC, "game"\) : "", lmhWhy := lmhWas " in the game"\n'
                             r'\t+if \(IsObject\(lmhC\) && lmhWas = ""\)\n\t+\{\n\t+lmhWhy := LearnMemAgainst\(lmhC, lmhM\)\n'
                             r'\t+if \(lmhWhy != ""\)\n\t+lmhWas := LearnName\(lmhC\)\n\t+\}\n'
                             r'\t+if \(lmhWas != "" && lmhWas != LearnMemGame\(lmhM\)\)')
        # (both of the branch's lines say why)
        self.assertEqual(lm.count('" (" lmhWhy ")'), 2)
        self.assertNotIn('" (" lmhWas', lm)

    def test_against_as_ported(self):
        ma = self.ma
        self.assertIn('return "named " Trim(c.name) " on the Spells tab"', ma)
        self.assertLess(ma.index("on the Spells tab"), ma.index('if (LearnHasFlag(c, "user"))\n\t\treturn ""'))
        self.assertIn('lmaCopy := lmaR.item || lmaR.tc || m["ench"] != "" || LearnHasFlag(c, "tc") || LearnHasFlag(c, "item")', ma)
        self.assertIn('lmaCn := LearnTextMarks(c.text " " c.value), lmaGn := LearnTextMarks(lmaR.text " " lmaR.value)', ma)
        self.assertLess(ma.index("if (lmaShared)\n\t\treturn \"\""), ma.index("lmaWhy := \"\", lmaOff := 0"))
        self.assertIn('if (lmaOff >= 2 || (lmaNumOff && LearnHasFlag(c, "two")))', ma)
        self.assertIn('c.type != "" && c.type != "keep" && lmaR.sure && lmaR.kind != "keep" && c.type != lmaR.kind', ma)
        self.assertIn('!lmaCopy && !c.guess && c.pips != "" && lmaR.pips != "" && c.pips != lmaR.pips', ma)
        nn = func(self.cl, "LearnNameNear")
        self.assertIn("return lnnPrev[lnnLb + 1] <= Max(1, Min(StrLen(a), lnnLb) // 6)", nn)
        self.assertIn("if (IsObject(lnnPrev2) && A_Index > 1 && lnnCa == lnnB[A_Index - 1] && lnnCaWas == lnnB[A_Index])\n"
                      "\t\t\t\tlnnD := Min(lnnD, lnnPrev2[A_Index - 1] + 1)", nn)
        self.assertIn("lnnPrev2 := lnnPrev, lnnPrev := lnnCur, lnnCaWas := lnnCa", nn)
        tm = func(self.cl, "LearnTextMarks")
        self.assertIn(SCHOOLS, tm)
        self.assertIn("ltmAt += Max(1, ltmM.Len)", tm)

    def test_left_out_box_not_seen_again(self):
        """a box LearnMemHand left out isn't fed to LearnSeenAgain (its OCR reread, pip digit, icon) - review 2026-11-28"""
        lm, cl = self.lm, self.cl
        self.assertLess(lm.index("lmhOff := V1Obj(), LearnOffBoxes(lmhOff)"), lm.index("lmhHand := VisionCards("))
        m = re.search(r'that box left out \(said once\)"\)\n\t+lmhOff\[lmhB\.n\] := lmhC\.id\n\t+continue\n', lm)
        self.assertIsNotNone(m, "the left-out branch notes its box before continue")
        self.assertEqual(lm.count("lmhOff["), 1)
        lc = func(cl, "LearnCards")
        self.assertIn("\n\toffBoxes := LearnOffBoxes()\n", lc)
        self.assertLess(lc.index("relearnBoxes := LearnRelearnBoxes()\n"), lc.index("offBoxes := LearnOffBoxes()"))
        self.assertLess(lc.index("offBoxes := LearnOffBoxes()"), lc.index("Loop Parse, answer"))
        self.assertRegex(lc, r'if \(V1At\(f, 14\) = 1\)\n\t+relook := 1\n(?:\t*;[^\n]*\n)*'
                             r'\t+if \(card\.known != "" && offBoxes\.Has\(boxes\)\)\n\t+continue\n'
                             r'\t+if \(card\.known != ""\)\n\t+placed \+= LearnSeenAgain\(card\)')
        ob = func(cl, "LearnOffBoxes")
        self.assertRegex(ob, r"static boxes := V1Obj\(\)\n\tif \(IsObject\(set\)\)\n\t\tboxes := set\n\treturn boxes")

    def test_new_names_once(self):
        for name in ("LearnMemAgainst", "LearnNameNear", "LearnTextMarks", "LearnOffBoxes"):
            self.assertEqual(len(re.findall(r"^" + name + r"\(", self.cl, re.M)), 1, name)


if __name__ == "__main__":
    unittest.main()
