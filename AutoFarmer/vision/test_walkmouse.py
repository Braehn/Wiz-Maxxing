"""test_walkmouse.py - walking with the mouse only (Settings: walkmouse, 2026-11-30), checked by reading the AHK sources - no
AutoHotkey, nothing pressed: python -m unittest test_walkmouse  (from AutoFarmer\\vision)

You asked for a setting on the Walking page that drops every keyboard movement and moves the wizard with the mouse alone.
Wizard101's own mouse walking (its Player's Guide): both buttons held walk the wizard forward, the mouse slid with the right
button held turns him (running - standing it turns the camera); there's no mouse way back or sideways. Players say a walk by
the mouse carried through a loading screen walks on by itself after it. Pins:
  - the setting: walkmouse, a switch on the Walking page, off (def 0), read with AutoFarmer's Stat - AutoQuester by itself
    (no Stat) keeps the keys; not starred as seen working;
  - ONE door: every Send in the repo's scripts that holds or taps a movement key (W/A/S/D, the arrow keys, Q/E) is in
    MouseSteer.ahk's MoveKey / MoveKeysUp - a raw {w down}-style Send anywhere else fails here, and so does a Send of a key
    held in a variable outside the few known non-movement ones (the speed keys, the teleport keys, X's spam, chat). The pet
    dance game's random W/A/S/D (dev mode, PetTrainer) are the mini-game's keys, not walking;
  - the mapping: forward = both buttons (the left one pressed with the right one held), a turn = the right button held and the
    mouse slid as far as A/D held as long would turn him (TurnRate, WkTurnDelay, the game's speed - a model below), back =
    a turn round (180), a walk, a turn back; a strafe a quarter round; standing, a short press of both faces him where the
    camera turned; the counts' worth MouseTurn's measured one, else 0.338 (measured on your PC);
  - letting go: ReleaseKeys and BotOnError (MoveKeysUp), so every path that lets go of the keys - F6, F8 off, a battle,
    the afk hold, the walker's stops, the bot closing - lets go of the buttons too (KeysDown set while the mouse holds a
    key); its timer lets go at a loading screen (the game's log), the game behind, the bot off, a battle - pressed again
    after; a click of the bot's own pauses it; the mouse lock held the whole walk and the pointer put back;
  - the port's rules for what's new: the timer keeps the interrupted thread's ErrorLevel, its globals declared, blanked and
    declared where they're set, ASCII and each file's own line endings."""
import os
import re
import unittest

from test_thread_errorlevel import load, strip_code, no_strings

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.normpath(os.path.join(HERE, "..", ".."))
MOVE_KEYS = {"w", "a", "s", "d", "q", "e", "up", "down", "left", "right"}


def read(rel):
    with open(os.path.join(ROOT, rel), encoding="utf-8-sig") as f:
        return f.read().replace("\r\n", "\n")


def raw(rel):
    with open(os.path.join(ROOT, rel), "rb") as f:
        return f.read()


FILES, DEFS = load(ROOT)


def body(name, rel=None):
    """a function's code, its comments taken out (the one definition - in rel when given)"""
    ds = [d for d in DEFS[name] if rel is None or d["rel"] == rel]
    assert len(ds) == 1, (name, [d["rel"] for d in DEFS.get(name, [])])
    return ds[0]["code"]


HOLE = "\x00"


def template(arg):
    """a Send's argument as the text it sends: its top-level string literals joined, every other piece (a variable, a call,
    a bracketed expression - "down" : "up" inside one is no key of its own) one HOLE"""
    out, i, n = [], 0, len(arg)
    while i < n:
        c = arg[i]
        if c == '"':
            j = i + 1
            while j < n and arg[j] != '"':
                j += 2 if arg[j] == "`" else 1
            out.append(arg[i + 1:j])
            i = j + 1
        elif c == "(":
            depth, j = 1, i + 1
            while j < n and depth:
                if arg[j] == '"':
                    j += 1
                    while j < n and arg[j] != '"':
                        j += 2 if arg[j] == "`" else 1
                depth += {"(": 1, ")": -1}.get(arg[j], 0) if j < n else 0
                j += 1
            out.append(HOLE)
            i = j
        elif c.isspace():
            i += 1
        else:
            j = i
            while j < n and not arg[j].isspace() and arg[j] not in '"(':
                j += 1
            out.append(HOLE)
            i = j
    return "".join(out)


def send_keys(text):
    """the keys a Send's text presses: {Name ...} the name, else each character - {Blind}, {Raw}... and the modifier signs
    left out; a key that's a HOLE (in a variable) as HOLE"""
    keys, i = [], 0
    while i < len(text):
        c = text[i]
        if c == "{":
            j = text.find("}", i + 2)
            if j < 0:
                keys.append(HOLE if HOLE in text[i:] else "{")
                break
            inner = text[i + 1:j].strip()
            name = inner.split()[0] if inner else "}"
            if name.lower() not in ("blind", "raw", "text"):
                keys.append(HOLE if HOLE in name else name.lower())
            i = j + 1
            continue
        if c not in "^+!#":
            keys.append(c if c == HOLE else c.lower())
        i += 1
    return keys


def classify(arg):
    """a Send's argument: (movement keys it presses, whether a key it presses is in a variable)"""
    keys = send_keys(template(arg))
    return {k for k in keys if k in MOVE_KEYS}, HOLE in keys


SEND = re.compile(r"(?<![\w.%])(Send|SendInput|SendEvent|SendPlay|SendText|ControlSend)\(")


def call_arg(code, start):
    """the text between the ( at code[start - 1] and its own )"""
    depth, i, q = 1, start, None
    while i < len(code):
        c = code[i]
        if q:
            if c == "`":
                i += 2
                continue
            if c == q:
                q = None
        elif c == '"':
            q = c
        elif c == "(":
            depth += 1
        elif c == ")":
            depth -= 1
            if depth == 0:
                return code[start:i]
        i += 1
    return code[start:]


def sends():
    """every Send-family call in the repo's .ahk files: [(rel, line, function or "", argument)]"""
    where = {}
    for name, ds in DEFS.items():
        for d in ds:
            for k in range(len(d["body"])):
                where[(d["rel"], d["line"] + k)] = name
    out = []
    for rel, lines in FILES.items():
        for n, ln in enumerate(lines, 1):
            c = strip_code(ln)
            for m in SEND.finditer(c):
                out.append((rel, n, where.get((rel, n), ""), call_arg(c, m.end())))
    return out


MS = os.path.join("AutoQuester", "MouseSteer.ahk")
WK = os.path.join("AutoQuester", "Walker.ahk")
AF = os.path.join("AutoFarmer", "Autofarmer.ahk")
PO = os.path.join("AutoFarmer", "Potions.ahk")
ST = os.path.join("AutoFarmer", "Settings.ahk")

