; MouseSteer.ahk - turning the wizard with the mouse while it walks: the right button held and the mouse slid left or
; right turns the wizard itself while W runs (you checked it, 2026-10-23), at once - no 400-unit arc as with A/D (the
; wizard walks ~1000 units a second and A/D turns ~145 degrees a second). AHK v1.1; #Included at the end of Walker.ahk.
;
; Only while walking (W held), steering by the game's memory (it reads the facing back as it turns: the turn is closed
; loop, and how far a mouse count turns the wizard is measured on the first turn - MsK), out of battle, Wizard101 in
; front, you away from the keyboard and mouse (3 s - its own moves don't count; you touching anything mid-turn ends it,
; the mouse left to you), above 5x the game at 1x for the turn (as A/D's), no window open over the middle of the game (a
; window's words there: Crowns, shop, buy, quest... - not the bot's own windows' - and the game itself under the point
; the button's pressed at). The right button is pressed at a point in the middle of the scene, the mouse slid, the button
; let go; the mouse back where it was. A right click that doesn't drag opens nothing (you checked it). Anything not sure:
; A/D as before (turns on the spot always A/D) - and why, in debug.log (MouseSteerNote). Setting: mousesteer (on unless
; 0). In AutoFarmer your mouse is locked for the turn (mouselock - Settings.ahk MouseLockOn): what it swallows doesn't end
; the turn, your keys still do.
;
; Also here: walking with the mouse only (Settings: walkmouse, off unless 1) - every movement key the bot presses goes
; through MoveKey, the key itself with the setting off; on, the game's own mouse walking instead (its Player's Guide: both
; buttons held walk the wizard forward, the mouse slid with the right button held turns him) - MouseWalkWant and after.

