"""test_fix3_af.py - the 2026-11-28 re-check's third round of AutoFarmer main-file fixes (Autofarmer.ahk read, not run).
python -m unittest test_fix3_af  (from AutoFarmer\\vision; the chat-line model needs Pillow - skipped without it)

Pins: gap4-2 - a chat command (walk, enter, port, afk) only on a line that IS the command: CommandFind's ink checks either
side of the matched word, modelled here on the real pictures ("walk" alone taken; "walked", "center", "walk to" not);
x-usersafety-3 - a round's cast stops when you take the keys or mouse, or press F6, in the middle of it (RoundYield before
every click, target click, discard and the mouse's move off the cards, only while RoundCasting); gap4-7 - a target click
in the strip right of the Crown corner with EARN CROWNS not read by the game's memory looks at the screen's words (OCR)."""
import os
import re
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
AF = os.path.dirname(HERE)

try:
    from PIL import Image
except ImportError:  # pragma: no cover
    Image = None


def read(*parts):
    with open(os.path.join(*parts), encoding='utf-8-sig') as f:
        return f.read().replace('\r\n', '\n')


def func(src, name):
    """a function's text: 'Name(...)' then '\\t{' ... '\\t}', or 'Name(...) {' ... '}' at the line's start"""
    m = re.search(r'(?ms)^' + re.escape(name) + r'\([^\n]*\)[ \t]*\n\t\{[^\n]*\n(.*?)^\t\}', src)
    if not m:
        m = re.search(r'(?ms)^' + re.escape(name) + r'\([^\n]*\)[ \t]*\{[^\n]*\n(.*?)^\}', src)
    assert m, name + ' not found'
    return m.group(1)


def code(text):
    """the lines without their comments (a ; at the start of a line, or ' ;' after code)"""
    out = []
    for ln in text.split('\n'):
        if ln.strip().startswith(';'):
            continue
        out.append(re.sub(r'\s;.*$', '', ln))
    return '\n'.join(out)


AFK = read(AF, 'Autofarmer.ahk')


def fn(name):
    if name == 'BattleLoop':
        return code(AFK[AFK.index('\nBattleLoop() {'):AFK.index('\nmobloop() {')])
    return code(func(AFK, name))


# ------------------------------------------------------------------------------------------------ gap4-2
# (picture, h0, top, bot - as the calls pass them)
PICS = {'walk': ('resources\\walk.png', 13, 4, 12), 'enter': ('resources\\enter.png', 12, 3, 11),
        'port': ('resources\\wordport.png', 18, 4, 12), 'afk': ('resources\\afk.png', 16, 5, 13)}
CALLERS = {'walk': 'CommandWalk', 'enter': 'CommandEnter', 'port': 'CommandPort', 'afk': 'CommandAfk'}