# (the door itself)
LAYER = {(MS, "MoveKey"), (MS, "MoveKeysUp")}
# (a key in a variable that is never a movement key: the speed keys F13-F24, the teleport keys, X's spam, a chat line, the
# Equipment Set's Ctrl+number)
NOT_MOVEMENT = {(WK, "SpeedSetIn"), (AF, "MenuSpeedKey"), (AF, "Spam"), (AF, "Respond"), (PO, "PotionTeleport"),
                (os.path.join("AutoFarmer", "Decks.ahk"), "DeckEquip")}
# (the pet dance game's random W/A/S/D - dev mode's loop (HK1_, Developer mode) and the old pet trainer: the mini-game's
# keys, not walking)
PET_GAME = {(AF, "HK1_"), (os.path.join("AutoPetTrainer", "PetTrainer.ahk"), "")}


class TheSetting(unittest.TestCase):
    def setUp(self):
        self.st = read(ST)
        lst = self.st[self.st.index("\nCfgList()"):self.st.index("\nCfgSimpleKeys()")]
        self.entry = re.search(r'list\.Push\(V1Obj\(\{key: "walkmouse",(.*?)\}\)\)\n', lst, re.S)
        self.lst = lst

    def test_on_the_walking_page_off(self):
        self.assertIsNotNone(self.entry)
        e = self.entry.group(0)
        self.assertIn('label: "Walk with the mouse only (no movement keys)"', e)
        self.assertIn('kind: "check", def: 0', e)
        # (its heading the Walking page's)
        before = self.lst[:self.entry.start()]
        heads = re.findall(r'\{key: "-", label: "([^"]+)", page: "([^"]+)"', before)
        self.assertEqual(heads[-1], ("WALKING", "Walking"))
        # (next to Turn with the mouse while walking)
        self.assertLess(before.rindex('key: "mousesteer"'), self.entry.start())

    def test_help_says_what_it_does(self):
        h = re.search(r'help: "((?:`.|[^"`])*)"', self.entry.group(0)).group(1)
        for bit in ("with the mouse alone", "Both buttons held", "right button held", "as far as A/D would have turned him",
                    "a turn round, a walk and a turn back", "Lock my mouse applies", "window in front", "loading screen",
                    "pressed again after it", "a battle starts", "stay keys", "Off: the movement keys, as before"):
            self.assertIn(bit, h, bit)
        for bad in ("untested", "not tested", "not checked", "not seen", "not built", "NOT BUILT"):
            self.assertNotIn(bad, h, bad)

    def test_not_starred_and_in_the_simple_view(self):
        tried = self.st[self.st.index("\nCfgTried()"):self.st.index("\nCfgList()")]
        self.assertNotIn('"walkmouse"', tried)
        simple = self.st[self.st.index("\nCfgSimpleKeys()"):self.st.index("\nCfgViewList()")]
        self.assertIn('"mousesteer", "walkmouse"', simple)

    def test_read_with_stat_keys_in_autoquester(self):
        on = body("MouseWalkOn")
        self.assertIn('mwStat := V1IsFunc("Stat") ? %"Stat"% : 0', on)
        self.assertIn('return (mwStat && IsObject(Stats)) ? mwStat.Call("walkmouse") = 1 : false', on)
        # (AutoQuester by itself has no Stat - KillCalc.ahk is AutoFarmer's: MouseWalkOn false, the keys)
        aq = read(os.path.join("AutoQuester", "AutoQuester.ahk"))
        self.assertIn('#Include "%A_ScriptDir%\\Walker.ahk"', aq)
        self.assertNotIn("KillCalc.ahk", aq)
        for rel in (WK, MS, os.path.join("AutoQuester", "ArrowReader.ahk")):
            self.assertNotRegex(read(rel), r"#Include[^\n]*KillCalc", rel)
        self.assertIn('#Include "%A_ScriptDir%\\KillCalc.ahk"', read(AF))
        self.assertEqual([d["rel"] for d in DEFS["Stat"]], [os.path.join("AutoFarmer", "KillCalc.ahk")])

    def test_the_mouse_lock_names_it(self):
        self.assertIn('walkmouse: "walking with the mouse"', body("MouseLockWhat"))


