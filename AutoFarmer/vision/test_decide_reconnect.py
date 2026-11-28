"""test_decide_reconnect.py - the 2026-11-28 decision on Reconnect's clicks ("Game in front, real mouse" - review finding
reconnect-settings-1; the AHK source read, not run). Standard library only:
python -m unittest test_decide_reconnect  (from AutoFarmer\\vision)

Pins: no click posted to a window in the background anywhere in Reconnect.ahk (no mouse messages, no ControlClick, no
RcClick and its RcClickBg/RcLastBg); every Click() the real mouse's - RECONNECT and Play (RcFrontClick), the message box's
button over the login box and the login box's fields and OK (RcRealClick), the title bar that brings the game up
(RcFrontGame) and the launcher's PLAY! (RcPatchStep) - each only with its window in front and nothing over it there; the
game brought to the front only while the PC's screen is there (RcDeskOk) and not in the tray, else nothing clicked, said at
most once a minute; RECONNECT seen with the game behind brought up only once you've left the keys and mouse alone 3 s, the
login box's clicks only once you've left the PC alone 30 s (RcBgWait); a click not made stops typing the login in - nothing
more typed, Enter never; the login box's 15-minute close held while the screen isn't there; only the login's letters still
go as WM_CHAR (RcChars - the user's choice: keys are not clicks)."""
import os
import re
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
AF = os.path.dirname(HERE)


def read(name):
    with open(os.path.join(AF, name), encoding='utf-8-sig') as f:
        return f.read().replace('\r\n', '\n')


def function(text, name):
    """the function's body: from its header to its closing brace at one tab"""
    m = re.search(r'^' + name + r'\([^\n]*\)\s*\n', text, re.M)
    assert m, name + ' not found'
    rest = text[m.end():]
    end = re.search(r'^\t}\s*$', rest, re.M)
    assert end, name + ' has no end'
    return rest[:end.end()]


def code(body):
    """the body without ; comments (a whole-line one, or one after a space or tab)"""
    out = []
    for ln in body.splitlines():
        if ln.strip().startswith(';'):
            continue
        out.append(re.sub(r'[ \t];.*$', '', ln))
    return '\n'.join(out)


def functions(text):
    """{name: body} of every function in the file"""
    return {m.group(1): function(text, m.group(1))
            for m in re.finditer(r'(?m)^([A-Za-z]\w*)\([^\n]*\)\s*\n\t\{', text)}


