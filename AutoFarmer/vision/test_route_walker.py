"""test_route_walker.py - the walker's side of the route-vs-path work (2026-11-28), checked by reading the AHK sources - no
AutoHotkey: python -m unittest test_route_walker  (from AutoFarmer\\vision)

  - the contract with the helper: every /nav ask says the walker's mode (&mode= - WalkModeNow, one of route, arrow,
    straight, mobwait, escape, unstuck, own, blind, or "" not walking); the route line's fields 17 (off) and 18 (side)
    read only when they're there (an older helper sends 16), side only L or R.
  - the minute's line: the off-route distance (median, max) and how old the place was when the turn was decided.
  - the place read again right before a turn when the step's reading is a moment old (WalkNavFresh - the talk prompt's
    OCR ran between); the walker's own wait after a missed reading put back.
  - the A/D turn rate measured by NavTurn's turned / took, eased into TurnRate within 0.08-0.25, kept as turnrate: in
    nav_calibration.txt and read back; the turning circle from it.
  - Unstick: along the route's side when the helper says one, the blind 75-degree move as the fallback; the press gates
    (WalkMayPress, HoldFor) kept; nothing AutoFarmer-only called unguarded (the standalone AutoQuester)."""
import os
import re
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
WALKER = os.path.join(HERE, "..", "..", "AutoQuester", "Walker.ahk")
VISION = os.path.join(HERE, "..", "Vision.ahk")
MODES = {"route", "arrow", "straight", "mobwait", "escape", "unstuck", "own", "blind", ""}


def read(path):
    with open(path, encoding="utf-8-sig") as f:
        return f.read().replace("\r\n", "\n")


def func(src, name):
    m = re.search(r"^" + name + r"\(.*?\n\t\}\n", src, re.M | re.S)
    assert m, name + " not found"
    return m.group(0)


def code(text):
    """the lines without their comments (a ; at the start of a line, or ' ;' after code)"""
    out = []
    for ln in text.split("\n"):
        if ln.strip().startswith(";"):
            continue
        out.append(re.sub(r"\s;.*$", "", ln))
    return "\n".join(out)