class ChatCommandWholeLine(unittest.TestCase):
    """gap4-2: walk.png / enter.png matched a substring of any player's line ("walked", "center")"""

    def test_callers_use_commandfind(self):
        for word, (pic, h0, top, bot) in PICS.items():
            b = fn(CALLERS[word])
            call = 'CommandFind("%s", %d, %d, %d, &' % (pic, h0, top, bot)
            self.assertIn(call, b, word)
            # (no raw search of the picture left in it)
            self.assertNotIn('PicOpt("%s"' % pic, b, word)
            # (its answer read straight after - nothing between to reset ErrorLevel)
            after = b[b.index(call):]
            self.assertRegex(after, r'^CommandFind\([^\n]*\)\n\t+(?:if \(ErrorLevel == 1\)|if \(ErrorLevel == 0\))', word)
        # (the once-a-line rule kept as it was)
        for word in ('walk', 'enter', 'port'):
            self.assertRegex(fn(CALLERS[word]), r'if \(ErrorLevel == 1\)\n\t+CommandNew\("%s", false\)' % word)

    def test_picture_sizes_as_passed(self):
        if Image is None:
            self.skipTest('Pillow not installed')
        for word, (pic, h0, top, bot) in PICS.items():
            with Image.open(os.path.join(AF, pic)) as im:
                self.assertEqual(im.size[1], h0, word)
            self.assertTrue(0 < top < bot < h0, word)

    def test_commandfind_checks(self):
        f = fn('CommandFind')
        self.assertIn('global ErrorLevel', f)
        self.assertIn('PicRead(cfFile, &cfPix, &cfW, &cfH)', f)
        self.assertIn('V1ImageSearch(&fx, &fy, cfX1, cfY, cfX2, cfY2, PicOpt(pic, 120))', f)
        # (ink as dark as the matched black: 0x000000 by 120, both sides; only "none" - 1 - lets it through)
        self.assertEqual(f.count('0x000000, 120, "Fast RGB")'), 2)
        # (both windows measured from the word's ink, not the picture's edge - afk.png and wordport.png start and end with
        # a blank column: the picture read once, its first and last ink columns in rows cfT..cfB kept with its size)
        self.assertIn('sizes[cfFile] := [cfW, cfH, cfInkL, cfInkR]', f)
        self.assertIn('cfInkL := sizes[cfFile][3], cfInkR := sizes[cfFile][4]', f)
        self.assertIn('fx + cfInkR + 1 + Max(2, Px(2)), fy + cfT, fx + cfInkR + 1 + Px(12), fy + cfB', f)
        # (before it: only the column(s) a letter a pixel's gap off ends in - never as far as the name's colon, 2026-11-28)
        self.assertIn('if (fx + cfInkL - Max(2, Px(2)) >= cfX1)', f)
        self.assertIn('fx + cfInkL - Max(2, Px(2)), fy + cfT, fx + cfInkL - 2, fy + cfB', f)
        self.assertNotIn('fx - Px(3)', f)
        self.assertIn('if (cfAfter = 1 && cfBefore = 1)\n\t\t\treturn ErrorLevel := 0', f)
        # (looked for again below a match that isn't alone, a few times at most; then not found)
        self.assertIn('Loop 6', f)
        self.assertIn('cfY := fy + 1', f)
        self.assertTrue(f.rstrip().endswith('return ErrorLevel := 1'))
        self.assertIn('return ErrorLevel := 2', f)
        # (the same chat box area the pictures were searched in before)
        self.assertIn('cfX1 := Round(GameLeft), cfX2 := Round(GameLeft + GameW / 7.4)', f)
        self.assertIn('cfY := Round(GameTop + GameH * 0.65), cfY2 := Round(GameTop + GameH * 0.775)', f)


def _ink(px):
    return all(c <= 120 for c in px[:3])


def _px(n, scale):
    """Px(n): AutoHotkey's Round - half away from zero"""
    v = n * scale
    return int(v + 0.5) if v >= 0 else -int(-v + 0.5)


def _inks(p, top, bot):
    """CommandFind's cfInkL, cfInkR: the picture's first and last columns with ink in rows top..bot (its edges if none)"""
    cols = [x for x in range(p.size[0]) if any(_ink(p.getpixel((x, y))) for y in range(top, min(bot, p.size[1] - 1) + 1))]
    return (cols[0], cols[-1]) if cols else (0, p.size[0] - 1)


def _alone(canvas, fx, fy, w, h, top, bot, scale=1.0, inks=None):
    """CommandFind's two checks at that UI scale (Px(n) = Round(n * scale)) on canvas (a dict-like getpixel); top, bot
    already scaled to the picture in use; inks: its (cfInkL, cfInkR) - the picture's edges if not given"""
    W, H = canvas.size
    il, ir = inks if inks else (0, w - 1)
    px = lambda n: _px(n, scale)  # noqa: E731
    def any_ink(x1, x2, y1, y2):
        for x in range(max(0, x1), min(W - 1, x2) + 1):
            for y in range(y1, y2 + 1):
                if _ink(canvas.getpixel((x, y))):
                    return True
        return False
    after = any_ink(fx + ir + 1 + max(2, px(2)), fx + ir + 1 + px(12), fy + top, fy + bot)
    before = fx + il - max(2, px(2)) >= 0 and any_ink(fx + il - max(2, px(2)), fx + il - 2, fy + top, fy + bot)
    return not after and not before