class NoBackgroundClicks(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.rc = read('Reconnect.ahk')
        cls.all = code(cls.rc)
        cls.fns = functions(cls.rc)

    def test_nothing_posted_to_a_window(self):
        for bad in ('PostMessage', 'ControlClick', 'MouseClick', 'SendInput', 'SendEvent'):
            self.assertIsNone(re.search(r'(?<![\w.])%s\b' % bad, self.all), bad)
        # (the mouse messages: WM_MOUSEMOVE, WM_LBUTTONDOWN/UP, WM_RBUTTON..., WM_NCLBUTTON...)
        self.assertIsNone(re.search(r'\b0x0?(200|201|202|204|205|A1|A2)\b', self.all, re.I))
        self.assertNotIn('RcClick(', self.all)
        self.assertNotIn('RcClick\n', self.all)
        for gone in ('RcClickBg', 'RcLastBg'):
            self.assertNotIn(gone, self.rc, gone)

    def test_only_the_logins_letters_go_as_messages(self):
        # (SendMessage only in RcChars, and only WM_CHAR - the user chose to keep typing the login that way)
        users = [n for n, b in self.fns.items() if re.search(r'(?<![\w.])SendMessage\(', code(b))]
        self.assertEqual(users, ['RcChars'])
        for m in re.finditer(r'(?<![\w.])SendMessage\((0x[0-9A-Fa-f]+)', code(self.fns['RcChars'])):
            self.assertEqual(m.group(1), '0x102')
        # (no ControlSend at all - the launcher's Enter, when it has no PLAY! button, a real key with it in front; ControlSetText
        # its boxes)
        self.assertEqual(re.findall(r'(?<![\w.])ControlSend\b[^\n]*', self.all), [])

    def test_launcher_enter_a_real_key_in_front(self):
        p = code(self.fns['RcPatchStep'])
        # (the same wait as for PLAY! - you away 30 s, the screen there, the launcher in front - with no PLAY! button too)
        wait = p.index('rcPlayWhy := UserIdle() <= 30000 ?')
        self.assertRegex(p[:wait], r'\n\tif \(passBox = ""\)')
        self.assertNotRegex(p[:wait], r'if \(playBtn != ""\)\s*\{\s*$')
        self.assertIn('if (rcPlayWhy = "" && playBtn != "" && !RcLauncherBtn(playBtn, launchWin, &rcPlayX, &rcPlayY))', p)
        self.assertRegex(p, r'else\s*\{\s*try ControlFocus\(passBox, "ahk_id " launchWin\)\s*'
                            r'if \(!WinActive\("ahk_id " launchWin\)\)\s*\{\s*RcLogMsg\([^\n]*\)\s*return true\s*\}\s*'
                            r'Send\("\{Enter\}"\)\s*\}\s*RcTyped := 1')
        self.assertEqual(len(re.findall(r'(?<![\w.])Send\(', p)), 1)

    def test_every_click_where_it_should_be(self):
        clickers = sorted(n for n, b in self.fns.items() if re.search(r'(?<![\w.])Click\(', code(b)))
        self.assertEqual(clickers, ['RcFrontClick', 'RcFrontGame', 'RcPatchStep', 'RcRealClick'])

    def test_real_click_only_on_the_game_in_front(self):
        f = code(self.fns['RcRealClick'])
        first = f.index('if (!gameWin || GameInTray || !WinActive("ahk_id " gameWin) || !RcOnGame(px, py, gameWin))')
        self.assertLess(first, f.index('MouseMove(px, py, 0)'))
        # (looked at again once the pointer's there, the mouse locked meanwhile)
        again = f.index('rcClicked := !GameInTray && WinActive("ahk_id " gameWin) && RcOnGame(px, py, gameWin)')
        self.assertRegex(f[again:], r'^[^\n]*\n\tif \(rcClicked\)\n\t\tClick\(\)')
        self.assertLess(f.index('MouseLockOn("login")'), f.index('Click()'))
        self.assertLess(f.index('Click()'), f.index('MouseLockOff("login")'))
        self.assertIn('return rcClicked ? true : false', f)
        # (RcLoginFocus: only through it - no other way to click)
        lf = code(self.fns['RcLoginFocus'])
        self.assertIn('if (RcRealClick(rcPx, rcPy, gameWin, rcDesc))\n\t\treturn true', lf)
        self.assertNotIn('Click(', lf.replace('RcRealClick(', ''))
        # (its "didn't click" lines at most once a minute - 2026-11-28 review: twice at every look)
        self.assertIn('static clickSaidAt := 0', f)
        self.assertEqual(len(re.findall(r'(?<!, )RcLogMsg\("didn\'t click ', f)), 0)
        self.assertEqual(len(re.findall(r'clickSaidAt := A_TickCount, RcLogMsg\("didn\'t click ', f)), 2)

    def test_front_game(self):
        g = code(self.fns['RcFrontGame'])
        self.assertIn('static failSaidAt := 0', g)
        self.assertRegex(g, r'if \(WinActive\("ahk_id " gameWin\)\)\s*return true')
        self.assertIn('rcWhy := GameInTray ? "Wizard101 is in the tray" : !RcDeskOk() ?', g)
        # (the title bar clicked only when it's the game's, nothing over it there)
        self.assertIn('if (V1Ge(V1Sub(GameTop, winY), 12) && RcOnGame(barX, barY, gameWin))', g)
        # (true only once it's really in front - no more "looked at, so let on")
        self.assertIn('if (!rcUp || !WinActive("ahk_id " gameWin))', g)
        self.assertNotIn('ErrorLevel', g)
        # (said at most once a minute, and nothing clicked)
        self.assertRegex(g, r'if \(!failSaidAt \|\| A_TickCount - failSaidAt >= 60000\)\s*failSaidAt := A_TickCount, '
                            r'RcLogMsg\("couldn\'t bring the game to the front to click " what [^\n]*\)\s*return false')
        fc = code(self.fns['RcFrontClick'])
        self.assertRegex(fc, r'if \(!RcFrontGame\(gameWin, what\)\)\s*return false\s*RcFrontOk := 1\s*btn := RcFindWord\(')

    def test_launcher_play_with_the_real_mouse(self):
        p = code(self.fns['RcPatchStep'])
        self.assertIn('static rcPlaySaidAt := 0', p)
        wait = p.index('rcPlayWhy := UserIdle() <= 30000 ?')
        self.assertIn('!RcDeskOk() ?', p[wait:wait + 200])
        # (waited for before anything's filled in)
        self.assertLess(wait, p.index('RcCredLoad('))
        self.assertLess(p.index('if (rcPlayWhy != "")'), p.index('ControlSetText'))
        self.assertIn('if (nowMs - rcPlaySaidAt >= 60000)', p)
        # (in front and the button seen right before, and under the pointer once it's there)
        click = p.index('\t\t\tClick(rcPlayX, rcPlayY)')
        self.assertLess(p.index('if (!WinActive("ahk_id " launchWin) || !RcLauncherBtn(playBtn, launchWin, &rcPlayX, &rcPlayY))'), click)
        self.assertRegex(p, r'rcPlayOk := WinActive\("ahk_id " launchWin\) && RcOnGame\(rcPlayX, rcPlayY, launchWin\)\s*'
                            r'if \(rcPlayOk\)\s*Click\(rcPlayX, rcPlayY\)')
        # (clicked at the button's own point - not wherever the pointer went meanwhile: no mouse lock on the launcher)
        self.assertNotIn('Click()', p[p.index('rcPlayOk :='):])
        # (not pressed: RcTyped not set - tried again)
        self.assertRegex(p, r'if \(!rcPlayOk\)\s*\{\s*RcLogMsg\([^\n]*\)\s*return true')
        b = code(self.fns['RcLauncherBtn'])
        self.assertIn('ControlGetPos(&rcBx, &rcBy, &rcBw, &rcBh, btn, "ahk_id " launchWin)', b)
        self.assertIn('WinGetClientPos(&rcWx, &rcWy, , , "ahk_id " launchWin)', b)
        self.assertIn('return RcOnGame(atX, atY, launchWin) ? true : false', b)


class WhenItClicks(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.rc = read('Reconnect.ahk')
        cls.step = code(function(cls.rc, 'RcStep'))
        cls.start = code(function(cls.rc, 'RcStartStep'))

    def test_reconnect_behind_waits_for_3_s_alone(self):
        box = self.step[self.step.index('if (RcState = "box")'):self.step.index('if (RcState = "wait")')]
        idle = box.index('if (IsObject(btn) && !inFront && UserIdle() < 3000)\n\t\t\treturn true')
        self.assertLess(idle, box.index('RcFrontClick("i)^reconn?ect$"'))
        self.assertIn('nowMs - RcPeekAt > 120000 && UserIdle() > 60000) && RcDeskOk()))', box)
        # ("wait": no background click to look after any more)
        wait = self.step[self.step.index('if (RcState = "wait")'):self.step.index('if (RcState = "select")')]
        self.assertNotIn('RcFrontClick', wait)
        self.assertNotIn('RcFindWord', wait)

    def test_message_box_button(self):
        s = self.start
        mb = s[s.index('if (IsObject(rcBoxBtn) && RcBoxClicks < 3 && nowMs - RcClickAt > 4000)'):s.index('if (rcMemSeen)')]
        self.assertIn('if (RcGameActive() && UserIdle() < (RcBoxFound ? 30000 : 3000))', mb)
        self.assertRegex(mb, r'if \(!RcGameActive\(\)\)\s*\{\s*if \(UserIdle\(\) <= 30000\)\s*\{\s*RcBgWait := 1\s*'
                             r'if \(RcNote != 3\)\s*RcNote := 3, RcLogMsg\([^\n]*\)\s*return true\s*\}\s*'
                             r'RcFrontGame\(gameWin, rcBoxWhat\)\s*return true\s*\}\s*'
                             r'RcClickAt := nowMs, RcBoxClicks \+= 1\s*RcRealClick\(rcBoxBtn\.x, rcBoxBtn\.y, gameWin, rcBoxWhat\)\s*return true')
        self.assertRegex(function(self.rc, 'RcStartStep'), r'(?m)^\tglobal [^\n]*\bRcClickAt\b')

    def test_login_box_brought_up_first(self):
        s = self.start
        front = s.index('\tif (!RcGameActive())\n\t\t{\n\t\tif (UserIdle() <= 30000)')
        self.assertLess(s.index('if (RcGameActive() && UserIdle() < (RcBoxFound ? 30000 : 3000))', s.index('rcField := RcAccountField(rcPw)')), front)
        self.assertLess(front, s.index('rcGoAt := A_TickCount, rcFront := RcGameActive()'))
        self.assertLess(front, s.index('RcCredLoad('))
        self.assertRegex(s[front:], r'^\tif \(!RcGameActive\(\)\)\s*\{\s*if \(UserIdle\(\) <= 30000\)\s*\{\s*RcBgWait := 1\s*'
                                    r'if \(RcNote != 2\)\s*RcNote := 2, RcLogMsg\([^\n]*\)\s*return true\s*\}\s*'
                                    r'RcFrontGame\(gameWin, "into the login box"\)\s*return true\s*\}')
        # (the old background retry and its "clicked with the game in the background" gone)
        self.assertNotIn('rcBg', s)
        self.assertIn('rcDist := RcLoginTest(rcField, gameWin, rcGoAt, rcFront, &rcHalt, &rcRead, &rcTestSent)', s)

    def test_a_click_not_made_stops_the_typing(self):
        t = code(function(self.rc, 'RcLoginTest'))
        self.assertRegex(t, r'if \(!RcLoginFocus\(field, "Account", &halt\)\)\s*return 99')
        self.assertLess(t.index('RcLoginFocus(field, "Account", &halt)'), t.index('RcChars(gameWin, "zq7")'))
        s = self.start
        self.assertRegex(s, r'if \(!RcLoginFocus\(rcPwAt, "Password", &rcPwWhy\)\)\s*\{\s*loginUser := "", loginPass := ""\s*'
                            r'return RcLoginCut\(rcPwWhy\)\s*\}')
        self.assertLess(s.index('RcLoginFocus(rcPwAt, "Password", &rcPwWhy)'), s.index('RcChars(gameWin, "xqz")'))
        # (the whys: RcFocusWhy's or RcLoginFocus's own, each "... for the click into ..." - RcLoginCut's branch for them;
        # never taken for you at the game or the keys not taken)
        fw = code(function(self.rc, 'RcFocusWhy'))
        lf = code(function(self.rc, 'RcLoginFocus'))
        whys = re.findall(r'return "([^"]+)" rcDesc', fw) + re.findall(r'why := "([^"]+)" rcDesc', lf) + re.findall(r'" (was over the game[^"]+)" rcDesc', fw)
        self.assertEqual(len(whys), 3)
        self.assertEqual(len(re.findall(r'return "', fw)), 3)
        for why in whys:
            self.assertIn('for the click', why)
            self.assertNotIn('you touched', why)
            self.assertNotIn("didn't take", why)
        self.assertIn('"into the login box\'s " what " field"', code(function(self.rc, 'RcFocusAt')))

    def test_covered_login_box_waits_counts_and_hands_over(self):
        """review 2026-11-28 [1]/[6]: a window over the login box with the game in front - looked at before anything's
        loaded or typed, looked at again 10 s on, counted 3 times then left to you naming it; the game gone from the front
        not counted and said once a minute; [2]: a cut before anything's typed keeps the username-already-there check"""
        s = self.start
        pre = s.index('rcCover := RcFocusWhy(rcField)')
        self.assertLess(s.index('RcFrontGame(gameWin, "into the login box")'), pre)
        self.assertLess(pre, s.index('rcGoAt := A_TickCount, rcFront := RcGameActive()'))
        self.assertLess(pre, s.index('RcCredLoad('))
        self.assertRegex(s[pre:], r'^rcCover := RcFocusWhy\(rcField\)\s*if \(rcCover = "" && IsObject\(V1At\(rcField, "pw"\)\)\)\s*'
                                  r'rcCover := RcFocusWhy\(V1At\(rcField, "pw"\), "Password"\)\s*'
                                  r'if \(rcCover != ""\)\s*return RcLoginCut\(rcCover, false\)')
        cut = code(function(self.rc, 'RcLoginCut'))
        self.assertIn('RcLoginCut(why, typed := true)', self.rc)
        self.assertRegex(cut, r'if \(typed\)\s*RcCutTyped := 1')
        self.assertNotRegex(cut, r'(?m)^\tRcCutTyped := 1')
        br = cut[cut.index('if (InStr(why, "for the click into"))'):]
        self.assertRegex(br, r'^if \(InStr\(why, "for the click into"\)\)\s*\{\s*RcLookAt := A_TickCount \+ 8500\s*'
                             r'if \(InStr\(why, "a window"\) = 1\)\s*\{\s*RcLoginTests \+= 1\s*'
                             r'if \(RcLoginTests >= 3\)\s*return RcLoginHelp\(')
        self.assertIn('static cutSaidAt := 0', cut)
        self.assertRegex(br, r'if \(!cutSaidAt \|\| A_TickCount - cutSaidAt >= 60000\)\s*cutSaidAt := A_TickCount, RcLogMsg\(')
        # (after the "didn't take" branch - fix2's count of RcLoginTests += from there on)
        self.assertLess(cut.index('if (InStr(why, "didn\'t take"))'), cut.index('if (InStr(why, "for the click into"))'))
        t = code(function(self.rc, 'RcLoginTest'))
        self.assertIn('RcLoginTest(field, gameWin, goAt := 0, front := 0, &halt := "", &readInfo := "", &typedAny := 0)', self.rc)
        self.assertLess(t.index('RcLoginFocus(field, "Account", &halt)'), t.index('typedAny := 1'))
        self.assertLess(t.index('typedAny := 1'), t.index('RcChars(gameWin, "", 40)'))
        self.assertIn('return RcLoginCut(rcHalt, rcTestSent)', s)

    def test_front_click_checks_right_before_the_click(self):
        """review 2026-11-28 [5]: RECONNECT / Play clicked only with the game still in front and its own window at the
        word - before the pointer's moved there and again right before Click(); else not clicked, said once a minute"""
        fc = code(function(self.rc, 'RcFrontClick'))
        chk ='GameInTray || !WinActive("ahk_id " gameWin) || !RcOnGame(btn.x, btn.y, gameWin)'
        self.assertEqual(fc.count(chk), 2)
        self.assertLess(fc.index(chk), fc.index('MouseMove(btn.x, btn.y, 0)'))
        self.assertRegex(fc, r'Sleep\(150\)\s*if \(' + re.escape(chk) + r'\)\s*btn := "", rcGone := 1\s*else\s*Click\(\)\s*'
                             r'Sleep\(150\)\s*MouseLockOff\("login"\)')
        self.assertIn('static goneSaidAt := 0', fc)
        self.assertRegex(fc, r'if \(rcGone && \(!goneSaidAt \|\| A_TickCount - goneSaidAt >= 60000\)\)')

    def test_play_and_early_peeks_wait_for_you(self):
        """review 2026-11-28 [4]/[7]: character select's Play and the first minute's peeks only once you've left the
        keyboard and mouse alone 3 s - no try counted meanwhile, the 90 s held; and a try counted only once Play's
        clicked (a refused click - the game not in front, a window over it - counts none)"""
        sel = self.step[self.step.index('if (RcState = "select")'):self.step.index('if (RcState = "enter")')]
        self.assertRegex(sel, r'if \(UserIdle\(\) < 3000\)\s*\{\s*RcStateAt := Max\(RcStateAt, nowMs - 60000\)\s*'
                              r'if \(!RcNote\)\s*RcNote := 1, RcLogMsg\([^\n]*\)\s*\}\s*else\s*\{\s*'
                              r'if \(RcFrontClick\("i\)\^play!\?\$"[^\n]*\)\)\s*RcPlayTries \+= 1\s*\}')
        self.assertEqual(sel.count('RcPlayTries += 1'), 1)
        self.assertRegex(function(self.rc, 'RcStep'), r'(?m)^\tglobal [^\n]*\bRcStateAt\b')
        self.assertIn('(early ? nowMs - RcPeekAt > 20000 && UserIdle() >= 3000 : ', self.step)

    def test_ok_button(self):
        ls = code(function(self.rc, 'RcLoginStep'))
        ok = ls[ls.index('if (IsObject(rcOkBtn) && !(RcGameActive() && UserIdle() < 3000))'):]
        self.assertRegex(ok, r'if \(!RcGameActive\(\)\)\s*\{\s*if \(UserIdle\(\) > 30000\)\s*RcFrontGame\([^\n]*\)\s*\}\s*'
                             r'else\s*\{\s*RcOkClicks \+= 1\s*RcLogMsg\([^\n]*\)\s*RcLoginFocus\(rcOkBtn, "OK"\)')

    def test_close_held_while_the_screen_is_gone(self):
        self.assertIn('if ((UserIdle() < 30000 && (RcGameActive() || RcBgWait)) || (RcBoxUpAt && !RcGameActive() && !RcDeskOk()))',
                      self.start)
        hold = self.start.index('(RcBoxUpAt && !RcGameActive() && !RcDeskOk()))')
        self.assertLess(hold, self.start.index('RcCloseGame()'))


if __name__ == '__main__':
    unittest.main()