class Contract(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.w = read(WALKER)
        cls.v = read(VISION)

    def test_mode_sent_on_every_ask(self):
        nr = code(func(self.v, "NavRead"))
        self.assertIn('modeAsk := (V1IsFunc("WalkModeNow") ? "&mode=" %"WalkModeNow"%.Call() : "") (againAsk ? "&fresh=1" : "")', nr)
        # (the walker's place read again right before a turn told apart on the helper's step log - WalkNavFresh)
        self.assertIn('%"NavRead"%.Call(150, false, NavRoute, WalkNavAvoid(), WalkGoalLine, false, true)',
                      code(func(self.w, "WalkNavFresh")))
        ask = re.search(r'answer := VisionGet\("/nav\?[^\n]*', nr).group(0)
        self.assertIn("modeAsk", ask)
        # (sent whatever the ask - not only with the route)
        self.assertNotRegex(nr, r"modeAsk := \(withRoute")

    def test_modes_are_the_contracts(self):
        for m in re.finditer(r'\bWkMode := ([^\n]+)', code(self.w)):
            for word in re.findall(r'"([^"]*)"', m.group(1)):
                self.assertIn(word, MODES, m.group(0))
        mn = code(func(self.w, "WalkModeNow"))
        for word in re.findall(r'return "([^"]*)"', mn):
            self.assertIn(word, MODES)
        self.assertIn("return WkArrived = 0 ? WkMode : \"\"", mn)
        # (not walking: "")
        self.assertLess(mn.index('if (!Walking || inbattle)\n\t\treturn ""'), mn.index("return WkArrived = 0"))

    def test_own_walks_say_own(self):
        # (every /navto ask - Dungeons, Party, Potions, Puzzle, Collect - marks the own walk: VisionGet, guarded for AutoQuester)
        vg = code(func(self.v, "VisionGet"))
        self.assertIn('if (SubStr(path, 1, 7) = "/navto?" && V1IsFunc("WalkModeOwn"))\n\t\t%"WalkModeOwn"%.Call()', vg)
        mn = code(func(self.w, "WalkModeNow"))
        self.assertLess(mn.index('return "own"'), mn.index('if (!Walking || inbattle)'))

    def test_fields_17_18_only_when_there(self):
        nr = code(func(self.v, "NavRead"))
        self.assertRegex(nr, r'if \(f\.Length >= 17\)\n\t+nav\.off := NavNum\(V1At\(f, 17\)\)')
        self.assertRegex(nr, r'if \(f\.Length >= 18\)\n\t+\{\n\t+navSide := StrUpper\(Trim\(V1At\(f, 18\)\)\)\n'
                             r'\t+nav\.side := \(navSide = "L" \|\| navSide = "R"\) \? navSide : ""')
        self.assertIn('off: "", side: ""', nr)
        # (inside the route line's own branch)
        route = nr.index('else if (V1At(f, 1) = "route" && withRoute)')
        self.assertLess(route, nr.index("nav.off := "))
        self.assertLess(nr.index("nav.side := "), nr.index('else if (V1At(f, 1) = "blind" && withRoute)'))

    def test_side_parse_like_ahk(self):
        # (the AHK's own rule, in Python: StrUpper(Trim(x)) in L / R, else "")
        def side(fields):
            if len(fields) < 18:
                return ""
            s = fields[17].strip().upper()
            return s if s in ("L", "R") else ""
        old = "route|1|2|300|||||||||||||".split("|")[:16]
        self.assertEqual(side(old), "")
        self.assertEqual(side(("route|1|2|300" + "|" * 12 + "|42|r").split("|")), "R")
        self.assertEqual(side(("route|1|2|300" + "|" * 12 + "|42|").split("|")), "")
        self.assertEqual(side(("route|1|2|300" + "|" * 12 + "|42|x").split("|")), "")


class MinuteLine(unittest.TestCase):
    def test_off_and_age(self):
        w = read(WALKER)
        wm = code(func(w, "WalkMetrics"))
        self.assertIn('", off the route: median " Round(WalkListMid(WkMet.offs, &mtMost)) ", max " Round(mtMost)', wm)
        self.assertIn("ms old at the turn", wm)
        self.assertIn(". mtOff mtAge)", wm)
        self.assertIn("WkMet.offs := [], WkMet.ages := [], WkMet.fresh := 0", wm)
        # (each step's off from the helper's answer while walking; the age at the turn)
        wn = code(func(w, "WalkNav"))
        self.assertIn('if (nav.off != "" && WkArrived = 0 && nav.escape = "" && WkMode != "escape" && WkMode != "unstuck")\n\t\t\tWalkMetAdd("offs", nav.off)', wn)
        ws = code(func(w, "WalkStep"))
        self.assertIn('WalkMetAdd("ages", A_TickCount - WkNavReadAt)', ws)
        # (both of WkMet's makings know the lists)
        self.assertEqual(w.count("offs: [], ages: [], fresh: 0})"), 2)

    def test_list_mid_sorts_as_numbers(self):
        lm = code(func(read(WALKER), "WalkListMid"))
        self.assertIn('Sort(lmText, "N")', lm)
        self.assertIn("most := lmSorted[n] + 0", lm)


class FreshRead(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.w = read(WALKER)

    def test_read_again_before_the_turn(self):
        ws = code(func(self.w, "WalkStep"))
        fresh = ws.index("if (WkNavUse && A_TickCount - WkNavReadAt > 100)")
        self.assertLess(ws.index("prompt := InteractPrompt()"), fresh)
        self.assertLess(fresh, ws.index("steer := h\n"))
        self.assertIn("if (wsFresh = 2)\n\t\t\treturn Walking ? true : false", ws)
        self.assertIn("if (wsFresh = 1)\n\t\t\th := WkNavH", ws)

    def test_fresh_keeps_the_walkers_wait(self):
        nf = code(func(self.w, "WalkNavFresh"))
        self.assertIn('!V1IsFunc("NavRead")', nf)
        self.assertLess(nf.index('!V1IsFunc("NavRead")'), nf.index('%"NavRead"%.Call('))
        self.assertIn("NavWait := nfWait, NavWaitUntil := nfUntil, NavWhy := nfWhy", nf)
        self.assertIn("WkNavReadAt := nfAt", nf)
        # (another kind of answer: the next step's own reading)
        self.assertIn("return 2", nf)
        self.assertNotIn("WkNavPrev :=", nf)
        # (now a wait on the way - a mob, a battle, not a teleport: W let go before the step returns)
        rel = nf.index('if ((nav.mob != "" || nav.duel != "") && nav.jump = "" && (KeysDown || HeldW))\n\t\t\tReleaseKeys(true)')
        self.assertLess(rel, nf.index("return 2", rel))

    def test_read_time_set_by_walknav(self):
        wn = code(func(self.w, "WalkNav"))
        self.assertIn("navAt := A_TickCount", wn)
        self.assertIn("WkNavReadAt := navAt", wn)

    def test_avoid_the_same_both_ways(self):
        wn = code(func(self.w, "WalkNav"))
        av = code(func(self.w, "WalkNavAvoid"))
        expr = re.search(r"avoidMobs := (NavRoute[^\n]*\n\t\t&&[^\n]*)", wn).group(1)
        self.assertIn(expr.replace("\n\t\t", "\n\t\t"), av)


class TurnRate(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.w = read(WALKER)

    def test_learned_from_navturn(self):
        nt = code(func(self.w, "NavTurn"))
        # (the slope: from the first look that saw him turning to the last, each at its read's middle - not from the key down)
        self.assertIn('moveAt := "", moveTurned := 0, lastMid := 0', nt)
        self.assertIn("lookMid := (lookAt - downAt + took) / 2", nt)
        self.assertIn('if (moveAt = "" && turned * h > 0 && Abs(turned) > 1.5)\n\t\t\tmoveAt := lookMid, moveTurned := turned', nt)
        self.assertLess(nt.index('%"NavRead"%.Call(120)\n\t\ttook :='), nt.index("lookMid := "))
        i = nt.index("WalkTurnRateLearn(Abs(turned - moveTurned) / (lastMid - moveAt), moveAt, moveTurned)")
        self.assertIn('ending = "" && SpeedNow = 1', nt[i - 300:i])
        self.assertIn('moveAt != "" && lastMid - moveAt >= 150', nt[i - 300:i])
        self.assertIn("!MouseSteerYours(downAt)", nt[i - 300:i])
        self.assertNotIn("lookTook", nt)

    def test_slope_leaves_the_start_out(self):
        # (a model of NavTurn's looks: 30 ms before he starts, 0.15 deg/ms, each read 15 ms - the slope gives the rate)
        rate, start, read_ms = 0.15, 30, 15
        t, looks, move_at, move_turned, last_mid, turned = 0, [], None, 0, 0, 0
        while turned < 35:
            t += 10
            look_at = t
            t += read_ms
            mid = (look_at + t) / 2
            turned = max(0.0, (look_at + read_ms / 2 - start) * rate)
            last_mid = mid
            if move_at is None and turned > 1.5:
                move_at, move_turned = mid, turned
        slope = (turned - move_turned) / (last_mid - move_at)
        self.assertAlmostEqual(slope, rate, places=6)
        self.assertLess(turned / t, rate * 0.9)
        # (and the start itself, back along the slope from the first look that saw him turning - WalkTurnRateLearn's trD)
        self.assertAlmostEqual(move_at - abs(move_turned) / slope, start, places=6)

    def test_bounded_and_eased(self):
        tl = code(func(self.w, "WalkTurnRateLearn"))
        self.assertIn("TurnRate := Min(0.25, Max(0.08,", tl)
        self.assertIn("TurnRadius := Min(900, Max(60, WkWalkSpeed / (TurnRate * 0.0174533)))", tl)
        self.assertIn("WalkNavSave()", tl)
        # (the game's start after the key goes down: measured back along the slope, and the timed presses hold it longer)
        self.assertIn("trD := Min(150, Max(0, at - Abs(got) / r))", tl)
        self.assertIn("global TurnRate, TurnRadius, WkTurnRateN, WkTurnDelay", tl)
        self.assertIn("ms := Round(Abs(h) / (TurnRate * SpeedNow) + V1N(WkTurnDelay) / SpeedNow)", code(func(self.w, "Turn")))

    def test_kept_and_read_back(self):
        ld = code(func(self.w, "WalkNavLoad"))
        self.assertRegex(ld, r"global TurnRate, WkTurnRateSaved")
        pat = re.search(r'RegExMatch\(A_LoopReadLine, "(\^\\s\*turnrate[^"]*)"', ld).group(1)
        self.assertEqual(re.match(pat, "turnrate:0.1342").group(1), "0.1342")
        self.assertIsNone(re.match(pat, "turnrate:-1"))
        i = ld.find('"^\\s*turnrate\\s*:')
        self.assertIn(">= 0.08", ld[i:i + 300])
        self.assertIn("<= 0.25", ld[i:i + 300])
        # (no other line taken for it, nor it for another's)
        for other in (r'"\^\\s\*sign', r'"\^\\s\*checked', r'"\^\\s\*scale', r'"\^\\s\*zone', r'"\^\\s\*standk'):
            op = re.search(r'RegExMatch\(A_LoopReadLine, (' + other + r'[^"]*")', ld).group(1).strip('"')
            self.assertIsNone(re.match(op, "turnrate:0.13"), op)
        sv = code(func(self.w, "WalkNavSave"))
        self.assertIn('(trKeep ? "turnrate:" Round(TurnRate, 4) "`n" : "")', sv)
        self.assertLess(sv.find('"turnrate:"'), sv.find('V1Do(FileAppend, text, WkNavFile ".tmp"'))
        # (kept counted only once it is)
        self.assertGreater(sv.find("WkTurnRateSaved := TurnRate"), sv.find("V1Do(FileMove"))
        # (loaded after the first guess is set - WalkerInit)
        wi = func(self.w, "WalkerInit")
        self.assertLess(wi.index("TurnRate := 0.15"), wi.index("WalkNavLoad()"))
        self.assertLess(wi.index("WkTurnRateN := 0"), wi.index("WalkNavLoad()"))


class UnstickAlongTheRoute(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.w = read(WALKER)

    def test_side_then_blind(self):
        un = code(func(self.w, "Unstick"))
        self.assertIn('Unstick(side, walkMs, routeSide := "")', un)
        self.assertEqual(un.count("if (!WalkMayPress())"), 2)
        aim = un.index("WalkUnstickAimed(")
        blind = un.index("Turn(ArrowWrap(UnstickTurn * side - usTurned))")
        self.assertLess(un.index("BackUp(BackupTime)"), aim)
        self.assertLess(aim, blind)
        self.assertIn('return "blind"', un)

    def test_aimed_keeps_the_gates(self):
        ua = code(func(self.w, "WalkUnstickAimed"))
        self.assertIn("if (!WalkMayPress())\n\t\treturn \"\"", ua)
        self.assertIn('if (!HoldFor(uaMs))\n\t\treturn ""', ua)
        self.assertLess(ua.index("Turn(uaTurn)"), ua.index("HoldW(1)"))
        self.assertLess(ua.index("if (!WalkMayPress())"), ua.index("HoldW(1)"))
        self.assertIn("NavWait := uaWait, NavWaitUntil := uaUntil, NavWhy := uaWhy", ua)
        # (the NavRead is only reached with WalkNavFresh's 1 - which checks it's there)
        self.assertLess(ua.index("if (uaFresh != 1"), ua.index('%"NavRead"%.Call('))

    def test_aimed_miss_lets_w_up_for_the_blind_turn(self):
        ua = code(func(self.w, "WalkUnstickAimed"))
        miss = ua.index("the blind \" UnstickTurn")
        self.assertLess(miss, ua.index("HoldW(0)", miss))
        self.assertIn("return Abs(uaTurn) >= 3 ? uaTurn : 0", ua)

    def test_walkstep_passes_the_side(self):
        ws = code(func(self.w, "WalkStep"))
        # (the first try at an obstacle only - the blind ones after it, the other side first and further each time)
        self.assertIn('usRoute := (WkTries = 0 && !fromMem && WkNavUse && WkNavRouted && IsObject(WkNavObj) && A_TickCount - WkNavReadAt < 1500) ? WkNavObj.side : ""', ws)
        self.assertIn("usHow := Unstick(side, walkMs, usRoute)", ws)
        self.assertIn("WkSide := -usSide, WkTries += 1", ws)

    def test_side_in_the_turns_way(self):
        # (the helper's side is before WkNavSign: R times the sign, in Unstick, the side kept and the log's words)
        un = code(func(self.w, "Unstick"))
        self.assertIn('WalkUnstickAimed((routeSide = "R" ? 1 : -1) * WkNavSign, walkMs)', un)
        ws = code(func(self.w, "WalkStep"))
        self.assertIn('usSide := usHow = "aimed" ? (usRoute = "R" ? 1 : -1) * WkNavSign : side', ws)
        self.assertIn('usRouteS := usRoute = "" ? 0 : (usRoute = "R" ? 1 : -1) * WkNavSign', ws)
        self.assertIn('(usRouteS > 0 ? "right" : "left")', ws)
        self.assertNotIn('(usRoute = "R" ? "right" : "left")', ws)

    def test_changed_answer_is_not_a_try(self):
        ua = code(func(self.w, "WalkUnstickAimed"))
        self.assertIn('if (uaFresh = 2)\n\t\treturn "changed"', ua)
        un = code(func(self.w, "Unstick"))
        self.assertIn("if (!IsNumber(usTurned))\n\t\t\treturn usTurned", un)
        ws = code(func(self.w, "WalkStep"))
        self.assertIn("static usChanged := 0, usChangedAt := 0", ws)
        # (the second in a row - within 10 s - counts; a counted one made no move: nothing learned or marked bad)
        i = ws.index('if (usHow = "changed" && !(usChanged && A_TickCount - usChangedAt < 10000))')
        self.assertIn('usOwn := usHow != "aimed" && usHow != "changed"', ws)
        self.assertIn('zone: usOwn ? zone : ""', ws)
        self.assertIn("mem: fromMem && usOwn", ws)
        e = ws.index("else", i)
        self.assertNotIn("WkTries += 1", ws[i:e])
        self.assertNotIn("WkBias", ws[i:e])
        self.assertNotIn("WkEsc", ws[i:e])
        self.assertIn("WkTries += 1", ws[e:e + 700])
        self.assertIn("usChanged := 0", ws[e:e + 100])

    def test_aimed_walk_judged_from_after_the_turn(self):
        ua = code(func(self.w, "WalkUnstickAimed"))
        turn = ua.index("Turn(uaTurn)")
        frm = ua.index('uaFrom := %"NavRead"%.Call(120)')
        self.assertLess(turn, frm)
        self.assertLess(frm, ua.index("HoldW(1)"))
        self.assertNotIn("uaFromX := WkNavObj.x", ua)
        self.assertIn('if (uaFromX = "" || !IsObject(uaNav)', ua)
        self.assertEqual(ua.count("NavWait := uaWait, NavWaitUntil := uaUntil, NavWhy := uaWhy"), 2)


class FreshRouted(unittest.TestCase):
    def test_routed_as_walknav_counts_it(self):
        # (an aim on the wizard's own spot gives no heading: not routed - as WalkNav, so not "another kind" every step)
        nf = code(func(read(WALKER), "WalkNavFresh"))
        self.assertIn('nfAim := (NavRoute && nav.ax != "" && nav.ay != "") ? WalkNavHeading(nav.x, nav.y, nav.yaw, nav.ax, nav.ay) : ""', nf)
        self.assertIn('nfRouted := nfAim != "" ? 1 : 0', nf)
        self.assertIn("nfH := nfRouted ? nfAim : nfTarget", nf)


class Standalone(unittest.TestCase):
    def test_new_globals_declared_and_blank(self):
        w = read(WALKER)
        bl = func(w, "WalkerBlank")
        for g in ("WkMode", "WkModeOwnAt", "WkNavReadAt", "WkTurnRateN", "WkTurnRateSaved", "WkTurnDelay"):
            self.assertRegex(w, r"(?m)^global [^\n]*\b" + g + r"\b", g)
            self.assertRegex(bl, r"\b" + g + r" := ", g)

    def test_no_autofarmer_call_unguarded(self):
        w = read(WALKER)
        for name in ("WalkNavFresh", "WalkUnstickAimed", "WalkModeNow", "WalkModeOwn", "WalkTurnRateLearn", "WalkMetAdd",
                     "WalkListMid", "WalkNavAvoid"):
            body = code(func(w, name))
            self.assertIsNone(re.search(r"(?<![\"%])\bNavRead\(", body), name)
            self.assertIsNone(re.search(r"(?<![\"%])\bVisionGet\(", body), name)


if __name__ == "__main__":
    unittest.main()