class OneDoor(unittest.TestCase):
    def test_the_classifier(self):
        for arg, want in (('"{Blind}{w down}"', ({"w"}, False)), ('"{w Down}"', ({"w"}, False)), ('"w"', ({"w"}, False)),
                          ('"{Blind}{w up}{a up}{s up}{d up}"', ({"w", "a", "s", "d"}, False)), ('"{Up}"', ({"up"}, False)),
                          ('"{Blind}{" key " down}"', (set(), True)), ('"{" direction " up}"', (set(), True)),
                          ('"{Blind}x"', (set(), False)), ('"{Blind}{Space}"', (set(), False)), ('"{PgUp}"', (set(), False)),
                          ('"{Blind}^o"', (set(), False)), ('"{Esc}"', (set(), False)), ('"{Blind}{s down}"', ({"s"}, False)),
                          ('"{Raw}" Text', (set(), True)), ('"{Blind}{RButton " (down ? "down" : "up") "}"', (set(), False)),
                          ('"{Blind}^" key', (set(), True)), ('"{" speedKeyName " down}"', (set(), True)),
                          ('(blind ? "{Blind}" : "") "{" key (down ? " down}" : " up}")', (set(), True)),
                          ('"{Blind}{LButton " (down ? "down" : "up") "}"', (set(), False)), ('"{Shift down}"', (set(), False)),
                          ('"{s}"', ({"s"}, False)), ('"{Left down}"', ({"left"}, False)), ('"{e up}"', ({"e"}, False))):
            self.assertEqual(classify(arg), want, arg)

    def test_every_movement_send_goes_through_movekey(self):
        found, bad = sends(), []
        self.assertGreater(len(found), 50)
        for rel, n, fn, arg in found:
            moves, variable = classify(arg)
            if (rel, fn) in LAYER:
                continue
            if moves and (rel, fn) not in PET_GAME:
                bad.append("%s:%d %s - a movement key %s sent straight: %s" % (rel, n, fn or "(top level)", sorted(moves), arg))
            elif variable and not moves and (rel, fn) not in NOT_MOVEMENT:
                bad.append("%s:%d %s - a key in a variable sent straight (MoveKey, or a known non-movement one): %s"
                           % (rel, n, fn or "(top level)", arg))
        self.assertEqual(bad, [])

    def test_the_known_ones_are_still_there(self):
        # (each place let through above still sends what it's let through for - an entry no longer needed is taken out)
        found = {(rel, fn) for rel, n, fn, arg in sends()}
        for place in LAYER | NOT_MOVEMENT | PET_GAME:
            self.assertIn(place, found, place)
        self.assertIn('SpeedKey(', body("SpeedSetIn"))
        self.assertIn('speedKeyName := SpeedKey(fast)', body("MenuSpeedKey"))
        for rel, n, fn, arg in sends():
            if (rel, fn) == (AF, "Spam"):
                self.assertEqual(arg, '"{" key "}"')
        self.assertEqual(set(re.findall(r'\bSpam\("(\w+)"\)', read(AF))), {"x"})
        for args in re.findall(r'\bPotionTeleport\((".*?"|\w+),', read(PO)):
            self.assertIn(args, ('"{PgUp}"', '"{Home}"', '"{End}"', 'PotionStartKey()', 'key'), args)

    def test_each_mover_calls_movekey(self):
        for name, calls in (("HoldW", ('MoveKey("w", 1)', 'MoveKey("w", 0)')), ("Turn", ("MoveKey(key, 1)", "MoveKey(key, 0)")),
                            ("BackUp", ('MoveKey("s", 1)', 'MoveKey("s", 0)')),
                            ("NavTurnOrKeys", ("MoveKey(key, 1)", "MoveKey(key, 0)")),
                            ("NavTurn", ("MoveKey(key, 1)", "MoveKey(key, 0)")), ("PressKey", ("MoveKey(key, 1)", "MoveKey(key, 0)")),
                            ("MouseStandTap", ('MoveKey("w", 1)', 'MoveKey("w", 0)')),
                            ("LockMove", ("MoveKey(direction, 1, false)", "MoveKey(direction, 0, false)")),
                            ("CommandWalk", ('MoveKey("w", 1, false)', 'MoveKey("w", 0, false)')),
                            ("mobloop", ('MoveKey("s", 1, false)', 'MoveKey("s", 0, false)', 'MoveKey("w", 1, false)', 'MoveKey("w", 0, false)')),
                            ("PotionReplay", ('MoveKey(name, f[4] = "down")', "MoveKey(name, 0)")),
                            ("PotionHoldW", ('MoveKey("w", 1)', 'MoveKey("w", 0)')),
                            ("PotionTurnBy", ("MoveKey(key, 1)", "MoveKey(key, 0)")),
                            ("PotionWalkTo", ('MoveKey("s", 1)', 'MoveKey("s", 0)'))):
            b = body(name)
            for c in calls:
                self.assertIn(c, b, (name, c))
        # (the keys as before with it off: {Blind} where the call had it, not where it hadn't)
        mk = body("MoveKey")
        self.assertIn('Send((blind ? "{Blind}" : "") "{" key (down ? " down}" : " up}"))', mk)
        self.assertIn("MoveKey(key, down, blind := true)", mk)
        # (a key the mouse holds let go by the mouse - the setting switched off meanwhile or not; any other key: the key)
        self.assertIn('if (mkKind != "" && (down ? MouseWalkOn() : (IsObject(MwWant) && MwWant.Has(mkKind))))', mk)
        self.assertLess(mk.index("return MouseWalkWant(mkKind, down)"), mk.index("Send("))