@unittest.skipIf(Image is None, 'Pillow not installed')
class ChatLineModel(unittest.TestCase):
    """the checks on the real pictures laid on a chat line: the picture's own edges never trip them; a colon and a space
    before it, the end of the line after it, pass; a letter right before or after it, or a next word, doesn't"""

    GROUND = (226, 220, 205)

    def pic(self, word):
        with Image.open(os.path.join(AF, PICS[word][0])) as im:
            return im.convert('RGB')

    def line(self, parts, width=160):
        """parts: [(image, x)], on the chat's light ground; the word's own picture at x"""
        h = max(p.size[1] for p, _ in parts)
        c = Image.new('RGB', (width, h + 4), self.GROUND)
        for p, x in parts:
            # (its white as the chat's ground - the match takes white within 120)
            q = p.copy()
            for qx in range(q.size[0]):
                for qy in range(q.size[1]):
                    if sum(q.getpixel((qx, qy))) > 600:
                        q.putpixel((qx, qy), self.GROUND)
            c.paste(q, (x, 2))
        return c

    def colon(self, h, top, bot):
        c = Image.new('RGB', (2, h), self.GROUND)
        for y in (top + 1, bot - 1):
            c.putpixel((0, y), (10, 10, 10)), c.putpixel((1, y), (10, 10, 10))
        return c

    def test_alone_after_a_colon(self):
        for word, (pic, h0, top, bot) in PICS.items():
            p = self.pic(word)
            il, ir = _inks(p, top, bot)
            fx = 40
            # ("Name: walk" - the colon's dots, a space of 3 px before the word's ink, the word; nothing after it)
            c = self.line([(self.colon(h0, top, bot), fx + il - 5), (p, fx)])
            self.assertTrue(_alone(c, fx, 2, p.size[0], p.size[1], top, bot, inks=(il, ir)), word)

    def test_blank_edge_columns(self):
        # (afk.png and wordport.png: their word a pixel in from both edges - walk.png's and enter.png's at the edges)
        got = {w: _inks(self.pic(w), PICS[w][2], PICS[w][3]) for w in PICS}
        self.assertEqual(got, {'walk': (0, 32), 'enter': (0, 40), 'port': (1, 31), 'afk': (1, 25)})

    def test_a_letter_after_it(self):
        e = self.pic('enter').crop((0, 0, 8, 12))
        for word in ('walk', 'enter', 'port', 'afk'):
            pic, h0, top, bot = PICS[word]
            p = self.pic(word)
            il, ir = _inks(p, top, bot)
            fx = 40
            # ("walked", "entered": an 'e' (enter.png's own) a pixel's gap on from its word's last ink, on its x-height)
            c = self.line([(p, fx), (e, fx + ir + 2)])
            self.assertFalse(_alone(c, fx, 2, p.size[0], p.size[1], top, bot, inks=(il, ir)), word)
            # ("walk to": a space of 4 px, then a letter)
            c = self.line([(p, fx), (e, fx + ir + 5)])
            self.assertFalse(_alone(c, fx, 2, p.size[0], p.size[1], top, bot, inks=(il, ir)), word)

    def test_a_letter_before_it(self):
        # ("center", "teleport": a letter a pixel before its left edge - the 'e' of enter.png, set on the word's x-height)
        e = self.pic('enter').crop((0, 0, 8, 12))
        for word in ('walk', 'enter', 'port', 'afk'):
            pic, h0, top, bot = PICS[word]
            p = self.pic(word)
            il, ir = _inks(p, top, bot)
            fx = 40
            # (the 'e' ends in its crop's last column: a pixel's gap before the word's first ink)
            c = self.line([(e, fx + il - 8 - 1), (p, fx)])
            self.assertFalse(_alone(c, fx, 2, p.size[0], p.size[1], top, bot, inks=(il, ir)), word)


