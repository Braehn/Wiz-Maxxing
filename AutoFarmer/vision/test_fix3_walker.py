"""test_fix3_walker.py - the walker's last review fixes (2026-11-28), checked by reading the AHK sources - no AutoHotkey:
python -m unittest test_fix3_walker  (from AutoFarmer\\vision)

  - gap3-4: an F6 between SpeedWalking's looks and SpeedSet's Critical sent 1x and let go of W; the resumed thread then
    sent the fast key, the game left sped up with the bot off. SpeedSetIn - inside the Critical - now sends the fast key
    only while W is held and the walker may press (WalkMayPress: walking, the bot on, the game in front, you not seen);
    else it wants 1x.
  - walker-2-3: the standing turn's own worth (MsStandK) started blank each run, so each run's first turn from standing
    overshot ~1.5x. It's kept in resources\\nav_calibration.txt (standk:), read back by WalkNavLoad, written through
    WalkNavSave's .tmp, and saved by MouseStandTurn once it has moved 0.05 from what's kept."""
import os
import re
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
AQ = os.path.join(HERE, "..", "..", "AutoQuester")


def read(*parts):
    with open(os.path.join(*parts), encoding="utf-8-sig") as f:
        return f.read().replace("\r\n", "\n")


def func(src, name):
    m = re.search(r"^" + name + r"\(.*?\n\t\}\n", src, re.M | re.S)
    assert m, name + " not found"
    return m.group(0)


def code(text):
    """the lines without their comments (a ; at the start of a line, or ' ;' after code)"""
    out = []
    for ln in text.split("\n"):
        s = ln.strip()
        if s.startswith(";"):
            continue
        out.append(re.sub(r"\s;.*$", "", ln))
    return "\n".join(out)


W = read(AQ, "Walker.ahk")
MS = read(AQ, "MouseSteer.ahk")


class SpeedGate(unittest.TestCase):
    def test_fast_key_gated_inside_critical(self):
        si = code(func(W, "SpeedSetIn"))
        gate = si.find("if (want > 1 && !(HeldW && WalkMayPress()))")
        self.assertGreater(gate, 0)
        # (after want is worked out, before it's compared with SpeedNow - and before any key goes)
        self.assertGreater(gate, si.find("want := (fast && SpeedOn())"))
        self.assertLess(gate, si.find("if (want = SpeedNow"))
        self.assertLess(gate, si.find("Send("))
        self.assertIn("want := 1, why :=", si[gate:gate + 200])
        # (SpeedSetIn is only ever called from SpeedSet, inside its Critical)
        self.assertEqual(len(re.findall(r"SpeedSetIn\(", code(W))), 2)
        ss = code(func(W, "SpeedSet"))
        self.assertLess(ss.find("Critical()"), ss.find("SpeedSetIn("))

    def test_walk_may_press_is_the_gate(self):
        wm = code(func(W, "WalkMayPress"))
        for part in ("Walking", "GameActive()", "WalkBotOn()", "!WalkYouHeld()"):
            self.assertIn(part, wm)


class StandKKept(unittest.TestCase):
    def test_load(self):
        ld = code(func(W, "WalkNavLoad"))
        self.assertRegex(ld, r"global MsStandK\b")
        i = ld.find('"^\\s*standk\\s*:')
        self.assertGreater(i, 0)
        self.assertIn("MsStandK := m[1] + 0", ld[i:i + 300])
        self.assertIn(">= 0.6", ld[i:i + 300])
        self.assertIn("<= 2", ld[i:i + 300])
        # (the regex itself, as AHK's PCRE would take it - Python's re agrees for this one)
        pat = re.search(r'RegExMatch\(A_LoopReadLine, "(\^\\s\*standk[^"]*)"', ld).group(1)
        self.assertEqual(re.match(pat, "standk:1.4731").group(1), "1.4731")
        self.assertEqual(re.match(pat, " standk : 2 ; x").group(1), "2")
        self.assertIsNone(re.match(pat, "standk:-1"))
        # (no other line of the file taken for it, nor it for another's)
        for other in (r'"\^\\s\*sign', r'"\^\\s\*checked', r'"\^\\s\*scale', r'"\^\\s\*zone'):
            op = re.search(r'RegExMatch\(A_LoopReadLine, (' + other + r'[^"]*")', ld).group(1).strip('"')
            self.assertIsNone(re.match(op, "standk:1.47"), op)

    def test_save(self):
        sv = code(func(W, "WalkNavSave"))
        self.assertIn('(V1IsNum(MsStandK) ? "standk:" Round(MsStandK, 4) "`n" : "")', sv)
        # (in the text written through the .tmp - the save's whole-or-nothing path)
        self.assertLess(sv.find('"standk:"'), sv.find('V1Do(FileAppend, text, WkNavFile ".tmp"'))

    def test_mouse_stand_turn_saves(self):
        st = code(func(MS, "MouseStandTurn"))
        self.assertIn('static msKept := "-"', st)
        learn = st.find("MsStandK := Min(2, Max(0.6,")
        save = st.find('if (Abs(MsStandK - msKept) >= 0.05 && WkNavFile != "")')
        self.assertGreater(learn, 0)
        self.assertGreater(save, learn)
        self.assertIn("msKept := MsStandK, WalkNavSave()", st[save:save + 120])
        # (WkNavFile only read here, never set - the walker's global)
        self.assertNotRegex(st, r"WkNavFile\s*:=")
        self.assertRegex(W, r"(?m)^global .*\bWkNavFile\b")

    def test_blank_and_declared(self):
        self.assertRegex(MS, r"(?m)^global MsStandK$")
        self.assertIn('global MsStandK := ""', func(MS, "MouseSteerBlank"))


if __name__ == "__main__":
    unittest.main()