class TheMapping(unittest.TestCase):
    def test_which_movement_each_key_is(self):
        mk = body("MoveKind")
        m = re.search(r"V1Obj\(\{(.*?)\}\)", mk)
        pairs = dict(re.findall(r'(\w+): "(\w+)"', m.group(1)))
        self.assertEqual(pairs, {"w": "f", "up": "f", "s": "b", "down": "b", "a": "l", "left": "l", "d": "r", "right": "r",
                                 "q": "sl", "e": "sr"})

    def test_forward_is_both_buttons(self):
        ap = body("MouseWalkApply")
        # (the mouse taken - the right button down - before the left one goes down: both held walk him)
        take = ap.index("MouseWalkTake(byTick)")
        left = ap.index("MouseWalkLeft(1)")
        self.assertLess(take, left)
        self.assertIn("if (mwMove && MwR && !MwL)\n\t\tMouseWalkLeft(1)", ap)
        self.assertIn('mwMove := MwWant.Has("f") || MwWant.Has("b") || MwWant.Has("sl") || MwWant.Has("sr")', ap)
        self.assertIn('Send("{Blind}{LButton " (down ? "down" : "up") "}")', body("MouseWalkLeft"))
        tk = body("MouseWalkTake")
        self.assertIn("MouseSteerPoint(&mwPx, &mwPy)", tk)
        self.assertLess(tk.index("MouseMove(mwPx, mwPy, 0)"), tk.index("MouseWalkRight(1)"))
        # (the right button pressed as a mouse turn's is - a raw one once AutoHotkey's own didn't reach the game)
        self.assertIn("MouseSteerButton(1)\n\t\tMwR := MsHeld, MsHeld := 0", body("MouseWalkRight"))

    def test_back_and_strafes_a_turn_round(self):
        ap = body("MouseWalkApply")
        self.assertIn('mwSpin := MwWant.Has("f") ? 0 : MwWant.Has("b") ? 180 : MwWant.Has("sl") ? -90 : MwWant.Has("sr") ? 90 : 0', ap)
        self.assertIn("MouseWalkSlide(mwSpin - MwSpun)", ap)
        # (stopping: the left button up first - he stops, then turns back - and standing, a short press of both faces him
        # the way the camera turned back to)
        self.assertLess(ap.index("if (!mwMove && MwL)\n\t\tMouseWalkLeft(0)"), ap.index("MouseWalkSlide("))
        self.assertIn("if (MwCam && MwR)\n\t\t\tMouseWalkTap()", ap)
        self.assertLess(ap.index("MouseWalkTap()"), ap.index("MouseWalkRight(0)"))
        tap = body("MouseWalkTap")
        self.assertIn("Sleep(Max(40, Round(120 / mwSpd)))", tap)
        self.assertLess(tap.index("MouseWalkLeft(1)"), tap.index("MouseWalkLeft(0)"))

    def test_a_turn_is_a_right_button_slide_as_far_as_ad(self):
        due = body("MouseWalkTurnDue")
        self.assertIn("if (!MwTurn || !MwR)\n\t\treturn", due)
        self.assertIn("mwRate := (V1IsNum(TurnRate) && TurnRate > 0 ? TurnRate : 0.15) * mwSpd", due)
        self.assertIn("mwDue := Max(0, A_TickCount - MwTurnFrom - V1N(WkTurnDelay) / mwSpd) * mwRate", due)
        self.assertIn("MouseWalkSlide(MwTurn * (mwDue - MwTurnDone))", due)
        sl = body("MouseWalkSlide")
        self.assertIn("mwK := (V1IsNum(MsK) && Abs(MsK) >= 0.02 && Abs(MsK) <= 5) ? Abs(MsK) : MouseWalkK()", sl)
        self.assertIn("if (V1IsNum(MsStandK))\n\t\tmwK := mwK * MsStandK", sl)
        self.assertIn("MouseSteerMove(mwS)", sl)
        self.assertIn("mwMost := Max(8, Round(V1N(GameW) * 0.3))", sl)
        self.assertIn("return 0.338", body("MouseWalkK"))
        # (the turn ends: slid to its time first, while the right button's still down)
        ww = body("MouseWalkWant")
        self.assertLess(ww.index("MouseWalkTurnDue()"), ww.index("MouseWalkApply()"))
        self.assertIn("mwT := (MwWant.Has(\"r\") ? 1 : 0) - (MwWant.Has(\"l\") ? 1 : 0)", ww)
        # (the walker's own timed turn - what each A/D hold is sized by)
        self.assertIn("ms := Round(Abs(h) / (TurnRate * SpeedNow) + V1N(WkTurnDelay) / SpeedNow)", body("Turn"))

    def test_the_turn_model(self):
        """Turn holds A/D ms = |h| / (rate x speed) + delay / speed; the slide owed at its end is (ms - delay / speed) x rate x
        speed - |h| again, in counts |h| / 0.338 (or the measured worth)"""
        for h in (3, 12, 45, 90, 120):
            for rate in (0.15, 0.12, 0.2):
                for delay in (0, 40, 120):
                    for speed in (1, 2, 4):
                        ms = round(abs(h) / (rate * speed) + delay / speed)
                        due = max(0, ms - delay / speed) * rate * speed
                        self.assertAlmostEqual(due, abs(h), delta=rate * speed)
        self.assertEqual(round(180 / 0.338), 533)

    def test_counts_turn_the_way_the_key_does(self):
        # (A left, D right: the slide's sign the key's - MouseSteerMove's + is right)
        self.assertIn("mwC := deg / mwK + V1N(MwTurnRest)", body("MouseWalkSlide"))
        self.assertIn("Abs(MsK)", body("MouseWalkSlide"))
        self.assertIn('DllCall("mouse_event", "UInt", 0x0001, "Int", d, "Int", 0, "UInt", 0, "UPtr", 0)', body("MouseSteerMove"))

    def test_nav_turn_by_the_mouse(self):
        nt = body("NavTurn")
        branch = nt.index("if (MouseWalkOn())")
        self.assertLess(nt.index('first := %"NavRead"%.Call(120)'), branch)
        end = nt.index("\n\t\treturn true\n\t\t}", branch)
        self.assertIn("if (MouseWalkOn())\n\t\t{\n\t\twmFrom := A_TickCount\n\t\tTurn(h, false)\n", nt)
        self.assertLess(end, nt.index("MoveKey(key, 1)"))
        self.assertLess(branch, nt.index("MoveKey(key, 1)"))
        tn = body("Turn")
        self.assertIn("Turn(h, viaNav := true)", tn)
        self.assertIn("if (viaNav && WkNavUse && NavTurn(h))", tn)

    def test_mouse_turns_share_the_walks_right_button(self):
        sb = body("MouseSteerButton")
        self.assertIn("if (down && MwR)\n\t\t{\n\t\tMsHeld := 3\n\t\treturn", sb)
        self.assertIn("if (!down && (MsHeld = 3 || MwR = 3))", sb)
        for name in ("MouseTurn", "MouseStandTurn"):
            b = body(name)
            self.assertIn("msWalk := MwR = 1 || MwR = 2", b, name)
            self.assertIn("if (!msWalk)\n\t\tMouseMove(msPx, msPy, 0)", b, name)
            self.assertIn("if (!msWalk && !MouseSteerYours(msFrom))\n\t\t\tMouseMove(msX0, msY0, 0)", b, name)
        self.assertIn("!MsRaw && !msWalk && InStr(msCur0", body("MouseTurn"))