@unittest.skipIf(Image is None, 'Pillow not installed')
class ChatLineModelScaled(ChatLineModel):
    """the same at the UI sizes played at (0.856 and 1.265 - 1920x1080 and bigger): the pictures, the colon, the space after
    it and a letter's gap all scaled - the space either way it rounds. Before, the letter check's Px(3) reached the colon
    at 0.856 with a 2 px space: "Name: walk" taken for a word inside a line"""

    def scaled(self, im, scale):
        w, h = im.size
        return im.resize((max(1, round(w * scale)), max(1, round(h * scale))), Image.BILINEAR)

    def rows(self, word, scale):
        pic, h0, top, bot = PICS[word]
        p = self.scaled(self.pic(word), scale)
        # (as CommandFind's cfT, cfB: the rows scaled to the picture in use)
        return p, round(top * p.size[1] / h0), round(bot * p.size[1] / h0)

    def test_alone_after_a_colon(self):
        for scale in (0.856, 1.265):
            dot = max(1, round(2 * scale))
            for space in sorted({int(3 * scale), int(3 * scale) + 1}):
                for word in PICS:
                    p, t, b = self.rows(word, scale)
                    il, ir = _inks(p, t, b)
                    fx = 60
                    c = Image.new('RGB', (dot, p.size[1]), self.GROUND)
                    for y in (t + 1, b - 1):
                        for dx in range(dot):
                            c.putpixel((dx, y), (10, 10, 10))
                    # (the space measured from the word's first ink - afk's and port's a pixel in from the picture's edge)
                    line = self.line([(c, fx + il - space - dot), (p, fx)], width=200)
                    self.assertTrue(_alone(line, fx, 2, p.size[0], p.size[1], t, b, scale, (il, ir)), (word, scale, space))
                    # (and the edge-measured window - before 2026-11-28's second re-check: afk's and port's colon in it)
                    if il and space == max(2, _px(2, scale)):
                        self.assertFalse(_alone(line, fx, 2, p.size[0], p.size[1], t, b, scale), (word, scale, space))
                    # (the old window's reach, Px(3) - for the record: at 0.856 a 2 px space put the colon in it)
                    if scale == 0.856 and space == 2:
                        self.assertEqual(fx - space - 1, fx - _px(3, scale))

    def test_a_letter_before_it(self):
        for scale in (0.856, 1.265):
            e = self.scaled(self.pic('enter').crop((0, 0, 8, 12)), scale)
            gap = max(1, round(1 * scale))
            for word in PICS:
                p, t, b = self.rows(word, scale)
                il, ir = _inks(p, t, b)
                fx = 60
                line = self.line([(e, fx + il - e.size[0] - gap), (p, fx)], width=200)
                self.assertFalse(_alone(line, fx, 2, p.size[0], p.size[1], t, b, scale, (il, ir)), (word, scale))

    def test_a_letter_after_it(self):
        for scale in (0.856, 1.265):
            e = self.scaled(self.pic('enter').crop((0, 0, 8, 12)), scale)
            for word in PICS:
                p, t, b = self.rows(word, scale)
                il, ir = _inks(p, t, b)
                fx = 60
                for gap in (max(1, round(1 * scale)), round(4 * scale)):
                    line = self.line([(p, fx), (e, fx + ir + 1 + gap)], width=200)
                    self.assertFalse(_alone(line, fx, 2, p.size[0], p.size[1], t, b, scale, (il, ir)), (word, scale, gap))