;How far one mouse count turns the wizard (degrees, its sign the way it turns - "" not measured yet) and the WkNavSign it
;was measured under, off till (tick), probes that found no turn, the right button held by the bot, the window check
;(when, its answer, why), what was last said and when, the radius sent with the last route ask and whether it was the
;mouse's
global MsK, MsKSign, MsOffUntil, MsFails, MsHeld, MsWinAt, MsWinOk, MsWinWhy, MsSaid, MsSaidAt, WkArcSentR, WkArcMouse
;Measured mouse turns that didn't turn the wizard, in a row (two: the count's worth measured again - one alone is
;likely the moment's: a battle pulling him round, a window)
global MsMiss
;When a mouse turn last missed (it isn't tried again at once by another way round - Turn, BackUp, DgTurn); one that
;worked doesn't count
global MsTriedAt
;Turns from standing by the mouse that didn't turn the wizard, in a row, and till when they aren't tried (two: 10 minutes)
global MsStandMiss, MsStandOff
;How far the last turn from standing that missed did turn him (degrees, + right; "" none, not read, or it didn't miss) - the
;callers turn the rest, not the whole turn again on top (2026-10-25 11:42:26: 158 wanted, -168 by the mouse, then 158 by A/D)
global MsStandGot
;(v2-only) How much further than MsK says a turn from standing turns him (turned / asked, learned from each one read back of
;30 degrees or more; "" not yet: 1). MsK is measured running - read 40 ms after each slide, the wizard still following the
;camera - and a turn from standing has no look on the way to put that right: 2026-11-26/27 nine misses in a row went 1.3-1.8
;times too far (131 wanted, 202 turned). Kept from run to run (standk: in resources\nav_calibration.txt - Walker.ahk
;WalkNavLoad, WalkNavSave), or each run's first turn from standing went that far too far again
global MsStandK
;Why the last facing read failed (NavWhy then - MouseSteerYaw puts the walker's back), the right button pressed as a raw
;mouse_event for the rest of the run (1: the bot's own press didn't reach the game and that one turned him - MouseTurn,
;MouseSteerButton), and the last measuring miss in words: which half failed (MouseSteerGaveUp)
global MsYawWhy, MsRaw, MsMissWhy
;Walking with the mouse only (walkmouse - MoveKey): the movement keys it holds now ({f, b, sl, sr, l, r: 1} - forward, back,
;a strafe, a turn; "" none yet), the buttons it holds (MwL 1; MwR 1 AutoHotkey's own press, 2 raw - as MouseSteerButton
;presses it -, 3 a mouse turn's own press it shares), how far it has turned round for a back-up or a strafe (degrees, +
;right), and whether the camera's been turned since the wizard last faced it (standing: a short press of both faces him so)
global MwWant, MwL, MwR, MwSpun, MwCam
;Your pointer as the walk took the mouse (MwX0 "" not taken), when it took it, the mouse lock held for it and when that was
;last renewed, when it last held no key (the mouse given back half a second on - MouseWalkTick)
global MwX0, MwY0, MwFrom, MwLock, MwLockAt, MwIdleAt
;The turn held: its way (-1 left, 1 right, 0 none), since when, the degrees slid for it so far, a count's fraction left over
global MwTurn, MwTurnFrom, MwTurnDone, MwTurnRest
;Why its buttons are let go though keys are held ("" pressed as wanted - pressed again once it's over: MouseWalkTick), a
;zone change by the game's log since when and when the last one ended, the walk's timer on, clicks of the bot's own under way
;(MouseWalkPause)
global MwOff, MwLoadAt, MwLoadEnd, MwTicking, MwPause
;When the walk was held back with keys held, from pressed (MwOff from none - Walker.ahk WalkStep: a walk held back isn't
;stuck, and 15 s of it is said where you see it; 0 pressed), the bot's last Escape (MouseWalkEscaped - the game's menu may
;have opened) and the look for that menu (when, up - 1, not - 0, not read - 2: MouseWalkMenu), and a recorded route being
;replayed (MouseWalkReplay - a turn key up with nothing else held keeps the right button for the recording's next key)
global MwOffAt, MwEscAt, MwMenuAt, MwMenuUp, MwReplay

;The setting (mousesteer, on unless 0) and the game's memory there to read the facing by
MouseSteerOn()
	{
	;(Stats: AutoFarmer's settings - blank in AutoQuester, as in v1)
	return V1IsFunc("NavRead") && !(IsObject(Stats) && Stats.Has("mousesteer") && !Stats["mousesteer"])
	}

;Whether a mouse turn may go now: why not ("" it may). needW: W held already (false: about to be). byMem false: a
;dungeon run, following the party's leader or walking to a quest item (AutoFarmer DgSteer) - steering by the game's
;memory, not the walker's arrow, and not at the walker's goal. slows: above 5x the turn drops the game to 1x first
;(MouseTurn, MouseStandTurn - as Turn's A/D): the speed no reason then; false where it can't - a turn walking on whose
;arc was looked at for the speed now (WalkStep's msWalk)
MouseSteerWhyNot(needW := true, byMem := true, slows := false)
	{
	if (!MouseSteerOn())
		return V1IsFunc("NavRead") ? "off (Settings: Turn with the mouse while walking)" : "off (no game memory read here)"
	if (MsOffUntil && A_TickCount < MsOffUntil)
		return "off for now (the mouse didn't turn the wizard)"
	if (!Walking || (needW && !HeldW) || inbattle)
		return "not walking"
	;(AutoFarmer's F6: the bot off - Walker.ahk WalkBotOn; AutoQuester has none)
	if (!WalkBotOn())
		return "the bot's off"
	;(the wizard running already - the right button turns him while he runs; standing, it turns the camera)
	if (needW && WkWalkFrom && A_TickCount - WkWalkFrom < 600)
		return "just set off"
	if (!GameActive())
		return "Wizard101 not in front"
	if (byMem && (!WkNavUse || !WkNavOk))
		return "not steering by the game's memory"
	if (SpeedNow > 5 && !slows)
		return "sped up over 5x"
	if (byMem && WkArrived != 0 && WkArrived != 3 && WkArrived != 7)
		return "at the goal"
	if (PlayerActive || UserIdle() < 3000)
		return "you're at the keyboard or mouse"
	if (GetKeyState("RButton", "P") || GetKeyState("LButton", "P") || GetKeyState("Shift", "P") || GetKeyState("Ctrl", "P")
		|| GetKeyState("Alt", "P") || GetKeyState("LWin", "P") || GetKeyState("RWin", "P"))
		return "a key or button of yours is down"
	if (!MouseSteerWindowClear())
		return MsWinWhy
	return ""
	}

;No window over the middle of the game - a shop, a quest offer, a Crown one: the game itself under the point the button's
;pressed at (not another program's window or one of the bot's own - its notice, the party window: the press would go to
;it), and none of a window's words where it's pressed (an OCR of the middle - a close-button search over the whole game
;takes seconds) - but for the words inside the bot's own windows over the game, which aren't the game's (nothing hidden
;for it: no flicker, and you still see them). Looked at once in 2.5 s - and afresh after the walker presses a key or
;clicks (PressKey, WalkClick: MsWinAt := 0)
MouseSteerWindowClear()
	{
	global MsWinOk, MsWinWhy, MsWinAt ; (v1 globals it sets)
	if (MsWinAt && A_TickCount - MsWinAt < 2500)
		return MsWinOk
	MsWinOk := 0, MsWinWhy := ""
	;(what the press would land on - read only, nothing sent to it)
	MouseSteerPoint(&mwPx, &mwPy)
	mwWhat := ""
	mwTop := MouseSteerUnder(mwPx, mwPy, &mwWhat)
	if (!mwTop || mwTop != GameActive())
		{
		MsWinWhy := "a window under the press point (" mwWhat " at " (mwPx - GameLeft) "," (mwPy - GameTop) " in the game)", MsWinAt := A_TickCount
		return 0
		}
	mwLines := ""  ; (v1: a ByRef output OcrRect may leave unset was blank)
	mwT := OcrRect(Round(GameLeft + GameW * 0.3), Round(GameTop + GameH * 0.15), Round(GameW * 0.4), Round(GameH * 0.3), "en", 1, &mwLines)
	if (ErrorLevel)
		{
		MsWinWhy := "the middle of the game couldn't be read", MsWinAt := A_TickCount
		return 0
		}
	mwRx := "i)cr[o0]wn|\bshop|\bbuy\b|\bsell\b|purchase|accept|decline|\bquest|reward|\btrade|upgrade|member|recipe|reagent|\bgold\b|friend|okay|\bok\b|cancel|confirm|\bclose\b"
	;(word by word, each by its own box: one inside a window of the bot's own over the game left out - where a word that
	;refuses is, said)
	mwOwn := MouseSteerOwnRects(), mwLeft := ""
	if (IsObject(mwLines))
		for mwI, mwL in mwLines
			{
			if (!IsObject(mwL.words))
				continue
			for mwJ, mwW in mwL.words
				{
				if (!RegExMatch(mwW.text, mwRx, &mwM))
					continue
				if (MouseSteerInRects(mwW.x + mwW.w // 2, mwW.y + mwW.h // 2, mwOwn))
					{
					mwLeft .= (mwLeft = "" ? "" : ", ") "`"" mwM[0] "`""
					continue
					}
				MsWinWhy := "a window over the game (`"" mwM[0] "`" at " (mwW.x - GameLeft) "," (mwW.y - GameTop) " in the game)", MsWinAt := A_TickCount
				return 0
				}
			}
	if (mwLeft != "")
		MouseSteerNote("a window of the bot's own over the middle of the game - its words left out (" mwLeft ")")
	;(no window of the bot's own there: the whole text too, as before - a line the OCR gave no word boxes)
	if (!mwOwn.Length && RegExMatch(mwT, mwRx, &mwM))
		{
		MsWinWhy := "a window over the game (`"" mwM[0] "`")", MsWinAt := A_TickCount
		return 0
		}
	MsWinOk := 1, MsWinAt := A_TickCount
	return 1
	}

;The window under screen point x, y: its top window (0 none) and, in what, the window in words - its class, program and
;title. Read only: nothing is sent to it
MouseSteerUnder(x, y, &what)
	{
	what := "no window"
	msHwnd := DllCall("WindowFromPoint", "Int64", (y << 32) | (x & 0xFFFFFFFF), "Ptr")
	if (!msHwnd)
		return 0
	;(GA_ROOT: a control's own window is its program's)
	msTop := DllCall("GetAncestor", "Ptr", msHwnd, "UInt", 2, "Ptr")
	msTop := msTop ? msTop : msHwnd
	msCls := "?", msExe := "?", msTitle := ""
	try msCls := WinGetClass("ahk_id " msTop)
	try msExe := WinGetProcessName("ahk_id " msTop)
	try msTitle := WinGetTitle("ahk_id " msTop)
	what := msCls " of " msExe (msTitle != "" ? " `"" SubStr(msTitle, 1, 60) "`"" : "")
	return msTop
	}

;The bot's own windows showing over the game now - its notice, the party window: any of this program's above Wizard101
;and not click-through (the overlay is - and the screen reading can't see it anyway): [[left, top, right, bottom], ...]
;on the screen. Read only: nothing hidden, moved or sent
MouseSteerOwnRects()
	{
	msOwn := [], msH := GameActive()
	if (!msH)
		return msOwn
	msPid := DllCall("GetCurrentProcessId", "UInt"), msRc := Buffer(16, 0)
	;(each window above the game's, the nearest first - GW_HWNDPREV)
	Loop 500
		{
		msH := DllCall("GetWindow", "Ptr", msH, "UInt", 3, "Ptr")
		if (!msH)
			break
		if (!DllCall("IsWindowVisible", "Ptr", msH) || DllCall("IsIconic", "Ptr", msH))
			continue
		msWin := 0
		DllCall("GetWindowThreadProcessId", "Ptr", msH, "UInt*", &msWin)
		;(WS_EX_TRANSPARENT 0x20: click-through)
		if (msWin != msPid || (DllCall("GetWindowLong", "Ptr", msH, "Int", -20, "Int") & 0x20))
			continue
		if (DllCall("GetWindowRect", "Ptr", msH, "Ptr", msRc))
			msOwn.Push([NumGet(msRc, 0, "Int"), NumGet(msRc, 4, "Int"), NumGet(msRc, 8, "Int"), NumGet(msRc, 12, "Int")])
		}
	return msOwn
	}

;Whether screen point x, y is inside one of rects ([[left, top, right, bottom], ...])
MouseSteerInRects(x, y, rects)
	{
	for msI, msR in rects
		if (x >= msR[1] && x < msR[3] && y >= msR[2] && y < msR[4])
			return true
	return false
	}

;Where the right button's pressed: the middle of the scene, a little high - not the hand, the arrow, the prompt or any
;corner's buttons
MouseSteerPoint(&x, &y)
	{
	x := Round(GameLeft + GameW * 0.5), y := Round(GameTop + GameH * 0.3)
	}

;The wizard's facing now off the game's memory (radians, "" not read - why in MsYawWhy) - a short ask without the route;
;a miss doesn't put the walker's own reads off (NavRead's wait after one is put back)
MouseSteerYaw()
	{
	global NavWait, NavWaitUntil, NavWhy, MsYawWhy ; (v1 globals it sets)
	mwWait := NavWait, mwUntil := NavWaitUntil, mwWhy := NavWhy
	nav := %"NavRead"%.Call(120)
	;(not read: why - NavRead's NavWhy, before the walker's is put back; no ask at all while its reads wait after a miss)
	MsYawWhy := IsObject(nav) ? (nav.yaw = "" ? "no facing in its answer" : "")
		: (NavWhy != "" ? NavWhy : "no answer") (V1Lt(A_TickCount, mwUntil) ? " - its reads wait a moment after a miss" : "")
	NavWait := mwWait, NavWaitUntil := mwUntil, NavWhy := mwWhy
	return (IsObject(nav) && nav.yaw != "") ? nav.yaw : ""
	}

;The mouse slid c counts sideways (+ right), in steps of at most 8, 2 ms apart - as a mouse sends them (Windows' pointer
;speed works on each step). With the right button held the game hides the cursor and puts it back where it was pressed
;every 25-40 ms, turning by how far it went meanwhile (watched 2026-10-23 on a drag of yours)
MouseSteerMove(c)
	{
	left := c
	DllCall("winmm\timeBeginPeriod", "UInt", 1)
	while (left != 0)
		{
		d := left > 8 ? 8 : left < -8 ? -8 : left
		DllCall("mouse_event", "UInt", 0x0001, "Int", d, "Int", 0, "UInt", 0, "UPtr", 0)
		left -= d
		if (left != 0)
			DllCall("Sleep", "UInt", 2)
		}
	DllCall("winmm\timeEndPeriod", "UInt", 1)
	}

;The right button down (1) or up (0) where the mouse is - sent by AutoHotkey itself (the same mouse_event the game sees,
;marked as the script's own): AutoFarmer's mouse lock swallows your right button with a hotkey, and a raw mouse_event
;call would look like yours to it (Settings.ahk MouseLockKeys). MsRaw (that press didn't reach the game, a raw one turned
;him - MouseTurn): a raw mouse_event, the lock's right-button hotkey off while it's down (Settings.ahk MouseLockRightFree -
;the rest of the lock as it was). Let go the way it was pressed (MsHeld 2: raw). Walking with the mouse only (MoveKey): the
;walk holding it already - shared (MsHeld 3), never let go under the walk; the walk taking on one held here (MouseStandTurn's
;W tap) - the walk's from here if it's still held when this one ends
MouseSteerButton(down)
	{
	global MsHeld, MwR ; (v1 globals it sets)
	if (down && MwR)
		{
		MsHeld := 3
		return
		}
	if (!down && (MsHeld = 3 || MwR = 3))
		{
		if (MwR = 3)
			MwR := MsHeld
		MsHeld := 0
		return
		}
	if (down ? MsRaw : (MsHeld = 2))
		{
		if (down && V1IsFunc("MouseLockRightFree"))
			%"MouseLockRightFree"%.Call(1)
		DllCall("mouse_event", "UInt", down ? 0x0008 : 0x0010, "Int", 0, "Int", 0, "UInt", 0, "UPtr", 0)
		if (!down && V1IsFunc("MouseLockRightFree"))
			%"MouseLockRightFree"%.Call(0)
		MsHeld := down ? 2 : 0
		return
		}
	Send("{Blind}{RButton " (down ? "down" : "up") "}")
	MsHeld := down ? 1 : 0
	}

;How far the wizard turned since yaw0 (degrees, positive to the right - as Turn's h)
MouseSteerTurned(yaw, yaw0)
	{
	return WkNavSign * ArrowWrap((yaw - yaw0) * 57.29578)
	}

;You touched the keyboard or mouse since from (the bot's own input doesn't count: the hooks), or Wizard101 isn't in front
MouseSteerYours(from)
	{
	return UserIdle() < A_TickCount - from || !GameActive()
	}

;Where the cursor is and whether it shows: "x,y shown" / "x,y hidden" (screen), "?" not known
MouseSteerCursor()
	{
	ci := Buffer(16 + A_PtrSize, 0), NumPut("UInt", 16 + A_PtrSize, ci, 0)
	if (!DllCall("GetCursorInfo", "Ptr", ci.Ptr))
		return "?"
	return NumGet(ci, 8 + A_PtrSize, "Int") "," NumGet(ci, 12 + A_PtrSize, "Int") (NumGet(ci, 4, "UInt") & 1 ? " shown" : " hidden")
	}

;Said in debug.log at most once a minute for the same thing - each thing its own minute (two reasons taking turns aren't
;said every time; what's said is kept for a minute: at most 50 things, then all forgotten). Where a window or word was
;seen (" at x,y in the game") isn't part of the thing: one moving about the scene is said once a minute, not at each look
MouseSteerNote(what)
	{
	static msNoted := Map()
	global MsSaid, MsSaidAt ; (v1 globals it sets)
	msKey := RegExReplace(what, " at -?\d+,-?\d+ in the game", "")
	if (msNoted.Has(msKey) && A_TickCount - msNoted[msKey] < 60000)
		return
	if (msNoted.Count >= 50)
		msNoted.Clear()
	msNoted[msKey] := A_TickCount, MsSaid := what, MsSaidAt := A_TickCount
	WalkLog("mouse steering: " what)
	}

;Turn the wizard h degrees (+ right) walking on, by the mouse: how far it turned ("" not done - A/D then). The first
;turn measures how far a count turns it (a few counts more each look till it turns 3 degrees - MouseSteerProbe); each
;turn after goes in up to 5 looks, to within 4 degrees (45 degrees' worth in the first, 90 after). A look turning it the
;wrong way: undone, and measured again next time; measured, but not turning him now (a window, the game's menu): A/D,
;which notices and deals with it, and measured again next time; no turn after 168 counts - or the facing not read on the
;way - three times: off for 10 minutes (said where you see it: MouseSteerGaveUp); a measuring try that missed: the next
;one 10 s after it at the soonest. Above 5x: the game to 1x for it first (as Turn). You touching anything meanwhile: the
;turn ends there, the mouse left where you have it. Each way it doesn't turn him is said in debug.log (MouseSteerNote)
MouseTurn(h, byMem := true)
	{
	global MsK, MsKSign, MsFails, MsOffUntil, MsTriedAt, MsMiss, WkTurnAt, MsRaw, MsMissWhy ; (v1 globals it sets)
	;(the memory's heading turned round since the count was measured: so is the count)
	if (MsK != "" && MsKSign != WkNavSign)
		MsK := -MsK, MsKSign := WkNavSign
	why := MouseSteerWhyNot(true, byMem, true)
	if (why != "")
		{
		MouseSteerNote("not now - " why)
		return ""
		}
	;(a measuring try that missed: the next one 10 s after it at the soonest - three misses within seconds would leave the
	;mouse alone for 10 minutes, and one whose facing read failed would come again at every small correction)
	if (MsK = "" && MsTriedAt && A_TickCount - MsTriedAt < 10000)
		{
		MouseSteerNote("not now - the last try missed (the next one 10 s after it)")
		return ""
		}
	;(sped up over 5x: the turn at 1x, as Turn's A/D - the walking speed back after it, SpeedWalking)
	if (SpeedNow > 5)
		SpeedSet(0, "a mouse turn")
	yaw0 := MouseSteerYaw()
	if (yaw0 = "")
		{
		MouseSteerNote("the facing couldn't be read (" MsYawWhy ") - A/D")
		return ""
		}
	wasCrit := A_IsCritical
	Critical()
	;(the window and the read let other threads run: F6, F8, you - looked at again before anything's pressed)
	if (!Walking || !HeldW || inbattle || !WalkBotOn() || !GameActive() || PlayerActive || UserIdle() < 3000)
		{
		if (!wasCrit)
			Critical("Off")
		MouseSteerNote("not now - " ((!Walking || !HeldW || inbattle) ? "not walking" : !WalkBotOn() ? "the bot's off" : !GameActive() ? "Wizard101 not in front" : "you're at the keyboard or mouse") " (just before the press)")
		return ""
		}
	MouseGetPos(&msX0, &msY0)
	MouseSteerPoint(&msPx, &msPy)
	;(your mouse locked till it's back where it was, in AutoFarmer - Settings.ahk MouseLockOn; your keys still end the turn)
	if (V1IsFunc("MouseLockOn"))
		%"MouseLockOn"%.Call("turn")
	;(walking with the mouse only - MoveKey: the walk's buttons are down at the press point already - the pointer not moved
	;to it nor back after: with the right button down a move turns him)
	msWalk := MwR = 1 || MwR = 2
	if (!msWalk)
		MouseMove(msPx, msPy, 0)
	;(your clicks swallowed too now the pointer's on the game - Settings.ahk MouseLockMoved: no tick runs in this Critical)
	if (V1IsFunc("MouseLockMoved"))
		%"MouseLockMoved"%.Call()
	sent := 0, turned := 0, probed := false, msUser := false, msFrom := A_TickCount, msY := "", msRetry := false, msGaveUp := false
	try
		{
		MouseSteerButton(1)
		Sleep(60)
		;(where the cursor is and whether it shows, before the slide and after: the game hiding it or putting it back
		;says it took the drag - for debug.log when the mouse doesn't turn him)
		msCur0 := MouseSteerCursor()
		;(how far a count turns it, not known: measured - MouseSteerProbe)
		if (MsK = "")
			{
			probed := true
			MouseSteerProbe(h, yaw0, msFrom, &sent, &turned, &msY, &msUser)
			msCur1 := MouseSteerCursor()
			;(the cursor shown before the slide and after - the game never took the drag: the press didn't reach it. Which
			;window is under the press point - once a run - and the try once more with the button pressed by a raw
			;mouse_event, the mouse lock's right-button hotkey off for it (MouseSteerButton): pressed so for the rest of
			;the run if that turns him)
			if (MsK = "" && msY != "" && !msUser && !MsRaw && !msWalk && InStr(msCur0, "shown") && InStr(msCur1, "shown"))
				{
				MouseSteerUnderSay(msPx, msPy, msCur0, msCur1)
				msRetry := true
				MouseSteerButton(0)
				Sleep(20)
				MouseMove(msPx, msPy, 0)
				if (V1IsFunc("MouseLockMoved"))
					%"MouseLockMoved"%.Call()
				MsRaw := 1
				MouseSteerButton(1)
				Sleep(60)
				msCur0 := MouseSteerCursor()
				;(from where he faces now - the first try turned him under 3 degrees - and its counts not his)
				yaw0 := msY, sent := 0, turned := 0
				MouseSteerProbe(h, yaw0, msFrom, &sent, &turned, &msY, &msUser)
				msCur1 := MouseSteerCursor()
				if (MsK != "")
					MouseSteerNote("the right button pressed as a raw mouse_event turned the wizard - pressed that way for the rest of the run")
				else
					MsRaw := 0
				}
			;(no turn, or the facing not read on the way - a miss either way: three, and the mouse is left alone for 10
			;minutes. Which half failed, for that: the cursor shown before the slide and after - the drag never reached
			;the game; hidden - the game took it but didn't turn him)
			if (MsK = "" && !msUser)
				{
				MsFails := (MsFails ? MsFails : 0) + 1
				MsMissWhy := msY = "" ? "the wizard's facing couldn't be read from the game's memory mid-turn (" MsYawWhy ")"
					: (InStr(msCur0, "shown") && InStr(msCur1, "shown")) ? "the game didn't take the right-button drag"
					: (InStr(msCur0, "hidden") || InStr(msCur1, "hidden")) ? "the game took the drag but the wizard didn't turn"
					: "the mouse didn't turn the wizard"
				if (msY = "")
					MouseSteerNote("the facing couldn't be read mid-turn (" MsYawWhy "; " Abs(sent) " counts sent) - A/D" (MsFails >= 3 ? ", and the mouse left alone for 10 minutes" : ""))
				else
					MouseSteerNote("the mouse didn't turn the wizard (" Abs(sent) " counts, " Round(turned, 1) " degrees; the cursor " msCur0 " before the slide, " msCur1 " after" (msRetry ? "; pressed as a raw mouse_event too" : "") ") - A/D" (MsFails >= 3 ? ", and the mouse left alone for 10 minutes" : ""))
				if (MsFails >= 3)
					MsFails := 0, MsOffUntil := A_TickCount + 600000, msGaveUp := true
				}
			}
		if (MsK != "" && !msUser)
			Loop 5
				{
				if (MouseSteerYours(msFrom))
					{
					msUser := true
					break
					}
				err := h - turned
				if (Abs(err) <= 4)
					break
				;(45 degrees' worth at most in the first look, 90 after: a count's worth measured wrong can't swing him far)
				;(and never more than a third of the game's width at once: should the game read where the cursor is, it
				;doesn't run off the screen)
				most := Min(Round((A_Index = 1 ? 45 : 90) / Abs(MsK)), Round(GameW * 0.3))
				msC := Round(err / MsK)
				msC := msC > most ? most : msC < -most ? -most : msC
				if (msC = 0)
					break
				MouseSteerMove(msC), sent += msC
				Sleep(35)
				msY := MouseSteerYaw()
				if (MouseSteerYours(msFrom))
					{
					if (msY != "")
						turned := MouseSteerTurned(msY, yaw0)
					msUser := true
					break
					}
				;(not read: taken as turned as far as the counts should have - said)
				if (msY = "")
					{
					MouseSteerNote("the facing couldn't be read mid-turn (" MsYawWhy ") - taken as turned as far as the counts should have")
					turned += msC * MsK
					break
					}
				;(summed look by look - this look's own turn, wrapped - so a turn past 180 isn't read as one the other way)
				got := ArrowWrap(MouseSteerTurned(msY, yaw0) - turned), now := turned + got
				want := msC * MsK
				;(turned the wrong way: measured again next time - the camera snapped, a battle pulled him round)
				if (want * got < 0 && Abs(got) >= 3)
					{
					MouseSteerNote("a look turned the wizard the wrong way (" Round(got) " degrees, " Round(want) " wanted) - undone, measured again next turn")
					MouseSteerMove(-msC), sent -= msC
					MsK := ""
					break
					}
				;(10 degrees' worth sent and nothing turned: the mouse isn't turning him now - no more counts after it)
				if (Abs(want) >= 10 && Abs(got) < 1)
					{
					turned := now
					break
					}
				;(the count's worth refined as it goes - a fifth each look)
				if (Abs(got) >= 2 && Abs(want) >= 2)
					MsK := MsK * 0.8 + (got / msC) * 0.2
				turned := now
				}
		}
	finally
		{
		MouseSteerButton(0)
		Sleep(20)
		;(the mouse back where it was - not if you've taken it meanwhile, nor under the walk's buttons)
		if (!msWalk && !MouseSteerYours(msFrom))
			MouseMove(msX0, msY0, 0)
		if (V1IsFunc("MouseLockOff"))
			%"MouseLockOff"%.Call("turn")
		if (!wasCrit)
			Critical("Off")
		}
	;(the mouse left alone for 10 minutes: said where you see it - out of the Critical)
	if (msGaveUp)
		MouseSteerGaveUp()
	;(you took over: what it got to - not "", or the walker would turn him with A/D against you)
	if (msUser)
		{
		MouseSteerNote("you took the keyboard or mouse mid-turn (or Wizard101 went behind) - the turn left there, the mouse yours")
		return turned
		}
	;(nothing sent, or the measuring found no turn - not read, or none: A/D does this one)
	if (!sent || (probed && MsK = ""))
		{
		if (!sent && MsK != "")
			MouseSteerNote("too small a turn for a mouse count - A/D")
		;(a look that turned him the wrong way, undone - said above, MsK blank: measured again at the next turn half a
		;second on, not the 10 s a measuring try that missed waits)
		MsTriedAt := A_TickCount - ((!probed && MsK = "") ? 9500 : 0)
		return ""
		}
	;(measured before, and the mouse doesn't turn him now - a window, the game's menu: A/D, which notices and deals with
	;it; measured again next time - three of those with no turn switch the mouse off)
	if (!probed && Abs(h) > 6 && Abs(turned) < 2)
		{
		;(once: likely the moment's - a battle pulling him round, a window - the mouse again next turn; twice in a row:
		;measured again. The keyboard only for this turn either way - 2026-10-24: the mouse is the steadier)
		MsMiss := (MsMiss ? MsMiss : 0) + 1
		MouseSteerNote("the mouse didn't turn the wizard (" Abs(sent) " counts) - A/D this once" (MsMiss >= 2 ? ", measured again next time" : ""))
		if (MsMiss >= 2)
			MsK := "", MsMiss := 0
		MsTriedAt := A_TickCount
		return ""
		}
	MsMiss := 0
	if (IsObject(WkMet))
		WkMet.mturns := (WkMet.mturns ? WkMet.mturns : 0) + 1
	if (Abs(turned) >= 15)
		WkTurnAt := A_TickCount
	return turned
	}

;A measuring look (MouseTurn, no count's worth known yet - the right button down already): a few counts at a time, more
;each look, the way it should turn - mouse right taken to turn it right - till it's seen to turn 3 degrees: the count's
;worth measured (MsK). sent, turned: the counts sent and how far he turned since yaw0 (added to); msY: the last facing read
;("" not read - the look stops there); user: you touched something meanwhile (the look stops there too)
MouseSteerProbe(h, yaw0, from, &sent, &turned, &msY, &user)
	{
	global MsK, MsKSign, MsFails ; (v1 globals it sets)
	for msI, msC in [8, 24, 64, 72]
		{
		msC := h > 0 ? msC : -msC
		MouseSteerMove(msC), sent += msC
		Sleep(40)
		msY := MouseSteerYaw()
		if (MouseSteerYours(from))
			{
			if (msY != "")
				turned := MouseSteerTurned(msY, yaw0)
			user := true
			break
			}
		if (msY = "")
			break
		turned := MouseSteerTurned(msY, yaw0)
		if (Abs(turned) >= 3)
			{
			MsK := turned / sent, MsKSign := WkNavSign, MsFails := 0
			MouseSteerNote("a mouse count turns the wizard " Round(Abs(MsK), 3) " degrees (" (MsK > 0 ? "" : "the other way - ") "measured: " Round(Abs(turned)) " degrees for " Abs(sent) " counts" (MsRaw ? ", the right button pressed as a raw mouse_event" : "") ")")
			break
			}
		}
	}

;Said once a run, before the raw press is tried (MouseTurn): the cursor showed through a measuring try, before the slide
;and after - the right-button drag never reached the game - and which window is under the press point x, y (read only)
MouseSteerUnderSay(x, y, cur0, cur1)
	{
	static msUnderSaid := 0
	if (msUnderSaid)
		return
	msUnderSaid := 1
	msWhat := ""
	MouseSteerUnder(x, y, &msWhat)
	WalkLog("mouse steering: the cursor showed through the slide (" cur0 " before, " cur1 " after) - the right-button drag didn't reach the game. Under the press point (" x "," y "): " msWhat " - trying the press again as a raw mouse_event, the mouse lock's right-button hotkey off for it (said once a run)")
	}

;The mouse left alone for 10 minutes (three measuring tries missed - MouseTurn): said where you see it - the walker's
;status each time (its next step's status soon over it, but SetStatus puts it in debug.log and the Dashboard's log);
;once a run a tray tip and a line in debug.log - which half failed (MsMissWhy: off the cursor shown or hidden through
;the slide, or the facing not read) and what to try
MouseSteerGaveUp()
	{
	static msTold := 0
	msTry := InStr(MsMissWhy, "facing couldn't be read") ? "if it keeps happening, send debug.log's 'mouse steering:' and 'the game's memory' lines"
		: "check your wizard turns when you right-drag yourself" (V1IsFunc("MouseLockOn") ? "; or untick Settings > Lock my mouse while the bot uses it for one run" : "")
	SetStatus("mouse steering off for 10 minutes - " MsMissWhy " (A/D meanwhile)")
	if (msTold)
		return
	msTold := 1
	WalkLog("mouse steering: off for 10 minutes - " MsMissWhy " (A/D meanwhile). What to try: " msTry " (said once a run)")
	TrayTip(SubStr("Turning with the mouse is off for 10 minutes: " MsMissWhy ". " StrUpper(SubStr(msTry, 1, 1)) SubStr(msTry, 2) ".", 1, 250), "Wizard101 bot", 2)
	}

;A turn from standing by the mouse (2026-10-24: the keyboard only when the mouse fails): the right button held, the
;camera turned h degrees' worth of counts (the right button turns only the camera while he stands), then W tapped with
;the button still down - the wizard faces where the camera does (a step that way). Checked by the game's memory and put
;right as it goes (2026-11-28: sent in one go it ended 7-72 degrees off, 0.73-1.44 times as far as asked, from turn to
;turn - no gain learned can take that out): looked at after the W tap, and while more than 5 degrees off, the rest slid
;and looked at again - up to 3 times, each by a short W tap (the facing doesn't follow the camera as he stands, only on
;W - looked at once a run before the first tap: if it does follow, the turn's put right before the tap instead). Within
;25 degrees of h at the end - else "" (A/D then). He's left standing, as a turn on the spot leaves him. Only once a
;count's worth is measured. Two misses in a row: not tried for 10 minutes (said in the log). Above 5x: the game to 1x for
;it first (as Turn). Each way it doesn't turn him is said in debug.log (MouseSteerNote)
MouseStandTurn(h)
	{
	;(the standing worth as last kept in resources\nav_calibration.txt - or read from it at the start: "-" not looked at yet)
	static msKept := "-"
	;(whether the facing follows the camera as he stands - read before the W tap: "" not known yet, 1 it does, 0 it doesn't
	;(two turns of 20 or more read 2 degrees or less before the tap, then turned by it); how many read so; a short W tap seen not to turn
	;him to the camera: the full one from then on - this run)
	static msLive := "", msLiveNo := 0, msShortBad := 0
	global MsStandGot, MsK, MsKSign, MsTriedAt, KeysDown, HeldW, WkWalkFrom, MsStandMiss, WkTurnAt, MsStandOff ; (v1 globals it sets)
	global MsStandK ; (sets)
	MsStandGot := ""
	;(the memory's heading turned round since the count was measured: so is the count - as MouseTurn)
	if (MsK != "" && MsKSign != WkNavSign)
		MsK := -MsK, MsKSign := WkNavSign
	why := ""
	;(switched off, or left alone for 10 minutes: that said, not the count's worth it left unmeasured)
	if (!MouseSteerOn() || (MsOffUntil && A_TickCount < MsOffUntil))
		why := MouseSteerWhyNot(false, false, true)
	else if (MsK = "")
		why := "a mouse count's worth not measured yet (a turn walking on measures it)"
	else if (Abs(h) < 3)
		why := "a turn under 3 degrees"
	else if (MsStandOff && A_TickCount < MsStandOff)
		why := "off for now (two turns from standing missed)"
	else if (MsTriedAt && A_TickCount - MsTriedAt < 500)
		why := "a mouse turn missed a moment ago"
	;(the heading's sign not checked yet: a mouse turn can't tell it turned the wrong way - A/D's check does)
	else if (!WkNavTrusted && !WkNavChecked)
		why := "the game's memory's heading not checked yet"
	;(the W tap is a step: not with a mob's reach or sight ahead - on the spot by A/D instead)
	else if (IsObject(WkNavObj) && WkNavObj.blindahead != "" && IsObject(WkNavPrev) && A_TickCount - WkNavPrev.at < 1500)
		why := WkNavObj.blindahead "'s reach or sight ahead (the W tap is a step)"
	else
		why := MouseSteerWhyNot(false, false, true)
	if (why != "")
		{
		MouseSteerNote("not now (from standing) - " why)
		return ""
		}
	;(sped up over 5x: the turn at 1x, as Turn's A/D)
	if (SpeedNow > 5)
		SpeedSet(0, "a mouse turn")
	yaw0 := MouseSteerYaw()
	if (yaw0 = "")
		{
		MouseSteerNote("the facing couldn't be read (" MsYawWhy ") - A/D from standing")
		return ""
		}
	MsTriedAt := A_TickCount
	wasCrit := A_IsCritical
	Critical()
	if (!Walking || inbattle || !WalkBotOn() || !GameActive() || PlayerActive || UserIdle() < 3000)
		{
		if (!wasCrit)
			Critical("Off")
		MouseSteerNote("not now (from standing) - " ((!Walking || inbattle) ? "not walking" : !WalkBotOn() ? "the bot's off" : !GameActive() ? "Wizard101 not in front" : "you're at the keyboard or mouse") " (just before the press)")
		return ""
		}
	MouseGetPos(&msX0, &msY0)
	MouseSteerPoint(&msPx, &msPy)
	;(your mouse locked till it's back where it was, in AutoFarmer - Settings.ahk MouseLockOn)
	if (V1IsFunc("MouseLockOn"))
		%"MouseLockOn"%.Call("turn")
	;(the walk's buttons down at the press point already - walking with the mouse only: not moved, as MouseTurn)
	msWalk := MwR = 1 || MwR = 2
	if (!msWalk)
		MouseMove(msPx, msPy, 0)
	;(your clicks swallowed too now the pointer's on the game - Settings.ahk MouseLockMoved)
	if (V1IsFunc("MouseLockMoved"))
		%"MouseLockMoved"%.Call()
	;(how far he's turned, summed look by look - so a turn past 180 isn't read as one the other way: "" not read; at the
	;first look - what the standing worth is learned from; the counts sent; the W taps; the slides that put it right; you
	;touched something meanwhile)
	real := "", real1 := "", sent := 0, msTaps := 0, msFixes := 0, msUser := false, msFrom := A_TickCount
	msSk := V1IsNum(MsStandK) ? MsStandK : 1, msLiveNow := false, msLiveMaybeNo := false
	;(W tapped inside the Critical - HoldW lets other threads in, with the button and W down - a short step at any speed:
	;the first as before, the ones that check a correction shorter)
	msSpd := SpeedNow ? SpeedNow : 1
	msTapFull := Max(40, Round(120 / msSpd)), msTapShort := Max(30, Round(60 / msSpd))
	try
		{
		MouseSteerButton(1)
		Sleep(60)
		;(the counts for h in looks of 90 degrees' worth at most, a third of the game's width at most each - by the standing
		;turn's own worth: MsK's times MsStandK, as learned below)
		want := Round(h / MsK / msSk), most := Min(Round(90 / Abs(MsK)), Round(GameW * 0.3))
		while (want != 0)
			{
			c := want > most ? most : want < -most ? -most : want
			MouseSteerMove(c), want -= c, sent += c
			Sleep(35)
			}
		Sleep(40)
		;(the facing read before the tap while it isn't known whether it follows the camera as he stands: if it does, the
		;turn's looked at and put right without a step - the tap at the end only)
		if (msLive != 0 && Abs(h) >= 20)
			{
			msYL := MouseSteerYaw()
			if (msYL != "")
				{
				msTL := MouseSteerTurned(msYL, yaw0), msRL := h + ArrowWrap(msTL - h)
				if (msRL * h > 0 && Abs(msRL) >= Abs(h) * 0.4)
					{
					if (msLive = "")
						MouseSteerNote("the wizard's facing follows the camera as he stands (" Round(msRL) " of " Round(h) " read before the W tap) - a turn from standing put right before the tap")
					msLive := 1, msLiveNow := true, real := msRL, real1 := msRL
					}
				;(no turn read before the tap: counted only once the tap shows the mouse did turn the camera - a slide the
				;game didn't take reads no turn too, and says nothing about the facing)
				else if (Abs(msTL) <= 2)
					msLiveMaybeNo := true
				}
			}
		if (!msLiveNow)
			{
			MouseStandTap(msTapFull), msTaps += 1
			Sleep(40)
			real := MouseStandLook(yaw0, h), real1 := real
			if (msLiveMaybeNo && real1 != "" && real1 / h >= 0.3 && real1 / h <= 3)
				{
				msLiveNo += 1
				if (msLiveNo >= 2 && msLive = "")
					{
					msLive := 0
					MouseSteerNote("the wizard's facing doesn't follow the camera as he stands (two turns read no turn before the W tap, then turned by it) - a turn from standing checked by short W taps")
					}
				}
			}
		;(put right while more than 5 degrees off: the rest slid by this turn's own worth (all it turned for all the counts
		;sent - from turn to turn it's 0.73-1.44 times what's learned), looked at by a short W tap. Only a turn the mouse
		;did take - the way asked, a third to three times as far: not one it didn't turn at all (the mouse not taking), not
		;a battle pulling him round. Up to 3 times; each look summed onto the last. Not getting out of a mob's reach (Walker.ahk
		;WalkStep's WkMode "escape" - the way out behind): standing and stepping in its reach is how it catches him, and 25
		;degrees off is near enough to run out)
		if (real1 != "" && real1 / h >= 0.3 && real1 / h <= 3 && WkMode != "escape")
			Loop 3
				{
				err := h - real
				if (Abs(err) <= 5)
					break
				if (MouseSteerYours(msFrom) || !WalkBotOn())
					{
					msUser := MouseSteerYours(msFrom)
					break
					}
				kNow := sent != 0 ? real / sent : 0
				if (kNow * MsK <= 0)
					kNow := MsK * msSk
				most := Min(Round(90 / Abs(kNow)), Round(GameW * 0.3))
				c := Round(err / kNow)
				c := c > most ? most : c < -most ? -most : c
				if (c = 0)
					break
				MouseSteerMove(c), sent += c, msFixes += 1
				Sleep(35)
				was := real, msShortNow := false
				if (!msLiveNow)
					{
					msShortNow := !msShortBad
					MouseStandTap(msShortNow ? msTapShort : msTapFull), msTaps += 1
					Sleep(40)
					}
				else
					{
					;(read before the tap: the slide given the same time to be taken up as before the first look - the
					;game takes a slide up only every 25-40 ms)
					Sleep(40)
					}
				msR := MouseStandLook(yaw0, was)
				;(not read: taken as turned as far as the counts should have - as MouseTurn - and no more looks)
				if (msR = "")
					{
					real := was + c * kNow
					break
					}
				real := msR, got := real - was, wantD := c * kNow
				;(3 degrees' worth slid or more - every correction is, it's for more than 5 off - and a short tap turned
				;him nothing: the tap not taken, not a turn of 0 - the full tap now, the camera's turned already. The full
				;tap from here on once that one does turn him)
				if (msShortNow && Abs(wantD) >= 3 && Abs(got) < 1)
					{
					MouseStandTap(msTapFull), msTaps += 1
					Sleep(40)
					msR := MouseStandLook(yaw0, was)
					;(not read: the full tap's turn taken as the counts sent, as above - not lost)
					if (msR = "")
						{
						real := was + wantD
						break
						}
					real := msR, got := real - was
					if (Abs(got) >= 1 && got * wantD > 0)
						{
						msShortBad := 1
						MouseSteerNote("a short W tap (" msTapShort " ms) didn't turn the wizard to the camera - the full one (" msTapFull " ms) from here on")
						}
					}
				;(slid and nothing turned, or turned the wrong way: no more slides - they'd pile up on a camera that's moved
				;already - what it got to stands)
				if ((Abs(wantD) >= 3 && Abs(got) < 1) || (wantD * got < 0 && Abs(got) >= 3))
					break
				}
		;(the facing followed the camera before any tap: W tapped now - he steps the way he faces, as a turn from standing
		;by the mouse always left him - and the facing read after it)
		if (msLiveNow)
			{
			MouseStandTap(msTapFull), msTaps += 1
			Sleep(40)
			msR := real != "" ? MouseStandLook(yaw0, real) : ""
			if (msR != "")
				real := msR
			}
		}
	finally
		{
		MouseSteerButton(0)
		Sleep(20)
		;(the mouse back where it was - not if you've taken it meanwhile, nor under the walk's buttons)
		if (!msWalk && !MouseSteerYours(msFrom))
			MouseMove(msX0, msY0, 0)
		if (V1IsFunc("MouseLockOff"))
			%"MouseLockOff"%.Call("turn")
		if (!wasCrit)
			Critical("Off")
		}
	;(how far it really went at the first look - h and the wrap's difference: 131 asked, -158 read is 202 - for the standing
	;worth, from a turn of 30 or more that went the way asked between half and 2.5 times as far: not one the mouse didn't turn
	;at all (the 0s of 2026-11-26 18:31 - the mouse not taking then), not a battle pulling him round. Eased in, 0.6-2. The
	;slides that put it right after don't count: they're sized by the turn's own worth, not this)
	if (real1 != "" && Abs(h) >= 30 && !MouseSteerYours(MsTriedAt))
		{
		msReal := real1, msRatio := msReal / h
		if (msRatio >= 0.5 && msRatio <= 2.5)
			{
			msWas := msSk
			MsStandK := Min(2, Max(0.6, V1IsNum(MsStandK) ? MsStandK * 0.6 + msSk * msRatio * 0.4 : msSk * msRatio))
			if (Abs(MsStandK - msWas) >= 0.05)
				MouseSteerNote("a turn from standing went " Round(msRatio, 2) " times as far as asked (" Round(h) " asked, " Round(msReal) " turned) - its worth now " Round(MsStandK, 2) " times the running one's")
			;(kept for the next run - standk: in resources\nav_calibration.txt, beside the memory's sign and scales, written
			;whole or not at all: Walker.ahk WalkNavSave, WalkNavLoad - so a run's first turn from standing isn't the 1.5x
			;overshoot this learns away. Once it's moved 0.05 from what's kept: small steps add up too, a file write each turn
			;doesn't. WkNavFile blank: WalkerInit hasn't read the file - nothing written over it)
			if (msKept = "-")
				msKept := msSk
			if (Abs(MsStandK - msKept) >= 0.05 && WkNavFile != "")
				msKept := MsStandK, WalkNavSave()
			}
		}
	;(put right on the way: said - how far off the first look was and where it ended, so how well it checks can be seen)
	if (msFixes)
		MouseSteerNote("a turn from standing checked: " Round(h) " asked, " Round(real1) " at the first look, " (real = "" ? "not read after" : Round(real) " after " msFixes " correction" (msFixes = 1 ? "" : "s")) " (" msTaps " W tap" (msTaps = 1 ? "" : "s") (msLiveNow ? ", read before the tap" : "") ")" (msUser ? " - you took the keyboard or mouse" : ""))
	;(off from h by the wrap - a turn of 180 reads -180 as often as 180)
	if (real != "" && Abs(ArrowWrap(real - h)) <= 25)
		{
		MsStandMiss := 0
		WkTurnAt := A_TickCount
		if (IsObject(WkMet))
			WkMet.mturns := (WkMet.mturns ? WkMet.mturns : 0) + 1
		return h + ArrowWrap(real - h)
		}
	MsTriedAt := A_TickCount
	MsStandMiss := (MsStandMiss ? MsStandMiss : 0) + 1
	;(what it did turn him, -180 to 180 - the caller's A/D turns the rest: MsStandGot)
	turned := real = "" ? "" : ArrowWrap(real)
	MsStandGot := turned
	MouseSteerNote("a turn from standing by the mouse didn't turn the wizard (" Round(h) " wanted, " (turned = "" ? "not read: " MsYawWhy : Round(turned)) (msFixes ? ", " msFixes " correction" (msFixes = 1 ? "" : "s") : "") ") - A/D" (turned != "" && Abs(turned) >= 3 ? " for the rest" : "") (MsStandMiss >= 2 ? ", and not tried from standing for 10 minutes" : ""))
	if (MsStandMiss >= 2)
		MsStandMiss := 0, MsStandOff := A_TickCount + 600000
	return ""
	}

;A W tap of ms with the right button held (MouseStandTurn, inside its Critical): the wizard turns to face where the
;camera does, a short step that way. W let go however it ends. Through MoveKey: walking with the mouse only, the left
;button's tap instead - both held is the game's W
MouseStandTap(ms)
	{
	global KeysDown, HeldW, WkWalkFrom ; (v1 globals it sets)
	KeysDown := 1
	MoveKey("w", 1)
	HeldW := 1, WkWalkFrom := A_TickCount
	try
		Sleep(ms)
	finally
		{
		MoveKey("w", 0)
		HeldW := 0
		}
	}

;How far a turn from standing has turned the wizard (MouseStandTurn), off the game's memory: degrees since yaw0, + right,
;taken the nearer way round ref (h at the first look, the last look's after - so a turn past 180 isn't read as one the
;other way). "" not read (one more try 60 ms on)
MouseStandLook(yaw0, ref)
	{
	msY := MouseSteerYaw()
	if (msY = "")
		{
		Sleep(60)
		msY := MouseSteerYaw()
		}
	if (msY = "")
		return ""
	return ref + ArrowWrap(MouseSteerTurned(msY, yaw0) - ref)
	}

;Any turn by the mouse: running - MouseTurn; standing - MouseStandTurn (still standing after it). "" it couldn't
MouseTurnAny(h)
	{
	if (HeldW)
		return MouseTurn(h, false)
	return MouseStandTurn(h)
	}

;---- Walking with the mouse only (Settings: walkmouse) ----
;Every movement key the bot presses - the walker's, the potion runs' and their recorded ways', the dungeon runs', the
;party's, the mob loop's, the afk step's - goes down and up through MoveKey. With walkmouse on the mouse does it instead,
;the game's own mouse walking: both buttons held with the pointer in the middle of the scene (MouseSteerPoint) walk the
;wizard forward; the mouse slid with the right button held turns him running, or the camera standing - a short press of
;both then faces him that way (as MouseStandTurn's W tap); a back-up (S) is a turn round, a walk and a turn back; a strafe
;(Q/E) the same a quarter round. A turn key held t ms slides as far as A/D turns him in t ms (MouseWalkTurnDue). The mouse
;is taken only with Wizard101 in front, no key or button of yours down, no window over the middle of the game and not the
;game's own menu after an Escape of the bot's (MouseWalkMenu - closed) - held back otherwise, pressed once it can (a walk
;held back isn't stuck: Walker.ahk WalkStep); its buttons let go at a loading screen and pressed again after it; your
;pointer and the mouse lock (Settings.ahk "walkmouse") held the whole walk, given back once no key's held. Every release of
;the keys (ReleaseKeys, BotOnError - MoveKeysUp) lets go of it all

;The setting: walkmouse (off unless 1 - AutoFarmer's Stat, KillCalc.ahk; AutoQuester has no settings: the keys, as ever)
MouseWalkOn()
	{
	;(looked up once - asked at every movement key and by the walk's timer)
	static mwStat := "-"
	if (mwStat = "-")
		mwStat := V1IsFunc("Stat") ? %"Stat"% : 0
	return (mwStat && IsObject(Stats)) ? mwStat.Call("walkmouse") = 1 : false
	}

;Which movement a key is: "f" forward (W, Up), "b" back (S, Down), "l" / "r" a turn (A, Left / D, Right), "sl" / "sr" a
;strafe (Q / E); "" not a movement key (X, Space, Escape, the teleport keys...)
MoveKind(key)
	{
	static kinds := ""
	if (!IsObject(kinds))
		kinds := V1Obj({w: "f", up: "f", s: "b", down: "b", a: "l", left: "l", d: "r", right: "r", q: "sl", e: "sr"})
	return kinds.Has(key) ? kinds[key] : ""
	}

;A key down (1) or up (0) - the one way the bot presses a movement key. walkmouse off, or not a movement key: the key, as
;the call had it ({Blind} unless blind is false). On: the mouse instead (MouseWalkWant) - and a key the mouse holds is let
;go by the mouse, the setting switched off meanwhile or not. False: the mouse couldn't be taken now (why in debug.log) - the
;key's kept held all the same, pressed once it can (MouseWalkTick)
MoveKey(key, down, blind := true)
	{
	mkKind := MoveKind(key)
	if (mkKind != "" && (down ? MouseWalkOn() : (IsObject(MwWant) && MwWant.Has(mkKind))))
		return MouseWalkWant(mkKind, down)
	Send((blind ? "{Blind}" : "") "{" key (down ? " down}" : " up}"))
	return true
	}

;Every movement key up - W/A/S/D sent whether walkmouse is on or not: one held from before it was switched on goes up too
;- and the walk by the mouse let go, no button left down (ReleaseKeys, BotOnError)
MoveKeysUp()
	{
	Send("{Blind}{w up}{a up}{s up}{d up}")
	MouseWalkLetGo()
	}

;A movement wanted by the mouse (down 1) or not any more (0) - MoveKey's with walkmouse on. A turn ending (or turning the
;other way): slid to its time first, the right button still down; then the buttons made to match (MouseWalkApply).
;KeysDown set while any is held: every let-go of the walker's and the main loop's (ReleaseKeys where KeysDown || HeldW)
;sees it. Critical: the walk's timer never runs half way through it
MouseWalkWant(kind, down)
	{
	global MwWant, MwTurn, MwTurnFrom, MwTurnDone, MwTurnRest, KeysDown ; (sets)
	mwCrit := A_IsCritical
	Critical()
	if (!IsObject(MwWant))
		MwWant := V1Obj()
	if (down)
		MwWant[kind] := 1
	else
		MwWant.Delete(kind)
	if (MwWant.Count)
		KeysDown := 1
	mwT := (MwWant.Has("r") ? 1 : 0) - (MwWant.Has("l") ? 1 : 0)
	if (mwT != MwTurn)
		{
		if (MwTurn)
			MouseWalkTurnDue()
		MwTurn := mwT, MwTurnFrom := A_TickCount, MwTurnDone := 0, MwTurnRest := 0
		}
	mwOk := MouseWalkApply()
	if (!mwCrit)
		Critical("Off")
	return mwOk
	}

;The buttons made to match the keys held (MwWant): the mouse taken first if it isn't (MouseWalkTake - byTick: the walk's
;timer pressing a held key again), then a back-up's or strafe's turn round - or back - slid (running, the wizard turns;
;standing, the camera), the left button down while it walks and up as it stops - up first: he stops, then turns back.
;Nothing held: the camera turned since he faced it - a short press of both turns him to it (MouseWalkTap) - and the right
;button up; the mouse given back half a second on (MouseWalkTick). False: the mouse couldn't be taken
MouseWalkApply(byTick := false)
	{
	global MwSpun, MwCam, MwIdleAt ; (sets)
	mwMove := MwWant.Has("f") || MwWant.Has("b") || MwWant.Has("sl") || MwWant.Has("sr")
	mwSpin := MwWant.Has("f") ? 0 : MwWant.Has("b") ? 180 : MwWant.Has("sl") ? -90 : MwWant.Has("sr") ? 90 : 0
	if (!mwMove && MwL)
		MouseWalkLeft(0)
	if (MwWant.Count && !MwR && !MouseWalkTake(byTick))
		return false
	if (MwR && mwSpin != MwSpun)
		{
		MouseWalkSlide(mwSpin - MwSpun)
		MwSpun := mwSpin
		if (!MwL)
			MwCam := 1
		}
	if (mwMove && MwR && !MwL)
		MouseWalkLeft(1)
	if (!MwWant.Count)
		{
		;(a recorded route replayed - MouseWalkReplay: the camera's turn kept, the right button still down - the recording's
		;next forward key faces him to it (MouseWalkLeft) with no step it never had; none in 300 ms: the short press of both
		;and the right button up then, MouseWalkTick)
		if (MwReplay && MwCam && MwR)
			{
			MwIdleAt := A_TickCount
			return true
			}
		if (MwCam && MwR)
			MouseWalkTap()
		MwCam := 0, MwSpun := 0
		MouseWalkRight(0)
		MwIdleAt := A_TickCount
		}
	return true
	}

;Why the walk can't take the mouse now ("" it can): Wizard101 not in front, the bot off, a battle, a click of the bot's own
;under way, a loading screen (MouseWalkLoading), a key or button of yours down, the game's own menu maybe up after an Escape
;of the bot's (MouseWalkMenu - the left button on it is a click: closed), a window over the middle of the game
;(MouseSteerWindowClear - the press point's window and the words there, its look kept 2.5 s). byTick - a held key pressed
;again by the walk's timer: not within half a second of a loading screen's end, and only once you've left the keyboard
;and mouse alone 1.5 s (the bot's own input never counts - UserIdle); a look at the screen it couldn't make - the timer came
;in the middle of another reading of the screen (OcrRect takes one at a time) - not kept for the 2.5 s: the look before put
;back, the screen read afresh next time
MouseWalkWhyNot(byTick := false)
	{
	global MsWinAt, MsWinOk, MsWinWhy ; (sets)
	if (!GameActive())
		return "Wizard101 not in front"
	if (!WalkBotOn())
		return "the bot's off"
	if (inbattle = 1)
		return "a battle"
	if (MwPause)
		return "a click of the bot's own"
	if (MouseWalkLoading() || (byTick && Max(V1N(MwLoadEnd), V1N(WkLoadedAt)) > A_TickCount - 500))
		return "a loading screen"
	if (byTick && UserIdle() < 1500)
		return "you're at the keyboard or mouse"
	if (GetKeyState("LButton", "P") || GetKeyState("RButton", "P") || GetKeyState("MButton", "P") || GetKeyState("Shift", "P")
		|| GetKeyState("Ctrl", "P") || GetKeyState("Alt", "P") || GetKeyState("LWin", "P") || GetKeyState("RWin", "P"))
		return "a key or button of yours is down"
	;(the game's menu - its words aren't the window check's, and its QUIT / IDLE / HELP / OK row is below where that reads)
	mwMenu := MouseWalkMenu()
	if (mwMenu != "")
		return mwMenu
	mwAt := MsWinAt, mwOk := MsWinOk, mwWas := MsWinWhy
	if (!MouseSteerWindowClear())
		{
		;(no why: a look begun in what the timer came in on, not finished - not clear yet)
		mwWhy := MsWinWhy != "" ? MsWinWhy : "the middle of the game being read"
		if (byTick && MsWinWhy = "the middle of the game couldn't be read")
			MsWinAt := mwAt, MsWinOk := mwOk, MsWinWhy := mwWas
		return mwWhy
		}
	return ""
	}

;The mouse taken for the walk (MouseWalkWhyNot): your pointer kept - the first one, while it's not given back yet - and
;moved to the press point, your mouse locked (Settings.ahk MouseLockOn "walkmouse" - renewed by MouseWalkTick), the right
;button down. A mouse turn holding the right button already (MouseStandTurn's W tap): shared - its pointer, its lock, its
;checks - but for the game's menu maybe up (MouseWalkMenu: not closed from inside the turn). A turn held meanwhile is timed
;from this press. False: held back - why in MwOff (said in debug.log; since when, MwOffAt), pressed by the walk's timer once
;it can
MouseWalkTake(byTick := false)
	{
	global MwR, MwX0, MwY0, MwFrom, MwLock, MwLockAt, MwOff, MwOffAt, MwTurnFrom, MwTurnDone, MwTurnRest ; (sets)
	mwWhy := MsHeld ? MouseWalkMenu(false) : MouseWalkWhyNot(byTick)
	if (MsHeld && mwWhy = "")
		{
		MwR := 3, MwOff := "", MwOffAt := 0
		MouseWalkTimer()
		return true
		}
	if (mwWhy != "")
		{
		if (mwWhy != MwOff)
			MouseSteerNote("walking with the mouse: held back - " mwWhy " (pressed once it's over)")
		if (MwOff = "")
			MwOffAt := A_TickCount
		MwOff := mwWhy
		MouseWalkTimer()
		return false
		}
	if (MwX0 = "")
		{
		MouseGetPos(&mwX, &mwY)
		MwX0 := mwX, MwY0 := mwY, MwFrom := A_TickCount
		}
	if (!MwLock && V1IsFunc("MouseLockOn"))
		%"MouseLockOn"%.Call("walkmouse"), MwLock := 1, MwLockAt := A_TickCount
	MouseSteerPoint(&mwPx, &mwPy)
	MouseMove(mwPx, mwPy, 0)
	;(your clicks swallowed too now the pointer's on the game - Settings.ahk MouseLockMoved)
	if (V1IsFunc("MouseLockMoved"))
		%"MouseLockMoved"%.Call()
	MouseWalkRight(1)
	MwTurnFrom := A_TickCount, MwTurnDone := 0, MwTurnRest := 0
	if (MwOff != "")
		MouseSteerNote("walking with the mouse: pressed again (" MwOff " over)")
	MwOff := "", MwOffAt := 0
	MouseWalkTimer()
	return true
	}

;The walk's left button down (1) or up (0), pressed the way the right one's held: AutoHotkey's own press (MwL 1 - the mouse
;lock's hotkeys never take the script's own input for yours); a raw mouse_event (MwL 2) once AutoHotkey's own right press
;didn't reach the game (MsRaw - the right one raw: MwR 2, or a mouse turn's raw press shared), the lock's left-button hotkey
;off while it's down (Settings.ahk MouseLockButtonFree - as MouseSteerButton's right one). Let go the way it was pressed.
;Down: he faces where the camera does (MwCam over)
MouseWalkLeft(down)
	{
	global MwL, MwCam ; (sets)
	mwRaw := down ? (MwR = 2 || (MwR = 3 && MsHeld = 2) || MsRaw) : (MwL = 2)
	if (mwRaw)
		{
		if (down && V1IsFunc("MouseLockButtonFree"))
			%"MouseLockButtonFree"%.Call("LButton", 1)
		DllCall("mouse_event", "UInt", down ? 0x0002 : 0x0004, "Int", 0, "Int", 0, "UInt", 0, "UPtr", 0)
		if (!down && V1IsFunc("MouseLockButtonFree"))
			%"MouseLockButtonFree"%.Call("LButton", 0)
		}
	else
		Send("{Blind}{LButton " (down ? "down" : "up") "}")
	MwL := down ? (mwRaw ? 2 : 1) : 0
	if (down)
		MwCam := 0
	}

;The walk's right button down (1) or up (0), pressed as a mouse turn's is (MouseSteerButton: a raw mouse_event once
;AutoHotkey's own press didn't reach the game - MsRaw) and held as MwR. A mouse turn holding it already (MouseStandTurn's
;W tap): shared (3) - that turn lets go of it; one sharing the walk's (MouseTurn walking on - MsHeld 3) as the walk lets go:
;the turn's from there
MouseWalkRight(down)
	{
	global MsHeld, MwR ; (sets)
	if (down)
		{
		if (MwR)
			return
		if (MsHeld)
			{
			MwR := 3
			return
			}
		MouseSteerButton(1)
		MwR := MsHeld, MsHeld := 0
		return
		}
	if (MwR = 1 || MwR = 2)
		{
		if (MsHeld = 3)
			{
			MsHeld := MwR, MwR := 0
			return
			}
		MsHeld := MwR, MwR := 0
		MouseSteerButton(0)
		return
		}
	MwR := 0
	}

;A short press of both buttons (the right one down already): the wizard faces where the camera does, a short step that
;way - as MouseStandTurn's W tap, as long as its first (120 ms at 1x)
MouseWalkTap()
	{
	mwSpd := SpeedNow ? SpeedNow : 1
	MouseWalkLeft(1)
	Sleep(Max(40, Round(120 / mwSpd)))
	MouseWalkLeft(0)
	}

;A turn held (MwTurn) slid as far as A/D would have turned him by now: the walker's TurnRate (degrees a ms of A/D held -
;0.15 till it's measured) at the game's speed (SpeedNow), from the game's start after the key goes down (WkTurnDelay - the
;timed turns hold A/D that much longer): a turn key held t ms turns him the angle A/D held t ms would. Running (both buttons
;down) the wizard turns; standing, the camera (MwCam - a short press of both faces him that way once the keys are up)
MouseWalkTurnDue()
	{
	global MwTurnDone, MwCam ; (sets)
	if (!MwTurn || !MwR)
		return
	mwSpd := SpeedNow ? SpeedNow : 1
	mwRate := (V1IsNum(TurnRate) && TurnRate > 0 ? TurnRate : 0.15) * mwSpd
	mwDue := Max(0, A_TickCount - MwTurnFrom - V1N(WkTurnDelay) / mwSpd) * mwRate
	if (mwDue - MwTurnDone < 0.5)
		return
	MouseWalkSlide(MwTurn * (mwDue - MwTurnDone))
	MwTurnDone := mwDue
	if (!MwL)
		MwCam := 1
	}

;The mouse slid deg degrees' worth (+ right), the right button held: running, the wizard turns; standing, the camera. A
;count's worth: MouseTurn's measured one (MsK - its size only: a key's way is the screen's, while the memory's heading may be
;the other way round), else MouseWalkK's - times how much further a slide with no look on the way turns him (MsStandK: MsK
;is read 40 ms after each slide, the wizard still following the camera - a turn from standing went 1.3-1.8 times as far).
;A third of the game's width at most at once, 35 ms between (the game takes a slide up every 25-40 ms - MouseSteerMove); a
;count's fraction kept for the next slide (MwTurnRest)
MouseWalkSlide(deg)
	{
	global MwTurnRest ; (sets)
	mwK := (V1IsNum(MsK) && Abs(MsK) >= 0.02 && Abs(MsK) <= 5) ? Abs(MsK) : MouseWalkK()
	if (V1IsNum(MsStandK))
		mwK := mwK * MsStandK
	mwC := deg / mwK + V1N(MwTurnRest)
	mwN := mwC >= 0 ? Floor(mwC) : Ceil(mwC)
	MwTurnRest := mwC - mwN
	mwMost := Max(8, Round(V1N(GameW) * 0.3))
	while (mwN != 0)
		{
		mwS := mwN > mwMost ? mwMost : mwN < -mwMost ? -mwMost : mwN
		MouseSteerMove(mwS), mwN -= mwS
		if (mwN != 0)
			Sleep(35)
		}
	}

;How far one mouse count turns the wizard (degrees) before MouseTurn has measured it this run: the measuring on your PC
;(debug.log 2026-11-30: "a mouse count turns the wizard 0.338 degrees" - 11 degrees for 32 counts)
MouseWalkK()
	{
	return 0.338
	}

;A zone change under way by the game's log - its loading screen: a walk by the mouse carried through one walks on by itself
;after it (players say so), so its buttons are let go as one starts (MouseWalkTick) and pressed again once it's over. Read
;from where it was last read, at most every 150 ms (as Walker.ahk WalkZone reads it - its own place in the log: this runs in
;the walk's timer too, never inside WalkZone's own reading; a log started afresh from its top), or the walker's own
;WkLoading. One the log never says is over: over after 90 s, as WalkZone has it. 1 loading, 0 not
MouseWalkLoading()
	{
	static mlPath := "", mlPos := -1, mlOn := 0, mlAt := 0, mlPathAt := 0
	global MwLoadAt, MwLoadEnd ; (sets)
	if (A_TickCount - mlAt < 150)
		return mlOn || WkLoading = 1
	mlAt := A_TickCount
	;(the game's log beside it - looked up again every 30 s: the game restarted)
	if (mlPath = "" || A_TickCount - mlPathAt > 30000)
		{
		mlPathAt := A_TickCount
		mlExe := V1Try(WinGetProcessPath, WkGameWT())
		if (mlExe != "")
			{
			SplitPath(mlExe, , &mlDir)
			if (mlDir "\WizardClient.log" != mlPath)
				mlPath := mlDir "\WizardClient.log", mlPos := -1
			}
		}
	mlSize := mlPath = "" ? "" : V1Try(FileGetSize, mlPath)
	if (mlSize != "")
		{
		;(its first look: from here on - what's in it is history)
		if (mlPos < 0)
			mlPos := mlSize
		else if (mlSize < mlPos)
			mlPos := 0
		if (mlSize > mlPos)
			{
			;(64 bytes back over the last read: a line written half way then read whole)
			mlFrom := Max(mlPos - 64, mlSize - 262144, 0), mlText := ""
			try
				{
				mlFile := FileOpen(mlPath, "r", "CP0")
				mlFile.Pos := mlFrom
				mlText := mlFile.Read(mlSize - mlFrom)
				mlFile.Close()
				}
			mlPos := mlSize
			mlStart := InStr(mlText, "MSG_ZoneTransferRequest", false, -1)
			mlDone := Max(InStr(mlText, "ConnectComplete destination", false, -1), InStr(mlText, "Finished loading zone", false, -1))
			if (mlStart > mlDone)
				{
				if (!mlOn)
					MwLoadAt := A_TickCount
				mlOn := 1
				}
			else if (mlDone && mlOn)
				mlOn := 0, MwLoadEnd := A_TickCount
			}
		}
	if (mlOn && A_TickCount - MwLoadAt > 90000)
		mlOn := 0, MwLoadEnd := A_TickCount
	return mlOn || WkLoading = 1
	}

;The walk's timer (every 20 ms while it holds a key or the mouse): its buttons let go at once - the keys still held (MwOff,
;MouseWalkHoldBack) - for a loading screen, the game not in front, the bot off, a battle; pressed again once that's over
;(MouseWalkApply by the timer's rules); a turn held slid as A/D would have turned him by now (MouseWalkTurnDue); the mouse
;lock renewed every 5 s; the mouse given back half a second after the last key came up; stops itself once there's nothing.
;A recorded route's turn kept (MouseWalkApply, MwReplay) with no key 300 ms on: the short press of both that faces him to
;the camera - not in a battle, a loading screen, the game behind or the bot off: let go only - and the right button up
MouseWalkTick()
	{
	local v1Keep := V1Thread() ; (v1: each thread had its own ErrorLevel)
	global MwTicking, MwLockAt, MwCam, MwSpun, MwIdleAt ; (sets)
	Critical()
	if (!IsObject(MwWant) || !MwWant.Count)
		{
		if (MwCam && MwR && A_TickCount - MwIdleAt >= 300)
			{
			if (GameActive() && WalkBotOn() && inbattle != 1 && !MouseWalkLoading())
				MouseWalkTap()
			MwCam := 0, MwSpun := 0
			MouseWalkRight(0)
			MwIdleAt := A_TickCount
			}
		if ((MwX0 != "" || MwLock) && A_TickCount - MwIdleAt < 500)
			return
		MouseWalkGive()
		SetTimer(MouseWalkTick, 0), MwTicking := 0
		return
		}
	if (MwR = 1 || MwR = 2)
		{
		mwWhy := !GameActive() ? "Wizard101 not in front" : !WalkBotOn() ? "the bot's off" : inbattle = 1 ? "a battle"
			: MouseWalkLoading() ? "a loading screen" : ""
		if (mwWhy != "")
			MouseWalkHoldBack(mwWhy)
		}
	if (!MwR && MwOff != "")
		MouseWalkApply(true)
	if (MwTurn && MwR)
		MouseWalkTurnDue()
	if (MwLock && A_TickCount - MwLockAt > 5000)
		{
		MwLockAt := A_TickCount
		if (V1IsFunc("MouseLockOn") && V1IsFunc("MouseLockOff"))
			%"MouseLockOn"%.Call("walkmouse"), %"MouseLockOff"%.Call("walkmouse")
		}
	}

;The walk's timer on (MouseWalkTick), once
MouseWalkTimer()
	{
	global MwTicking ; (sets)
	if (!MwTicking)
		MwTicking := 1, SetTimer(MouseWalkTick, 20)
	}

;The walk's buttons let go at once, its keys still held (MwOff: why - pressed again by MouseWalkTick once it's over). A
;loading screen forgets a back-up's turn round: the new zone faces him its own way
MouseWalkHoldBack(why)
	{
	global MwOff, MwOffAt, MwSpun, MwCam ; (sets)
	if (MwL)
		MouseWalkLeft(0)
	MouseWalkRight(0)
	if (why = "a loading screen")
		MwSpun := 0, MwCam := 0
	if (why != MwOff)
		MouseSteerNote("walking with the mouse: let go - " why " (the keys still held: pressed again once it's over)")
	if (MwOff = "")
		MwOffAt := A_TickCount
	MwOff := why
	}

;An Escape of the bot's about to go (Walker.ahk PressKey, WalkCloseGameMenu; Potions.ahk's after an X; Autofarmer.ahk Log):
;with nothing else open it opens the game's own menu - looked for before the walk presses again (MouseWalkMenu), its
;buttons let go first (the left one let go over the menu would be a click on it), its keys kept
MouseWalkEscaped()
	{
	global MwEscAt, MwMenuAt ; (sets)
	MwEscAt := A_TickCount, MwMenuAt := 0
	if (MwR = 1 || MwR = 2)
		MouseWalkHoldBack("an Escape of the bot's")
	}

;Why the walk mayn't press for the game's own menu ("" it may) - looked for only within a minute of an Escape of the bot's
;(MouseWalkEscaped: with nothing else open Escape opens it, and Walker.ahk WalkCloseGameMenu's look can miss it, leaving it
;up; the window check doesn't know its words), or after while it was last seen up: the walk's left button on it is a click
;on whatever option is under the press point. Not looked at in the first second after the Escape (it may still be opening);
;then by Walker.ahk WalkGameMenuOpen, its look kept 2.5 s as MsWinAt's - one it couldn't make (another reading of the screen
;under way: OcrRect takes one at a time) not clear either, looked at again half a second on. Up: closed (shut -
;WalkCloseGameMenu: Escape, its OK if need be; not from inside a mouse turn, nor while a close is under way - one that said
;"left to you" not tried again for 30 s) and looked at afresh after. Its Critical put back after the close: that one's own
;Critical("Off") ends the caller's
MouseWalkMenu(shut := true)
	{
	static mwBusy := 0, mwLeftAt := 0
	global MwMenuAt, MwMenuUp, MsWinAt ; (sets)
	;(a minute after the Escape - but a menu last seen up, or not read, is looked for till it's seen gone)
	if ((!MwEscAt || A_TickCount - MwEscAt > 60000) && !MwMenuUp)
		return ""
	if (A_TickCount - MwEscAt < 1000)
		return "an Escape of the bot's a moment ago (the game's menu may be opening)"
	if (mwBusy)
		return "the game's menu (being closed)"
	if (!MwMenuAt || A_TickCount - MwMenuAt >= 2500)
		{
		mwUp := WalkGameMenuOpen()
		if (!mwUp && ErrorLevel)
			MwMenuUp := 2, MwMenuAt := A_TickCount - 2000
		else
			MwMenuUp := mwUp ? 1 : 0, MwMenuAt := A_TickCount
		}
	if (MwMenuUp = 2)
		return "the game's menu not looked for yet (the screen being read)"
	if (!MwMenuUp)
		return ""
	if (shut && (!mwLeftAt || A_TickCount - mwLeftAt > 30000))
		{
		mwBusy := 1, mwCrit := A_IsCritical, mwShut := ""
		try
			mwShut := WalkCloseGameMenu(false)
		finally
			{
			mwBusy := 0
			if (mwCrit)
				Critical()
			}
		if (mwShut = 2)
			mwLeftAt := A_TickCount
		MwMenuAt := 0, MsWinAt := 0
		MouseSteerNote("walking with the mouse: the game's menu was up - " (mwShut = 1 ? "closed" : mwShut = 2 ? "it didn't close (left to you - tried again in 30 s)" : "not closed now (the bot mayn't act, or it wasn't read again)") " - no press of the left button on it")
		}
	return "the game's menu"
	}

;A recorded route being replayed (on 1 - Potions.ahk PotionReplay) or over (0): while it is, a turn key coming up with no
;other key held keeps the right button down and the camera's turn (MouseWalkApply) - the recording's next forward key faces
;him to it with no step the recording never had; none within 300 ms: the short press of both and the right button up then
;(MouseWalkTick). Over: a turn kept so finished at once - the short press, the right button up
MouseWalkReplay(on)
	{
	global MwReplay ; (sets)
	mwCrit := A_IsCritical
	Critical()
	MwReplay := on ? 1 : 0
	if (!on && MwCam && MwR && IsObject(MwWant) && !MwWant.Count)
		MouseWalkApply()
	if (!mwCrit)
		Critical("Off")
	}

;A click of the bot's own coming (on 1 - Walker.ahk WalkClick, a recorded potion route's click): the walk's buttons let go
;first, its keys kept; over (0): pressed again by MouseWalkTick
MouseWalkPause(on)
	{
	global MwPause ; (sets)
	mwCrit := A_IsCritical
	Critical()
	MwPause := on ? V1N(MwPause) + 1 : Max(0, V1N(MwPause) - 1)
	if (on && (MwR = 1 || MwR = 2))
		MouseWalkHoldBack("a click of the bot's own")
	if (!mwCrit)
		Critical("Off")
	}

;The mouse given back: both buttons up, your pointer back where it was (not if you've used the keyboard or mouse since it
;was taken, or the game's behind - MouseSteerYours), the mouse lock let go
MouseWalkGive()
	{
	global MwX0, MwLock ; (sets)
	if (MwL)
		MouseWalkLeft(0)
	MouseWalkRight(0)
	if (MwX0 != "")
		{
		Sleep(20)
		if (!MouseSteerYours(MwFrom))
			MouseMove(MwX0, MwY0, 0)
		MwX0 := ""
		}
	if (MwLock)
		{
		MwLock := 0
		if (V1IsFunc("MouseLockOff"))
			%"MouseLockOff"%.Call("walkmouse")
		}
	}

;Every key the walk holds let go and the mouse given back at once (MoveKeysUp: ReleaseKeys, BotOnError, the bot closing):
;no button left down, the timer off - and a replay's keeping of a turn over (MwReplay: a replay that threw never clears it)
MouseWalkLetGo()
	{
	global MwWant, MwTurn, MwOff, MwOffAt, MwSpun, MwCam, MwTicking, MwPause, MwReplay ; (sets)
	mwCrit := A_IsCritical
	Critical()
	if (IsObject(MwWant))
		MwWant.Clear()
	MwTurn := 0, MwOff := "", MwOffAt := 0, MwSpun := 0, MwCam := 0, MwPause := 0, MwReplay := 0
	MouseWalkGive()
	if (MwTicking)
		SetTimer(MouseWalkTick, 0), MwTicking := 0
	if (!mwCrit)
		Critical("Off")
	}

;(v2 port, CONVENTIONS.md "Blank start": v1 started every variable blank; v2 leaves it unset and throws on
;reading it. The entry script calls this first thing: this file's globals start blank, as in v1)
MouseSteerBlank()
	{
	global MsK := "", MsKSign := "", MsOffUntil := "", MsFails := "", MsHeld := "", MsWinAt := "", MsWinOk := "", MsWinWhy := "", MsSaid := ""
	global MsSaidAt := "", WkArcSentR := "", WkArcMouse := "", MsMiss := "", MsTriedAt := "", MsStandMiss := "", MsStandOff := "", MsStandGot := ""
	global MsYawWhy := "", MsRaw := "", MsMissWhy := ""
	global MsStandK := ""
	;(v2-only - walking with the mouse only: MoveKey)
	global MwWant := "", MwL := 0, MwR := 0, MwSpun := 0, MwCam := 0, MwX0 := "", MwY0 := "", MwFrom := 0, MwLock := 0, MwLockAt := 0
	global MwIdleAt := 0, MwTurn := 0, MwTurnFrom := 0, MwTurnDone := 0, MwTurnRest := 0, MwOff := "", MwLoadAt := 0, MwLoadEnd := 0
	global MwTicking := 0, MwPause := 0, MwOffAt := 0, MwEscAt := 0, MwMenuAt := 0, MwMenuUp := 0, MwReplay := 0
	}