class LettingGo(unittest.TestCase):
    def test_every_release_of_the_keys(self):
        self.assertIn("MoveKeysUp()", body("ReleaseKeys"))
        up = body("MoveKeysUp")
        self.assertIn('Send("{Blind}{w up}{a up}{s up}{d up}")', up)
        self.assertLess(up.index("Send("), up.index("MouseWalkLetGo()"))
        boe = body("BotOnError")
        self.assertLess(boe.index("try MoveKeysUp()"), boe.index("try ReleaseKeys(true)"))
        self.assertIn("ReleaseKeys()", body("WalkerQuit"))
        self.assertIn("OnExit(WalkerQuit)", read(AF))
        # (KeysDown while the mouse holds a key: every "if (KeysDown || HeldW) ReleaseKeys()" - F6, F8 off, a battle's start,
        # the afk hold, the walker's stops - sees it)
        self.assertIn("if (MwWant.Count)\n\t\tKeysDown := 1", body("MouseWalkWant"))
        for name in ("BotToggle", "WalkToggle"):
            self.assertRegex(body(name), r"if \(KeysDown \|\| HeldW\)\s*(?:\{\s*if \(!GameActive\(\)\)\s*Refocus := 1\s*)?ReleaseKeys\(\)", name)
        self.assertIn("ReleaseKeys()", body("HoldFor"))

    def test_let_go_leaves_nothing_down(self):
        lg = body("MouseWalkLetGo")
        self.assertIn("MwWant.Clear()", lg)
        self.assertIn("MouseWalkGive()", lg)
        self.assertIn("SetTimer(MouseWalkTick, 0), MwTicking := 0", lg)
        gv = body("MouseWalkGive")
        self.assertIn("if (MwL)\n\t\tMouseWalkLeft(0)", gv)
        self.assertIn("MouseWalkRight(0)", gv)
        self.assertLess(gv.index("MouseWalkRight(0)"), gv.index("MouseMove(MwX0, MwY0, 0)"))
        self.assertIn("if (!MouseSteerYours(MwFrom))", gv)
        self.assertIn('%"MouseLockOff"%.Call("walkmouse")', gv)
        rt = body("MouseWalkRight")
        self.assertIn("MsHeld := MwR, MwR := 0\n\t\tMouseSteerButton(0)", rt)
        hb = body("MouseWalkHoldBack")
        self.assertIn("if (MwL)\n\t\tMouseWalkLeft(0)", hb)
        self.assertIn("MouseWalkRight(0)", hb)

    def test_the_timer_lets_go_and_presses_again(self):
        tk = body("MouseWalkTick")
        self.assertRegex(tk, r'mwWhy := !GameActive\(\) \? "Wizard101 not in front" : !WalkBotOn\(\) \? "the bot\'s off" : '
                             r'inbattle = 1 \? "a battle"\s*: MouseWalkLoading\(\) \? "a loading screen" : ""')
        self.assertIn("MouseWalkHoldBack(mwWhy)", tk)
        self.assertIn('if (!MwR && MwOff != "")\n\t\tMouseWalkApply(true)', tk)
        self.assertIn("MouseWalkTurnDue()", tk)
        # (given back half a second after the last key, then the timer off)
        self.assertIn('if ((MwX0 != "" || MwLock) && A_TickCount - MwIdleAt < 500)', tk)
        why = body("MouseWalkWhyNot")
        for bit in ('return "Wizard101 not in front"', 'return "the bot\'s off"', 'return "a battle"',
                    'return "a click of the bot\'s own"', 'return "a loading screen"', 'if (byTick && UserIdle() < 1500)',
                    'GetKeyState("LButton", "P")', 'if (!MouseSteerWindowClear())'):
            self.assertIn(bit, why, bit)

    def test_loading_screens_by_the_games_log(self):
        ld = body("MouseWalkLoading")
        self.assertIn('mlPath := mlDir "\\WizardClient.log"', ld)
        self.assertIn('mlStart := InStr(mlText, "MSG_ZoneTransferRequest", false, -1)', ld)
        self.assertIn('InStr(mlText, "ConnectComplete destination", false, -1)', ld)
        self.assertIn('InStr(mlText, "Finished loading zone", false, -1)', ld)
        self.assertIn("return mlOn || WkLoading = 1", ld)
        # (its own place in the log - never WalkZone's statics from the timer)
        self.assertNotIn("WalkZone(", ld)
        self.assertIn('if (why = "a loading screen")\n\t\tMwSpun := 0, MwCam := 0', body("MouseWalkHoldBack"))

    def test_clicks_of_the_bots_own_pause_it(self):
        wc = body("WalkClick")
        self.assertLess(wc.index("MouseWalkPause(1)"), wc.index("MouseMove(x, y, 1)"))
        self.assertGreater(wc.index("MouseWalkPause(0)"), wc.index("Click()"))
        pr = body("PotionReplay")
        self.assertLess(pr.index("MouseWalkPause(1)"), pr.index("MouseMove(x, y, 3)"))
        self.assertGreater(pr.index("MouseWalkPause(0)"), pr.index("Click(x, y)"))
        self.assertLess(pr.index("MouseWalkPause(0)"), pr.index("if (!ok)\n\t\t\t\tbreak", pr.index("Click(x, y)")))
        self.assertIn('MouseWalkHoldBack("a click of the bot\'s own")', body("MouseWalkPause"))

    def test_the_mouse_lock_covers_the_walk(self):
        tk = body("MouseWalkTake")
        self.assertIn('%"MouseLockOn"%.Call("walkmouse"), MwLock := 1, MwLockAt := A_TickCount', tk)
        self.assertLess(tk.index('MouseLockOn'), tk.index("MouseMove(mwPx, mwPy, 0)"))
        self.assertIn('%"MouseLockOn"%.Call("walkmouse"), %"MouseLockOff"%.Call("walkmouse")', body("MouseWalkTick"))
        self.assertIn("if (MwLock && A_TickCount - MwLockAt > 5000)", body("MouseWalkTick"))
        # (the bot's own buttons: AutoHotkey's own presses - never the mouse lock's swallowed clicks, never you; a raw
        # mouse_event only the way the right one's held (MsRaw), the lock's left-button hotkey off for it as the right one's)
        lb = body("MouseWalkLeft")
        self.assertIn('else\n\t\tSend("{Blind}{LButton " (down ? "down" : "up") "}")', lb)
        self.assertLess(lb.index('%"MouseLockButtonFree"%.Call("LButton", 1)'), lb.index('DllCall("mouse_event"'))
        self.assertGreater(lb.index('%"MouseLockButtonFree"%.Call("LButton", 0)'), lb.index('DllCall("mouse_event"'))


def code_lines(name, rel=None):
    """a function's code lines, comments out and blank lines dropped, each stripped"""
    return [ln.strip() for ln in body(name, rel).split("\n") if ln.strip()]