# ------------------------------------------------------------------------------------------------ x-usersafety-3
class CastStopsWhenYouTakeOver(unittest.TestCase):
    """x-usersafety-3: no UserIdle / PlayerActing check in the middle of a cast chain"""

    def test_roundyield(self):
        r = fn('RoundYield')
        self.assertIn('global RoundLeft, PlayerTookRound', r)
        self.assertIn('global RoundCasting', r)
        # (only during a round the bot plays; once left, every later click of it refused)
        self.assertRegex(r, r'^\tglobal[^\n]*\n\tglobal[^\n]*\n\tif \(!RoundCasting\)\n\t\treturn false\n'
                            r'\tif \(RoundLeft\)\n\t\treturn true\n')
        # (the main loop's own rule - PlayerActing, which has UserIdle leave out the bot's input and the lock's - and F6)
        self.assertIn('if (BotOn && !PlayerActing())\n\t\treturn false\n\tRoundLeft := 1', r)
        self.assertNotIn('A_TimeIdle', r)
        self.assertIn('PlayerTookRound := 1', r)

    def test_before_each_click_and_move(self):
        ca = fn('ClickAt')
        first = ca.index('RoundYield("a click")')
        self.assertLess(ca.index('if (GameInTray)'), first)
        self.assertLess(first, ca.index('MoveToCard(x, y)'))
        self.assertLess(first, ca.index('MouseLockOn("click")'))
        self.assertIn('if (!RoundYield("a click") && (GameInTray || GameUnderMouse("a click")))', ca)
        self.assertLess(ca.rindex('RoundYield("a click")'), ca.index('Click()'))
        tc = fn('TargetClick')
        self.assertRegex(tc, r'TargetClickCovered := 0\n\t+if \(RoundYield\("a target click"\)\)\n\t+\{\n\t+'
                             r'TargetClickCovered := 1\n\t+return 0\n')
        self.assertLess(tc.index('RoundYield("a target click")'), tc.index('MouseMove(x, y'))
        self.assertIn('tcOn := (!RoundYield("a target click") && (GameInTray || GameUnderMouse("a target click")))', tc)
        for name, out, move in (('DiscardCard', 'return 0', 'MoveToCard(cardX'), ('DiscardSpent', 'break', 'MoveToCard(dspAt')):
            b = fn(name)
            guards = [m.start() for m in re.finditer(r'if \(RoundYield\("a discard"\)\)\n\t+' + out + r'\n', b)]
            self.assertEqual(len(guards), 2, name)
            self.assertLess(guards[0], b.index(move), name)
            # (the second after the click's wait, right before the window's and the tray's looks and the right-click)
            self.assertGreater(guards[1], b.index('s(Stats.Has("clickwait")'), name)
            self.assertLess(guards[1], b.index('GameUnderMouse("a discard")'), name)
            self.assertLess(guards[1], b.index('Click("right")'), name)
        cm = fn('CenterMouse')
        self.assertLess(cm.index('RoundYield('), cm.index('MouseMove('))
        # (MoveToCard itself not stopped: its callers' right-clicks would then go where your pointer is)
        self.assertNotIn('RoundYield', fn('MoveToCard'))

    def test_round_casting_span(self):
        loop = fn('BattleLoop')
        test = loop.index('\nTestRound:')
        self.assertRegex(loop[test:], r'^\nTestRound:\nLoop\n\{\n\tMouseLockOff\("round"\)\n\tRoundCasting := 0\n')
        rs = loop.index('\nRoundStart:')
        self.assertRegex(loop[rs:], r'global inbattle := 1\nRoundCasting := 1\n')
        self.assertLess(loop.index('RoundCasting := 1'), loop.index('TargetCrownWarm()'))
        self.assertLess(loop.index('RoundCasting := 1'), loop.index('CarryRoundMain()'))
        end = loop[loop.index('\nEndRound:'):]
        self.assertRegex(end, r'^\nEndRound:\nDebugLog\("Round done"\)\nRoundCasting := 0\n')
        self.assertIn('global RoundCasting := 0\n', AFK)
        self.assertIn('global RoundCasting := 0', fn('AutofarmerBlank'))

    def test_left_round_messages(self):
        h = fn('HitTarget')
        self.assertIn('(RoundLeft ? "the round\'s left to you" : "another window over Wizard101 at its plate")', h)
        cl = fn('CastLearnedHit')
        self.assertLess(cl.index('if (RoundLeft)\n\t\t\treturn false'), cl.index('LearnHitFails[c.id] := PipsNow'))
        # (UseHeal: a held-back card click - Pass still up - not learned as "it asks who", healNtarget:1; nor a held-back
        # plate click taken for "not enough pips")
        uh = fn('UseHeal')
        self.assertRegex(uh, r'ClickAt\(foundX, foundY, 300\)\n\tif \(RoundLeft\)\n\t\treturn false\n\tif \(tx = ""\)')
        self.assertLess(uh.index('if (RoundLeft)'), uh.index('TargetPending()'))
        self.assertLess(uh.index('if (RoundLeft)'), uh.index('StatsSet('))
        self.assertRegex(uh, r'\tif \(RoundLeft\)\n\t\treturn false\n\treturn CastResult\(title, &card, dir, 0, false\)')

    def test_window_looked_at_before_the_move(self):
        """the re-check's remaining part: the pointer glided over another window before the click was refused"""
        g = fn('GameUnderMouse')
        self.assertIn('GameUnderMouse(what := "a click", atX := "", atY := "")', AFK)
        # (braced: a v2 Else right under a one-line try is the try's own else - it'd run MouseGetPos after every
        # WindowFromPoint, and nothing at all with no point given: every click refused)
        self.assertIn('if (atX != "" && atY != "")\n\t\t{\n\t\ttry gumWin := DllCall("GetAncestor", "Ptr", DllCall("WindowFromPoint", '
                      '"Int64", (Round(atY) << 32) | (Round(atX) & 0xFFFFFFFF), "Ptr"), "UInt", 2, "Ptr")\n\t\t}\n\telse\n\t\t{\n\t\t'
                      'try MouseGetPos(, , &gumWin)\n\t\t}', g)
        ca = fn('ClickAt')
        pre = ca.index('if (x != "" && y != "" && !GameUnderMouse("a click", x, y))\n\t\treturn')
        self.assertLess(ca.index('RoundYield("a click")'), pre)
        self.assertLess(pre, ca.index('MouseGrab()'))
        self.assertLess(pre, ca.index('MoveToCard(x, y)'))
        tc = fn('TargetClick')
        pre = tc.index('if (!GameUnderMouse("a target click", x, y))\n\t\t{\n\t\tTargetClickCovered := 1\n\t\treturn 0')
        self.assertLess(tc.index('TargetClickSpot(&x, &y, box, &tcWhy)'), pre)
        self.assertLess(pre, tc.index('MouseMove(x, y'))
        for name, call, out, move in (
                ('DiscardCard', 'GameUnderMouse("a discard", cardX + Px(5), cardY + Px(5))', '\t\treturn 0', 'MoveToCard(cardX'),
                ('DiscardSpent', 'GameUnderMouse("a discard", dspAt.x, dspAt.y)', '\t\t\tbreak', 'MoveToCard(dspAt')):
            b = fn(name)
            pre = b.index('if (!GameInTray && !' + call + ')\n' + out)
            self.assertLess(b.index('RoundYield("a discard")'), pre, name)
            self.assertLess(pre, b.index(move), name)

    def test_the_other_files_discards_yield(self):
        """x-usersafety-3's leftover: the learned cards', the boosts' and the draw's right-click discards stop too"""
        stop = r'(?:break|return[^\n]*|\{\n\t+cut := true\n\t+break\n\t+\})'
        for file, name, move in (('CardLearn.ahk', 'DiscardUnused', 'MoveToCard(Round(c.x)'),
                                 ('CardLearn.ahk', 'LearnAllRound', 'MoveToCard(Round(c.x)'),
                                 ('KillCalc.ahk', 'BoostMisfitDiscard', 'MoveToCard(bmdX'),
                                 ('KillCalc.ahk', 'BoostOffSchoolDiscard', 'MoveToCard(bosX'),
                                 ('Draw.ahk', 'DrawMakeRoom', 'MoveToCard(x, y)')):
            b = code(func(read(AF, file), name))
            guards = [m.start() for m in re.finditer(r'if \(RoundYield\("a discard"\)\)\n\t+' + stop + r'\n', b)]
            self.assertEqual(len(guards), 2, name)
            self.assertLess(guards[0], b.index(move), name)
            self.assertGreater(guards[1], b.index('s(Stats.Has("clickwait")'), name)
            self.assertLess(guards[1], b.index('if (!GameInTray && !GameUnderMouse("a discard"))'), name)
            self.assertLess(guards[1], b.index('Click("right")'), name)

    def test_no_else_under_a_one_line_try(self):
        """an Else straight under a one-line try / loop / for / while at a deeper indent: in v2 it's that statement's own
        else (Try, Loop, For and While all take one), not the if above's - GameUnderMouse's read nothing with no point given"""
        one = re.compile(r'(?i)^(try|loop|for|while)\b(?!\s*\{?\s*$)')
        bad = []
        repo = os.path.dirname(AF)
        for top, dirs, files in os.walk(repo):
            dirs[:] = [d for d in dirs if d not in ('.git', 'Lib', 'node_modules')]
            for name in files:
                if not name.lower().endswith('.ahk'):
                    continue
                prev = None
                for i, ln in enumerate(read(top, name).split('\n')):
                    s = ln.strip()
                    if not s or s.startswith(';'):
                        continue
                    ind = len(ln) - len(ln.lstrip('\t'))
                    if re.match(r'(?i)^else\b', s) and prev and prev[0] > ind and one.match(prev[1]) \
                            and not prev[1].rstrip().endswith('{'):
                        bad.append('%s:%d' % (os.path.relpath(os.path.join(top, name), repo), i + 1))
                    prev = (ind, s)
        self.assertEqual(bad, [])


