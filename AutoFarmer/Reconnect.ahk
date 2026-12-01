; Reconnect.ahk - gets Wizard101 back online by itself after a disconnect. AHK v1.1, functions only,
; #Included by Autofarmer.ahk, whose main loop calls ReconnectCheck() on every pass.
;
; How it knows: the game writes what it's doing to Bin\WizardClient.log as it happens. A disconnect is a
; "DisplayMessageBox(" line there, e.g. "You have been disconnected due to inactivity." (key
; GUI_ConnectionAFK - about 15 minutes with no input outside battle) or "Connection Lost!"
; (GUI_ConnectionLost). The box the game draws for it has RECONNECT and QUIT buttons.
;
; What it does:
;  1. A disconnect box is up: finds RECONNECT on screen (OCR, word by word, so never QUIT) and clicks
;     it. The game logs back in with the launcher's session - no password - and puts you back where
;     you were in about 5 s. With the game behind another window it brings the game up for a moment
;     (once you've left the keyboard and mouse alone 3 s), clicks, and gives focus back.
;  2. Still on the character select screen 6 s after logging back in: brings the game to the front
;     and clicks Play, then gives focus back.
;  Every click is the real mouse's, on the game in front - never one posted to its window in the background (TODO.md:
;  declined 2026-11-05). The game can't be brought to the front (the PC's screen locked, its Remote Desktop session
;  disconnected, Windows not handing the focus over): nothing clicked - said once a minute, tried again later
;  (RcFrontGame). Only the login's letters go to the game's window as characters (RcChars), with it in front.
;  3. The game closed (a crash, or Quit): asks for 60 s whether to start it again (yes if nobody
;     answers), then starts it and logs in with the login saved with "Set Wizard101 login..." in the
;     tray menu. That's kept in Windows Credential Manager (encrypted, as "Wizard101Bot"), never in a
;     file, never written to debug.log, and only typed into the game's own login box once that box can
;     be seen - and Enter is only pressed once the username can be read back in it.
;  4. "Client is out of date" (a patch came out during maintenance): closes the game and starts the
;     launcher, fills in the login there so it can patch, and the launcher starts the game.
;  5. The servers down for maintenance ("Server has been brought down for maintenance", GUI_ServerShutdown):
;     that box has OK, no RECONNECT, so step 1 never gets a try in. 20 minutes on it with no RECONNECT
;     seen: closes the game and starts it again (step 3, the saved login), and while the servers stay down
;     keeps trying - the 4-try limit doesn't count then - for up to 12 hours (seen 2026-11-12: 14 hours
;     sat on that box). No saved login: says so once (debug.log, Discord alert) and leaves it to you.
;  A failed try waits longer before the next: 30 s, 1, 2, 4 minutes, then every 10 minutes (servers
;  down for maintenance: 10 minutes straight away). After 6 failed RECONNECTs it restarts the game
;  (step 3). A login the game turns down is never typed again until it's saved again - kept in dashboard.ini [reconnect]
;  badlogin, tied to when the login was saved (Credential Manager's LastWritten), so a restart of the bot doesn't forget it.
;
;  6. RECONNECT turned down ("Invalid username or password" a moment after a click on it - the launcher's session the
;     game reconnects with has run out: 2026-11-13 07:11): back to looking - RECONNECT clicked again if the game shows
;     one - and once the game's memory shows its login box (only a login gets past it), the saved login typed in as in
;     step 3; a message box saying a login was turned down has its one button clicked first. No saved login: said
;     (debug.log, Discord alert) and left to you - it sat on that box 7 hours that morning, looking for RECONNECT.
;  7. The game at its login box with nothing getting it past it (started by hand, or the bot started with the game sitting
;     there, or a disconnect box gone and the login box there instead): with a saved login, typed in as in step 3 once
;     you've left the PC alone a minute (and left to you if you're using the game); a message box over it saying the
;     login was turned down has its one button clicked first.
;  Enter not taken (nothing sent to the login server 8 s on - the game's log): the login box's OK clicked, twice at most.
;  The login box's Account field is found in the game's own memory (the helper's /gui: LoginWindow/loginName, READ-ONLY -
;  never what's typed in it), else from its PASSWORD label read on screen. (Before 2026-11-13 only the label: at 1920x1080
;  that put the field 12 px too low - the click went under it and the read-back saw half of it, so it never logged in.)
; Needs from the including script: the super-globals GameExe, GameClass, GameLeft, GameTop, GameW, GameH
; (kept up to date by its UpdateGameRect()), UiScale (optional), OcrRect() (Ocr.ahk), and optionally
; DebugLog(), UpdateGameRect(), ReleaseKeys() and NavGui() (Vision.ahk - the login box from the game's memory).
; Locals must not share a name with any super-global of the including script (AHK names are case-insensitive).

global RcOn, RcLog, RcPos, RcPid, RcExe, RcState, RcStateAt, RcMsg, RcTries, RcNext, RcLookAt
global RcCheckAt, RcProcAt, RcClickAt, RcCharAt, RcPlayTries, RcNoRelaunch
global RcLoginBad, RcNote, RcScanning, RcTyped, RcCredTarget, RcHead, RcPeekAt, RcPeeks, RcFrontOk, RcFindInfo
;A zone change under way by the game's log (when it began, 0 none), when the log last wrote anything but its memory
;notes, and a restart of a hung game (RcHungCheck) already asked about - RcGone doesn't ask again
global RcLoadAt, RcLastLineAt, RcHungAsked
;Restarts for a hang: how many, since when (two in an hour: left to you)
global RcHungCount, RcHungFirstAt
;(v2-only globals - the port tools don't know them: blank in ReconnectBlank, set in ReconnectInit)
;A relog: when the game was last back in the world after one (the bot's reconnect, or a character picked - yours too; 0 none since the
;start: the walker's sigil that won't start counts fewer X presses after one - RcBackAgo), and when a character was picked (0 none)
global RcBackAt, RcCharSelAt
;The servers down for maintenance: when that was first seen (0 not), and the restart question already asked meanwhile -
;once per spell of maintenance (RcGone). Cleared once back in the world
global RcMaintAt, RcMaintAsked
;The login box: the game logged in this run (its log: a login answered, the character select, the world - its login box
;looked for only before that, RcLoginBoxCheck), when this game was first seen running, when its login box was last looked
;for, and "no saved login for it" said once this run
global RcLoggedIn, RcPidAt, RcBoxLookAt, RcBoxSaid
;Typing a login in (RcStartStep), set afresh at every "start" (RcSet): when the login box was first seen up, the tests
;(zq7) not read back, the message box's button clicked, and 1 when the login box was found up rather than opened by the
;bot's own restart (RcAtLoginBox, RcLoginBoxCheck - you may be at it: left to you if you're using the game)
global RcBoxUpAt, RcLoginTests, RcBoxClicks, RcBoxFound
;(and 1 once the game was behind another window while you were at the PC when the login box wanted a click: waited for you
;to leave it alone 30 s to bring the game to the front for it - every click the real mouse's, on the game in front)
global RcBgWait
;(the "box" state: when the login box's PASSWORD label was last looked for on screen - the game's memory unreadable)
global RcPwLookAt
;(the "login" state: when the game's log said the login went to the login server (0 not yet), the login box's OK clicks
;since Enter, and when the last was - RcLoginStep)
global RcLoginSentAt, RcOkClicks, RcOkAt
;(typing the login in stopped half way - RcLoginCut: the bot's own letters maybe left in the login box, cleared at the next
;try rather than taken for a username already there; till the game's logged in or a new one starts)
global RcCutTyped
;(the bot off - F6: the game's log read meanwhile, quietly - ReconnectOff: 1 while it reads; when it last did, 0 not since
;the bot was last on - ReconnectCheck starts Reconnect's waits afresh then)
global RcOffRead, RcOffAt

;Call once at start. Picks up a disconnect box that's already showing
ReconnectInit()
	{
	global RcCredTarget, RcOn, RcState, RcStateAt, RcTries, RcNext, RcLookAt, RcCheckAt, RcProcAt ; (v1 globals it sets)
	global RcClickAt, RcCharAt, RcPlayTries, RcNoRelaunch, RcLoginBad, RcNote, RcTyped, RcMsg, RcHead, RcPeekAt, RcPeeks ; (v1 globals it sets)
	global RcLoadAt, RcLastLineAt, RcHungAsked, RcHungCount, RcHungFirstAt, ErrorLevel, RcPid, RcPos, RcScanning ; (v1 globals it sets)
	global RcBackAt, RcCharSelAt, RcMaintAt, RcMaintAsked, RcLoggedIn, RcPidAt, RcBoxLookAt, RcBoxSaid ; (v2-only: the port tools don't know them)
	global RcBoxUpAt, RcLoginTests, RcBoxClicks, RcBoxFound, RcBgWait, RcPwLookAt ; (v2-only: the port tools don't know them)
	global RcLoginSentAt, RcOkClicks, RcOkAt, RcCutTyped, RcOffRead, RcOffAt ; (v2-only: the port tools don't know them)
	RcCredTarget := "Wizard101Bot"
	RcOn := 1, RcState := "", RcStateAt := A_TickCount, RcTries := 0, RcNext := 0, RcLookAt := 0
	RcCheckAt := 0, RcProcAt := 0, RcClickAt := 0, RcCharAt := 0
	RcPlayTries := 0, RcNoRelaunch := 0, RcLoginBad := 0, RcNote := 0, RcTyped := 0, RcMsg := ""
	RcHead := "", RcPeekAt := 0, RcPeeks := 0, RcLoadAt := 0, RcLastLineAt := A_TickCount, RcHungAsked := 0
	RcHungCount := 0, RcHungFirstAt := 0, RcBackAt := 0, RcCharSelAt := 0, RcMaintAt := 0, RcMaintAsked := 0
	;(the game already running: how long for isn't known - old enough to look at its login box)
	RcLoggedIn := 0, RcPidAt := A_TickCount - 60000, RcBoxLookAt := 0, RcBoxSaid := 0
	RcBoxUpAt := 0, RcLoginTests := 0, RcBoxClicks := 0, RcBoxFound := 0, RcBgWait := 0, RcPwLookAt := 0
	RcLoginSentAt := 0, RcOkClicks := 0, RcOkAt := 0, RcCutTyped := 0, RcOffRead := 0, RcOffAt := 0
	;(a saved login the game turned down before - this run of the bot or an earlier one: not typed till it's saved again)
	if (RcBadStored())
		RcLogMsg("the saved login was turned down by the game before - it won't be typed until it's saved again (tray menu: Set Wizard101 login...)")
	ErrorLevel := GameRunning()
	RcPid := ErrorLevel
	RcSetClient(RcFindClient())
	;Replay the end of the game's log (quietly) to see where things stand
	RcPos := 0
	;(v1: no log yet - its size blank, not > 131072)
	logSize := V1Try(FileGetSize, RcLog)
	if (V1Gt(logSize, 131072))
		RcPos := logSize - 131072
	RcScanning := 1
	RcReadLog()
	RcScanning := 0
	;(the saved login's mark as kept - nothing in the replay changes it)
	RcLoginBad := RcBadStored()
	;(only the log's last 128 KB replayed: its login further back - the login box's log is about 20 KB)
	if (RcPos > 131072)
		RcLoggedIn := 1
	if ((RcState = "box" || RcState = "outdated") && RcPid)
		{
		RcTries := 0, RcNext := 0, RcStateAt := A_TickCount
		RcLogMsg("a disconnect box is already up: `"" RcMsg "`"")
		}
	;Started (or restarted) in the middle of getting back in after a disconnect: carry on from there
	else if ((RcState = "select" || RcState = "enter") && RcPid)
		{
		RcTries := 0, RcNext := 0, RcStateAt := A_TickCount
		RcLogMsg("the game is logging back in after a disconnect (" (RcState = "select" ? "character select" : "going into the world") ")")
		}
	else
		RcState := "", RcTries := 0, RcMaintAt := 0
	A_TrayMenu.Check("Auto-reconnect on/off")
	return true
	}

;Call on every pass of the main loop. True while it's getting back online (the caller then skips
;battles and walking)
ReconnectCheck()
	{
	global RcProcAt, ErrorLevel, RcPid, RcNoRelaunch, RcLoadAt, RcLastLineAt, RcHungAsked, RcTries, RcNext, RcCheckAt ; (v1 globals it sets)
	global RcPidAt, RcOffAt ; (v2-only: the port tools don't know them)
	;(off: the log still read, for a relog only - the walker's sigil that won't start, RcBackAgo; RcLogLine does nothing else
	;while off. It also keeps RcPos current: switched back on, the lines from while it was off aren't replayed as new)
	if (!RcOn)
		{
		if (A_TickCount - RcCheckAt >= 1000)
			RcCheckAt := A_TickCount, RcReadLog()
		return false
		}
	;(the bot back on after F6 - its log read meanwhile, ReconnectOff: what Reconnect times - a disconnect box's first
	;minute, the login box's 3 and 15 minutes - starts afresh, as after Wizard101 back from the tray; none ran on while off)
	if (RcOffAt)
		{
		RcOffAt := 0
		RcAfterTray()
		if (RcState != "" && RcState != "stopped")
			RcLogMsg("the bot's on again - carrying on getting back online (" RcState ")")
		}
	nowMs := A_TickCount
	;Is the game still running? A new game process starts a new log, from the top
	if (nowMs - RcProcAt >= 2000)
		{
		RcProcAt := nowMs
		ErrorLevel := GameRunning()
		gamePid := ErrorLevel
		if (gamePid && gamePid != RcPid)
			{
			;(its new log is told apart from the old one by its first line: see RcReadLog)
			RcPid := gamePid, RcNoRelaunch := 0, RcLoadAt := 0, RcLastLineAt := nowMs, RcHungAsked := 0, RcPidAt := nowMs
			RcSetClient(RcFindClient())
			if (RcState = "gone" || RcState = "stopped")
				RcSet("", "the game is running again")
			}
		;(the picked client gone - Alt+M, Carry.ahk GamePid - and the game the bot started itself running: that's no close -
		;the new game isn't the main yet, MainTick takes it once its window's up. 2026-11-27 review: taken for closed 2 s after
		;the start, the restart question asked again and a second Wizard101 started - RcOwnGame)
		else if (!gamePid && RcPid && !RcOwnGame())
			{
			RcPid := 0, RcLoadAt := 0
			if (RcState != "patch")
				{
				;Closed by itself (not during one of our own restarts): count tries afresh
				if (!RcTyped && RcState != "start")
					RcTries := 0, RcNext := 0
				RcSet("gone", "the game has closed")
				}
			}
		;(the game the bot started itself not the main yet - RcOwnGame: MainTick taken now, so its window's the one worked on
		;once it's up - the AFK hold's loop - AutoFarmer - runs this, not CarryTick: 2026-11-27 review, no login typed there -
		;no window for the gone main -, and the healthy new game closed by the 3-minute wait). CarryTick when it's there: it
		;runs MainTick and, in carry mode, ends it for a gone main's client - GamePid's carry pids left on the dead game else)
		else if (!gamePid && RcPid && V1IsFunc("CarryTick"))
			CarryTick.Call()
		else if (!gamePid && RcPid && V1IsFunc("MainTick"))
			MainTick.Call()
		}
	if (nowMs - RcCheckAt >= 1000)
		{
		RcCheckAt := nowMs
		RcReadLog()
		}
	;(online: a loading screen that never finishes - RcHungCheck)
	if (RcState = "")
		RcHungCheck()
	;(the game sitting at its login box: logged in with the saved login - RcLoginBoxCheck)
	if (RcState = "")
		RcLoginBoxCheck()
	if (RcState = "" || RcState = "stopped")
		return false
	return RcStep()
	}

;Call on every pass of the main loop while the bot's off (F6). The game's log read all the same, once a second, as at the
;start - quietly: no tips, Discord alerts or log lines (RcScanning) - so where things stand is kept (a disconnect box still
;up is clicked once the bot's on again) and, switched on, the lines from meanwhile aren't taken as new: 2026-11-27 review,
;"Disconnected... Reconnecting..." and "Back in the game." at once, a relog said 0 s ago - the walker's sigil counting fewer
;X presses for 30 minutes from then -, a stale Discord alert. A relog meanwhile counted when it happened (RcOffRead); a
;game message while the login's being answered taken for nothing - no game closed, no login marked bad (RcLogLine)
ReconnectOff()
	{
	global RcCheckAt, RcScanning ; (v1 globals it sets)
	global RcOffRead, RcOffAt ; (v2-only: the port tools don't know them)
	if (A_TickCount - RcCheckAt < 1000)
		return
	RcCheckAt := A_TickCount, RcOffAt := A_TickCount
	RcScanning := 1, RcOffRead := 1
	try
		RcReadLog()
	finally
		RcScanning := 0, RcOffRead := 0
	}

;One step of getting back online, by state. True while it's busy
RcStep()
	{
	global RcLookAt, RcTries, RcPlayTries, RcPeekAt, RcNote, RcStateAt ; (v1 globals it sets)
	global RcPwLookAt ; (v2-only: the port tools don't know it)
	nowMs := A_TickCount
	if (RcState = "box")
		{
		if (nowMs < RcNext)
			{
			RcStatus("disconnected - trying again in " Ceil((RcNext - nowMs) / 1000) " s")
			return true
			}
		;The first minute: look every second, and the bot waits. After that, if it still can't see the
		;button (the screen asleep, a screensaver, the game covered...): let the bot carry on meanwhile
		;and look again every 30 s - the game only says "disconnected" once, so never give up on it
		early := nowMs - Max(RcStateAt, RcNext) <= 60000
		if (nowMs - RcLookAt < (early ? 1000 : 30000))
			return early
		RcLookAt := nowMs
		;RECONNECT keeps failing: maybe the session ran out - start the game afresh (needs the login)
		if (RcTries >= 6 && !RcLoginBad && RcHaveLogin())
			{
			RcTries := 0
			RcCloseGame()
			RcSet("gone", "RECONNECT didn't work 6 times - restarting the game")
			return true
			}
		;The game's own memory shows its login box (it has no RECONNECT): RECONNECT was turned down - whoever clicked it - or
		;the game went back to it; only a login gets past it (RcAtLoginBox) - also when a message box saying a login was
		;turned down is up with one button (RcStartStep clicks it). 2026-11-13 07:14-13:57 it looked for RECONNECT on the
		;login box
		;(the game's memory can't be read - the helper off: its PASSWORD label on a line of its own on screen, every 10 s)
		rcBoxField := RcLoginMem(&rcBoxWhy, &rcBoxSeen, &rcBoxBtn, &rcAtLogin, &rcMemOk)
		rcBySight := 0
		if (!IsObject(rcBoxField) && !rcMemOk && nowMs - RcPwLookAt > 10000)
			{
			RcPwLookAt := nowMs
			rcBySight := IsObject(RcFindWord("i)^password:?$", "all", "PASSWORD", 2)) ? 1 : 0
			}
		if (IsObject(rcBoxField) || rcBySight || IsObject(rcBoxBtn))
			return RcAtLoginBox("the game is at its login box, not a disconnect box" (rcBySight ? " (its PASSWORD label on screen)" : ""))
		;Clicked with the real mouse, the game brought to the front for it (RcFrontClick) - never a click posted to it in the
		;background (TODO.md: declined 2026-11-05). RECONNECT seen with the game behind another window: brought up once you've
		;left the keyboard and mouse alone 3 s (what you type would go into the game), looked at again in a moment meanwhile.
		;Not seen: brought to the front to look and click, every 20 s in the first minute (once you've left the keyboard and
		;mouse alone 3 s, as for one seen - 2026-11-28 review), after that every 2 minutes and only once you've left the
		;computer alone for a minute - and not while the PC's screen isn't there to be brought up on (locked, or its Remote
		;Desktop session disconnected - RcDeskOk; RcFrontGame waits for it too)
		inFront := RcGameActive()
		btn := RcFindWord("i)^reconn?ect$", "box", "RECONNECT")
		if (IsObject(btn) && !inFront && UserIdle() < 3000)
			return true
		if (IsObject(btn) || inFront || ((early ? nowMs - RcPeekAt > 20000 && UserIdle() >= 3000 : nowMs - RcPeekAt > 120000 && UserIdle() > 60000) && RcDeskOk()))
			{
			RcPeekAt := nowMs
			if (RcFrontClick("i)^reconn?ect$", "box", "RECONNECT", "RECONNECT"))
				{
				RcTries += 1, RcPlayTries := 0
				RcSet("wait", "try " RcTries ": clicked RECONNECT - waiting to log back in")
				return true
				}
			}
		if (!RcNote)
			RcNote := 1, RcLogMsg("can't see the RECONNECT button yet - still looking (" RcFindInfo ")")
		if (!early && RcNote = 1)
			RcNote := 2, RcLogMsg("still can't see the RECONNECT button (" RcFindInfo ") - carrying on meanwhile, looking again every 30 s")
		;The servers down for maintenance: their box has OK, no RECONNECT - 20 minutes on it with none seen: start the game afresh
		if (RcMaintAt && nowMs - RcStateAt >= 1200000)
			return RcMaintRestart()
		return early
		}
	if (RcState = "wait")
		{
		if (nowMs - RcStateAt > 60000)
			RcFail("no login a minute after clicking RECONNECT")
		return true
		}
	if (RcState = "select")
		{
		;Character select: if the game doesn't carry on by itself after a RECONNECT, click Play - with
		;the game in front, as every click (RcFrontClick). Only once you've left the keyboard and mouse alone 3 s - the game
		;brought to the front would take what you type next, and with it in front you may be picking a character yourself
		;(2026-11-28 review): waited for meanwhile, no try counted, said once, and the 90 s below held to 30 s after it
		if (RcCharAt && nowMs - RcCharAt > 6000 && nowMs - RcClickAt > 8000 && RcPlayTries < 3)
			{
			if (UserIdle() < 3000)
				{
				RcStateAt := Max(RcStateAt, nowMs - 60000)
				if (!RcNote)
					RcNote := 1, RcLogMsg("still on the character select screen - waiting till you've left the keyboard and mouse alone 3 s to click its Play")
				}
			else
				{
				;(a try counted only once Play's clicked: refused - the game not brought up, gone from the front or a
				;window over the word - none, as RECONNECT's. RcFrontClick sets RcClickAt either way: still 8 s apart, and
				;the 90 s below ends it)
				if (RcFrontClick("i)^play!?$", "low", "Play on the character select screen", "PLAY"))
					RcPlayTries += 1
				}
			}
		if (nowMs - RcStateAt > 90000)
			RcFail("still not in the game 90 s after logging in")
		return true
		}
	if (RcState = "enter")
		{
		if (nowMs - RcStateAt > 60000)
			RcFail("the character didn't get into the world within a minute")
		return true
		}
	if (RcState = "gone")
		return RcGone()
	if (RcState = "start")
		return RcStartStep()
	if (RcState = "login")
		return RcLoginStep()
	if (RcState = "outdated")
		return RcOutdated()
	if (RcState = "patch")
		return RcPatchStep()
	return false
	}

;Reads what the game has written to its log since last time, a whole line at a time
RcReadLog()
	{
	global RcPos, RcHead ; (v1 globals it sets)
	global RcLoggedIn, RcBoxSaid, RcCutTyped ; (v2-only: the port tools don't know them)
	;(v1's FileOpen gave no object when it couldn't open the file; v2 throws)
	logFile := V1Try(FileOpen, RcLog, "r", "CP0")
	if (!IsObject(logFile))
		return
	logSize := logFile.Length
	;Which log this is: the game starts a new one each time it starts, and its first line (a time
	;stamp) changes - read a new one from the top, even if it's already longer than the old one was
	logHead := logFile.Read(17)
	if (logHead != RcHead)
		{
		if (RcHead != "")
			RcPos := 0
		RcHead := logHead
		;(a new game: not logged in yet, its login box not said about, nothing of the bot's typed in it)
		RcLoggedIn := 0, RcBoxSaid := 0, RcCutTyped := 0
		}
	if (logSize < RcPos)
		RcPos := 0
	if (logSize - RcPos > 1048576)
		RcPos := logSize - 1048576
	if (logSize <= RcPos)
		{
		logFile.Close()
		return
		}
	logFile.Pos := RcPos
	chunk := logFile.Read(logSize - RcPos)
	logFile.Close()
	;A line still being written is read next time
	lastNl := InStr(chunk, "`n", false, -1)
	if (!lastNl)
		return
	chunk := SubStr(chunk, 1, lastNl)
	RcPos += StrLen(chunk)
	Loop Parse, chunk, "`n", "`r"
		RcLogLine(A_LoopField)
	}

;What one line of the game's log means for getting back online
RcLogLine(logLine)
	{
	global RcLastLineAt, RcLoadAt, RcMsg, RcLoginBad, RcTries, RcNext, RcCharAt, RcTyped ; (v1 globals it sets)
	global RcBackAt, RcCharSelAt, RcMaintAt, RcMaintAsked, RcLoggedIn, RcLoginSentAt, RcCutTyped ; (v2-only: the port tools don't know them)
	;(a zone change under way, and the log's last sign of life - RcHungCheck. Its memory notes come every 5 minutes
	;whatever the game's doing: they don't count)
	;(not the empty field after the chunk's last line break - RcReadLog's Loop Parse)
	if (logLine != "" && !InStr(logLine, "PROCESS MEMORY USAGE"))
		RcLastLineAt := A_TickCount
	if (InStr(logLine, "MSG_ServerTransfer") || InStr(logLine, "Transition windows has appeared"))
		RcLoadAt := RcLoadAt ? RcLoadAt : A_TickCount
	;(the zone loaded - "GameClient::LoadZone() - Finished loading zone '...'", then "OnZoneLoaded": never written in the
	;hang; or the character select screen or the login: no zone change under way - you may sit there a while)
	else if (InStr(logLine, "Finished loading zone") || InStr(logLine, "OnZoneLoaded")
		|| InStr(logLine, "WizardCharacterSelect") || InStr(logLine, "LOGIN RESPONSE"))
		RcLoadAt := 0
	;(logged in this run - also while auto-reconnect is off: its login box isn't looked for after this, RcLoginBoxCheck)
	if (InStr(logLine, "LOGIN RESPONSE: Error=0") || InStr(logLine, "WizardCharacterSelect") || InStr(logLine, "MSG_CharacterSelected: Error=0")
		|| InStr(logLine, "ConnectComplete destination Zone=") || InStr(logLine, "Finished loading zone"))
		RcLoggedIn := 1, RcCutTyped := 0
	;(auto-reconnect off: only a relog's lines - ReconnectCheck: the character select's scene, the character picked, back in
	;the world)
	if (!RcOn && !InStr(logLine, "MSG_CharacterSelected: Error=0") && !InStr(logLine, "ConnectComplete destination Zone=")
		&& !InStr(logLine, "WizardCharacterSelect: The scene has been loaded successfully"))
		return
	if (InStr(logLine, "DisplayMessageBox("))
		{
		;(the msg string key can be empty - e.g. a Crown Shop error, keyed by its title: GUI_CrownShopError)
		RegExMatch(logLine, "msg = (.*?), title = (.*?), msg string key = (\w*)(?:, title string key = (\w*))?", &box)
		;(v1: no match - box1.. blank)
		boxMsg := V1At(box, 1), boxKey := (V1At(box, 3) != "") ? box[3] : V1At(box, 4)
		if (boxMsg = "")
			boxMsg := logLine
		if (RegExMatch(boxKey, "i)OutOfDate") || RegExMatch(boxMsg, "i)out of date"))
			{
			RcMsg := boxMsg
			RcSet("outdated", "the game says `"" boxMsg "`" - it needs patching")
			return
			}
		;Kicked because the account logged in somewhere else, or by an admin: don't fight that. ("Ban" a word of the key on its
		;own - GUI_AccountBanned, GUI_BanAccount -, not in GUI_BankEquipped, GUI_TrashBanking...: the game's confirmations for
		;the bank - 2026-11-27 review: taken for a ban, auto-reconnect stopped and a Discord alert sent)
		rcKeyWords := "_" RegExReplace(boxKey, "([a-z0-9])(?=[A-Z])", "$1_") "_"
		if (RegExMatch(boxKey, "i)ForceDisconnect|CSRDisconnect|Suspend") || RegExMatch(rcKeyWords, "i)_ban(ned)?_")
			|| RegExMatch(boxMsg, "i)someone else has logged in|logged in (from|on|at) another|by an Administrator|suspended|banned"))
			{
			RcMsg := boxMsg
			RcSet("stopped", "not reconnecting: `"" boxMsg "`" (" boxKey ")")
			if (!RcScanning)
				TrayTip("Not reconnecting: " boxMsg, "Wizard101 bot", 2)
			return
			}
		;While typing the login in: whatever the game says is about that
		if (RcState = "login")
			{
			;(the bot off meanwhile - its lines read quietly, ReconnectOff: no answer taken from them - not the game closed for
			;it, nor the saved login marked bad: the login box may be yours by then, a password of yours mistyped. Left to
			;RcLoginStep once the bot's on - the answer on screen, the minute's wait for one started afresh. 2026-11-27 review)
			if (RcOffRead)
				return
			;(another Wizard101 open beside it - both write this one log, Carry.ahk: a box the game's memory doesn't show up over
			;this one is the other's - "You have been disconnected due to inactivity." in the world there, say - not this login's
			;answer: 2026-11-27 review, the game being logged in closed for it, or the saved login marked bad. The login's own
			;refusal is still read off the screen - RcLoginStep)
			if (RcOtherClients())
				{
				RcLoginMem(&rcBoxWhy, &rcBoxSeen, , , &rcBoxMemOk, &rcBoxUp)
				;(the memory read only the game being logged in's when the client picked is it - Carry.ahk GamePid, RcPid: with
				;none picked the helper reads the foreground client's, with another picked that one's - so its answer, box or
				;none, no more this game's than the screen's is then: RcBoxOnGame's own rule, left to RcLoginStep below.
				;2026-11-28 re-check)
				rcBoxPinned := RcPid && GamePid() = RcPid
				if (rcBoxPinned && rcBoxMemOk && !rcBoxUp)
					{
					RcLogMsg("(a game message while logging in, but not over this game's login box - another Wizard101's: `"" boxMsg "`")")
					return
					}
				;(the game's memory not read - the helper off, an older one, its GUI root not the shape of the game area: the box's
				;own words looked for on this game's window instead, RcBoxOnGame - the log says nothing of which client wrote a
				;line. Not there - the other's, or this game behind another window: not taken as the login's answer, left to
				;RcLoginStep - "Invalid" read off this game's screen, a minute with no answer closing it. 2026-11-28 re-check:
				;with the helper off the other's "disconnected due to inactivity" still closed the game being logged in)
				;(the servers down for maintenance said, though, still taken - the login's fault or not, whichever client's box
				;it is the servers are down for both: RcMaintAt set, so the minute RcLoginStep waits out doesn't count towards
				;the 4 tries - RcStep - but no RcFail on a box maybe not this game's. "Shutdown|maintenance" only - "try again
				;later" ends other boxes in the world too. 2026-11-28 review: OCR missing this game's own maintenance box, the
				;4-try stop after 10 minutes where it used to wait out the maintenance)
				if ((!rcBoxMemOk || !rcBoxPinned) && !RcBoxOnGame(boxMsg))
					{
					if (RegExMatch(boxKey "|" boxMsg, "i)Shutdown|maintenance"))
						RcMaintAt := RcMaintAt ? RcMaintAt : A_TickCount
					RcLogMsg("(a game message while logging in, not seen on this game's window - another Wizard101's, perhaps: `"" boxMsg "`" - " rcBoxWhy (RcMaintAt ? " - the servers taken as down for maintenance" : "") ")")
					return
					}
				}
			;(the servers still down: not the login's fault - before the check below, which a message naming the account would
			;trip, and the login never typed again. Tried again later, the 4-try limit not counting meanwhile - RcGone)
			if (RegExMatch(boxKey "|" boxMsg, "i)Shutdown|maintenance|try again later"))
				{
				RcMaintAt := RcMaintAt ? RcMaintAt : A_TickCount
				RcFail("logging in: the game says `"" boxMsg "`" - the servers are still down for maintenance")
				return
				}
			;(the login's own words - "Invalid username or password", an account locked or closed -, not any message with
			;"account" in it: "This item will be bound to your account" isn't the login turned down)
			if (RegExMatch(boxMsg, "i)invalid|incorrect|password|user\s*name|account\W+(is|has been|was)\W+(locked|disabled|closed|deactivated)|no such account|account (not found|does ?n.t exist)"))
				{
				RcMarkBad()
				RcSet("stopped", "the game turned the saved login down (`"" boxMsg "`") - it won't be typed again until it's saved again (tray menu: Set Wizard101 login...)")
				if (!RcScanning)
					TrayTip("The game turned the saved login down. Save it again with `"Set Wizard101 login...`" in the tray menu.", "Wizard101 bot", 2)
				}
			else
				RcFail("logging in: the game says `"" boxMsg "`"")
			return
			}
		;RECONNECT turned down: "Invalid username or password" a moment after a click on it (2026-11-13 07:11:24 - the
		;launcher's session the game reconnects with had run out) - the bot's ("wait") or yours while it waits to try again
		;("box"). The game's login box comes up - not at once: that morning a box with a button the bot took for RECONNECT
		;was still up at 07:12:51, and the login box by 07:14:52. So back to looking, 5 s on ("box"): RECONNECT clicked if
		;one's up, and once the game's memory shows the login box, the login (RcAtLoginBox). That morning it sat on the
		;login box 7 hours looking for RECONNECT, and said nothing
		if ((RcState = "wait" || RcState = "box") && RegExMatch(boxMsg, "i)invalid|user\s*name|password"))
			{
			RcLoggedIn := 0, RcNext := A_TickCount + 5000
			if (RcState = "wait")
				RcSet("box", "RECONNECT was turned down (`"" boxMsg "`" - the game's session ran out) - looking for its login box")
			else
				RcLogMsg("RECONNECT was turned down (`"" boxMsg "`" - the game's session ran out) - looking for its login box")
			return
			}
		if (!RegExMatch(boxKey, "i)Connect|Disconnect|Shutdown|Maintenance|FailedTo|Attach|ZoneFull|NoZones|Unavailable|EnterWorld|Technical|LoginError")
			&& !RegExMatch(boxMsg, "i)disconnect|connection|connect to|maintenance|failed to (load|enter)|try again later|unable to (connect|reach|contact|log ?in|enter|join)"))
			{
			RcLogMsg("(a game message, not a disconnect: `"" boxMsg "`")")
			return
			}
		;(the game gone already - its log's last lines read after it closed: no box to click any more. It stays closed, for
		;RcGone - started again with the saved login, asked first - and never a RECONNECT looked for on a screen with no game.
		;A maintenance box still counts for RcGone. 2026-12-01 10:38: "disconnected due to inactivity" read just after the
		;game closed, and RECONNECT looked for 40 s)
		if (RcState = "gone" || !GameRunning())
			{
			if (RegExMatch(boxKey "|" boxMsg, "i)Shutdown|maintenance|try again later"))
				RcMaintAt := RcMaintAt ? RcMaintAt : A_TickCount
			RcLogMsg("(the game was disconnected before it closed: `"" boxMsg "`" - it's closed now, nothing to click)")
			return
			}
		;A disconnect. Straight after one of our tries: that try failed, so wait longer this time
		retry := (RcState = "wait" || RcState = "select" || RcState = "enter")
		if (!retry && RcState != "box")
			RcTries := 0
		RcMsg := boxMsg
		maintBox := RegExMatch(boxKey "|" boxMsg, "i)Shutdown|maintenance|try again later")
		;(that box has no RECONNECT: RcStep restarts the game once it's been up 20 minutes - RcMaintRestart)
		if (maintBox)
			RcMaintAt := RcMaintAt ? RcMaintAt : A_TickCount
		RcNext := maintBox ? A_TickCount + 600000
			: retry ? A_TickCount + RcBackoff() : 0
		RcSet("box", "disconnected: `"" boxMsg "`" (" boxKey ")")
		if (!RcScanning && !retry)
			TrayTip("Disconnected: " boxMsg "`nReconnecting...", "Wizard101 bot", 2)
		return
		}
	;(the login sent to the login server - the game's own line once Enter (or OK) is taken: RcLoginStep clicks no OK then)
	if (InStr(logLine, "Send MSG_USER_AUTHEN") || InStr(logLine, "LoginServer Connection Timer"))
		{
		RcLoginSentAt := A_TickCount
		return
		}
	if (InStr(logLine, "LOGIN RESPONSE: Error=0"))
		{
		;Only after our own tries (not when you log in yourself)
		if (RegExMatch(RcState, "^(box|wait|start|login|patch)$"))
			{
			;(a login box the bot found up - and you logged in at it yourself, nothing typed by the bot: yours, the character
			;select left to you)
			if (RcState = "start" && RcBoxFound && !RcTyped)
				{
				RcCharAt := 0
				RcSet("", "you logged in yourself at the login box - the character select left to you")
				return
				}
			;(RcLoginBad - the saved login turned down - left as it is: a RECONNECT logs in with the launcher's session, not the
			;saved login, and the saved one is only typed with the mark clear; only saving the login again clears it)
			RcCharAt := 0
			RcSet("select", "logged back in")
			}
		return
		}
	if (InStr(logLine, "WizardCharacterSelect: The scene has been loaded successfully"))
		{
		RcCharAt := A_TickCount
		return
		}
	if (InStr(logLine, "MSG_CharacterSelected: Error=0"))
		{
		;(a character picked - yours too: the world it goes into next is a relog's - not the start's replay of the log. Only
		;with the character select's scene up before it: the game writes the same line - with a SERVER TRANSFER - at every
		;zone change onto another of its servers (2026-11-22: "a relog" said at each of them). The bot off meanwhile - its
		;lines read quietly, ReconnectOff: counted all the same, when it happened)
		if (RcOffRead && RcCharAt)
			RcCharSelAt := A_TickCount
		if (!RcScanning && RcCharAt)
			RcCharSelAt := A_TickCount
		RcCharAt := 0
		if (RcOn && RcState = "select")
			RcSet("enter", "character chosen - going into the world")
		return
		}
	if (InStr(logLine, "ConnectComplete destination Zone="))
		{
		;(back in the world after a relog - the bot's reconnect, or a character picked in the last 2 minutes: when, for the walker's sigil
		;that won't start - RcBackAgo. 2026-10-26 21:44: one never started after a relog)
		if ((!RcScanning || RcOffRead) && ((RcOn && RcState != "") || (RcCharSelAt && A_TickCount - RcCharSelAt < 120000)))
			{
			RcBackAt := A_TickCount
			if (!RcOn || RcState = "")
				{
				RegExMatch(logLine, "Zone=(\S+)", &rcZone)
				RcLogMsg("in the world after a character select (" V1At(rcZone, 1) ") - a relog")
				}
			}
		RcCharSelAt := 0
		;(in the world: the servers are up)
		RcMaintAt := 0, RcMaintAsked := 0
		if (RcOn && RcState != "")
			{
			RegExMatch(logLine, "Zone=(\S+)", &zone)
			RcSet("", "back in the game (" V1At(zone, 1) ")")
			RcTries := 0, RcNext := 0, RcTyped := 0
			if (!RcScanning)
				TrayTip("Back in the game.", "Wizard101 bot", 1)
			}
		return
		}
	}

;How long ago the game was last back in the world after a relog (ms - the bot's reconnect, or a character picked: yours too); "" none
;since the bot started. The walker's sigil that won't start (Walker.ahk WalkSigilCheck) counts fewer X presses within 30 minutes of one
RcBackAgo()
	{
	return RcBackAt ? A_TickCount - RcBackAt : ""
	}

;A loading screen that never finishes (2026-10-23 18:30: a defeat's trip back to Celestia's hub connected, then the game
;wrote nothing but its memory notes for 69 minutes and showed its loading picture): a zone change the log says began
;hungload minutes ago (5; 0 never - Settings), the log silent for 3 minutes since, the game still running, and neither the
;spellbook nor a battle round seen since it began (AutoFarmer: BotWorldSeenSince - that's the load done, however the log
;put it). Asks - yes in 60 s if nobody answers - then closes the game and starts it again (RcGone, not asking again)
RcHungCheck()
	{
	global RcLoadAt, ErrorLevel, RcHungCount, RcHungFirstAt, RcTries, RcNext, RcHungAsked ; (v1 globals it sets)
	if (!RcLoadAt || !RcPid || RcScanning)
		return
	;(only with the game in front - covered by another window, the spellbook can't be seen on screen even when it's up)
	if (!RcGameActive())
		return
	hungMin := V1IsFunc("Stat") ? Stat.Call("hungload") : ""
	;(v1: a setting that isn't a number + 0 is blank, and a blank <= 0 as text: TRUE - never)
	hungMin := (hungMin = "") ? 5 : V1Add(hungMin, 0)
	if (V1Le(hungMin, 0))
		return
	;(in the world again - the spellbook, a battle round - since the zone change began: done)
	if (V1IsFunc("BotWorldSeenSince") && BotWorldSeenSince.Call(RcLoadAt))
		{
		RcLoadAt := 0
		return
		}
	if (A_TickCount - RcLoadAt < hungMin * 60000 || A_TickCount - RcLastLineAt < 180000)
		return
	;(a last look at the screen itself - the spellbook, a round's Pass: BotWorldSeenSince with look)
	if (V1IsFunc("BotWorldSeenSince") && BotWorldSeenSince.Call(RcLoadAt, true))
		{
		RcLoadAt := 0
		return
		}
	hungFor := Round((A_TickCount - RcLoadAt) / 60000), quietFor := Round((A_TickCount - RcLastLineAt) / 60000)
	RcLogMsg("the game has been on a loading screen " hungFor " minutes (nothing in its log for " quietFor ") - it's hung")
	;(not closed when it can't be started and logged in again: left to you, said once)
	if (RcLoginBad || RcNoRelaunch || !RcHaveLogin())
		{
		RcLoadAt := 0
		RcLogMsg("no saved login to start it again with (tray menu: Set Wizard101 login...) - the hung game left to you")
		if (V1IsFunc("AlertSend"))
			AlertSend.Call("hung", "Wizard101 hung on a loading screen", "Stuck " hungFor " minutes with nothing in the game's log - and no saved login to start it again with: close and start Wizard101 yourself.")
		return
		}
	;(two restarts for a hang within an hour: it's not going away - left to you)
	if (RcHungCount >= 2 && A_TickCount - RcHungFirstAt < 3600000)
		{
		RcLoadAt := 0
		RcSet("stopped", "the game hung on a loading screen again after " RcHungCount " restarts within an hour - left to you")
		return
		}
	if (V1IsFunc("ReleaseKeys"))
		ReleaseKeys.Call()
	if (V1IsFunc("AlertSend"))
		AlertSend.Call("hung", "Wizard101 hung on a loading screen", "Stuck " hungFor " minutes with nothing in the game's log - closing it and starting it again (Settings: hungload).")
	rcHungPid := RcPid
	msgResult := MsgBox("Wizard101 has been stuck on a loading screen for " hungFor " minutes.`n`nClose it and start it again, logging back in?`n(It will in 60 seconds if nobody answers.)", "Wizard101 bot", "4145 T60")
	if (msgResult = "Cancel")
		{
		RcLoadAt := 0
		RcLogMsg("the hung game left to you (you chose not to restart it)")
		return
		}
	;(things may have moved on while the question was up - the bot or auto-reconnect switched off, the load finished, a
	;disconnect, the game closed or started afresh: the log read now, and the screen looked at again)
	if (!RcOn || (V1IsFunc("BotIsOn") && !BotIsOn.Call()))
		{
		RcLoadAt := 0
		return
		}
	RcReadLog()
	if (!RcLoadAt || RcState != "" || (V1IsFunc("BotWorldSeenSince") && BotWorldSeenSince.Call(RcLoadAt, true)))
		{
		RcLoadAt := 0
		return
		}
	ErrorLevel := GameRunning()
	if (!ErrorLevel || ErrorLevel != rcHungPid)
		return
	RcCloseGame()
	RcHungCount := (RcHungFirstAt && A_TickCount - RcHungFirstAt < 3600000) ? RcHungCount + 1 : 1
	RcHungFirstAt := RcHungCount = 1 ? A_TickCount : RcHungFirstAt
	RcLoadAt := 0, RcTries := 0, RcNext := 0, RcHungAsked := 1
	RcSet("gone", "closed the hung game - starting it again")
	}

;A try didn't work: back to looking for RECONNECT, after a longer wait each time
RcFail(why)
	{
	global RcTries, RcNext ; (v1 globals it sets)
	RcLogMsg(why)
	;On the login box or the character select screen there's no RECONNECT: start the game afresh
	if (RegExMatch(RcState, "^(start|login|select|enter)$"))
		{
		if (!RcLoginBad && RcHaveLogin())
			{
			RcTries := RcTyped ? RcTries + 1 : 1
			RcCloseGame()
			RcNext := A_TickCount + RcBackoff()
			RcSet("gone", "closing the game to start it again")
			return
			}
		RcSet("stopped", "can't get back into the game by itself - please log in yourself")
		if (!RcScanning)
			TrayTip("Couldn't get back into the game by itself - please log in yourself.", "Wizard101 bot", 2)
		return
		}
	RcNext := A_TickCount + RcBackoff()
	RcSet("box", "")
	}

;How long to wait before the next try: 30 s, 1, 2, 4 minutes, then 10 minutes
RcBackoff()
	{
	return RcTries <= 1 ? 30000 : RcTries = 2 ? 60000 : RcTries = 3 ? 120000 : RcTries = 4 ? 240000 : 600000
	}

;The servers down for maintenance, and their box (OK, no RECONNECT) up 20 minutes: close the game and start it again with the
;saved login (RcGone) - the only way back in after one. Seen 2026-11-12: 14 hours sat on that box. No saved login: said
;once, and left to you
RcMaintRestart()
	{
	global RcNote, RcTries, RcNext ; (v1 globals it sets)
	if (RcLoginBad || !RcHaveLogin())
		{
		if (RcNote != 3)
			{
			RcNote := 3
			RcLogMsg("the servers were down for maintenance and their box has no RECONNECT - only logging in again gets back, and there's no " (RcLoginBad ? "usable " : "") "saved login (tray menu: Set Wizard101 login...): log in yourself once they're back")
			if (!RcScanning)
				{
				TrayTip("Wizard101's servers were down for maintenance - log in yourself once they're back (or save your login in the tray menu).", "Wizard101 bot", 2)
				if (V1IsFunc("AlertSend"))
					AlertSend.Call("reconnect", "Wizard101 needs logging in", "The servers were down for maintenance, and there's no saved login to get back in with (tray menu: Set Wizard101 login...).")
				}
			}
		return false
		}
	maintMin := Round((A_TickCount - RcStateAt) / 60000)
	RcTries := 0, RcNext := 0
	RcCloseGame()
	RcSet("gone", "the servers were down for maintenance: " maintMin " minutes on their box with no RECONNECT - closing the game to start it again with the saved login")
	return true
	}

;The game has closed: start it again (asking first, yes if nobody answers in 60 s) and log in
RcGone()
	{
	global RcNote, RcNoRelaunch, ErrorLevel, RcHungAsked ; (v1 globals it sets)
	global RcMaintAsked ; (v2-only: the port tools don't know it)
	if (RcNoRelaunch || RcLoginBad)
		return false
	if (A_TickCount < RcNext)
		return true
	if (!RcHaveLogin())
		{
		if (!RcNote)
			{
			RcNote := 1
			RcLogMsg("the game has closed and there's no saved login (tray menu: Set Wizard101 login...), so it can't start it again by itself")
			TrayTip("Wizard101 has closed. Save your login with `"Set Wizard101 login...`" in the tray menu and the bot can start it again by itself.", "Wizard101 bot", 2)
			if (V1IsFunc("AlertSend"))
				AlertSend.Call("reconnect", "Wizard101 has closed", "There's no saved login to start it again with (tray menu: Set Wizard101 login...).")
			}
		return false
		}
	;(the servers down for maintenance: tries that fail meanwhile don't count - they come back when they come back - but
	;not for ever)
	if (RcMaintAt && A_TickCount - RcMaintAt > 43200000)
		{
		RcSet("stopped", "the servers went down for maintenance over 12 hours ago and the game still isn't back in - log in yourself")
		TrayTip("Couldn't get back into Wizard101 after the maintenance - please log in yourself.", "Wizard101 bot", 2)
		return false
		}
	if (RcTries >= 4 && !RcMaintAt)
		{
		RcSet("stopped", "couldn't get the game started and logged in after 4 tries - start it yourself")
		TrayTip("Couldn't restart Wizard101 by itself - please start it yourself.", "Wizard101 bot", 2)
		return false
		}
	if (V1IsFunc("ReleaseKeys"))
		ReleaseKeys.Call()
	;(a hung game the bot closed itself has been asked about already - RcHungCheck; the servers down for maintenance:
	;asked the first time only, not at every try while they stay down)
	if (!RcHungAsked && !(RcMaintAt && RcMaintAsked))
		{
		msgResult := MsgBox((RcMaintAt ? "Wizard101's servers were down for maintenance." : "Wizard101 has closed.") "`n`nStart it again and log back in?`n(It will in 60 seconds if nobody answers.)", "Wizard101 bot", "4145 T60")
		if (msgResult = "Cancel")
			{
			RcNoRelaunch := 1
			RcLogMsg("the game has closed - you chose not to start it again")
			return false
			}
		if (RcMaintAt)
			RcMaintAsked := 1
		}
	;Things may have changed while the question was up: the game started some other way, or
	;auto-reconnect switched off in the tray menu. (The hung game still going away: looked at again next time, not
	;asked about again)
	ErrorLevel := GameRunning()
	if (ErrorLevel && RcHungAsked)
		return true
	if (ErrorLevel || !RcOn || RcState != "gone")
		return false
	RcHungAsked := 0
	return RcLaunchClient()
	}

;Starts the game itself (not the launcher), which then shows its own login box
RcLaunchClient()
	{
	global RcNext, RcPid, RcTyped ; (v1 globals it sets)
	SplitPath(RcExe, , &binDir)
	loginHost := "login.us.wizard101.com", loginPort := 12000
	patchCfg := V1FileRead(binDir "\PatchConfig.xml")
	;(v1's match variable cfg: renamed - v2's Cfg is the Settings window's Gui object, a global)
	if (RegExMatch(patchCfg, "CommandLine args=`"-L\s+(\S+)\s+(\d+)", &pcfgM))
		loginHost := pcfgM[1], loginPort := pcfgM[2]
	V1Run("`"" RcExe "`" -L " loginHost " " loginPort, binDir, "", &newPid)
	if (ErrorLevel)
		{
		RcNext := A_TickCount + 600000
		RcLogMsg("couldn't start " RcExe " - trying again in 10 minutes")
		return true
		}
	RcPid := newPid, RcTyped := 0
	RcSet("start", "started the game - waiting for its login box")
	return true
	}

;Waiting for the game's login box (Account / Password), then types the saved login into it
RcStartStep()
	{
	global RcNext, RcTries, RcLookAt, RcTyped, RcNote, RcStateAt, RcClickAt ; (v1 globals it sets)
	global RcBoxUpAt, RcLoginTests, RcBoxClicks, RcBgWait, RcOkClicks, RcOkAt ; (v2-only: the port tools don't know them)
	nowMs := A_TickCount
	;No login box 3 minutes after starting (15 once it's been up - typing waits for you to leave it alone): closed and
	;started again. Not while you're using the game - perhaps logging in yourself - or the bot is waiting for you to leave
	;the PC alone (RcBgWait): a login box found up is left to you then, else another minute. Nor while its login box is up
	;with the game behind and the PC's screen not there to bring it up on (locked, or its Remote Desktop session disconnected -
	;RcDeskOk): nothing's clicked in the background, so a fresh start couldn't log in either - waited for the screen
	if (nowMs - RcStateAt > (RcBoxUpAt ? 900000 : 180000))
		{
		if ((UserIdle() < 30000 && (RcGameActive() || RcBgWait)) || (RcBoxUpAt && !RcGameActive() && !RcDeskOk()))
			{
			if (RcBoxFound && RcGameActive())
				{
				RcSet("", "you're using the game - its login box left to you")
				return false
				}
			RcStateAt := nowMs - (RcBoxUpAt ? 840000 : 120000)
			return true
			}
		RcCloseGame()
		RcNext := nowMs + RcBackoff(), RcTries += 1
		RcSet("gone", (RcBoxUpAt ? "not logged in 15 minutes after its login box came up" : "no login box 3 minutes after starting the game") " - closing it and trying again later")
		return true
		}
	if (nowMs - RcStateAt < 5000 || nowMs - RcLookAt < 1500)
		return true
	RcLookAt := nowMs
	;(v1: no game window - blank)
	gameWin := V1Try(WinGetID, GameWT())
	if (!gameWin)
		return true
	if (V1IsFunc("UpdateGameRect"))
		UpdateGameRect.Call()
	;The Account field: from the game's own memory (its exact box), else from the PASSWORD label read on screen. The memory
	;read but the login box not up in it yet (still patching) or a message box over it: waited for, not looked for on screen
	rcField := RcLoginMem(&rcMemWhy, &rcMemSeen, &rcBoxBtn)
	if (!IsObject(rcField))
		{
		;(a message box over it saying a login was turned down - "Invalid username or password" after a RECONNECT the game
		;turned down: its one button (OK) clicked so the login box can be got at - 3 times at most, 4 s apart; then the
		;3-minute wait closes the game and starts it afresh). Clicked as the login box is, below: with the real mouse on the
		;game in front - never a click posted to it in the background (TODO.md: declined 2026-11-05). Not while you're using
		;the game (a login box the bot found up: left to you then). The game behind another window: brought to the front for
		;it once you've left the PC alone 30 s (RcBgWait: waited for meanwhile) and the PC's screen is there to bring it up on
		;(RcFrontGame: said once a minute, tried again later), and clicked at the next look - its place read with it in front
		if (IsObject(rcBoxBtn) && RcBoxClicks < 3 && nowMs - RcClickAt > 4000)
			{
			rcBoxWhat := "the message box's " rcBoxBtn.label " over the login box (`"" rcBoxBtn.text "`")"
			if (RcGameActive() && UserIdle() < (RcBoxFound ? 30000 : 3000))
				{
				if (RcBoxFound)
					{
					RcSet("", "you're using the game - its login box left to you")
					return false
					}
				return true
				}
			if (!RcGameActive())
				{
				if (UserIdle() <= 30000)
					{
					RcBgWait := 1
					if (RcNote != 3)
						RcNote := 3, RcLogMsg(rcBoxWhat " wants clicking, and the game is behind another window - waiting till you've left the PC alone 30 s to bring it to the front for it")
					return true
					}
				RcFrontGame(gameWin, rcBoxWhat)
				return true
				}
			RcClickAt := nowMs, RcBoxClicks += 1
			RcRealClick(rcBoxBtn.x, rcBoxBtn.y, gameWin, rcBoxWhat)
			return true
			}
		if (rcMemSeen)
			{
			if (!RcNote && nowMs - RcStateAt > 30000)
				RcNote := 1, RcLogMsg("waiting for the login box: " rcMemWhy)
			return true
			}
		;(its PASSWORD label - read badly at 1440p, "PASSWQD:": a word near it counts; the Account field worked out from it.
		;On a line of its own - not the "password" of a message such as "Invalid username or password")
		rcPw := RcFindWord("i)^password:?$", "all", "PASSWORD", 2)
		if (!IsObject(rcPw))
			return true
		rcField := RcAccountField(rcPw)
		}
	;(the login box only just up: 2 s to finish drawing before it's clicked)
	if (!RcBoxUpAt)
		RcBoxUpAt := nowMs
	if (nowMs - RcBoxUpAt < 2000)
		return true
	;(you're using the game - a key or click in it in the last 3 s: what you type could go in with the login, so nothing's
	;typed meanwhile. A login box the bot found up rather than opened itself (RcBoxFound) - you may be logging in yourself:
	;left to you if you've touched anything in the last 30 s with the game in front)
	if (RcGameActive() && UserIdle() < (RcBoxFound ? 30000 : 3000))
		{
		if (RcBoxFound)
			{
			RcSet("", "you're using the game - its login box left to you")
			return false
			}
		return true
		}
	;(the game behind another window: brought to the front for the login - every click into the login box is the real
	;mouse's, on the game in front, never one posted to it in the background (TODO.md: declined 2026-11-05), and the
	;read-backs only see the game where nothing covers it. Only once you've left the PC alone 30 s, else what you type next
	;would go into the login box (RcBgWait: waited for meanwhile), and while the PC's screen is there to bring it up on
	;(RcFrontGame: said once a minute, tried again at a later look). Typed in from the next look on - the login box's
	;place read again with the game in front)
	if (!RcGameActive())
		{
		if (UserIdle() <= 30000)
			{
			RcBgWait := 1
			if (RcNote != 2)
				RcNote := 2, RcLogMsg("the game's login box is behind another window - waiting till you've left the PC alone 30 s to bring the game to the front to log in")
			return true
			}
		RcFrontGame(gameWin, "into the login box")
		return true
		}
	;(the game in front, but another window over its login box where it's clicked - the party window, a note of the bot's,
	;a toast: nothing loaded or typed, looked at again 10 s on, 3 times in all, then left to you naming it - RcLoginCut,
	;RcFocusWhy. 2026-11-28 review: the login loaded, the username's check read and the click refused at every look)
	rcCover := RcFocusWhy(rcField)
	if (rcCover = "" && IsObject(V1At(rcField, "pw")))
		rcCover := RcFocusWhy(V1At(rcField, "pw"), "Password")
	if (rcCover != "")
		return RcLoginCut(rcCover, false)
	;(from now on you touching the keyboard or mouse with the game in front stops it - RcLoginHalt, below)
	rcGoAt := A_TickCount, rcFront := RcGameActive()
	if (!RcCredLoad(&loginUser, &loginPass))
		{
		RcSet("stopped", "the saved login is gone - save it again (tray menu: Set Wizard101 login...)")
		return false
		}
	;(read back from the Account field alone, closer up, allowing an OCR slip or two in a longer username - RcLineTol:
	;2026-10-23 19:39 it was typed, but the whole game read at once didn't find it, and the login was left to you)
	rcTol := RcLineTol(loginUser)
	;A fresh start has an empty login box: if the username is already there, don't guess where the
	;typing would go. (Not the bot's own, left by a try stopped half way - RcLoginCut: the test's backspaces clear it)
	if (!RcCutTyped && RcLineDist(loginUser, gameWin, &rcDistX, rcField) <= rcTol)
		{
		loginUser := "", loginPass := ""
		return RcLoginHelp("the login box already has the username in it")
		}
	;(from here on, at each step: stopped at once - nothing more typed, clicked or pressed, no try counted - when the bot's
	;switched off (F6) or auto-reconnect is, you touch the keyboard or mouse with the game in front, or the game doesn't take
	;the keys: RcLoginHalt, RcLoginCut. 2026-11-27 review: checked only before it began, the login typed and Enter pressed
	;after F6, and what you typed meanwhile could go into the masked Password box with it - the login marked bad)
	;Typed straight to the game window as characters, checking each step. 0. Into the Account field: a click there, and a
	;test (zq7) typed and read back before anything of the login is - nothing of the login typed where it can't be seen
	rcDist := RcLoginTest(rcField, gameWin, rcGoAt, rcFront, &rcHalt, &rcRead, &rcTestSent)
	if (rcHalt != "")
		{
		loginUser := "", loginPass := ""
		return RcLoginCut(rcHalt, rcTestSent)
		}
	if (rcDist > 1)
		{
		loginUser := "", loginPass := ""
		RcLoginTests += 1
		;(what was read there: how much, never what - rcRead, RcLineDist; and why not from the game's memory when it isn't)
		rcTestWhy := "a test (zq7) typed into the login box's Account field wasn't read back there (" (rcDist = 99 ? "nothing like it read" : rcDist " letters off") " - " rcRead ", the field at " rcField.x - GameLeft "," rcField.y - GameTop " " rcField.w "x" rcField.h " - " (rcField.mem ? "from the game's memory" : "worked out from its PASSWORD label" (rcMemWhy != "" ? " (the game's memory: " rcMemWhy ")" : "")) ")"
		;(tried again at the next look - the box may not have been ready - 3 times in all)
		if (RcLoginTests < 3)
			{
			RcLogMsg(rcTestWhy " - trying again in a moment (" RcLoginTests " of 3)")
			return true
			}
		return RcLoginHelp(rcTestWhy)
		}
	;1. The username into the Account box (cleared first), then read it back
	rcOk := RcChars(gameWin, "", 40) && RcChars(gameWin, loginUser)
	Sleep(400)
	rcDist := RcLineDist(loginUser, gameWin, &rcDistX, rcField)
	rcHalt := RcLoginHalt(rcGoAt, rcFront, rcOk)
	if (rcHalt != "")
		{
		loginUser := "", loginPass := ""
		return RcLoginCut(rcHalt)
		}
	if (rcDist > rcTol)
		{
		RcChars(gameWin, "", 40)
		loginUser := "", loginPass := ""
		return RcLoginHelp("couldn't see the username in the login box after typing it (" (rcDist = 99 ? "no line like it read" : "the nearest line read was " rcDist " letters off") ")")
		}
	;2. Into the Password box - a click on it (the game's memory has its place, else under the PASSWORD label: rcField.pw);
	;a Tab typed as a character doesn't move the game's focus (2026-11-13 22:00:24: the test letters went into the Account
	;box) - Tab only when its place isn't known. Test letters (xqz) typed now mustn't show up in the Account box - the line
	;read is nearer the username than the username with them after it, by 2 letters or more (an OCR slip can't make up for 3)
	rcPwAt := V1At(rcField, "pw")
	;(the click not made - the game gone from the front meanwhile, or a window over it there: RcLoginFocus - stopped, as a
	;halt: nothing more typed, Enter never)
	if (IsObject(rcPwAt))
		{
		if (!RcLoginFocus(rcPwAt, "Password", &rcPwWhy))
			{
			loginUser := "", loginPass := ""
			return RcLoginCut(rcPwWhy)
			}
		Sleep(300)
		rcOk := true
		}
	else
		rcOk := RcChars(gameWin, Chr(9))
	rcOk := rcOk && RcChars(gameWin, "xqz")
	Sleep(400)
	rcDist := RcLineDist(loginUser, gameWin, &rcDistX, rcField)
	rcHalt := RcLoginHalt(rcGoAt, rcFront, rcOk)
	if (rcHalt != "")
		{
		loginUser := "", loginPass := ""
		return RcLoginCut(rcHalt)
		}
	if (rcDist > rcTol || rcDistX < rcDist + 2)
		{
		RcChars(gameWin, "", 40)
		loginUser := "", loginPass := ""
		return RcLoginHelp((IsObject(rcPwAt) ? "the click into the Password box didn't take" : "Tab didn't move on to the Password box") " - the test letters (xqz) went into the Account box, or the username couldn't be read there any more (" rcDist " letters off)")
		}
	;3. The test letters taken off again (3 backspaces), and the Account box still the username: had they been dropped by the
	;Account box - the username as long as it takes - rather than gone into the Password box, the backspaces took its last 3
	;letters, and nothing of the password's typed (2026-11-27 review: else the 40 backspaces below clear the username, and the
	;password goes into the Account box, in plain sight)
	rcOk := RcChars(gameWin, "", 3)
	Sleep(300)
	rcDist := RcLineDist(loginUser, gameWin, &rcDistX, rcField)
	rcHalt := RcLoginHalt(rcGoAt, rcFront, rcOk)
	if (rcHalt != "")
		{
		loginUser := "", loginPass := ""
		return RcLoginCut(rcHalt)
		}
	if (rcDist > rcTol)
		{
		RcChars(gameWin, "", 40)
		loginUser := "", loginPass := ""
		return RcLoginHelp("the test letters (xqz) weren't in the Password box - 3 backspaces took letters off the username in the Account box (" (rcDist = 99 ? "no line like it read" : rcDist " letters off") ")")
		}
	;4. The password (the box cleared first), and the Account box still just the username
	rcOk := RcChars(gameWin, "", 40) && RcChars(gameWin, loginPass)
	loginPass := ""
	Sleep(300)
	rcDist := RcLineDist(loginUser, gameWin, &rcDistX, rcField)
	rcHalt := RcLoginHalt(rcGoAt, rcFront, rcOk)
	if (rcHalt != "")
		{
		loginUser := ""
		return RcLoginCut(rcHalt)
		}
	if (rcDist > rcTol)
		{
		RcChars(gameWin, "", 40)
		loginUser := ""
		return RcLoginHelp("the login box didn't look right after typing the password")
		}
	loginUser := ""
	;(then the login box's OK clicked at once - with the real mouse, the game in front as for the fields' clicks - when the
	;game's memory has its place. An Enter typed as a character never logs in: 2026-11-28 17:19:21 the login typed and Enter
	;sent, nothing to the login server till the bot's OK click 8 s on, 17:19:29 - MSG_USER_AUTHEN went that same second
	;(the game's own log) and the login was taken at 17:19:30. The Enter's typed only when the OK's place isn't known (the
	;screen's way) or the click couldn't be made; RcLoginStep clicks the OK again 8 s on if nothing went)
	rcOkBtn := IsObject(rcField) ? V1At(rcField, "ok") : ""
	rcOkNow := IsObject(rcOkBtn) && RcLoginHalt(rcGoAt, rcFront, true) = ""
	if (!rcOkNow)
		RcChars(gameWin, Chr(13))
	RcTyped := 1
	RcSet("login", "typed the saved login into the game's login box")
	if (rcOkNow)
		{
		Sleep(200)
		RcOkClicks := 1, RcOkAt := A_TickCount
		if (!RcLoginFocus(rcOkBtn, "OK"))
			RcChars(gameWin, Chr(13))
		}
	return true
	}

;Step 0 of typing the login in: a click into the Account field (field), then a test (zq7) typed - the box cleared first -
;read back from the field alone, and cleared again. How many letters off it read (99 nothing like it). goAt, front: when
;typing the login in began and the game in front then - halt: why it stopped half way (RcLoginHalt; or the click not made -
;the game not in front there, or a window over it - RcLoginFocus - nothing more typed then, 99), else ""; readInfo: how much
;was read there (RcLineDist); typedAny: 1 once anything's been typed into the box (a halt before it leaves nothing of the
;bot's there - RcLoginCut: the username-already-there check kept for the next try. 2026-11-28 review)
RcLoginTest(field, gameWin, goAt := 0, front := 0, &halt := "", &readInfo := "", &typedAny := 0)
	{
	halt := "", readInfo := "", typedAny := 0
	goAt := goAt ? goAt : A_TickCount
	;(looked at before the click too - the guard's reads of the box before it, RcLineDist, take a while: you back at the
	;mouse meanwhile, it isn't taken for the click. 2026-11-27 review)
	halt := RcLoginHalt(goAt, front)
	if (halt != "")
		return 99
	if (!RcLoginFocus(field, "Account", &halt))
		return 99
	Sleep(300)
	halt := RcLoginHalt(goAt, front)
	if (halt != "")
		return 99
	typedAny := 1
	rcSent := RcChars(gameWin, "", 40) && RcChars(gameWin, "zq7")
	Sleep(400)
	rcTestD := RcLineDist("zq7", gameWin, &rcTestX, field, &readInfo)
	halt := RcLoginHalt(goAt, front, rcSent)
	if (halt != "")
		return 99
	RcChars(gameWin, "", 10)
	return rcTestD
	}

;Typing the login in (RcStartStep): why to stop now, "" carry on - the bot switched off (F6 - Autofarmer.ahk BotIsOn) or
;auto-reconnect; you at the keyboard or mouse since it began at goAt (UserIdle: the bot's own clicks aren't you) with the
;game in front then (front) or now - what you type goes in with the login, unseen in the masked Password box; or the game
;not taking the keys (typed: false - RcChars)
RcLoginHalt(goAt, front, typed := true)
	{
	if (!typed)
		return "the game didn't take the keys typed - its window gone, or not answering"
	if (!RcOn)
		return "auto-reconnect was switched off"
	if (V1IsFunc("BotIsOn") && !BotIsOn.Call())
		return "the bot was switched off"
	if ((front || RcGameActive()) && UserIdle() < A_TickCount - goAt)
		return "you touched the keyboard or mouse"
	return ""
	}

;Typing the login in stopped half way (why: RcLoginHalt's): nothing more typed, clicked or pressed - Enter never - no try
;counted, nothing marked. The bot's own letters may be left in the login box (RcCutTyped: the next try clears them rather
;than taking them for a username already there). You at the game - perhaps logging in yourself: its login box is yours, as
;one the bot found up (RcBoxFound), the saved login typed only once you've left the PC alone a minute (RcLoginBoxCheck). The
;game not taking the keys, or a window over its login box: counted with the tests, 3 in all, then left to you
;(RcLoginHelp). Else started again from the top at a later look (the bot on again). typed: false when nothing had been typed
;yet (RcLoginTest's typedAny, RcStartStep's look before it) - RcCutTyped left as it was, so a username in the box that isn't
;the bot's still stops it (2026-11-28 review: a click refused before anything was typed had it cleared at the next try)
RcLoginCut(why, typed := true)
	{
	static cutSaidAt := 0
	global RcLookAt ; (v1 globals it sets)
	global RcCutTyped, RcLoginTests ; (v2-only: the port tools don't know them)
	if (typed)
		RcCutTyped := 1
	;(2026-11-27 review: a game the bot started itself typed in again after 3 s left alone - your own username cleared, a
	;test (zq7) typed over it, at every pause)
	;Only with you at the game - Wizard101 in front now, or its login box found up (RcBoxFound): RcLoginHalt's "you touched"
	;is any key or mouse on the PC, and handed over there was no 3/15-minute close, no tip and no alert after it - a login
	;never typed. Elsewhere: still the bot's, tried again 30 s on (the game brought to the front again once you've left the
	;PC alone 30 s - RcStartStep)
	if (InStr(why, "you touched") && (RcGameActive() || RcBoxFound))
		{
		RcSet("", "typing the saved login in stopped (" why ") - its login box left to you")
		return false
		}
	if (InStr(why, "you touched"))
		{
		RcLookAt := A_TickCount + 30000
		RcLogMsg("typing the saved login in stopped (" why ", Wizard101 not in front) - nothing more typed, Enter not pressed; tried again in 30 s")
		return true
		}
	;(a hung game, or one run as administrator - its window takes no keys from the bot: looked at again 10 s on, not at every
	;look - 2026-11-27 review: the Account field clicked and this said 40 times a minute till the 15-minute close)
	if (InStr(why, "didn't take"))
		{
		RcLoginTests += 1, RcLookAt := A_TickCount + 8500
		if (RcLoginTests >= 3)
			return RcLoginHelp("typing the saved login in stopped 3 times (" why ")")
		RcLogMsg("typing the saved login in stopped (" why ") - nothing more typed, Enter not pressed; trying again in 10 s (" RcLoginTests " of 3)")
		return true
		}
	;(the click into the login box not made - RcFocusWhy: looked at again 10 s on, not at every look - 2026-11-28 review:
	;the login loaded and this said twice every 1.5 s till the 15-minute close. A window over the game there with the game
	;in front - the party window, a note of the bot's, a toast: counted with the tests, 3 in all, then left to you naming it.
	;The game gone from the front: not counted - brought up again once you've left the PC alone (RcStartStep) - said at most
	;once a minute)
	if (InStr(why, "for the click into"))
		{
		RcLookAt := A_TickCount + 8500
		if (InStr(why, "a window") = 1)
			{
			RcLoginTests += 1
			if (RcLoginTests >= 3)
				return RcLoginHelp("the login box couldn't be clicked 3 times (" why ")")
			RcLogMsg("the saved login not typed in (" why ") - nothing " (typed ? "more " : "") "typed, Enter not pressed; trying again in 10 s (" RcLoginTests " of 3)")
			return true
			}
		if (!cutSaidAt || A_TickCount - cutSaidAt >= 60000)
			cutSaidAt := A_TickCount, RcLogMsg("the saved login not typed in (" why ") - nothing " (typed ? "more " : "") "typed, Enter not pressed; trying again in 10 s")
		return true
		}
	RcLogMsg("typing the saved login in stopped (" why ") - nothing more typed, Enter not pressed; it starts again from the top later")
	return true
	}

;The login box's Account field from the game's own memory (the helper's /gui - READ-ONLY, Vision.ahk NavGui: its
;LoginWindow/loginName - never what's typed in it): {x, y, w, h, cx, cy, mem: 1, pw, ok} (screen), as RcAccountField's - its
;box exactly; pw the Password box's {x, y, w, h, cx, cy} (LoginWindow/loginPassword), ok the OK button's {cx, cy}
;(LoginWindow/okButton), each "" not read. "" otherwise, why saying which; seen: 1 nothing to be clicked yet - a message box up (over the login box or not)
;or the login box hidden (still patching): wait; 0 the screen's way then (the windows not read - the helper off, an older
;one - or no login box in them, or one in an odd place). boxBtn: the message box's one button when its words say a login
;was turned down ("Invalid username or password") - {x, y (screen), label, text}, else "". atLogin: 1 the login box is
;in the game's windows, shown (under a message box or not); memOk: 1 the game's windows were read at all; boxUp: 1 a message
;box is up in them (over the login box or not)
RcLoginMem(&why, &seen, &boxBtn := "", &atLogin := "", &memOk := "", &boxUp := "")
	{
	why := "", seen := 0, boxBtn := "", atLogin := 0, memOk := 0, boxUp := 0
	if (!V1IsFunc("NavGui"))
		{
		why := "no reader for the game's memory"
		return ""
		}
	rcG := NavGui.Call("LoginWindow/loginName,LoginWindow/loginPassword,LoginWindow/okButton", 900)
	if (!IsObject(rcG))
		{
		why := "the game's windows not read (" NavGuiWhy ")"
		return ""
		}
	memOk := 1
	;(the game's GUI root the shape of the game area, else the area isn't what the game draws and its places can't be put on
	;the screen - the screen's way then, memOk 0. 2026-11-21: the window 1920x1200, the game drawing 1920x1080 - its root
	;1827x1027 - GameRect.ahk: the Account field put 58 px too low, on the Password box - "the field at 845,583 231x22 - from
	;the game's memory" - and the test (zq7) typed never read back there)
	if (V1IsNum(rcG.rootW) && V1IsNum(rcG.rootH) && rcG.rootW > 0 && rcG.rootH > 0 && GameW > 0 && GameH > 0
		&& Abs(rcG.rootW * GameH / (rcG.rootH * GameW) - 1) > 0.03)
		{
		memOk := 0
		why := "the game's windows (" rcG.rootW "x" rcG.rootH ") aren't the shape of the game area (" GameW "x" GameH ")"
		return ""
		}
	rcW := V1At(rcG.win, "LoginWindow/loginName")
	atLogin := (IsObject(rcW) && rcW.found && rcW.shown) ? 1 : 0
	;(a message box up - over the login box or not: nothing clicked blind meanwhile, the screen's way included - wait; its one
	;button given when its words say a login was turned down)
	if (rcG.box.shown)
		{
		seen := 1, boxUp := 1
		rcBoxText := rcG.box.caption != "" ? rcG.box.caption : rcG.box.title
		why := "a message box is up (`"" rcBoxText "`")"
		if (RegExMatch(rcG.box.caption " " rcG.box.title, "i)invalid|user\s*name|password") && rcG.btns.Length = 1)
			{
			rcBt := rcG.btns[1]
			boxBtn := V1Obj({x: GameLeft + Round((rcBt.l + rcBt.r) / 2 * GameW / rcG.rootW), y: GameTop + Round((rcBt.t + rcBt.b) / 2 * GameH / rcG.rootH)
				, label: rcBt.label != "" ? rcBt.label : rcBt.name, text: rcBoxText})
			}
		return ""
		}
	if (!IsObject(rcW) || !rcW.found)
		{
		why := "no login box in the game's windows"
		return ""
		}
	seen := 1
	if (!rcW.shown)
		{
		why := "the login box isn't shown"
		return ""
		}
	rcX := GameLeft + Round(rcW.l * GameW / rcG.rootW), rcY := GameTop + Round(rcW.t * GameH / rcG.rootH)
	rcR := GameLeft + Round(rcW.r * GameW / rcG.rootW), rcB := GameTop + Round(rcW.b * GameH / rcG.rootH)
	if (rcR - rcX < 20 || rcB - rcY < 8 || rcX < GameLeft || rcY < GameTop || rcR > GameLeft + GameW || rcB > GameTop + GameH)
		{
		seen := 0
		why := "an odd place for the Account field (" rcW.l "," rcW.t " to " rcW.r "," rcW.b " of " rcG.rootW "x" rcG.rootH ")"
		return ""
		}
	;(the Password box's place too, the same way - pw, "" when it isn't read or is somewhere odd: RcStartStep presses Tab then)
	rcPwBox := "", rcP := V1At(rcG.win, "LoginWindow/loginPassword")
	if (IsObject(rcP) && rcP.found && rcP.shown)
		{
		rcPx := GameLeft + Round(rcP.l * GameW / rcG.rootW), rcPy := GameTop + Round(rcP.t * GameH / rcG.rootH)
		rcPr := GameLeft + Round(rcP.r * GameW / rcG.rootW), rcPb := GameTop + Round(rcP.b * GameH / rcG.rootH)
		if (rcPr - rcPx >= 20 && rcPb - rcPy >= 8 && rcPy >= rcB && rcPb <= GameTop + GameH)
			rcPwBox := V1Obj({x: rcPx, y: rcPy, w: rcPr - rcPx, h: rcPb - rcPy, cx: (rcPx + rcPr) // 2, cy: (rcPy + rcPb) // 2})
		}
	;(the OK button's middle too - ok, "" when it isn't read, is greyed or somewhere odd: RcLoginStep clicks it if Enter wasn't
	;taken)
	rcOkBtn := "", rcO := V1At(rcG.win, "LoginWindow/okButton")
	if (IsObject(rcO) && rcO.found && rcO.shown && rcO.greyed != 1)
		{
		rcOx := GameLeft + Round(rcO.l * GameW / rcG.rootW), rcOy := GameTop + Round(rcO.t * GameH / rcG.rootH)
		rcOr := GameLeft + Round(rcO.r * GameW / rcG.rootW), rcOb := GameTop + Round(rcO.b * GameH / rcG.rootH)
		if (rcOr - rcOx >= 10 && rcOb - rcOy >= 8 && rcOy >= rcB && rcOx >= GameLeft && rcOr <= GameLeft + GameW && rcOb <= GameTop + GameH)
			rcOkBtn := V1Obj({cx: (rcOx + rcOr) // 2, cy: (rcOy + rcOb) // 2})
		}
	return V1Obj({x: rcX, y: rcY, w: rcR - rcX, h: rcB - rcY, cx: (rcX + rcR) // 2, cy: (rcY + rcB) // 2, mem: 1, pw: rcPwBox, ok: rcOkBtn})
	}

;The game sitting at its login box with nothing getting it past it - started by hand, or the bot started with the game
;there (2026-11-13: 13:59 on): with the saved login it's typed in as after a restart (RcStartStep). Only once the game's
;been running 20 s, you've left the PC alone a minute (not while you're logging in yourself) and the game's own memory
;shows the login box. Looked for every 10 s while the game's log says it hasn't logged in this run; after that (or a long
;log only partly read at the start - taken as logged in) once a minute, and only when the world hasn't been seen for 2
;minutes (the bot started with the game back at its login box after hours in the world). No saved login: said once
RcLoginBoxCheck()
	{
	global RcBoxLookAt, RcBoxSaid ; (v1 globals it sets)
	if (!RcPid || RcScanning || RcNoRelaunch || RcLoginBad)
		return
	nowMs := A_TickCount
	if (nowMs - RcPidAt < 20000 || nowMs - RcBoxLookAt < (RcLoggedIn ? 60000 : 10000) || UserIdle() < 60000)
		return
	if (RcLoggedIn && (!V1IsFunc("BotWorldSeenSince") || BotWorldSeenSince.Call(nowMs - 120000)))
		return
	RcBoxLookAt := nowMs
	if (V1IsFunc("UpdateGameRect"))
		UpdateGameRect.Call()
	;(a message box saying a login was turned down - yours, say - with one button, over the login box itself or before the
	;game's logged in again (a RECONNECT turned down - its box can come up before the login box): as a login box -
	;RcStartStep clicks it. The same words on a box in the world, logged in - "This code is invalid." - aren't a login box)
	rcBoxField := RcLoginMem(&rcBoxWhy, &rcBoxSeen, &rcBoxBtn, &rcAtLogin, &rcMemOk)
	rcAt := IsObject(rcBoxField) || (IsObject(rcBoxBtn) && (rcAtLogin || !RcLoggedIn))
	;(the game's memory can't be read - the helper off: before the game has logged in this run, its PASSWORD label on a line
	;of its own on screen - not once it has: nothing's typed into the world on a word read)
	if (!rcAt && !rcMemOk && !RcLoggedIn)
		rcAt := IsObject(RcFindWord("i)^password:?$", "all", "PASSWORD", 2))
	if (!rcAt)
		return
	if (!RcHaveLogin())
		{
		if (!RcBoxSaid)
			{
			RcBoxSaid := 1
			RcLogMsg("the game is at its login box and there's no saved login (tray menu: Set Wizard101 login...) - log in yourself")
			if (V1IsFunc("AlertSend"))
				AlertSend.Call("reconnect", "Wizard101 needs logging in", "The game is at its login box, and there's no saved login to get past it with (tray menu: Set Wizard101 login...).")
			}
		return
		}
	RcAtLoginBox("the game is at its login box")
	}

;The game at its login box with no RECONNECT to click (a RECONNECT turned down, the game gone back to it, or found sitting
;there): the saved login typed in (RcStartStep, as after a restart - tries counted afresh, and left to you if you're using
;the game: RcBoxFound), else said and left to you. why: what was seen. True while it's logging in
RcAtLoginBox(why)
	{
	global RcLoggedIn, RcTyped, RcTries, RcNext, RcBoxFound ; (v1 globals it sets)
	RcLoggedIn := 0, RcTyped := 0, RcTries := 0, RcNext := 0
	if (!RcLoginBad && RcHaveLogin())
		{
		RcSet("start", why " - logging in with the saved login")
		RcBoxFound := 1
		return true
		}
	RcSet("stopped", why " - it wants its login box filled in, and there's no " (RcLoginBad ? "usable " : "") "saved login (tray menu: Set Wizard101 login...): log in yourself")
	if (!RcScanning)
		TrayTip("Wizard101 wants logging in - log in yourself (or save your login in the tray menu).", "Wizard101 bot", 2)
	return false
	}

;Typing the login in didn't work out: stop and leave it to you
RcLoginHelp(why)
	{
	RcSet("stopped", why " - didn't press Enter, log in yourself")
	TrayTip("Couldn't fill in the game's login box - please log in yourself.", "Wizard101 bot", 2)
	return false
	}

;How near a line of text on the game comes to reading text (the username in the login box): the fewest letter changes
;between them - both lower case, spaces left out, an "Account:" in front taken off or not, and the text cursor after it
;(read as a "1", "l", "i" or "|") taken off or not, whichever is nearer; 99 nothing like it read. withX: the same for
;text with xqz after it (the test letters of RcStartStep's Tab step). Nothing read is kept or logged - readInfo: only how
;much was read (how many lines, the longest's length: something else in the box with it shows there)
RcLineDist(text, gameWin, &withX := "", field := "", &readInfo := "")
	{
	rcWant := RegExReplace(Format("{:L}", text), "\s"), rcBest := 99, withX := 99, rcLineN := 0, rcLongest := 0
	;(field: only that box - the login box's Account field - read at 2x, then 1x, then 3x. Windows OCR reads nothing there
	;at 3x or 4x - seen 2026-11-13 21:22 on the real field with zq7 in it, white on black, which 1x read "ZQ71" and 2x
	;"zq71": the 3x/4x of before is why the login never got past its test. Then, nothing near it read, the box with half its
	;height round it, at 2x and 1x - text that fills a box read alone can go unread: 2026-11-26 19:05 the test not read back
	;in a field worked out from the PASSWORD label, though at its place)
	for each, rcPass in (IsObject(field) ? [[2, 0], [1, 0], [3, 0], [2, 1], [1, 1]] : [[1, 0], [2, 0]])
		{
		zoom := rcPass[1]
		if (rcPass[2] && rcBest <= 1)
			break
		if (IsObject(field))
			{
			rcPad := rcPass[2] ? field.h // 2 : 0
			rcAx := Max(field.x - rcPad, GameLeft), rcAy := Max(field.y - rcPad, GameTop)
			OcrRect(rcAx, rcAy, Min(field.x + field.w + rcPad, GameLeft + GameW) - rcAx, Min(field.y + field.h + rcPad, GameTop + GameH) - rcAy, "en", zoom, &ocrLines)
			}
		else
			OcrRect(GameLeft, GameTop, GameW, GameH, "en", zoom, &ocrLines)
		if (ErrorLevel || !IsObject(ocrLines))
			continue
		rcLines := 0
		for i, ocrLine in ocrLines
			{
			if (!RcOnGame(ocrLine.x + ocrLine.w // 2, ocrLine.y + ocrLine.h // 2, gameWin))
				continue
			rcRaw := RegExReplace(Format("{:L}", Trim(ocrLine.text)), "\s")
			rcLines += 1, rcLongest := Max(rcLongest, StrLen(rcRaw))
			rcNoAcct := RegExReplace(rcRaw, "^account:?")
			for each2, rcSeen in [rcRaw, rcNoAcct, RegExReplace(rcRaw, "[1li|!]$"), RegExReplace(rcNoAcct, "[1li|!]$")]
				{
				if (rcSeen = "" || Abs(StrLen(rcSeen) - StrLen(rcWant)) > 4)
					continue
				rcD := RcEditDistance(rcSeen, rcWant), rcDX := RcEditDistance(rcSeen, rcWant "xqz")
				rcBest := rcD < rcBest ? rcD : rcBest, withX := rcDX < withX ? rcDX : withX
				}
			}
		ocrLines := "", rcLineN := Max(rcLineN, rcLines)
		if (rcBest = 0 && withX > 0)
			break
		}
	rcWant := "", rcSeen := "", rcRaw := "", rcNoAcct := ""
	readInfo := rcLineN ? rcLineN " line" (rcLineN = 1 ? "" : "s") " of text read there, the longest " rcLongest " characters" : "no text read there"
	return rcBest
	}

;The login box's Account field, from its PASSWORD label (word, RcFindWord: its left, top, height) - the box is small and
;its labels read badly ("PASSWQD:", "Accmna:" at 1440p, 2026-10-23): the field is the black box over that label, from 2.5
;to 0.8 of the label's height above it, 17 heights wide - as the game's memory has it (2026-11-13 at 1920x1080: the field
;525-545, the label's top 557, 13 high; the old 1.6 to 0.1 put it 12 px too low). The way when the game's memory can't be
;read (RcLoginMem first). {x, y, w, h, cx, cy, pw} (screen) - pw the Password box under the label, from 1.2 to 2.7 of
;its height below the label's top (the game's memory: 572-592)
RcAccountField(word)
	{
	rcH := word.h
	rcX := word.left - Round(rcH * 0.2), rcY := word.top - Round(rcH * 2.5), rcW := Round(rcH * 17), rcFH := Round(rcH * 1.7)
	rcPy := word.top + Round(rcH * 1.2)
	return V1Obj({x: rcX, y: rcY, w: rcW, h: rcFH, cx: rcX + rcW // 2, cy: rcY + rcFH // 2
		, pw: V1Obj({x: rcX, y: rcPy, w: rcW, h: rcFH, cx: rcX + rcW // 2, cy: rcPy + rcFH // 2})})
	}

;A click into one of the login box's fields (field: RcAccountField's, or its pw; what: "Account" or "Password"), so what's
;typed goes there - or on its OK button (field: RcLoginMem's ok, what "OK"): with the real mouse on the game in front (your
;mouse held off meanwhile, put back after - RcRealClick), never a click posted to it in the background (TODO.md: declined
;2026-11-05). The game not in front (the callers bring it up first - once you've left the PC alone), or another window over
;it there: not clicked, false. A field's near its right end, not its middle: the text cursor then goes after anything in it,
;and the backspaces typed next clear all of it (letters left by a try stopped half way - RcLoginCut - or there before: a
;click in the middle of them left some, and the test never read back). why: when it's not clicked, why not (RcFocusWhy -
;"... for the click into ...", RcLoginCut's)
RcLoginFocus(field, what := "Account", &why := "")
	{
	why := ""
	rcDesc := RcFocusAt(field, what, &rcPx, &rcPy)
	;(v1: no game window - blank)
	gameWin := V1Try(WinGetID, GameWT())
	if (RcRealClick(rcPx, rcPy, gameWin, rcDesc))
		return true
	why := RcFocusWhy(field, what)
	if (why = "")
		why := "the game went from the front for the click " rcDesc
	return false
	}

;Where RcLoginFocus clicks a field (or the OK button - what "OK") on the screen (px, py), and the click's words for the log:
;"into the login box's Account field", "the login box's OK button"
RcFocusAt(field, what, &px, &py)
	{
	px := (what = "OK") ? field.cx : Max(field.cx, field.x + field.w - Max(4, field.h // 2)), py := field.cy
	return (what = "OK") ? "the login box's OK button" : "into the login box's " what " field"
	}

;Why the login box can't be clicked at a field (RcLoginFocus's place - what: "Account" or "Password") now, "" when it can:
;the game not in front ("the game wasn't in front for the click into ..."), or another window over it there - the party
;window, a note of the bot's, a toast: "a window of <its program> was over the game for the click into ..." (RcOnGame's
;look; its program as AutoFarmer's GameUnderMouse names it)
RcFocusWhy(field, what := "Account")
	{
	rcDesc := RcFocusAt(field, what, &rcPx, &rcPy)
	;(v1: no game window - blank)
	gameWin := V1Try(WinGetID, GameWT())
	if (!gameWin || GameInTray || !WinActive("ahk_id " gameWin))
		return "the game wasn't in front for the click " rcDesc
	if (RcOnGame(rcPx, rcPy, gameWin))
		return ""
	rcCoverWin := 0, rcCoverExe := ""
	try rcCoverWin := DllCall("GetAncestor", "Ptr", DllCall("WindowFromPoint", "Int64", (rcPy << 32) | (rcPx & 0xFFFFFFFF), "Ptr"), "UInt", 2, "Ptr")
	if (rcCoverWin)
		try rcCoverExe := WinGetProcessName("ahk_id " rcCoverWin)
	return "a window" (rcCoverExe != "" ? " of " rcCoverExe : "") " was over the game for the click " rcDesc
	}

;A click of the real mouse at a screen point on the game (gameWin) - in front, as a player clicks: your mouse held off
;meanwhile (Settings.ahk MouseLockOn) and put back after; the game left in front. Not clicked - false, said at most once a
;minute (2026-11-28 review: twice at every look) - with the game not in front, gone to the tray (AutoFarmer's Settings:
;traygame - it would land on the window behind), or another window over it at that point (RcOnGame, as AutoFarmer's
;GameUnderMouse) - looked at again once the pointer's there. what: for the log ("clicked " what)
RcRealClick(px, py, gameWin, what)
	{
	static clickSaidAt := 0
	if (!gameWin || GameInTray || !WinActive("ahk_id " gameWin) || !RcOnGame(px, py, gameWin))
		{
		if (!clickSaidAt || A_TickCount - clickSaidAt >= 60000)
			clickSaidAt := A_TickCount, RcLogMsg("didn't click " what " - the game isn't in front there")
		return false
		}
	MouseGetPos(&rcMx, &rcMy)
	;(your mouse locked meanwhile - Settings.ahk MouseLockOn)
	MouseLockOn("login")
	MouseMove(px, py, 0)
	;(its clicks too, now the pointer's on the game - Settings.ahk MouseLockMoved)
	MouseLockMoved()
	Sleep(120)
	rcClicked := !GameInTray && WinActive("ahk_id " gameWin) && RcOnGame(px, py, gameWin)
	if (rcClicked)
		Click()
	Sleep(120)
	MouseMove(rcMx, rcMy, 0)
	MouseLockOff("login")
	if (rcClicked)
		RcLogMsg("clicked " what " at " px - GameLeft "," py - GameTop)
	else if (!clickSaidAt || A_TickCount - clickSaidAt >= 60000)
		clickSaidAt := A_TickCount, RcLogMsg("didn't click " what " - the game went from the front meanwhile, at " px - GameLeft "," py - GameTop)
	return rcClicked ? true : false
	}

;The OCR slips let through reading the username back: none in a short one, 1 from 6 letters, 2 from 14
RcLineTol(text)
	{
	rcN := StrLen(RegExReplace(text, "\s"))
	return rcN >= 14 ? 2 : rcN >= 6 ? 1 : 0
	}
;Logging in: the log's LOGIN RESPONSE moves on to "select"; "Invalid..." stops for good. Enter not taken - nothing sent to
;the login server 8 s on (the game's log: RcLoginSentAt), the login box still up with nothing over it (RcLoginMem): its OK
;clicked, twice at most, 8 s apart (2026-11-14 10:09 / 10:11: two logins sat a minute with no answer - a minute each before
;the game was closed and started again - the third went through)
RcLoginStep()
	{
	global RcLookAt, RcLoginBad, RcTries, RcNext ; (v1 globals it sets)
	global RcOkClicks, RcOkAt ; (v2-only: the port tools don't know them)
	nowMs := A_TickCount
	if (!RcLoginSentAt && RcOkClicks < 2 && nowMs - RcStateAt > 8000 && nowMs - RcOkAt > 8000)
		{
		RcOkAt := nowMs
		if (V1IsFunc("UpdateGameRect"))
			UpdateGameRect.Call()
		rcOkField := RcLoginMem(&rcOkWhy, &rcOkSeen)
		rcOkBtn := IsObject(rcOkField) ? V1At(rcOkField, "ok") : ""
		;(you using the game meanwhile - perhaps logging in yourself: not clicked. The real mouse on the game in front - never a
		;click posted to it in the background: the game gone behind another window since Enter brought to the front for it
		;only once you've left the PC alone 30 s, as for typing the login in (RcFrontGame - else looked at again 8 s on), and
		;clicked at that next look - its place read with it in front)
		if (IsObject(rcOkBtn) && !(RcGameActive() && UserIdle() < 3000))
			{
			if (!RcGameActive())
				{
				if (UserIdle() > 30000)
					RcFrontGame(V1Try(WinGetID, GameWT()), "the login box's OK button")
				}
			else
				{
				RcOkClicks += 1
				RcLogMsg("nothing sent to the login server " Round((nowMs - RcStateAt) / 1000) " s after the login was typed - clicking the login box's OK (" RcOkClicks " of 2)")
				RcLoginFocus(rcOkBtn, "OK")
				}
			}
		}
	if (nowMs - RcStateAt > 4000 && nowMs - RcLookAt > 2000)
		{
		RcLookAt := nowMs
		if (IsObject(RcFindWord("i)^invalid$", "all")))
			{
			RcMarkBad()
			RcSet("stopped", "the game says the saved login is invalid - it won't be typed again until it's saved again")
			TrayTip("The game turned the saved login down. Save it again with `"Set Wizard101 login...`" in the tray menu.", "Wizard101 bot", 2)
			return false
			}
		}
	if (nowMs - RcStateAt > 60000)
		{
		RcTries += 1
		RcCloseGame()
		RcNext := nowMs + RcBackoff()
		RcSet("gone", "no answer from the login server within a minute - closing the game and trying again later")
		}
	return true
	}

;"Client is out of date": close the game and let the launcher patch it (it needs the login too)
RcOutdated()
	{
	global RcTyped ; (v1 globals it sets)
	if (RcLoginBad || !RcHaveLogin())
		{
		RcSet("stopped", "the game needs patching and there's no usable saved login - start Wizard101 yourself")
		TrayTip("Wizard101 needs patching - start it yourself (or save your login in the tray menu).", "Wizard101 bot", 2)
		return false
		}
	RcCloseGame()
	SplitPath(RcExe, , &binDir)
	SplitPath(binDir, , &gameRoot)
	V1Run("`"" gameRoot "\Wizard101.exe`"", gameRoot)
	if (ErrorLevel)
		{
		RcSet("stopped", "couldn't start the launcher (" gameRoot "\Wizard101.exe) - start Wizard101 yourself")
		return false
		}
	RcTyped := 0
	RcSet("patch", "started the launcher to patch the game")
	return true
	}

;The launcher: fill in the login, press PLAY!, then wait while it patches and starts the game (the
;process check notices the new game, and the log takes it from there)
RcPatchStep()
	{
	static rcPlaySaidAt := 0
	global RcLookAt, RcTyped, RcStateAt ; (v1 globals it sets)
	nowMs := A_TickCount
	if (RcTyped)
		{
		if (RcPid)
			RcSet("select", "the launcher started the game")
		else if (nowMs - RcStateAt > 1200000)
			RcSet("stopped", "the launcher hasn't started the game after 20 minutes - check it yourself")
		return true
		}
	if (nowMs - RcLookAt < 2000)
		return true
	RcLookAt := nowMs
	;(v1: no launcher window - blank)
	launchWin := V1Try(WinGetID, "ahk_exe WizardLauncher.exe")
	if (!launchWin)
		{
		if (nowMs - RcStateAt > 180000)
			RcSet("stopped", "the launcher didn't open - start Wizard101 yourself")
		return true
		}
	userBox := "", passBox := "", playBtn := "", seen := ""
	;(v1's WinGet ControlList: the names a line each - blank when the window's gone; ControlGet / ControlGetText on a control
	;that's gone: blank)
	ctlList := "", ctlNames := V1Try(WinGetControls, "ahk_id " launchWin)
	if (IsObject(ctlNames))
		for ctlName in ctlNames
			ctlList .= (A_Index = 1 ? "" : "`n") ctlName
	Loop Parse, ctlList, "`n"
		{
		ctlVis := V1Try(ControlGetVisible, A_LoopField, "ahk_id " launchWin)
		ctlStyle := V1Try(ControlGetStyle, A_LoopField, "ahk_id " launchWin)
		if (!ctlVis)
			continue
		if (InStr(A_LoopField, "Edit") = 1)
			{
			if (V1IsNum(ctlStyle) && (ctlStyle & 0x20))
				passBox := A_LoopField
			else if (userBox = "")
				userBox := A_LoopField
			continue
			}
		ctlText := V1Try(ControlGetText, A_LoopField, "ahk_id " launchWin)
		if (RegExMatch(ctlText, "i)^\s*(play!?|log\s*in)\s*$"))
			playBtn := A_LoopField
		seen .= A_LoopField " "
		}
	if (passBox = "")
		{
		;Its login boxes show once the page has loaded
		if (nowMs - RcStateAt > 120000)
			{
			RcLogMsg("launcher controls seen: " seen)
			RcSet("stopped", "the launcher is open but its password box wasn't found - log in there yourself")
			TrayTip("The launcher needs you: log in there yourself.", "Wizard101 bot", 2)
			}
		return true
		}
	;(its PLAY! button pressed with the real mouse, the launcher brought to the front for it - never a click posted to a
	;window in the background (TODO.md: declined 2026-11-05). Only once you've left the PC alone 30 s - the launcher would
	;take the focus from what you're typing in - and while the PC's screen is there to bring it up on (RcDeskOk): waited
	;for meanwhile, nothing filled in yet, said once a minute. No PLAY! button found: Enter in its password box - a real
	;key, the launcher in front, after the same wait - not sent to it in the background (2026-11-28 review))
	rcPlayWhy := UserIdle() <= 30000 ? "you've used the PC in the last 30 s" : !RcDeskOk() ? "the PC's screen is locked or its remote session disconnected" : ""
	if (rcPlayWhy = "" && !WinActive("ahk_id " launchWin))
		{
		try WinActivate("ahk_id " launchWin)
		if (!WinWaitActive("ahk_id " launchWin, , 2))
			rcPlayWhy := "Windows wouldn't bring the launcher to the front"
		else
			Sleep(300)
		}
	if (rcPlayWhy = "" && playBtn != "" && !RcLauncherBtn(playBtn, launchWin, &rcPlayX, &rcPlayY))
		rcPlayWhy := "its " playBtn " isn't to be seen on it"
	if (rcPlayWhy != "")
		{
		if (nowMs - rcPlaySaidAt >= 60000)
			rcPlaySaidAt := nowMs, RcLogMsg("launcher: not pressing its " (playBtn = "" ? "Enter" : "PLAY!") " yet (" rcPlayWhy ") - pressed " (playBtn = "" ? "as a real key" : "with the real mouse") " on the launcher in front, never in the background; trying again in a moment")
		return true
		}
	if (!RcCredLoad(&loginUser, &loginPass))
		{
		RcSet("stopped", "the saved login is gone - log in to the launcher yourself")
		return false
		}
	if (userBox != "")
		{
		curUser := V1Try(ControlGetText, userBox, "ahk_id " launchWin)
		if (curUser != loginUser)
			V1Do(ControlSetText, loginUser, userBox, "ahk_id " launchWin)
		}
	;(v1: ErrorLevel 1 when the launcher's control has gone - v2 throws)
	V1Do(ControlSetText, loginPass, passBox, "ahk_id " launchWin)
	loginUser := "", loginPass := ""
	Sleep(300)
	if (playBtn != "")
		{
		;(looked at again right before the click - still in front, the button still where it was and nothing over it: else
		;not pressed, tried again at the next look - the login filled in afresh then)
		if (!WinActive("ahk_id " launchWin) || !RcLauncherBtn(playBtn, launchWin, &rcPlayX, &rcPlayY))
			{
			RcLogMsg("launcher: filled in the login, but it went from the front before its " playBtn " was clicked - trying again in a moment")
			return true
			}
		MouseGetPos(&rcMx, &rcMy)
		MouseMove(rcPlayX, rcPlayY, 0)
		Sleep(150)
		;(the pointer there now: still the launcher's button under it - clicked at the button's own point, not wherever the
		;pointer's been moved to meanwhile: the mouse lock only holds it on the game, not the launcher. 2026-11-28 review)
		rcPlayOk := WinActive("ahk_id " launchWin) && RcOnGame(rcPlayX, rcPlayY, launchWin)
		if (rcPlayOk)
			Click(rcPlayX, rcPlayY)
		Sleep(150)
		MouseMove(rcMx, rcMy, 0)
		if (!rcPlayOk)
			{
			RcLogMsg("launcher: filled in the login, but it went from the front before its " playBtn " was clicked - trying again in a moment")
			return true
			}
		}
	else
		{
		;(the launcher still in front, its password box given the focus, then a real Enter - else not pressed, tried again
		;at the next look)
		try ControlFocus(passBox, "ahk_id " launchWin)
		if (!WinActive("ahk_id " launchWin))
			{
			RcLogMsg("launcher: filled in the login, but it went from the front before Enter was pressed - trying again in a moment")
			return true
			}
		Send("{Enter}")
		}
	RcTyped := 1, RcStateAt := A_TickCount
	RcLogMsg("launcher: filled in the login and pressed " (playBtn = "" ? "Enter" : playBtn) " - it patches, then starts the game")
	return true
	}

;The launcher's button (btn: its control's name) to be clicked with the real mouse: its middle on the screen (atX, atY) and
;true when it's to be seen there - the launcher's own window at that point, nothing over it (RcOnGame's look, on the
;launcher's window). False when it can't be told (the control or the window gone). ControlGetPos: from the launcher's
;client area (v2)
RcLauncherBtn(btn, launchWin, &atX, &atY)
	{
	atX := "", atY := ""
	try
		{
		ControlGetPos(&rcBx, &rcBy, &rcBw, &rcBh, btn, "ahk_id " launchWin)
		WinGetClientPos(&rcWx, &rcWy, , , "ahk_id " launchWin)
		}
	catch
		return false
	if (!V1IsNum(rcBw) || !V1IsNum(rcBh) || rcBw < 4 || rcBh < 4)
		return false
	atX := rcWx + rcBx + rcBw // 2, atY := rcWy + rcBy + rcBh // 2
	return RcOnGame(atX, atY, launchWin) ? true : false
	}

;Closes the game (and makes sure it's gone)
RcCloseGame()
	{
	global ErrorLevel, RcPid ; (v1 globals it sets)
	;(the picked client only - Carry.ahk GamePid: another Wizard101 running beside it is never closed. The picked one gone
	;and the game the bot started itself not the main yet - RcOwnGame: that one)
	rcOwn := RcOwnGame()
	rcProc := rcOwn ? RcPid : GamePid() ? GamePid() : GameExe
	;(v1: no window - nothing; v2 throws)
	try WinClose(rcOwn ? "ahk_exe " GameExe " ahk_pid " RcPid : GameWT())
	ErrorLevel := ProcessWaitClose(rcProc, 15)
	if (ErrorLevel)
		{
		ErrorLevel := ProcessClose(rcProc)
		;(a hung game takes a moment to go even when forced)
		ErrorLevel := ProcessWaitClose(rcProc, 10)
		}
	RcPid := 0
	}

;The game the bot started itself (RcLaunchClient: RcPid) running while the client picked to play (Alt+M - Carry.ahk GamePid)
;is gone: the new one is the main once its window is up (Carry.ahk MainTick) - till then it's the game being logged in
RcOwnGame()
	{
	rcPicked := GamePid()
	return (RcPid && rcPicked && rcPicked != RcPid && !ProcessExist(rcPicked) && ProcessExist(RcPid)) ? 1 : 0
	}

;1 another Wizard101 is open beside the one being got back online (its windows - Carry.ahk CarryGameWins - of more than
;one process): both write the one WizardClient.log, so a line in it may be the other's
RcOtherClients()
	{
	if (!V1IsFunc("CarryGameWins"))
		return 0
	rcFirst := 0
	for i, w in CarryGameWins.Call()
		{
		if (!rcFirst)
			rcFirst := w.pid
		else if (w.pid != rcFirst)
			return 1
		}
	return 0
	}

;1 a game message box (msg: its words, as the game's log has them) is up on this game's window - not another Wizard101's
;beside it, both writing the one log (RcOtherClients) - when the game's memory can't say (RcLoginMem memOk 0): any of its
;three longest words (5 letters or more) read by OCR in the middle of this game's window, on it and not on a window over it
;(RcFindWord). Not the login box's own words - "Password", "Account" are on its labels, under any box. 0 none of them read
;there (another's box, this game behind another window, OCR not working), or no such word in it. 0 too when no client's
;picked to be this game - Carry.ahk GamePid 0 (no Alt+M, carry mode off - as a restart of carry's main leaves it) - or the
;picked one isn't the game being logged in (RcPid: the picked one gone, RcOwnGame): GameWT is then any Wizard101's window,
;the topmost - the other's box read on the other's window and passed (2026-11-28 review), its RcFail closing that one -
;RcCloseGame's GameWT the same window. RcPid itself no proof then: GameRunning's any Wizard101 (ReconnectCheck) may be the
;other's. So left to RcLoginStep - a minute with no answer
RcBoxOnGame(msg)
	{
	if (!RcPid || GamePid() != RcPid)
		return 0
	rcSeen := Map(), rcLines := "", rcPos := 1
	while (rcAt := RegExMatch(msg, "[A-Za-z]{5,}", &rcM, rcPos))
		{
		rcPos := rcAt + rcM.Len
		rcWord := StrLower(rcM[0])
		if (rcSeen.Has(rcWord) || RegExMatch(rcWord, "^(account|password|username|login|logging|remember|create|forgot|upgrade)$"))
			continue
		rcSeen[rcWord] := 1
		rcLines .= (rcLines = "" ? "" : "`n") StrLen(rcWord) "`t" rcWord
		}
	if (rcLines = "")
		return 0
	rcPat := ""
	Loop Parse, Sort(rcLines, "N R"), "`n"
		{
		if (A_Index > 3)
			break
		rcPat .= (rcPat = "" ? "" : "|") SubStr(A_LoopField, InStr(A_LoopField, "`t") + 1)
		}
	if (V1IsFunc("UpdateGameRect"))
		UpdateGameRect.Call()
	return IsObject(RcFindWord("i)^\W*(" rcPat ")\W*$", "box")) ? 1 : 0
	}

;Brings the game (gameWin: its window) to the front for a click of the real mouse on it - as a player would; never a click
;posted to its window in the background instead (TODO.md: declined 2026-11-05). Windows sometimes won't hand over the focus
;(e.g. to Windows' own hidden input window): then a real click on the game's title bar, which always brings it up and does
;nothing in the game. True once the game's in front (waited for a moment to draw, its place read again - UpdateGameRect).
;False - nothing clicked - when it isn't: the PC's screen not there to bring it up on (locked, or its Remote Desktop session
;disconnected - RcDeskOk), Wizard101 gone to the tray (AutoFarmer's Settings: traygame), or Windows not bringing it up;
;said at most once a minute (what: the click it's for, "couldn't bring the game to the front to click " what), and the
;callers try again at a later look. (2026-11-26: "couldn't bring the game to the front" 8 times in 12 minutes, the same
;each time)
RcFrontGame(gameWin, what)
	{
	static failSaidAt := 0
	if (!gameWin)
		return false
	if (WinActive("ahk_id " gameWin))
		return true
	rcWhy := GameInTray ? "Wizard101 is in the tray" : !RcDeskOk() ? "the PC's screen is locked or its remote session disconnected" : ""
	if (rcWhy = "")
		{
		MouseGetPos(&rcMx, &rcMy)
		try WinActivate("ahk_id " gameWin)
		rcUp := WinWaitActive("ahk_id " gameWin, , 2)
		if (!rcUp)
			{
			;(v1: the window gone meanwhile - its place blank, and the sums with it blank: not >= 12; v2's WinGetPos unsets its
			;output variables before it throws - the blanks are set in the catch)
			try WinGetPos(&winX, &winY, &winW, , "ahk_id " gameWin)
			catch
				winX := "", winY := "", winW := ""
			barX := V1Add(winX, V1FloorDiv(winW, 2)), barY := V1Add(winY, V1FloorDiv(V1Sub(GameTop, winY), 2))
			;(only on the game's own title bar, nothing over it there - RcOnGame. Before, a title bar looked at but covered
			;let the click on as though the game had come up: now it's in front, or nothing's clicked)
			if (V1Ge(V1Sub(GameTop, winY), 12) && RcOnGame(barX, barY, gameWin))
				{
				;(Settings.ahk MouseLockOn - it only locks with the game in front, so not for this click)
				MouseLockOn("login")
				MouseMove(barX, barY, 0)
				Click()
				MouseLockOff("login")
				rcUp := WinWaitActive("ahk_id " gameWin, , 2)
				}
			MouseMove(rcMx, rcMy, 0)
			}
		if (!rcUp || !WinActive("ahk_id " gameWin))
			rcWhy := "Windows wouldn't bring it up"
		}
	if (rcWhy != "")
		{
		if (!failSaidAt || A_TickCount - failSaidAt >= 60000)
			failSaidAt := A_TickCount, RcLogMsg("couldn't bring the game to the front to click " what " (" rcWhy ") - nothing clicked in the background; trying again later")
		return false
		}
	Sleep(700)
	if (V1IsFunc("UpdateGameRect"))
		UpdateGameRect.Call()
	return true
	}

;Brings the game to the front (if it isn't - RcFrontGame), finds the word there again and clicks it with the real
;mouse - your mouse movements held off meanwhile - then gives the focus and the mouse back. False if
;the game couldn't be brought up, the word isn't there, or the game wasn't in front with nothing over it there by the click
RcFrontClick(pattern, area, what, fuzzy := "")
	{
	static goneSaidAt := 0
	global RcClickAt, RcFrontOk ; (v1 globals it sets)
	;(v1: no window - blank)
	gameWin := V1Try(WinGetID, GameWT())
	if (!gameWin)
		return false
	RcClickAt := A_TickCount, RcFrontOk := 0
	prevWin := V1Try(WinGetID, "A")
	MouseGetPos(&mouseX, &mouseY)
	if (!RcFrontGame(gameWin, what))
		return false
	RcFrontOk := 1
	btn := RcFindWord(pattern, area, fuzzy)
	;(the game still in front once the word's been read, and its own window at the word - nothing over it there, as
	;RcRealClick and AutoFarmer's GameUnderMouse: looked at before the pointer's moved there, and again right before the
	;click. Else not clicked - not said clicked, no try counted, said why: 2026-11-28 review - you back in your window
	;meanwhile, Alt+Tab, or a toast over it there, and the click landed there)
	rcGone := 0
	if (IsObject(btn) && (GameInTray || !WinActive("ahk_id " gameWin) || !RcOnGame(btn.x, btn.y, gameWin)))
		btn := "", rcGone := 1
	if (IsObject(btn))
		{
		;(your mouse locked meanwhile - Settings.ahk MouseLockOn)
		MouseLockOn("login")
		MouseMove(btn.x, btn.y, 0)
		;(its clicks too, now the pointer's on the game - Settings.ahk MouseLockMoved)
		MouseLockMoved()
		Sleep(150)
		;(Wizard101 gone to the tray meanwhile - AutoFarmer's Settings: traygame - or from the front, or a window over it at
		;the word: not clicked, it would land on the window behind)
		if (GameInTray || !WinActive("ahk_id " gameWin) || !RcOnGame(btn.x, btn.y, gameWin))
			btn := "", rcGone := 1
		else
			Click()
		Sleep(150)
		MouseLockOff("login")
		}
	if (rcGone && (!goneSaidAt || A_TickCount - goneSaidAt >= 60000))
		goneSaidAt := A_TickCount, RcLogMsg("didn't click " what " - the game went from the front, or a window came over it there, before the click (said at most once a minute)")
	;(the focus back to your window - not when you've left the PC, nothing touched for 5 minutes: the game stays in front,
	;else the bot can't walk and the game logs out for inactivity again)
	if (prevWin && prevWin != gameWin && UserIdle() < 300000)
		{
		Sleep(200)
		MouseMove(mouseX, mouseY, 0)
		try WinActivate("ahk_id " prevWin)
		}
	if (IsObject(btn))
		RcLogMsg("clicked " what " at " btn.x - GameLeft "," btn.y - GameTop (prevWin != gameWin ? " (brought the game to the front for it)" : ""))
	return IsObject(btn)
	}

RcGameActive()
	{
	return WinActive(GameWT())
	}

;Windows' input desktop open to the bot - a screen there to bring the game up on, read and click: not while the PC is locked
;or its Remote Desktop session is disconnected (2026-11-26 18:51-19:03, the session disconnected: "couldn't bring the game
;to the front to click RECONNECT" every 2 minutes, 0 words read, nothing it could do till the session came back). Said once
;when it goes and once when it's back
RcDeskOk()
	{
	static gone := 0
	;(DESKTOP_SWITCHDESKTOP)
	rcDesk := DllCall("OpenInputDesktop", "UInt", 0, "Int", 0, "UInt", 0x0100, "Ptr")
	if (rcDesk)
		DllCall("CloseDesktop", "Ptr", rcDesk)
	if (!rcDesk && !gone)
		gone := 1, RcLogMsg("the PC's screen is locked or its remote session disconnected - not bringing the game to the front till it's back")
	else if (rcDesk && gone)
		gone := 0, RcLogMsg("the PC's screen is back")
	return rcDesk ? 1 : 0
	}

;Is that screen point on the game window itself (not on another window over it)?
RcOnGame(px, py, gameWin)
	{
	hitWin := DllCall("WindowFromPoint", "Int64", (py << 32) | (px & 0xFFFFFFFF), "Ptr")
	return hitWin && DllCall("GetAncestor", "Ptr", hitWin, "UInt", 2, "Ptr") = gameWin
	}

;Screen {x, y, text} of the middle of the first word on screen matching pattern, read by OCR in an
;area of the game: "box" (the middle, where the disconnect box is), "low" (the bottom half) or "all".
;With fuzzy (e.g. "RECONNECT"), a word OCR got slightly wrong counts too - a letter or two off, 0 for
;O and the like, or split in two - but never QUIT. lineMax: only a word on a line of at most that many words (0 any) - a
;label, not the same word in a message
RcFindWord(pattern, area, fuzzy := "", lineMax := 0)
	{
	global RcFindInfo ; (v1 globals it sets)
	;(v1: UiScale not set - blank - isn't > 0)
	uiS := V1Gt(UiScale, 0) ? UiScale : 1
	midX := GameLeft + GameW // 2, midY := GameTop + GameH // 2
	if (area = "box")
		ax := midX - Round(450 * uiS), ay := midY - Round(220 * uiS), aw := Round(900 * uiS), ah := Round(440 * uiS)
	else if (area = "low")
		ax := GameLeft, ay := midY, aw := GameW, ah := GameH - GameH // 2
	else
		ax := GameLeft, ay := GameTop, aw := GameW, ah := GameH
	;Keep it inside the game
	if (ax < GameLeft)
		aw -= GameLeft - ax, ax := GameLeft
	if (ay < GameTop)
		ah -= GameTop - ay, ay := GameTop
	aw := (ax + aw > GameLeft + GameW) ? GameLeft + GameW - ax : aw
	ah := (ay + ah > GameTop + GameH) ? GameTop + GameH - ay : ah
	if (aw < 20 || ah < 20)
		return ""
	;Only words on the game itself: OCR reads the screen, and another window over the game could show
	;the same word
	;(v1: no window - blank)
	gameWin := V1Try(WinGetID, GameWT())
	if (!gameWin)
		return ""
	;For the log if it isn't found: how many words it read, and what window is over the middle
	hitWin := DllCall("GetAncestor", "Ptr", DllCall("WindowFromPoint", "Int64", (midY << 32) | (midX & 0xFFFFFFFF), "Ptr"), "UInt", 2, "Ptr")
	hitExe := V1Try(WinGetProcessName, "ahk_id " hitWin)
	hitClass := V1Try(WinGetClass, "ahk_id " hitWin)
	wordCount := 0, wordsSeen := "", loginSeen := 0
	for each, zoom in [1, 2]
		{
		OcrRect(ax, ay, aw, ah, "en", zoom, &ocrLines)
		if (ErrorLevel || !IsObject(ocrLines))
			continue
		for i, ocrLine in ocrLines
			for j, ocrWord in ocrLine.words
				{
				wordCount += 1
				;(a login box's label - "Account:", "PASSWORD:", read badly too ("Accmna:", "PASSWQD:"): its words aren't
				;logged - the Account field's username among them. 2026-11-27 review: they went into debug.log, and from there
				;to bug reports and the Network tab)
				if (!loginSeen && (RegExMatch(Trim(ocrWord.text), "i)^(acc\w*|pass\w{2,}):?$") || RcLooksLike(ocrWord.text, "PASSWORD") || RcLooksLike(ocrWord.text, "ACCOUNT")))
					loginSeen := 1
				if (lineMax && ocrLine.words.Length > lineMax)
					continue
				if (zoom = 1 && wordCount <= 30)
					wordsSeen .= (wordsSeen = "" ? "" : " ") ocrWord.text
				wx := ocrWord.x + ocrWord.w // 2, wy := ocrWord.y + ocrWord.h // 2
				found := RegExMatch(Trim(ocrWord.text), pattern) || RcLooksLike(ocrWord.text, fuzzy)
				;Split in two ("RECON NECT"): both halves together
				if (!found && fuzzy != "" && j < ocrLine.words.Length)
					{
					nextWord := ocrLine.words[j + 1]
					if (RcLooksLike(ocrWord.text nextWord.text, fuzzy))
						found := true, wx := (ocrWord.x + nextWord.x + nextWord.w) // 2
					}
				if (found && RcOnGame(wx, wy, gameWin))
					return V1Obj({x: wx, y: wy, text: ocrWord.text, left: ocrWord.x, top: ocrWord.y, w: ocrWord.w, h: ocrWord.h})
				}
		}
	RcFindInfo := wordCount " words read there (" (loginSeen ? "a login box's - not logged" : SubStr(wordsSeen, 1, 200)) "), over the middle: " (hitWin = gameWin ? "the game" : (hitClass = "" ? "an unknown window" : hitClass) (hitExe = "" ? "" : " (" hitExe ")"))
	return ""
	}

;Is an OCR'd word close enough to want (a word in capitals)? Letters only, digits OCR often swaps in
;for letters turned back, then at most 1 letter off (2 for words of 7 or more). Never QUIT
RcLooksLike(word, want)
	{
	if (want = "")
		return false
	word := StrUpper(word)
	word := RegExReplace(StrReplace(StrReplace(StrReplace(StrReplace(StrReplace(word, "0", "O"), "1", "I"), "5", "S"), "8", "B"), "|", "I"), "[^A-Z]")
	if (word = "" || word = "QUIT" || Abs(StrLen(word) - StrLen(want)) > 1)
		return false
	return RcEditDistance(word, want) <= (StrLen(want) >= 7 ? 2 : 1)
	}

;How many single-letter changes (add, drop or swap one) turn a into b
RcEditDistance(a, b)
	{
	lenB := StrLen(b), prevRow := []
	;(each item the next one: v2's Array grows by Push)
	Loop lenB + 1
		prevRow.Push(A_Index - 1)
	Loop Parse, a
		{
		row := [A_Index]
		charA := A_LoopField
		Loop lenB
			row.Push(Min(prevRow[A_Index + 1] + 1, row[A_Index] + 1, prevRow[A_Index] + (charA == SubStr(b, A_Index, 1) ? 0 : 1)))
		prevRow := row
		}
	return prevRow[lenB + 1]
	}

;Types text into a window as WM_CHAR messages (backspaces first: clears the box it goes into). False - and nothing more
;sent - at the first that isn't taken within a second (the window gone, or the game not answering): a password with letters
;missing is never sent on (2026-11-27 review: failures were let by, and Enter pressed after them - RcStartStep stops then)
RcChars(win, text, backspaces := 0)
	{
	global ErrorLevel ; (v1 globals it sets)
	;(v1: ErrorLevel the reply, FAIL when the window has gone - v2 throws, also when it times out)
	Loop backspaces
		{
		try ErrorLevel := SendMessage(0x102, 8, 0, , "ahk_id " win, , , , 1000)
		catch
			{
			ErrorLevel := "FAIL"
			return false
			}
		}
	Loop Parse, text
		{
		try ErrorLevel := SendMessage(0x102, Ord(A_LoopField), 0, , "ahk_id " win, , , , 1000)
		catch
			{
			ErrorLevel := "FAIL"
			return false
			}
		Sleep(15)
		}
	return true
	}

;Where the game is: the running one's path, else the last known one, else the usual install folder
RcFindClient()
	{
	;(v1: no game window - blank)
	exePath := V1Try(WinGetProcessPath, GameWT())
	if (exePath != "")
		return exePath
	if (RcExe != "")
		return RcExe
	progData := EnvGet("ProgramData")
	return (progData = "" ? "C:\ProgramData" : progData) "\KingsIsle Entertainment\Wizard101\Bin\" GameExe
	}

RcSetClient(exePath)
	{
	global RcExe, RcLog ; (v1 globals it sets)
	RcExe := exePath
	SplitPath(exePath, , &binDir)
	RcLog := binDir "\WizardClient.log"
	}

RcSet(newState, why := "")
	{
	global RcState, RcStateAt, RcNote, RcPeeks, RcPeekAt ; (v1 globals it sets)
	global RcBoxUpAt, RcLoginTests, RcBoxClicks, RcBoxFound, RcBgWait ; (v2-only: the port tools don't know them)
	global RcLoginSentAt, RcOkClicks, RcOkAt ; (v2-only: the port tools don't know them)
	RcState := newState, RcStateAt := A_TickCount, RcNote := 0, RcPeeks := 0, RcPeekAt := 0
	;(a login typed: whether it went to the login server, and the OK clicks, afresh - RcLoginStep)
	if (newState = "login")
		RcLoginSentAt := 0, RcOkClicks := 0, RcOkAt := 0
	;(a login about to be typed: its waits and tries afresh - RcStartStep. RcAtLoginBox / RcLoginBoxCheck say when the
	;login box was found up, after this)
	if (newState = "start")
		RcBoxUpAt := 0, RcLoginTests := 0, RcBoxClicks := 0, RcBoxFound := 0, RcBgWait := 0
	if (why != "")
		RcLogMsg(why)
	;(stopped: it needs you - to Discord too, if alerts are set up: Alerts.ahk)
	if (newState = "stopped" && !RcScanning && V1IsFunc("AlertSend"))
		AlertSend.Call("reconnect", "can't get back into the game", why)
	if (newState = "")
		RcStatus("online")
	}

RcLogMsg(text)
	{
	if (!RcScanning && V1IsFunc("DebugLog"))
		DebugLog.Call("Reconnect: " text)
	}

RcStatus(text)
	{
	static lastText := ""
	if (RcScanning || text = lastText)
		return
	lastText := text
	A_IconTip := "Wizard101 bot " BotVersion() ": " SubStr(text, 1, 100)
	}

;Wizard101 back from the tray (AutoFarmer's GameTrayForget - its Settings: traygame): the bot was off meanwhile, so what
;Reconnect times - a disconnect box's first minute, its looks and peeks - starts afresh (none ran on while it was hidden)
RcAfterTray()
	{
	global RcStateAt, RcLookAt, RcPeekAt ; (v1 globals it sets)
	if (RcState != "" && RcState != "stopped")
		RcStateAt := A_TickCount
	RcLookAt := 0, RcPeekAt := 0
	}

;Tray menu: switches auto-reconnect on and off
ReconnectToggle()
	{
	global RcOn, RcState, RcTries, RcNext, RcNoRelaunch ; (v1 globals it sets)
	RcOn := !RcOn
	if (RcOn)
		{
		RcState := "", RcTries := 0, RcNext := 0, RcNoRelaunch := 0
		A_TrayMenu.Check("Auto-reconnect on/off")
		}
	else
		A_TrayMenu.Uncheck("Auto-reconnect on/off")
	RcLogMsg("auto-reconnect " (RcOn ? "on" : "off"))
	TrayTip("Auto-reconnect " (RcOn ? "on" : "off"), "Wizard101 bot", 1)
	}

;Tray menu: asks for the Wizard101 login and keeps it in Windows Credential Manager
ReconnectSetLogin()
	{
	global ErrorLevel ; (v1 globals it sets)
	if (V1IsFunc("ReleaseKeys"))
		ReleaseKeys.Call()
	;(v1: no such value - blank)
	rememberedUser := RegRead("HKCU\Software\KingsIsle\Wizard101", "UserName", "")
	IB := InputBox("Your Wizard101 username.`nUsed only to log back in if the game closes.", "Wizard101 login", "w380 h160", rememberedUser), loginUser := IB.Value, ErrorLevel := IB.Result="OK" ? 0 : IB.Result="CANCEL" ? 1 : IB.Result="Timeout" ? 2 : "ERROR"
	if (ErrorLevel || Trim(loginUser) = "")
		return
	IB := InputBox("Password for " Trim(loginUser) ".`nKept encrypted in Windows Credential Manager as `"" RcCredTarget "`".", "Wizard101 login", "Password w380 h160"), loginPass := IB.Value, ErrorLevel := IB.Result="OK" ? 0 : IB.Result="CANCEL" ? 1 : IB.Result="Timeout" ? 2 : "ERROR"
	if (ErrorLevel || loginPass = "")
		return
	saved := RcCredSave(Trim(loginUser), loginPass)
	loginPass := ""
	if (saved)
		{
		RcLoginSaved()
		MsgBox("Saved. If Wizard101 closes, the bot can start it and log back in.`n`n(To remove it: Windows Credential Manager > Windows Credentials > " RcCredTarget ")", "Wizard101 bot", "64 T15")
		}
	else
		MsgBox("Couldn't save the login in Windows Credential Manager (error " A_LastError ").", "Wizard101 bot", 16)
	}

;A login just saved (ReconnectSetLogin): a new login - the game's turning the old one down forgotten - and, stopped for
;want of a usable one (at a login box: RcAtLoginBox, RcLoginHelp...), back to watching, so the login box is logged in at
;once you've left the PC alone a minute (RcLoginBoxCheck)
RcLoginSaved()
	{
	global RcLoginBad, RcBoxSaid ; (v1 globals it sets)
	RcLoginBad := 0, RcBoxSaid := 0
	try IniDelete(A_ScriptDir "\dashboard.ini", "reconnect", "badlogin")
	RcLogMsg("login saved (in Windows Credential Manager)")
	if (RcState = "stopped")
		RcSet("", "a login saved - the game's login box, if it's at one, logged in once you've left the PC alone a minute")
	}

;The saved login turned down by the game: never typed again until it's saved again - kept in dashboard.ini [reconnect]
;badlogin as the login's stamp (RcCredStamp), so a restart of the bot doesn't forget it (2026-11-13 review: a login box
;found up after a restart would have had it typed again)
RcMarkBad()
	{
	global RcLoginBad ; (v1 globals it sets)
	RcLoginBad := 1
	rcStamp := RcCredStamp()
	if (rcStamp != "")
		try IniWrite(rcStamp, A_ScriptDir "\dashboard.ini", "reconnect", "badlogin")
	}

;1 the saved login is the one the game turned down (dashboard.ini [reconnect] badlogin is its stamp), else 0
RcBadStored()
	{
	rcStamp := RcCredStamp()
	if (rcStamp = "")
		return 0
	try rcBadStamp := IniRead(A_ScriptDir "\dashboard.ini", "reconnect", "badlogin", "")
	catch
		rcBadStamp := ""
	return (rcBadStamp != "" && rcBadStamp = rcStamp) ? 1 : 0
	}

;When the saved login was last saved - Credential Manager's LastWritten (a FILETIME, as "high.low"); "" none. Saved again,
;it's a new login (RcMarkBad's mark no longer its). Nothing of the login itself read
RcCredStamp()
	{
	credPtr := 0
	targetW := Buffer((StrLen(RcCredTarget) + 1) * 2, 0), StrPut(RcCredTarget, targetW.Ptr, "UTF-16")
	if (!DllCall("Advapi32\CredReadW", "Ptr", targetW.Ptr, "UInt", 1, "UInt", 0, "Ptr*", &credPtr) || !credPtr)
		return ""
	is64 := (A_PtrSize = 8)
	;(CREDENTIALW.LastWritten: after Flags, Type, TargetName, Comment)
	rcLw := is64 ? 24 : 16
	rcStamp := NumGet(credPtr + 0, rcLw + 4, "UInt") "." NumGet(credPtr + 0, rcLw, "UInt")
	blobSize := NumGet(credPtr + 0, is64 ? 32 : 24, "UInt")
	blobPtr := NumGet(credPtr + 0, is64 ? 40 : 28, "Ptr")
	if (blobPtr && blobSize)
		DllCall("RtlZeroMemory", "Ptr", blobPtr, "Ptr", blobSize)
	DllCall("Advapi32\CredFree", "Ptr", credPtr)
	return rcStamp
	}

;Is there a saved login?
RcHaveLogin()
	{
	found := RcCredLoad(&loginUser, &loginPass)
	loginUser := "", loginPass := ""
	return found
	}

;Windows Credential Manager (CredWriteW / CredReadW): a "generic" credential named RcCredTarget.
;CREDENTIALW offsets differ between 32- and 64-bit AutoHotkey
RcCredSave(user, pass)
	{
	is64 := (A_PtrSize = 8)
	targetW := Buffer((StrLen(RcCredTarget) + 1) * 2, 0), StrPut(RcCredTarget, targetW.Ptr, "UTF-16")
	userW := Buffer((StrLen(user) + 1) * 2, 0), StrPut(user, userW.Ptr, "UTF-16")
	blobSize := StrLen(pass) * 2
	blob := Buffer(blobSize + 2, 0), StrPut(pass, blob.Ptr, "UTF-16")
	cred := Buffer(is64 ? 80 : 52, 0)
	NumPut("UInt", 1, cred, 4)                          ;Type: CRED_TYPE_GENERIC
	NumPut("Ptr", targetW.Ptr, cred, 8)                    ;TargetName
	NumPut("UInt", blobSize, cred, is64 ? 32 : 24)      ;CredentialBlobSize
	NumPut("Ptr", blob.Ptr, cred, is64 ? 40 : 28)          ;CredentialBlob
	NumPut("UInt", 2, cred, is64 ? 48 : 32)             ;Persist: CRED_PERSIST_LOCAL_MACHINE
	NumPut("Ptr", userW.Ptr, cred, is64 ? 72 : 48)         ;UserName
	saved := DllCall("Advapi32\CredWriteW", "Ptr", cred.Ptr, "UInt", 0)
	DllCall("RtlZeroMemory", "Ptr", blob.Ptr, "Ptr", blobSize + 2)
	return saved
	}

RcCredLoad(&user, &pass)
	{
	user := "", pass := "", credPtr := 0
	is64 := (A_PtrSize = 8)
	targetW := Buffer((StrLen(RcCredTarget) + 1) * 2, 0), StrPut(RcCredTarget, targetW.Ptr, "UTF-16")
	if (!DllCall("Advapi32\CredReadW", "Ptr", targetW.Ptr, "UInt", 1, "UInt", 0, "Ptr*", &credPtr) || !credPtr)
		return false
	blobSize := NumGet(credPtr + 0, is64 ? 32 : 24, "UInt")
	blobPtr := NumGet(credPtr + 0, is64 ? 40 : 28, "Ptr")
	userPtr := NumGet(credPtr + 0, is64 ? 72 : 48, "Ptr")
	if (blobPtr && blobSize)
		pass := StrGet(blobPtr, blobSize // 2, "UTF-16")
	if (userPtr)
		user := StrGet(userPtr, "UTF-16")
	if (blobPtr && blobSize)
		DllCall("RtlZeroMemory", "Ptr", blobPtr, "Ptr", blobSize)
	DllCall("Advapi32\CredFree", "Ptr", credPtr)
	return (user != "" && pass != "")
	}

;(v2 port, CONVENTIONS.md "Blank start": v1 started every variable blank; v2 leaves it unset and throws on
;reading it. The entry script calls this first thing: this file's globals start blank, as in v1)
ReconnectBlank()
	{
	global RcOn := "", RcLog := "", RcPos := "", RcPid := "", RcExe := "", RcState := "", RcStateAt := "", RcMsg := "", RcTries := "", RcNext := ""
	global RcLookAt := "", RcCheckAt := "", RcProcAt := "", RcClickAt := "", RcCharAt := "", RcPlayTries := ""
	global RcNoRelaunch := "", RcLoginBad := "", RcNote := "", RcScanning := "", RcTyped := "", RcCredTarget := "", RcHead := "", RcPeekAt := ""
	global RcPeeks := "", RcFrontOk := "", RcFindInfo := "", RcLoadAt := "", RcLastLineAt := "", RcHungAsked := "", RcHungCount := ""
	global RcHungFirstAt := "", RcBackAt := "", RcCharSelAt := "", RcMaintAt := "", RcMaintAsked := ""
	global RcLoggedIn := "", RcPidAt := "", RcBoxLookAt := "", RcBoxSaid := ""
	global RcBoxUpAt := "", RcLoginTests := "", RcBoxClicks := "", RcBoxFound := "", RcBgWait := "", RcPwLookAt := ""
	global RcLoginSentAt := "", RcOkClicks := "", RcOkAt := "", RcCutTyped := "", RcOffRead := "", RcOffAt := ""
	}
