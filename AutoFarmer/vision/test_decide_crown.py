"""test_decide_crown.py - the user's call on review finding potions-sell-6 (2026-11-28): "Failed capture = not safe".
Standard library only:  python -m unittest test_decide_crown  (from AutoFarmer\\vision)

  - OcrRect (Ocr.ahk) tells a screen capture that failed - no input desktop (the PC locked, Remote Desktop disconnected, a
    UAC prompt), the GDI setup failing, the BitBlt / StretchBlt that copies the box returning 0 - from a read that worked
    and found no words: the first sets ErrorLevel ("OcrRect: screen capture failed ...") and returns "" before any OCR;
    the second stays "" with ErrorLevel 0.
  - NoCrownsNear (Potions.ahk) refuses the click on that ErrorLevel and says why in debug.log; an empty read that worked
    is still taken as no Crown (the user's call: quick sell's and potion buying's tight boxes often hold no words).
  - The callers that test ErrorLevel after OcrRect keep their meaning ("couldn't read: don't act on it")."""
import os
import re
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.normpath(os.path.join(HERE, "..", ".."))


def read(*parts):
    with open(os.path.join(REPO, *parts), encoding="utf-8-sig") as f:
        return f.read().replace("\r\n", "\n")


def code(text):
    """The lines that aren't comments, with a line's own trailing ; comment cut off."""
    out = []
    for ln in text.split("\n"):
        if ln.lstrip().startswith(";"):
            continue
        out.append(re.sub(r"\s+;\s.*$", "", ln))
    return "\n".join(out)


def func(src, name, close="\n\t}\n"):
    m = re.search(r"^" + name + r"\(.*?" + re.escape(close), src, re.M | re.S)
    assert m, name + " not found"
    return m.group(0)


class OcrRectCaptureFailure(unittest.TestCase):
    def setUp(self):
        self.f = code(func(read("AutoFarmer", "Ocr.ahk"), "OcrRect", "\n}\n"))

    def test_no_input_desktop_is_a_failure_before_the_capture(self):
        desk = self.f.index('hDesk := DllCall("OpenInputDesktop", "UInt", 0, "Int", 0, "UInt", 0x0100, "Ptr")')
        block = self.f[desk:self.f.index("}", desk)]
        self.assertIn("if (!hDesk)", block)
        self.assertIn('err := "OcrRect: screen capture failed - no input desktop', block)
        self.assertIn("break", block)
        self.assertLess(desk, self.f.index('hdcScreen := DllCall("GetDC"'))
        # (the desktop handle closed again when it opened)
        self.assertIn('DllCall("CloseDesktop", "Ptr", hDesk)', self.f[desk:self.f.index('DllCall("GetDC"')])

    def test_every_copy_of_the_box_is_checked(self):
        # the plain path: the BitBlt (1:1) or StretchBlt (scaled) that copies the box sets blitOk; 0 -> err, break
        self.assertEqual(len(re.findall(r'blitOk := DllCall\("(BitBlt|StretchBlt)", "Ptr", hdcMem, "Int", ox', self.f)), 2)
        chk = self.f.index("if (!blitOk)")
        block = self.f[chk:self.f.index("}", chk)]
        self.assertIn('err := "OcrRect: screen capture failed - "', block)
        self.assertIn("break", block)
        # the colour-filter path: its BitBlt from the screen and its StretchBlt into the OCR bitmap
        self.assertIn('if (!DllCall("BitBlt", "Ptr", hdc1,', self.f)
        self.assertIn('blitErr := "OcrRect: screen capture failed - BitBlt (red filter) "', self.f)
        self.assertIn('if (!DllCall("StretchBlt", "Ptr", hdcMem, "Int", ox, "Int", oy, "Int", sw, "Int", sh\n, "Ptr", hdc1,', self.f)
        self.assertIn('blitErr := "OcrRect: screen capture failed - StretchBlt (red filter) "', self.f)
        # no filtering of pixels a failed BitBlt never copied
        self.assertLess(self.f.index("blitErr := \"OcrRect: screen capture failed - BitBlt"), self.f.index('if (blitErr = "")'))
        self.assertLess(self.f.index('if (blitErr = "")'), self.f.index("Loop w * h"))
        # its DC and bitmap freed before the break
        be = self.f.index('if (blitErr != "")')
        self.assertLess(self.f.index('DllCall("DeleteDC", "Ptr", hdc1)'), be)
        self.assertIn("err := blitErr", self.f[be:self.f.index("}", be)])

    def test_gdi_setup_failure_says_capture_failed(self):
        self.assertIn('err := "OcrRect: screen capture failed - GDI setup (GetDC / CreateCompatibleDC / CreateDIBSection)"', self.f)
        self.assertIn('err := "OcrRect: screen capture failed - GDI setup (red filter)"', self.f)
        self.assertNotIn("GDI capture setup failed", self.f)

    def test_failures_come_before_any_text(self):
        # every capture failure breaks before the recognised lines are built: text stays "", lineRects unset
        first_text = self.f.index('text .= (text = "" ? "" : "`n") . lineText')
        for m in re.finditer(r'"OcrRect: screen capture failed', self.f):
            self.assertLess(m.start(), first_text)
        self.assertLess(self.f.index("if (!blitOk)"), self.f.index("lineRects := []"))

    def test_an_empty_read_that_worked_stays_errorlevel_0(self):
        self.assertTrue(self.f.rstrip().endswith('ErrorLevel := (err = "") ? 0 : err\n    return text\n}'))
        # nothing sets err for zero lines recognised
        n = self.f.index("\n            n := 0\n")
        self.assertNotIn("err :=", self.f[n:self.f.index("catch Any as e")])