class TheGamesMenu(unittest.TestCase):
    """WM-1: the walk's left button is a click - never on Wizard101's own menu (Escape opens it when nothing else is open;
    the window check doesn't know its words, and WalkGameMenuOpen's look can miss it)"""

    def test_every_escape_of_the_bots_is_recorded_first(self):
        found = set()
        for rel, n, fn, arg in sends():
            if not ({"esc", "escape"} & set(send_keys(template(arg)))):
                continue
            found.add((rel, fn))
            prev = [strip_code(ln).strip() for ln in FILES[rel][:n - 1] if strip_code(ln).strip()][-1]
            self.assertEqual(prev, "MouseWalkEscaped()", (rel, n, fn))
        self.assertEqual(found, {(WK, "WalkCloseGameMenu"), (PO, "PotionCloseShop"), (AF, "Log")})
        # (PressKey's Escape - WalkEscape, WalkCloseAfterX: recorded before the key goes down)
        pk = body("PressKey")
        self.assertIn('if (key = "Escape")\n\t\t\tMouseWalkEscaped()', pk)
        self.assertLess(pk.index("MouseWalkEscaped()"), pk.index("MoveKey(key, 1)"))
        keys = set()
        for rel, lines in FILES.items():
            for ln in lines:
                keys |= set(re.findall(r'\bPressKey\("(\w+)"\)', strip_code(ln)))
        self.assertIn("Escape", keys)
        self.assertEqual({k for k in keys if k.lower().startswith("esc")}, {"Escape"})

    def test_an_escape_lets_go_first_and_looks_again(self):
        es = body("MouseWalkEscaped")
        self.assertIn("MwEscAt := A_TickCount, MwMenuAt := 0", es)
        self.assertIn('if (MwR = 1 || MwR = 2)\n\t\tMouseWalkHoldBack("an Escape of the bot\'s")', es)
        # (MouseWalkHoldBack lets go of the left button first - no release over the menu)
        hb = body("MouseWalkHoldBack")
        self.assertLess(hb.index("MouseWalkLeft(0)"), hb.index("MouseWalkRight(0)"))

    def test_the_menu_looked_for_before_any_press(self):
        why = body("MouseWalkWhyNot")
        self.assertIn('mwMenu := MouseWalkMenu()\n\tif (mwMenu != "")\n\t\treturn mwMenu', why)
        self.assertLess(why.index("MouseWalkMenu()"), why.index("MouseSteerWindowClear()"))
        tk = body("MouseWalkTake")
        # (a mouse turn's press shared - MouseStandTap's W: the menu looked for too, not closed from inside the turn)
        self.assertIn("mwWhy := MsHeld ? MouseWalkMenu(false) : MouseWalkWhyNot(byTick)", tk)
        self.assertIn('if (MsHeld && mwWhy = "")\n\t\t{\n\t\tMwR := 3', tk)
        self.assertLess(tk.index("MouseWalkMenu(false)"), tk.index("MouseWalkRight(1)"))

    def test_the_menu_look(self):
        mm = body("MouseWalkMenu")
        lines = code_lines("MouseWalkMenu")
        self.assertIn("MouseWalkMenu(shut := true)", mm)
        # (only within a minute of an Escape of the bot's - or while it was last seen up or not read: till it's seen gone;
        # none in its first second - the menu may be opening)
        self.assertIn('if ((!MwEscAt || A_TickCount - MwEscAt > 60000) && !MwMenuUp)\n\t\treturn ""', mm)
        self.assertIn("if (A_TickCount - MwEscAt < 1000)\n\t\treturn", mm)
        self.assertLess(mm.index("MwEscAt > 60000"), mm.index("WalkGameMenuOpen()"))
        self.assertLess(mm.index("MwEscAt < 1000"), mm.index("WalkGameMenuOpen()"))
        # (its look kept 2.5 s; one it couldn't make - ErrorLevel - neither up nor clear, looked at again half a second on)
        self.assertIn("if (!MwMenuAt || A_TickCount - MwMenuAt >= 2500)", mm)
        self.assertIn("mwUp := WalkGameMenuOpen()", lines)
        self.assertIn("if (!mwUp && ErrorLevel)", lines)
        self.assertIn("MwMenuUp := 2, MwMenuAt := A_TickCount - 2000", lines)
        self.assertIn("MwMenuUp := mwUp ? 1 : 0, MwMenuAt := A_TickCount", lines)
        self.assertIn('if (!MwMenuUp)\n\t\treturn ""', mm)
        self.assertRegex(mm, r'if \(MwMenuUp = 2\)\n\t\treturn "the game\'s menu not looked for yet')
        # (up: closed - not while a close is under way, nor from inside a mouse turn; Critical put back after it)
        self.assertIn("if (shut && (!mwLeftAt || A_TickCount - mwLeftAt > 30000))", lines)
        self.assertIn("mwShut := WalkCloseGameMenu(false)", lines)
        self.assertLess(mm.index("if (mwBusy)"), mm.index("WalkGameMenuOpen()"))
        fin = mm.index("finally", mm.index("mwShut := WalkCloseGameMenu(false)"))
        self.assertIn("mwBusy := 0\n\t\t\tif (mwCrit)\n\t\t\t\tCritical()", mm[fin:])
        self.assertIn("MwMenuAt := 0, MsWinAt := 0", lines)
        self.assertEqual(lines[-2:], ['return "the game\'s menu"', "}"])
        # (the window check alone doesn't know the menu: none of its labels in its words - why the look's needed)
        rx = re.search(r'mwRx := "i\)(.*?)"\n', body("MouseSteerWindowClear")).group(1)
        for label in ("graphics", "resolution", "fullscreen", "texture detail", "hardware cursor", "ui size", "quit", "idle", "help"):
            self.assertIsNone(re.search(rx, label, re.I), label)
        self.assertIn('graphics: "graphic"', body("WalkGameMenuOpen"))

    def test_nav_turn_notices_the_menu_as_the_keys_do(self):
        nt = body("NavTurn")
        branch = nt.index("if (MouseWalkOn())")
        b = nt[branch:nt.index("\n\t\treturn true\n\t\t}", branch)]
        self.assertIn('wmFrom := A_TickCount\n\t\tTurn(h, false)\n\t\twmNav := %"NavRead"%.Call(120)', b)
        self.assertIn('Walking && WalkBotOn() && Abs(h) >= 10 && IsObject(wmNav) && wmNav.yaw != ""', b)
        self.assertIn("Abs(WkNavSign * ArrowWrap((wmNav.yaw - first.yaw) * 57.29578)) < 2 && !MouseSteerYours(wmFrom)", b)
        self.assertIn('HoldW(0), SpeedSet(0, "the game\'s menu up?")\n\t\t\tWalkCloseGameMenu()', b)
        self.assertIn("if (A_TickCount - wmFrom > 1500)\n\t\t\tWkBestTime := A_TickCount, WkLastRead := A_TickCount", b)
        # (the same steps as the keys' "not turning")
        self.assertIn('if (ending = "not turning")\n\t\tHoldW(0), SpeedSet(0, "the game\'s menu up?")', nt)
        self.assertIn('if (ending = "not turning" && WalkCloseGameMenu() = 1)', nt)


class HeldBackIsNotStuck(unittest.TestCase):
    """WM-2: W held but the mouse held back (MwOff) isn't walking - no Unstick, no Commons; 15 s of it said"""

    def test_when_it_was_held_back(self):
        tk = body("MouseWalkTake")
        refuse = tk[tk.index('if (mwWhy != "")'):]
        self.assertIn('if (MwOff = "")\n\t\t\tMwOffAt := A_TickCount\n\t\tMwOff := mwWhy', refuse)
        self.assertIn('MwOff := "", MwOffAt := 0\n\tMouseWalkTimer()\n\treturn true', tk)
        self.assertIn('MwR := 3, MwOff := "", MwOffAt := 0', tk)
        self.assertIn('if (MwOff = "")\n\t\tMwOffAt := A_TickCount\n\tMwOff := why', body("MouseWalkHoldBack"))
        self.assertIn('MwOff := "", MwOffAt := 0', body("MouseWalkLetGo"))

    def test_the_walker_doesnt_count_it(self):
        ws = body("WalkStep")
        at = ws.index('if (HeldW && MwOff != "" && MouseWalkOn())')
        self.assertLess(ws.index("mvState := WalkMoveState()"), at)
        self.assertLess(at, ws.index("slowStuck := froStuck ||"))
        self.assertLess(at, ws.index("stillStuck := WkStill >= 2"))
        blk = ws[at:ws.index("froStuck := WkFroStuck", at)]
        self.assertIn('WkBestTime := A_TickCount, WkLastRead := A_TickCount, WkStill := 0, WkSnapPrev := ""', blk)
        self.assertIn('if (MwOff != "a loading screen" && MwOffAt && A_TickCount - MwOffAt > 15000)\n\t\t\tWalkNotify("mousewalk", '
                      '"Walking with the mouse held back", ', blk)
        self.assertIn('else if (MwOff = "" || !MouseWalkOn())\n\t\tWalkNotifyClose("mousewalk")', blk)
        # (MwOff blank once it presses again, and at every let-go of the keys - ReleaseKeys: the notice goes then)
        self.assertIn('MwTurn := 0, MwOff := "", MwOffAt := 0', body("MouseWalkLetGo"))
        # (both watches read WkBestTime / WkStill - put off above: no Unstick, WalkCommonsReset or "Stuck" from it)
        self.assertIn("slowStuck := froStuck || A_TickCount - WkBestTime >", ws)
        self.assertIn("stillStuck := WkStill >= 2 && A_TickCount - WkBestTime > FastStuckTime", ws)

    def test_the_notice_kind_ranked(self):
        nr = body("WalkNoteRank")
        self.assertIn('kind = "mousewalk" ? 2.5', nr)

        def rank(kind):
            return {"stuck": 4, "shop": 4, "ko": 3.5, "collect": 3, "puzzle": 3, "mousewalk": 2.5, "arrow": 2}.get(kind, 1)
        # (the model above is the code's: each kind's rank read off its return)
        for kind, want in (("stuck", 4), ("shop", 4), ("ko", 3.5), ("collect", 3), ("puzzle", 3), ("mousewalk", 2.5),
                           ("arrow", 2), ("wait", 1)):
            self.assertEqual(rank(kind), want)
            if want not in (1,):
                self.assertRegex(nr, r'kind = "%s"[^?]*\? %s\b' % (kind, re.escape(str(want))), kind)
        self.assertLess(rank("arrow"), rank("mousewalk"))
        self.assertLess(rank("mousewalk"), rank("collect"))