# ------------------------------------------------------------------------------------------------ gap4-7
OCR_WORD = re.compile(r'(?i)^\W*(EARN|CR[O0]WNS|UPGRADE|SHOP)\W*$')


class CrownStripFallback(unittest.TestCase):
    """gap4-7: the strip let a click through when nothing at all was read"""

    def test_strip_asks_the_screen(self):
        s = fn('TargetClickSpot')
        strip = s[s.index('if (!tsCorner)\n'):s.index('else if (tsAll && !tsUp)')]
        self.assertIn('if (!tsEarn && TargetCrownOcr(&tsOR, &tsOB, &tsSeen))', strip)
        self.assertLess(strip.index('TargetCrownOcr('), strip.index('if (!tsUp || tsR = "" || x > tsR + Px(12) || y > tsB + Px(12))'))
        # (only in the strip - the corner's rules, enemy 1's 157,60 at UI 0.856 among them, as they were)
        self.assertEqual(s.count('TargetCrownOcr('), 1)
        # (EARN CROWNS read - hidden, or shown with its place - no OCR)
        self.assertRegex(s, r'if \(!tsW\.shown\)\n\t+\{\n\t+if \(tsP = tsPaths\[3\]\)\n\t+tsEarn := 1\n\t+continue\n')
        self.assertRegex(s, r'tsOdd \+= 1\n\t+continue\n\t+\}\n\t+if \(tsP = tsPaths\[3\]\)\n\t+tsEarn := 1\n')
        self.assertIn('"windowHUD/btnEarnCrowns"]', fn('TargetCrownPaths'))
        # (the earlier fixes kept)
        self.assertIn('if (!tsUp || tsR = "" || x > tsR + Px(12) || y > tsB + Px(12))', s)
        self.assertRegex(s, r'if \(tsR != ""\)\n\t+tsClear := Max\(tsClear, tsR \+ Px\(12\) \+ 1\)')

    def test_ocr(self):
        o = fn('TargetCrownOcr')
        self.assertIn('OcrRect(Round(GameLeft), Round(GameTop), Px(300), Px(130), "en", 2, &tcoLines)', o)
        self.assertIn('"i)^\\W*(EARN|CR[O0]WNS|UPGRADE|SHOP)\\W*$"', o)
        self.assertIn('tcoB := Max(tcoB, GameTop + Px(98))', o)
        self.assertIn('tcoEl := ErrorLevel', o)
        self.assertIn('ErrorLevel := tcoEl', o)
        self.assertIn('return tcoR != ""', o)
        # (Ocr.ahk is in the merged script)
        self.assertRegex(AFK, r'(?mi)^#Include[^\n]*Ocr\.ahk')

    def test_ocr_words(self):
        for w in ('EARN', 'CROWNS', 'Cr0wns', 'crowns.', 'UPGRADE', 'SHOP'):
            self.assertTrue(OCR_WORD.match(w), w)
        # (an enemy's name, a plate's health line: not taken for a Crown button)
        for w in ('Crown', 'Earnest', 'NOW', 'Shopkeeper', '1250/1250', 'Crowned'):
            self.assertFalse(OCR_WORD.match(w), w)

    def test_strip_model(self):
        """the strip's answer (UI 0.856 at 1920x1080: Px(n) = round(n * 0.856)) with nothing read by the memory"""
        px = lambda n: round(n * 0.856)  # noqa: E731

        def strip_ok(x, y, ocr):
            up, r, b = 0, '', ''
            if ocr:
                up, r, b = 1, ocr[0], max(ocr[1], px(98))
            return not up or r == '' or x > r + px(12) or y > b + px(12)
        # (no Crown words on the screen - a member's, the button hidden: clicked as before)
        self.assertTrue(strip_ok(160, 60, None))
        # (EARN CROWNS read at 149-224 by OCR, its words to 40 down: the plate's middle under it - not clicked there)
        self.assertFalse(strip_ok(160, 60, (220, 40)))
        # (a plate clear of it, right or below: clicked)
        self.assertTrue(strip_ok(240, 60, (220, 40)))
        self.assertTrue(strip_ok(160, 100, (220, 40)))


if __name__ == '__main__':
    unittest.main()