class NoCrownsNearRefusesFailedCapture(unittest.TestCase):
    def setUp(self):
        self.f = code(func(read("AutoFarmer", "Potions.ahk"), "NoCrownsNear"))

    def test_refuses_and_says_why(self):
        ocr = self.f.index("text := OcrRect(")
        err = self.f.index("if (ErrorLevel)", ocr)
        block = self.f[err:self.f.index("}", err)]
        self.assertIn('couldn\'t be read (" ErrorLevel ") - not clicking', block)
        self.assertIn("return false", block)
        self.assertLess(err, self.f.index('RegExMatch(text, "i)cr[o0]wn")'))

    def test_empty_read_that_worked_still_allowed(self):
        empty = self.f.index('if (Trim(text) = "" && logAs = "Potions")')
        self.assertNotIn("return false", self.f[empty:])
        self.assertTrue(self.f.rstrip().endswith("return true\n\t}"))


class CallersKeepTheirMeaning(unittest.TestCase):
    """Each caller that tests ErrorLevel after OcrRect takes it as 'not read - don't act on it'."""

    def test_prompt_reads(self):
        self.assertIn('return (cprP = "" && ErrorLevel) ? "?" : cprP', read("AutoFarmer", "Collect.ahk"))
        w = read("AutoQuester", "Walker.ahk")
        self.assertIn('if (prompt = "" && ErrorLevel)', w)
        ip = code(func(w, "InteractPrompt"))
        first = ip.index("t := OcrRect(")
        self.assertIn('if (ErrorLevel)\n\t\treturn ""', ip[first:first + 200])

    def test_crown_guards_fail_closed(self):
        w = read("AutoQuester", "Walker.ahk")
        self.assertIn("couldn't be read for Crowns: not clicked", w)
        self.assertIn('if (ErrorLevel || !IsObject(acceptLines) || RegExMatch(t, "i)cr[o0]wn"))', w)
        ms = read("AutoQuester", "MouseSteer.ahk")
        self.assertIn('MsWinWhy := "the middle of the game couldn\'t be read"', ms)


if __name__ == "__main__":
    unittest.main()