class TheLeftButtonAsTheRight(unittest.TestCase):
    """WM-3: the left button pressed the way the right one's held - raw once AutoHotkey's own press didn't reach the game"""

    def test_raw_with_the_right(self):
        lb = body("MouseWalkLeft")
        self.assertIn("mwRaw := down ? (MwR = 2 || (MwR = 3 && MsHeld = 2) || MsRaw) : (MwL = 2)", lb)
        self.assertIn('DllCall("mouse_event", "UInt", down ? 0x0002 : 0x0004, "Int", 0, "Int", 0, "UInt", 0, "UPtr", 0)', lb)
        self.assertIn('if (down && V1IsFunc("MouseLockButtonFree"))\n\t\t\t%"MouseLockButtonFree"%.Call("LButton", 1)', lb)
        self.assertIn('if (!down && V1IsFunc("MouseLockButtonFree"))\n\t\t\t%"MouseLockButtonFree"%.Call("LButton", 0)', lb)
        self.assertIn("MwL := down ? (mwRaw ? 2 : 1) : 0", lb)
        # (the right one's the same way - MouseSteerButton: 0x0008 / 0x0010 raw)
        sb = body("MouseSteerButton")
        self.assertIn('DllCall("mouse_event", "UInt", down ? 0x0008 : 0x0010', sb)
        self.assertIn('%"MouseLockRightFree"%.Call(1)', sb)

    def test_the_lock_frees_either_button(self):
        bf = body("MouseLockButtonFree")
        self.assertIn("if (!MouseLockClicks)\n\t\treturn", bf)
        self.assertIn('HotIfWinActive("ahk_class Wizard Graphical Client ahk_exe WizardGraphicalClient.exe")', bf)
        self.assertIn('HkTry("*" btn, "Off")', bf)
        self.assertIn('HkTry("*" btn, MouseLockSwallow, "On")', bf)
        self.assertIn('MouseLockButtonFree("RButton", free)', body("MouseLockRightFree"))
        self.assertIn('"*LButton"', body("MouseLockKeyList"))

    def test_every_let_go_releases_it_the_way_it_went_down(self):
        # (MwL 2 is truthy: each "if (MwL) MouseWalkLeft(0)" lets go of a raw one raw)
        for name in ("MouseWalkGive", "MouseWalkHoldBack"):
            self.assertIn("if (MwL)\n\t\tMouseWalkLeft(0)", body(name), name)
        self.assertIn("if (!mwMove && MwL)\n\t\tMouseWalkLeft(0)", body("MouseWalkApply"))

    def test_the_model(self):
        """MwR 2 (raw right), MwR 3 with the turn's raw press (MsHeld 2) or MsRaw: raw; else AutoHotkey's own. Up: as it went
        down (MwL 2)"""
        def raw_down(mw_r, ms_held, ms_raw):
            return bool(mw_r == 2 or (mw_r == 3 and ms_held == 2) or ms_raw)
        self.assertTrue(raw_down(2, 0, ""))
        self.assertTrue(raw_down(3, 2, ""))
        self.assertFalse(raw_down(3, 1, ""))
        self.assertFalse(raw_down(1, 0, ""))
        self.assertTrue(raw_down(1, 0, 1))


class NoStepTowardAMob(unittest.TestCase):
    """WM-4: a turn on the spot by the mouse ends in a short press of both (a step) - not while the mob wait holds him"""

    def test_the_spot_turn_waits_with_the_mob_wait(self):
        ws = body("WalkStep")
        self.assertIn("if (Abs(steer) > TurnInPlace && WkSpins < 3 && !escaping && !walkTurn && !wmWait)", ws)
        wm = re.search(r"wmWait := (MouseWalkOn\(\) && .*?)\n\tif \(Abs\(steer\)", ws, re.S).group(1)
        wm = re.sub(r"\s+", " ", wm)
        wait = re.search(r'\n\tif \((!\(WkNavUse && WkNavRouted\) && !WkNavByArrow && WkNavOk && IsObject\(WkNavObj\) && '
                         r'WkNavObj\.blindahead != "" && WkNavObj\.blindin = "")\)', ws).group(1)
        # (the wait's own condition, and its 20 s with its mob - the same as the wait below holds him by)
        self.assertTrue(wm.startswith("MouseWalkOn() && " + wait), wm)
        self.assertTrue(wm.endswith("&& (!WkBlindAt || WkBlindMob != WkNavObj.blindahead || A_TickCount - WkBlindAt < 20000)"), wm)
        self.assertIn("if (A_TickCount - WkBlindAt < 20000)", ws)
        self.assertLess(ws.index("wmWait :="), ws.index("\n\tif (" + wait + ")"))

    def test_the_model(self):
        """wmWait's 20 s part is true exactly when the wait below holds him: it sets WkBlindAt for a new mob or none, then
        waits while that's under 20 s"""
        now = 100000
        for at in (0, now - 5000, now - 19999, now - 20000, now - 25000):
            for same in (True, False):
                mob = "Rat" if same else "Bat"
                part = (not at) or mob != "Rat" or now - at < 20000
                w_at, w_mob = at, mob
                if not w_at or w_mob != "Rat":
                    w_at, w_mob = now, "Rat"
                self.assertEqual(part, now - w_at < 20000, (at, same))


class ARecordingReplayed(unittest.TestCase):
    """WM-5: a recorded potion route on its own clock - the walk pressed again after a loading screen before the clock goes
    on; no short press of both after a recorded standing turn (the next forward key faces him)"""

    def test_the_clock_waits_for_the_press(self):
        pr = body("PotionReplay")
        zone = pr[pr.index('else if (f[2] = "zone")'):]
        wait = zone.index("if (MouseWalkOn() && IsObject(MwWant) && MwWant.Count)")
        self.assertLess(zone.index("while (WalkZone(true) != f[3] || WkLoading)"), wait)
        self.assertLess(wait, zone.index("t0 := V1Sub(A_TickCount, f[1])"))
        blk = zone[wait:zone.index("t0 := V1Sub(A_TickCount, f[1])")]
        self.assertIn('while (!(MwR && MwOff = "") && A_TickCount - w1 < 3000)', blk)
        self.assertIn("if (!PotionOk(false))\n\t\t\t\t\t\t{\n\t\t\t\t\t\tok := false\n\t\t\t\t\t\tbreak", blk)
        self.assertIn("Sleep(20)", blk)
        self.assertIn("if (!ok)\n\t\t\t\t\tbreak", blk)

    def test_the_replay_keeps_a_turn(self):
        pr = body("PotionReplay")
        self.assertLess(pr.index("MouseWalkReplay(1)"), pr.index('Loop Parse, text, "`n", "`r"'))
        self.assertLess(pr.index("MouseWalkReplay(0)"), pr.index("for name, isDown in down"))
        self.assertGreater(pr.index("MouseWalkReplay(0)"), pr.index("t0 := V1Sub(A_TickCount, f[1])"))
        ap = body("MouseWalkApply")
        keep = ap.index("if (MwReplay && MwCam && MwR)\n\t\t\t{\n\t\t\tMwIdleAt := A_TickCount\n\t\t\treturn true")
        self.assertLess(keep, ap.index("MouseWalkTap()"))
        self.assertLess(keep, ap.index("MouseWalkRight(0)"))
        # (the next forward key faces him: the left one down with the right still held - MwCam over)
        self.assertIn("if (down)\n\t\tMwCam := 0", body("MouseWalkLeft"))

    def test_none_comes_the_timer_finishes_it(self):
        tk = body("MouseWalkTick")
        at = tk.index("if (MwCam && MwR && A_TickCount - MwIdleAt >= 300)")
        self.assertLess(at, tk.index('if ((MwX0 != "" || MwLock) && A_TickCount - MwIdleAt < 500)'))
        blk = tk[at:tk.index('if ((MwX0 != "" || MwLock)')]
        self.assertIn("if (GameActive() && WalkBotOn() && inbattle != 1 && !MouseWalkLoading())\n\t\t\t\tMouseWalkTap()", blk)
        self.assertLess(blk.index("MouseWalkTap()"), blk.index("MouseWalkRight(0)"))
        self.assertIn("MwIdleAt := A_TickCount", blk)

    def test_over_finishes_it_and_any_let_go_clears_it(self):
        rp = body("MouseWalkReplay")
        self.assertIn("MwReplay := on ? 1 : 0", rp)
        self.assertIn("if (!on && MwCam && MwR && IsObject(MwWant) && !MwWant.Count)\n\t\tMouseWalkApply()", rp)
        self.assertIn("MwReplay := 0", body("MouseWalkLetGo"))


class PortRules(unittest.TestCase):
    NEW = ["MwWant", "MwL", "MwR", "MwSpun", "MwCam", "MwX0", "MwY0", "MwFrom", "MwLock", "MwLockAt", "MwIdleAt", "MwTurn",
           "MwTurnFrom", "MwTurnDone", "MwTurnRest", "MwOff", "MwLoadAt", "MwLoadEnd", "MwTicking", "MwPause",
           "MwOffAt", "MwEscAt", "MwMenuAt", "MwMenuUp", "MwReplay"]

    def test_the_timer_keeps_errorlevel(self):
        d = DEFS["MouseWalkTick"][0]
        first = [strip_code(ln).strip() for ln in d["body"][1:] if strip_code(ln).strip() not in ("", "{")][0]
        self.assertEqual(first, "local v1Keep := V1Thread()")
        self.assertIn("Critical()", d["code"])
        self.assertIn("SetTimer(MouseWalkTick, 20)", body("MouseWalkTimer"))

    def test_globals_declared_blanked_and_where_set(self):
        src = read(MS)
        top = " ".join(ln for ln in src.split("\n") if ln.startswith("global "))
        blank = body("MouseSteerBlank")
        for g in self.NEW:
            self.assertRegex(top, r"\b%s\b" % g, g)
            self.assertRegex(blank, r"\b%s := " % g, g)
        for name, ds in DEFS.items():
            for d in ds:
                if name == "MouseSteerBlank":
                    continue
                c = no_strings(d["code"])
                decl = " ".join(ln.strip() for ln in c.split("\n") if re.match(r"\s*global\b", ln))
                for g in self.NEW:
                    if re.search(r"(?<![\w.])(?:%s\s*(?::=|\+=|-=|\.=|\+\+|--)|&%s\b)" % (g, g), c):
                        self.assertTrue(decl == "global" or re.search(r"\b%s\b" % g, decl), "%s sets %s undeclared" % (name, g))

    def test_ascii_line_endings_no_semicolon_in_strings(self):
        for rel, crlf in ((MS, False), (WK, False), (PO, False), (AF, True), (ST, True)):
            b = raw(rel)
            self.assertFalse(b.startswith(b"\xef\xbb\xbf"), rel)
            self.assertEqual([i for i, c in enumerate(b) if c > 127][:1], [], rel)
            if crlf:
                self.assertEqual(b.count(b"\n"), b.count(b"\r\n"), rel)
            else:
                self.assertEqual(b.count(b"\r"), 0, rel)
        hits = []
        for n, ln in enumerate(read(MS).split("\n"), 1):
            for lit in re.findall(r'"(?:`.|[^"`])*"', strip_code(ln)):
                if " ;" in lit:
                    hits.append(n)
        self.assertEqual(hits, [])

    def test_other_files_functions_guarded(self):
        # (AutoQuester has no mouse lock nor Stat: each such call in the layer behind V1IsFunc)
        names = ["MouseWalkOn", "MouseWalkTake", "MouseWalkTick", "MouseWalkGive", "MouseWalkLeft"]
        for name in names:
            lines = body(name).split("\n")
            for i, ln in enumerate(lines):
                for fn in re.findall(r'%"(\w+)"%', ln):
                    self.assertIn('V1IsFunc("%s")' % fn, lines[i - 1] + ln, (name, fn))


if __name__ == "__main__":
    unittest.main()
