#Warn Unreachable, Off
#Requires AutoHotkey v2.0
; Setup.ahk - gets a PC ready to run the Wizard101 bot. Compiled to Setup.exe by build.ps1; it sits next to
; AutoFarmer\ and AutoQuester\. AutoHotkey v2 (ported from v1.1).
;
; Each part shows whether it's there already; the ones that are missing are ticked. Install does the ticked
; ones, in order, writing what happens in the log below:
;   Version           (the list above the parts) this folder's own version - or any release on GitHub (the repo is
;                     public: no token needed), downloaded and put in first: into your Programs folder when "Install
;                     to your Programs folder" is ticked (Setup then starts again from there, as below), else into this
;                     folder in place of its own, as an update does - settings, learned cards and routes kept. One
;                     older than what's there is asked about first, and that install's updating by itself switched
;                     off (autoupdate:0 - it would put the newest back within minutes; picking the latest again puts
;                     it back). Never into a git checkout (git checkout <tag>). A pre-release (alpha-v1: the 2018
;                     original, AutoHotkey v1.1, no exes) and the first few (v0.02-v0.06, before the Wiz-Maxxing.exe
;                     launcher) are only downloaded and unpacked in your Downloads folder
;   Install to your Programs folder   %LOCALAPPDATA%\Programs\Wiz-Maxxing (yours, no admin - the updater keeps
;                     working): the bot (and the watcher) closed, this folder copied there - over an install that's
;                     there already as an update does, its settings, learned cards and routes kept - then Setup
;                     starts from there and goes; that one does the rest of what was ticked (the shortcuts, Start
;                     menu, PATH and watcher now point there) and offers the download - the unpacked folder and the
;                     Wiz-Maxxing zip(s) beside it - to the Recycle Bin. Not for a git checkout.
;                     "Update your install in place" instead when your install is somewhere else (the folder the Start
;                     menu, desktop shortcut, watcher or Run box start, the bot has run there - SuOtherInstall): this
;                     version copied over that one the same way, its settings, learned cards and routes kept, and Setup
;                     goes on from there. Those shortcuts are then never ticked to point here by themselves - this
;                     folder would be the one you start, with none of your data (2026-11-21); tick them yourself for that.
;                     Of two such installs the one the bot ran last; your install's own data stays in use unless you
;                     say this folder's is yours (the bot ran here after it). Run from your install itself (what those
;                     start, the bot's run there - SuStartedHere) or with your install where Setup can't copy over (a
;                     git checkout...): never ticked by itself - nothing moves, no separate copy nothing starts
;   Python 3          the vision helper (card and badge matching) runs on it. winget installs it for you
;                     only (no admin); without winget, the installer from python.org
;   numpy and Pillow  the Python packages the vision helper uses (pip), then checked by importing them;
;                     katsuba too, as a spare reader of the game's zone files for the zone map (optional:
;                     the helper reads them itself)
;   Unblock files     Windows marks files that came from the internet and warns about every exe; this
;                     takes the mark off the bot's files
;   Start menu        a Wiz-Maxxing folder: Wiz-Maxxing (the bot), Wiz-Maxxing Setup, Stats reader, Quest walker only
;   Desktop shortcut  "Wiz-Maxxing" -> Wiz-Maxxing.exe (it starts AutoFarmer\Autofarmer.exe)
;   Run box and PATH  this folder on your PATH (type Wiz-Maxxing in a terminal) and Wiz-Maxxing.exe in "App
;                     Paths" (type Wiz-Maxxing in Win+R) - yours only, no admin
;   Cheat Engine speedhack  (optional, never ticked by itself - risky: KingsIsle may notice) the speedhack the bot's
;                     Settings switch on: Cheat Engine installed if it isn't (its installer from cheatengine.org,
;                     opened for you to click through - never silently: that takes the other programs it recommends),
;                     and the bot's script (CheatEngine\wiz-maxxing.lua) put in its autorun folder (Program Files: asks
;                     for admin) - Cheat Engine then attaches to Wizard101 by itself and the bot's two keys set the
;                     speed (of the Wizard101 window in front, the one the bot walks). Then, if you say so, the
;                     bot's speedhack setting on: the bot starts Cheat Engine
;   AutoHotkey v2     only to change the scripts and rebuild the exes (build.cmd); its installer run (asks for admin)
;                     only when Windows finds a valid signature on it and you've seen whose - else autohotkey.com opens
;   Git               only to get updates with git pull; asks for admin
;   GitHub updates    a read-only GitHub token, so Wiz-Maxxing can check for and download new versions when you
;                     open it (the repo is private): the token page opens, you paste the token, it's tested and
;                     kept in Windows Credential Manager (Updater.ahk)
;(v1's #NoEnv and SetBatchLines, -1: what v2 does anyway)
#SingleInstance force
V1Start(), SetupBlank(), UpdaterBlank() ; (v2 port: v1 started every variable blank - CONVENTIONS.md "Blank start")
SetWorkingDir(A_ScriptDir)

global SuLog, SuPyS, SuPkS, SuUnS, SuShS, SuAhS, SuGiS, SuPy, SuPk, SuUn, SuSh, SuAh, SuGi, SuGo, SuStart, SuSm, SuSmS, SuUp, SuUpS, SuPa, SuPaS
global SuWa, SuWaS, SuIn, SuInS, SuCe, SuCeS
;(the Version list: its items' releases - "" for this folder's own - every release found on GitHub, and why not)
global SuVer, SuVerS, SuVerList, SuRels, SuRelsErr
global SuLogHwnd := 0, SuBusy := 0
;(started again from the Programs folder after the copy: the folder it was in, the parts still to do, the old
;Setup's pid - /moved <folder> /do <py,pk,...> /oldpid <pid>)
global SuMovedFrom := "", SuMovedDo := "", SuMovedPid := 0, SuMovedSaved := ""
for suI, suA in A_Args
	{
	;(v1: A_Args[i] past the last one - blank; v2 throws. A blank or text + 0 - blank)
	if (suA = "/moved")
		SuMovedFrom := RTrim(V1At(A_Args, suI + 1), "\")
	else if (suA = "/saved")
		SuMovedSaved := V1At(A_Args, suI + 1)
	else if (suA = "/do")
		SuMovedDo := V1At(A_Args, suI + 1)
	else if (suA = "/oldpid")
		SuMovedPid := V1Add(V1At(A_Args, suI + 1), 0)
	}

if (!FileExist(A_ScriptDir "\AutoFarmer\Autofarmer.ahk"))
	{
	MsgBox("Setup.exe has to be in the bot's folder - next to AutoFarmer\ and AutoQuester\ (it's in " A_ScriptDir ").", "Wizard101 bot setup", 48)
	ExitApp()
	}

suVersion := V1FileRead(A_ScriptDir "\version.txt")
Su := Gui(, "Wizard101 bot setup " Trim(suVersion, " `t`r`n"))
Su.OnEvent("Close", SuGuiClose)
Su.OnEvent("Escape", SuGuiEscape)
Su.MarginX := 14, Su.MarginY := 12
Su.SetFont("s11 w600", "Segoe UI")
Su.Add("Text", "w620", "Get this PC ready to run the Wizard101 bot")
Su.SetFont("s9 w400", "Segoe UI")
Su.Add("Text", "w620 y+4", "The ticked parts get installed. Python and its packages are needed for the card matching and the zone map; the last two are only for changing the bot.")
Su.Add("Text", "xm y+14 w60 h23 0x200", "Version")
ogcDropDownListSuVer := Su.Add("DropDownList", "x+8 w192 R20 vSuVer")
ogcDropDownListSuVer.OnEvent("Change", SuVerPick)
ogcTextSuVerS := Su.Add("Text", "x+8 w350 h23 0x200 vSuVerS", "...")
ogcCheckboxSuIn := Su.Add("Checkbox", "xm y+8 w260 vSuIn", "Install to your Programs folder")
ogcCheckboxSuIn.OnEvent("Click", SuVerPick)
ogcTextSuInS := Su.Add("Text", "x+8 w350 vSuInS", "...")
ogcCheckboxSuPy := Su.Add("Checkbox", "xm y+8 w260 vSuPy", "Python 3")
ogcTextSuPyS := Su.Add("Text", "x+8 w350 vSuPyS", "...")
ogcCheckboxSuPk := Su.Add("Checkbox", "xm y+8 w260 vSuPk", "numpy and Pillow (Python packages)")
ogcTextSuPkS := Su.Add("Text", "x+8 w350 vSuPkS", "...")
ogcCheckboxSuUn := Su.Add("Checkbox", "xm y+8 w260 vSuUn", "Unblock the bot's files")
ogcTextSuUnS := Su.Add("Text", "x+8 w350 vSuUnS", "...")
ogcCheckboxSuUp := Su.Add("Checkbox", "xm y+8 w260 vSuUp", "GitHub updates (a token, once)")
ogcTextSuUpS := Su.Add("Text", "x+8 w350 vSuUpS", "...")
ogcCheckboxSuSm := Su.Add("Checkbox", "xm y+8 w260 vSuSm", "Start menu (Wiz-Maxxing)")
ogcTextSuSmS := Su.Add("Text", "x+8 w350 vSuSmS", "...")
ogcCheckboxSuSh := Su.Add("Checkbox", "xm y+8 w260 vSuSh", "Desktop shortcut `"Wiz-Maxxing`"")
ogcTextSuShS := Su.Add("Text", "x+8 w350 vSuShS", "...")
ogcCheckboxSuPa := Su.Add("Checkbox", "xm y+8 w260 vSuPa", "Run box and PATH (Win+R: Wiz-Maxxing)")
ogcTextSuPaS := Su.Add("Text", "x+8 w350 vSuPaS", "...")
ogcCheckboxSuWa := Su.Add("Checkbox", "xm y+8 w260 vSuWa", "Open with Wizard101 (" WatchBotKey(A_ScriptDir "\AutoFarmer") " starts it)")
ogcTextSuWaS := Su.Add("Text", "x+8 w350 vSuWaS", "...")
ogcCheckboxSuCe := Su.Add("Checkbox", "xm y+8 w260 vSuCe", "Cheat Engine speedhack (optional, risky)")
ogcTextSuCeS := Su.Add("Text", "x+8 w350 vSuCeS", "...")
ogcCheckboxSuAh := Su.Add("Checkbox", "xm y+8 w260 vSuAh", "AutoHotkey v2 (to rebuild; may open its site)")
ogcTextSuAhS := Su.Add("Text", "x+8 w350 vSuAhS", "...")
ogcCheckboxSuGi := Su.Add("Checkbox", "xm y+8 w260 vSuGi", "Git (to get updates with git pull)")
ogcTextSuGiS := Su.Add("Text", "x+8 w350 vSuGiS", "...")
ogcButtonSuGo := Su.Add("Button", "xm y+16 w120 h28 vSuGo Default", "Install")
ogcButtonSuGo.OnEvent("Click", SuInstall.Bind("Normal"))
ogcButtonSuStart := Su.Add("Button", "x+10 w140 h28 vSuStart", "Start the bot")
ogcButtonSuStart.OnEvent("Click", SuStartBot.Bind("Normal"))
ogcButtonClose := Su.Add("Button", "x+10 w90 h28", "Close")
ogcButtonClose.OnEvent("Click", SuGuiClose.Bind("Normal"))
Su.SetFont("s9", "Consolas")
ogcEditSuLog := Su.Add("Edit", "xm y+12 w620 h240 ReadOnly -Wrap +HScroll vSuLog"), SuLogHwnd := ogcEditSuLog.hwnd
Su.Show()
SuCheck(true)
;(the other versions from GitHub once the window is up - not when started again here after the copy, to go on with it)
SuVersionsFill("", SuMovedFrom = "" ? "this folder's - looking up the others on GitHub..." : "this folder's")
if (SuMovedFrom = "")
	SetTimer(SuVersionsLoad, -100)
;(started from the Programs folder after the copy: the parts that were ticked, and the shortcuts / Start menu / PATH /
;watcher that point to the old folder - SuCheck ticks those - done; then the download offered to the Recycle Bin)
if (SuMovedFrom != "")
	{
	SuMovedPrep()
	SuInstall()  ;(v1: gosub, SuInstall - in this same thread)
	SuOfferDelete(SuMovedFrom)
	}
return

;Before the moved-on install: the parts that were ticked ticked again, the old Setup gone, the old folder off the PATH
SuMovedPrep()
	{
	global ErrorLevel ; (v1 globals it sets)
	SuLogLine("Installed in " A_ScriptDir " - doing the rest here")
	;(never copied on again from here; the parts exactly as they were ticked - plus what still points into the old
	;folder, which may go to the Recycle Bin: the shortcuts, the watcher, the PATH)
	Su["SuIn"].Value := 0
	for each, code in ["py", "pk", "un", "up", "sm", "sh", "pa", "wa", "ce", "ah", "gi"]
		Su["Su" code].Value := InStr("," SuMovedDo ",", "," code ",") ? 1 : 0
	if (SuLinkHere(A_Programs "\Wiz-Maxxing\Wiz-Maxxing.lnk", SuMovedFrom))
		Su["SuSm"].Value := 1
	if (SuLinkHere(A_Desktop "\Wiz-Maxxing.lnk", SuMovedFrom))
		Su["SuSh"].Value := 1
	;(and when it's on for this install already - an update of your install in place: the old Setup closed the watcher
	;for the copy, and nothing else starts it again before you sign in next)
	if (SuLinkHere(WatchLink(), SuMovedFrom) || (WatchIsOn() && SuLinkHere(WatchLink())))
		Su["SuWa"].Value := 1
	;(Cheat Engine's script there, but another folder's - the old one's PlayerStats.txt: put in again for this one)
	suCeDir := CeDir()
	if (suCeDir != "" && FileExist(CeScriptPath(suCeDir)) && V1FileRead(CeScriptPath(suCeDir), "UTF-8") !== SuCeScript())
		Su["SuCe"].Value := 1
	;(v1's RegRead of a value that isn't there: blank - v2 throws)
	oldPath := V1Try(RegRead, "HKCU\Environment", "Path")
	if (SuInPath(oldPath, SuMovedFrom))
		Su["SuPa"].Value := 1
	;(the old Setup gone, so its folder can go)
	if (SuMovedPid)
		ErrorLevel := ProcessWaitClose(SuMovedPid, 15)
	;(the old folder off your PATH - this one goes on it)
	pa := Su["SuPa"].Value
	if (pa)
		SuRemovePath(SuMovedFrom)
	}

;What's there already. tick: tick the missing parts (the first look)
SuCheck(tick := false)
	{
	home := SuInstallDir()
	;(your install somewhere else - the shortcuts, watcher, PATH and Cheat Engine script that start it are left as they
	;are, never ticked by themselves: "Update your install in place" puts this version in there instead, your data kept)
	other := SuOtherInstall()
	forOther := "left for your install in " SuShort(other)
	Su["SuIn"].Text := SuSamePath(home, SuHome()) ? "Install to your Programs folder" : "Update your install in place"
	notOwn := SuOwnFolder(A_ScriptDir)
	newer := SuNewerThere(home)
	if (SuSamePath(A_ScriptDir, home))
		SuShow("SuIn", "SuInS", true, "installed: " SuShort(home), tick)
	else if (FileExist(A_ScriptDir "\.git") != "")
		SuShow("SuIn", "SuInS", true, "a git checkout - it stays where it is (git pull updates it)", tick)
	else if (notOwn != "")
		SuShow("SuIn", "SuInS", false, "can't from here: " notOwn " - put the bot's files in a folder of their own", tick, false)
	;(this folder your install itself - what your shortcuts start, the bot's run here: never moved by itself)
	else if (SuStartedHere())
		SuShow("SuIn", "SuInS", true, "your install, what your shortcuts start - tick it to move it to " SuShort(home), tick)
	else if (newer != "")
		SuShow("SuIn", "SuInS", true, "a newer version (" newer ") is installed - start that one", tick)
	;(your install somewhere Setup can't copy over - a git checkout, a drive or a folder of yours: not ticked by itself,
	;it would be a separate copy that nothing you start starts)
	else if (other != "" && !SuSamePath(other, home))
		SuShow("SuIn", "SuInS", false, "your install's in " SuShort(other) " (" (FileExist(other "\.git") != "" ? "a git checkout" : SuOwnFolder(other, false)) ") - ticked: a separate copy in " SuShort(home), tick, false)
	else if (!SuSamePath(home, SuHome()))
		SuShow("SuIn", "SuInS", false, "this version put over your install (settings, learned cards kept): " SuShort(home), tick)
	else
		SuShow("SuIn", "SuInS", false, "runs from " SuShort(A_ScriptDir) " - copies itself to " SuShort(home), tick)
	py := SuPython()
	SuShow("SuPy", "SuPyS", py != "", py != "" ? "found: " SuShort(py) : "not installed", tick)
	pk := py != "" && SuRun("`"" py "`" -c `"import numpy, PIL`"", false) = 0
	SuShow("SuPk", "SuPkS", pk, pk ? "installed" : (py = "" ? "needs Python first" : "not installed"), tick)
	marked := SuMarkedCount()
	SuShow("SuUn", "SuUnS", marked = 0, marked = 0 ? "nothing blocked" : marked " file(s) marked as downloaded", tick)
	up := UpToken() != ""
	SuShow("SuUp", "SuUpS", up, up ? "token saved - Wiz-Maxxing checks for updates when you open it" : "no token yet", tick)
	sm := SuLinkHere(A_Programs "\Wiz-Maxxing\Wiz-Maxxing.lnk")
	smOther := !sm && other != "" && SuLinkHere(A_Programs "\Wiz-Maxxing\Wiz-Maxxing.lnk", other)
	SuShow("SuSm", "SuSmS", sm, sm ? "in the Start menu" : smOther ? "there, " forOther : FileExist(A_Programs "\Wiz-Maxxing\Wiz-Maxxing.lnk") ? "there, but for another folder" : "not there", tick, !smOther)
	sc := SuLinkHere(A_Desktop "\Wiz-Maxxing.lnk")
	scOther := !sc && other != "" && SuLinkHere(A_Desktop "\Wiz-Maxxing.lnk", other)
	SuShow("SuSh", "SuShS", sc, sc ? "on the desktop" : scOther ? "there, " forOther : FileExist(A_Desktop "\Wiz-Maxxing.lnk") ? "there, but for another folder" : "not there", tick, !scOther)
	pa := SuPathOk()
	paOther := !pa && other != "" && SuPathFor(other)
	SuShow("SuPa", "SuPaS", pa, pa ? "Win+R or a terminal: Wiz-Maxxing" : paOther ? "set up, " forOther : "not set up", tick, !paOther)
	wa := WatchIsOn() && SuLinkHere(WatchLink())
	waOther := !wa && other != "" && WatchIsOn() && SuLinkHere(WatchLink(), other)
	SuShow("SuWa", "SuWaS", wa, wa ? "on - the bot opens in standby when the game starts" : waOther ? "on, " forOther : WatchIsOn() ? "on, but for another folder" : "off (the bot's tray menu switches it too)", tick, WatchIsOn() && !waOther)
	;(never ticked by itself - unless the bot's script is in Cheat Engine already, from another folder or older; not
	;when it's your install's elsewhere, with that one's PlayerStats.txt)
	ce := CeDir()
	ceIn := ce != "" && FileExist(CeScriptPath(ce)) != ""
	ceOk := ceIn && V1FileRead(CeScriptPath(ce), "UTF-8") == SuCeScript()
	ceOther := ceIn && !ceOk && other != "" && V1FileRead(CeScriptPath(ce), "UTF-8") == CeScriptText(other)
	SuShow("SuCe", "SuCeS", ceOk, ce = "" ? "not installed (only for the speedhack)" : ceOk ? "set up: attaches to Wizard101, the bot's speed keys" : ceOther ? "set up, " forOther : ceIn ? "found - its Wiz-Maxxing script is older or another folder's" : "found - not set up for the bot yet", tick, ceIn && !ceOther)
	ahk := SuAhk()
	SuShow("SuAh", "SuAhS", ahk != "", ahk != "" ? "found: " SuShort(ahk) : "not installed (to rebuild; may only open autohotkey.com)", tick, false)
	git := SuWhere("git.exe")
	SuShow("SuGi", "SuGiS", git != "", git != "" ? "found" : "not installed (only for updates)", tick, false)
	}

;A part's status; tick it when it's missing (and wanted by default)
SuShow(box, label, ok, text, tick, wanted := true)
	{
	Su[label].Text := (ok ? "OK - " : "") text
	if (tick)
		Su[box].Value := (!ok && wanted) ? 1 : 0
	}

SuInstall:
SuInstall()
	return

SuStartBot:
SuStartBot()
	return

SuGuiClose:
SuGuiClose()
return
SuGuiEscape:
SuGuiEscape()
	ExitApp()

;---- the parts ----

;A line in the log, and code back (for a return)
SuSay(text, code)
	{
	SuLogLine(text)
	return code
	}

;Your own Programs folder's Wiz-Maxxing (%LOCALAPPDATA%\Programs\Wiz-Maxxing: no admin needed, as Discord and VS Code)
SuHome()
	{
	la := EnvGet("LOCALAPPDATA")
	return (la = "" ? A_AppData "\..\Local" : la) "\Programs\Wiz-Maxxing"
	}

;The folders your Start menu's Wiz-Maxxing, desktop shortcut, "Open with Wizard101" watcher and Run box start (the
;ones there - none blank, in that order)
SuEntryDirs()
	{
	dirs := []
	for i, lnk in [A_Programs "\Wiz-Maxxing\Wiz-Maxxing.lnk", A_Desktop "\Wiz-Maxxing.lnk", WatchLink(), ""]
		{
		;(the shortcuts start in the bot's folder - else the folder of the Wiz-Maxxing.exe they start; the Run box: its
		;App Paths entry's folder. v1's RegRead of a value that isn't there: blank - v2 throws)
		if (lnk = "")
			dir := V1Try(RegRead, "HKCU\Software\Microsoft\Windows\CurrentVersion\App Paths\Wiz-Maxxing.exe", "Path")
		else
			{
			dir := "", target := ""
			if (!FileExist(lnk))
				continue
			;(v1: a shortcut it couldn't read - its outputs blank, ErrorLevel 1; v2 throws, and leaves them unset)
			if (V1Do(FileGetShortcut, lnk, &target, &dir))
				target := "", dir := ""
			if (dir = "" && RegExMatch(target, "i)\\Wiz-Maxxing\.exe$"))
				SplitPath(target, , &dir)
			}
		dir := RTrim(dir, "\")
		if (dir != "")
			dirs.Push(dir)
		}
	return dirs
	}

;Whether this folder is your install itself: one of your Start menu, desktop shortcut, watcher or Run box starts it,
;and the bot's run here (its debug.log). Then it's never moved anywhere, nor another folder updated from it, by itself
SuStartedHere()
	{
	here := SuLastRun(A_ScriptDir)
	if (!V1Gt(here, 0))
		return false
	;(and the one of those the bot ran from last: an old folder one shortcut still starts, with your install - what the
	;others start - run since, isn't your install)
	found := false
	for i, dir in SuEntryDirs()
		{
		if (SuSamePath(dir, A_ScriptDir))
			found := true
		else if (FileExist(dir "\AutoFarmer\Autofarmer.ahk") && V1Gt(SuLastRun(dir), here))
			return false
		}
	return found
	}

;Your install somewhere else: the folder your Start menu's Wiz-Maxxing, desktop shortcut, "Open with Wizard101" watcher
;or Run box start, when it isn't this one, the bot's there and has run there (its debug.log - so your settings, learned
;cards and routes are there) - of those, the one the bot ran from last. "" if none, or when this folder's your install
;itself (SuStartedHere: an old folder one shortcut still starts is never taken for it). Its shortcuts are never pointed
;at this folder by themselves then: this folder - a fresh download, say - would be the one you start every day, with
;none of that install's data (2026-11-21)
SuOtherInstall()
	{
	if (SuStartedHere())
		return ""
	best := "", bestAt := 0
	for i, dir in SuEntryDirs()
		{
		at := SuLastRun(dir)
		if (!SuSamePath(dir, A_ScriptDir) && FileExist(dir "\AutoFarmer\Autofarmer.ahk") && V1Gt(at, bestAt))
			best := dir, bestAt := at
		}
	return best
	}

;Where "Install" puts the bot: your install somewhere else (SuOtherInstall) - updated in place, its settings, learned
;cards and routes kept - when it's one Setup can copy over (not a git checkout, a drive or a folder of yours like the
;Desktop); else your Programs folder (SuHome). Run from your Programs folder's install: that one (nothing to copy)
SuInstallDir()
	{
	if (SuSamePath(A_ScriptDir, SuHome()))
		return SuHome()
	other := SuOtherInstall()
	if (other != "" && FileExist(other "\.git") = "" && SuOwnFolder(other, false) = "")
		return other
	return SuHome()
	}

;Whether your PATH, or the Run box's App Paths entry, has folder dir
SuPathFor(dir, envKey := "HKCU\Environment", appKey := "HKCU\Software\Microsoft\Windows\CurrentVersion\App Paths\Wiz-Maxxing.exe")
	{
	;(v1's RegRead of a value that isn't there: blank - v2 throws)
	return SuInPath(V1Try(RegRead, envKey, "Path"), dir) || SuSamePath(V1Try(RegRead, appKey, "Path"), dir)
	}

;Whether two folders are the same (any case, with or without a trailing \)
SuSamePath(a, b)
	{
	return RTrim(a, "\") = RTrim(b, "\")
	}

;Whether shortcut lnk is there and starts something in this folder (in: another) - its own folder, or the script it
;runs (v2 port: the parameter in is inV - "in" is a v2 word)
SuLinkHere(lnk, inV := "")
	{
	if (!FileExist(lnk))
		return false
	;(v1: a shortcut it couldn't read - its outputs blank, ErrorLevel 1; v2 throws, and leaves them unset)
	if (V1Do(FileGetShortcut, lnk, &target, &dir, &args))
		target := "", dir := "", args := ""
	here := RTrim(inV = "" ? A_ScriptDir : inV, "\") "\"
	return InStr(target, here) = 1 || InStr(dir "\", here) = 1 || InStr(args, here)
	}

;Why folder dir isn't the bot's own ("" if it is): a whole drive, a folder of yours (the Desktop, Documents,
;Downloads, your profile, OneDrive...), or one with other things in it besides the bot's - those are never copied
;into the Programs folder or offered to the Recycle Bin. contentsToo false: only whether it's a drive or such a folder
SuOwnFolder(dir, contentsToo := true)
	{
	dir := RTrim(dir, "\")
	if (RegExMatch(dir, "^[A-Za-z]:$") || RegExMatch(dir, "^\\\\[^\\]+\\[^\\]+$"))
		return "it's a whole drive"
	prof := EnvGet("USERPROFILE")
	od1 := EnvGet("OneDrive")
	od2 := EnvGet("OneDriveConsumer")
	od3 := EnvGet("OneDriveCommercial")
	for i, k in [A_Desktop, A_DesktopCommon, A_MyDocuments, prof, prof "\Downloads", SuKnownFolder("{374DE290-123F-4565-9164-39C4925E467B}")
		, od1, od2, od3, A_ProgramFiles, A_WinDir, A_Temp, A_AppData, RegExReplace(SuHome(), "\\[^\\]+$")]
		if (k != "" && SuSamePath(dir, k))
			return "it's " k " itself"
	if (!contentsToo)
		return ""
	;(v2 port: V1Compat.ahk - the port's own file beside Updater.ahk and Watch.ahk - is the bot's too. So are
	;CheatEngine\ and CheatEngine.ahk, GameRect.ahk and StreamView.ahk, in every release since v1.1.0: without them here
	;every unzipped release was "not the bot's own" - test_fix_setup.py checks each of the repo's top-level names is here)
	Loop Files, dir "\*", "FD"
		if (!RegExMatch(A_LoopFileName, "i)^(\.git.*|\.github|AutoFarmer|AutoPetTrainer|AutoQuester|CheatEngine|CheatEngine\.ahk|GameRect\.ahk|StreamView\.(ahk|exe)|assets|backups|README\.md|Setup\.(ahk|exe)|Updater\.ahk|Watch\.ahk|V1Compat\.ahk|Wiz-Maxxing\.(ahk|exe)|build\.(cmd|ps1)|version\.txt|updater\.(ini|log)|.+\.old|desktop\.ini|Thumbs\.db)$"))
			return "it has other things in it too (" A_LoopFileName ")"
	return ""
	}

;A known folder's path (guid: its FOLDERID), "" if Windows doesn't say
SuKnownFolder(guid)
	{
	id := Buffer(16, 0)
	if (DllCall("ole32\CLSIDFromString", "WStr", guid, "Ptr", id.Ptr) != 0)
		return ""
	;(v1: p blank - 0; v2's DllCall wants the variable set)
	p := 0
	if (DllCall("shell32\SHGetKnownFolderPath", "Ptr", id.Ptr, "UInt", 0, "Ptr", 0, "Ptr*", &p) != 0 || !p)
		return ""
	path := StrGet(p, "UTF-16")
	DllCall("ole32\CoTaskMemFree", "Ptr", p)
	return path
	}

;The version installed in home when it's newer than this folder's ("" if not, or none there)
SuNewerThere(home)
	{
	if (!FileExist(home "\AutoFarmer\Autofarmer.ahk"))
		return ""
	theirs := V1FileRead(home "\version.txt")
	mine := V1FileRead(A_ScriptDir "\version.txt")
	theirs := Trim(theirs, " `t`r`n"), mine := Trim(mine, " `t`r`n")
	return (theirs != "" && UpCompare(theirs, mine) > 0) ? theirs : ""
	}

;When the bot last ran from folder dir (its debug.log's time, else the last run's; 0 never)
SuLastRun(dir)
	{
	for i, f in [dir "\AutoFarmer\debug.log", dir "\AutoFarmer\debug.previous.log"]
		if (FileExist(f))
			{
			;(v1: a time it couldn't read - blank, and blank + 0 blank)
			at := V1Try(FileGetTime, f, "M")
			return V1Add(at, 0)
			}
	return 0
	}

;A last run's time as you read it (SuLastRun's) - "never" for none, or one it couldn't read
SuWhen(at)
	{
	return V1Gt(at, 0) ? FormatTime(at, "yyyy-MM-dd HH:mm") : "never"
	}

;Your files in folder from (settings, learned cards, routes, the walker's memory: the updater's UpIsMine - not the
;logs, backups or made pictures) copied into folder to, as they lie. How many
SuCopyMine(from, to)
	{
	slots := UpLearnedSlots(from "\AutoFarmer\learned\cards.txt")
	n := 0
	Loop Files, from "\*", "FR"
		{
		rel := SubStr(A_LoopFilePath, StrLen(from) + 2)
		if (RegExMatch(rel, "i)(^|\\)(backups|generated)\\|\.log$") || !UpIsMine(rel, slots))
			continue
		target := to "\" rel
		SplitPath(target, , &targetDir)
		V1Do(DirCreate, targetDir)
		V1Do(FileCopy, A_LoopFilePath, target, 1)
		if (!ErrorLevel)
			n++
		}
	return n
	}

;The install stopped: the watcher started again if it was closed for it (closedWatch), and -1 back
SuInstallStop(text, closedWatch)
	{
	SuLogLine(text)
	if (closedWatch && WatchIsOn())
		V1Run(WatchLink())
	return -1
	}

;Copies the bot to SuHome and starts Setup from there (the rest of what's ticked, /do) - 1 if it did (this Setup
;then goes), 0 if there was nothing to do (here already), -1 if it couldn't (nothing else is done). src: another
;version's files to put there instead of this folder's (picked in the Version list, downloaded - SuInstallVersion: it
;asked about an older one and a running bot already); your settings, learned cards and routes still come from this
;folder when the bot ran here. autoUp "off": that install's updating by itself switched off (an older version),
;"back": put back as it was before that (the latest version). Your install somewhere else - the one your shortcuts start,
;the bot's run there (SuInstallDir) - is updated in place instead, the same way, never a fresh copy beside it
SuInstallHome(src := "", autoUp := "")
	{
	global ErrorLevel ; (v1 globals it sets)
	home := SuInstallDir()
	there := SuSamePath(home, SuHome()) ? "your Programs folder" : home
	SuLogLine(SuSamePath(home, SuHome()) ? "== Install to your Programs folder" : "== Update your install in place: " home)
	from := src = "" ? A_ScriptDir : src
	if (SuSamePath(A_ScriptDir, home))
		return SuSay("installed here already", 0)
	if (src = "")
		{
		if (FileExist(A_ScriptDir "\.git") != "")
			return SuSay("this is a git checkout - it stays where it is", 0)
		if (InStr(home "\", A_ScriptDir "\") = 1 || InStr(A_ScriptDir "\", home "\") = 1)
			return SuSay("this folder and " home " are inside each other - move this folder somewhere else first", -1)
		notOwn := SuOwnFolder(A_ScriptDir)
		if (notOwn != "")
			return SuSay("not from " A_ScriptDir ": " notOwn " - put the bot's files in a folder of their own (unzip the download as it is) and run Setup there", -1)
		;(this older version over a newer one there: only if you say so - as one picked in the Version list)
		newer := SuNewerThere(home)
		if (newer != "")
			{
			msgResult := MsgBox("A newer version (" newer ") is installed in " there ". Put this older " UpVersion() " in its place?`n`nYour settings, learned cards and routes are kept. Its updating by itself gets switched off (Settings: autoupdate 0) - it would put the newest back within minutes.", "Wiz-Maxxing setup", 262180)
			if (msgResult = "No")
				return SuSay("a newer version (" newer ") is installed there - start that one (Start menu: Wiz-Maxxing); this older one isn't put over it", -1)
			autoUp := "off"
			}
		if (WatchBotRunning())
			{
			msgResult := MsgBox("The bot is running. Close it to install it in " there "?", "Wiz-Maxxing setup", 262180)
			if (msgResult = "No")
				return SuSay("the bot is running - not installed", -1)
			}
		}
	;(an install there the bot has run from - your install somewhere else updated in place, or your Programs folder's: its
	;own settings, learned cards and routes stay in use unless you say this folder's are yours - the bot started once from
	;a fresh download would else put that one's shipped settings and blank learned cards over your install's. The ones not
	;used are saved in its backups\ either way. No install there yet, or one the bot never ran from: this folder's, as before.
	;This folder your install itself (SuStartedHere - what your shortcuts start, moved to your Programs folder): its own,
	;as before - never asked, an old copy left there isn't "your install")
	keepHome := false
	if (!SuStartedHere() && FileExist(home "\AutoFarmer\Autofarmer.ahk") && V1Gt(SuLastRun(home), 0) && V1Gt(SuLastRun(A_ScriptDir), SuLastRun(home)))
		{
		msgResult := MsgBox("The bot ran from this folder (" A_ScriptDir ", " SuWhen(SuLastRun(A_ScriptDir)) ") after your install (" home ", " SuWhen(SuLastRun(home)) ").`n`nUse this folder's settings, learned cards and routes in your install?`n`nNo: your install's own stay in use. The ones not used are saved in its backups folder either way.", "Wiz-Maxxing setup", 262436)
		keepHome := msgResult = "No"
		}
	;(one update at a time: not while the bot's own is downloading or waiting to put one in there - both would write into
	;that install at once - kept until Setup closes; a version picked has it already, SuInstallVersion. Taken only now, past
	;the questions: an install you stopped at one of them doesn't hold it - the launcher's and the watcher's update checks
	;would skip while this Setup stays open)
	if (!UpOnlyOne(false))
		return SuSay("the bot is updating itself right now - try again in a minute", -1)
	;(the bot from here and from there, and the watcher - they keep their files open)
	UpCloseBots(A_ScriptDir)
	UpCloseBots(home)
	closedWatch := SuCloseWatch()
	ver := V1FileRead(from "\version.txt")
	ver := Trim(ver, " `t`r`n")
	if (FileExist(home "\AutoFarmer\Autofarmer.ahk"))
		{
		;(an install there already: this version's files over it - all or nothing, as an update does. Your settings,
		;learned cards and routes: the folder the bot ran from last keeps them in use - your install somewhere else its
		;own if you said so (keepHome) - the other's are saved in the install's backups\ - nothing lost)
		;(v1: a blank time - one it couldn't read - compared as text)
		oldWins := !keepHome && V1Gt(SuLastRun(A_ScriptDir), SuLastRun(home))
		stamp := FormatTime(, "yyyy-MM-dd HHmm")
		SplitPath(A_ScriptDir, , &oldParent)
		SplitPath(oldParent, &oldParentName)
		saved := home "\backups\install " stamp (oldWins ? " - the install's own before" : " - from " oldParentName)
		SuLogLine("an install is there already - copying " (src = "" ? "this version" : ver) " over it")
		rollback := A_Temp "\wiz-maxxing-install-rollback"
		V1Do(DirDelete, rollback, 1)
		res := UpCopy(from, home, rollback)
		if (res.failed.Length)
			{
			UpRollback(res, home, rollback)
			V1Do(DirDelete, rollback, 1)
			return SuInstallStop("couldn't write " res.failed.Length " file(s) there (in use?) - put back as it was: " res.failed[1], closedWatch)
			}
		V1Do(DirDelete, rollback, 1)
		if (oldWins)
			{
			n := SuCopyMine(home, saved)
			SuLogLine("the bot ran from here last: your settings, learned cards and routes from here are used there (the install's own " n " file(s) saved in " saved ")")
			SuCopyMine(A_ScriptDir, home)
			}
		else
			{
			n := SuCopyMine(A_ScriptDir, saved)
			SuLogLine("the install's own settings, learned cards and routes stay in use (this folder's " n " file(s) saved in " saved ")")
			}
		UpMergeStats(from "\AutoFarmer\PlayerStats.txt", home "\AutoFarmer\PlayerStats.txt", ver)
		V1Do(FileCopy, from "\version.txt", home "\version.txt", 1)
		SuLogLine(res.copied " file(s) copied")
		}
	else
		{
		existed := InStr(FileExist(home), "D")
		V1Do(DirCreate, home)
		V1Do(DirCopy, from, home, 1)
		if (ErrorLevel || !FileExist(home "\AutoFarmer\Autofarmer.ahk"))
			{
			;(half a copy must never count as an install)
			if (!existed)
				V1Do(DirDelete, home, 1)
			return SuInstallStop("couldn't copy everything to " home " (in use? the disk full?) - nothing installed", closedWatch)
			}
		saved := ""
		;(another version's files: yours from this folder put in too, when the bot ran here)
		if (src != "" && V1Gt(SuLastRun(A_ScriptDir), 0))
			SuLogLine("copied " ver " to " home " - with your settings, learned cards and routes from here (" SuCopyMine(A_ScriptDir, home) " file(s))")
		else
			SuLogLine("copied " (src = "" ? "" : ver " ") "to " home (src = "" ? " - with your settings, learned cards and routes" : ""))
		}
	if (autoUp = "off")
		SuAutoUpdateOff(home)
	else if (autoUp = "back")
		SuAutoUpdateBack(home)
	do := ""
	for each, code in ["py", "pk", "un", "up", "sm", "sh", "pa", "wa", "ce", "ah", "gi"]
		if (Su%code%)
			do .= (do = "" ? "" : ",") code
	if (!BotRun(home "\Setup", "/moved `"" A_ScriptDir "`" /do " (do = "" ? "-" : do) " /oldpid " DllCall("GetCurrentProcessId") (saved = "" ? "" : " /saved `"" saved "`""), home))
		return SuInstallStop("installed in " home ", but its Setup didn't start - start it there yourself (Start menu or " home "\Setup)", closedWatch)
	return 1
	}

;Closes the "Open with Wizard101" watcher (it keeps the bot's files open): true if one was running
SuCloseWatch()
	{
	global ErrorLevel ; (v1 globals it sets)
	DetectHiddenWindows(true)
	pids := WatchPids()
	for i, pid in pids
		{
		;(v1: WinClose of a window that's gone meanwhile did nothing - v2 throws)
		try WinClose("ahk_pid " pid " ahk_class AutoHotkey")
		ErrorLevel := ProcessWaitClose(pid, 5)
		if (ErrorLevel)
			ErrorLevel := ProcessClose(pid)
		}
	return pids.Length > 0
	}

;---- the Version list ----

;The other versions on GitHub into the Version list (a timer, once Setup's window is up). Offline: this folder's only,
;and why
SuVersionsLoad()
	{
	global SuRels, SuRelsErr
	local v1Keep := V1Thread() ; (v1: each thread had its own ErrorLevel)
	err := ""
	SuRels := SuReleases(&err), SuRelsErr := err
	SuVersionsFill(SuRels, "this folder's - couldn't list the others: " err)
	}

;Every release on GitHub, newest first: [{tag, name, date, pre, zipUrl, zipName}] - "" and err when they can't be
;listed. With the saved token if there is one; the repo is public, so without it too (and again without it if GitHub
;refuses it - an expired one)
SuReleases(&err)
	{
	err := ""
	token := UpToken()
	rels := []
	page := 1
	Loop
		{
		resp := UpHttp(UpApi() "/repos/" UpRepo() "/releases?per_page=100&page=" page, token, "application/vnd.github+json", &status, 15000)
		if ((status = 401 || status = 403) && token != "")
			{
			token := ""
			continue
			}
		if (status != 200)
			{
			token := ""
			err := status = 0 ? "no answer from GitHub (offline?)" : status = 403 ? "GitHub said no (403 - too many looks this hour? try again later)" : "GitHub answered " status
			return ""
			}
		;(100 to a page: a full one - there may be more)
		if (SuParseReleases(resp, rels) < 100 || page >= 20)
			break
		page++
		}
	token := ""
	return rels
	}

;The releases in one page of GitHub's answer (resp) added to rels - drafts left out. How many the page had. Each one's
;object starts with its own "url" (.../releases/<id>; its assets' end in /releases/assets/<id>)
SuParseReleases(resp, rels)
	{
	starts := [], pos := 1
	while (pos := RegExMatch(resp, '"url":\s*"[^"]*/releases/\d+"', &m, pos))
		starts.Push(pos), pos += m.Len
	for i, s in starts
		{
		one := SubStr(resp, s, (i < starts.Length ? starts[i + 1] : StrLen(resp) + 1) - s)
		if (!RegExMatch(one, '"tag_name":\s*"([^"]+)"', &m) || RegExMatch(one, '"draft":\s*true'))
			continue
		rel := V1Obj({tag: m[1], name: m[1], date: "", pre: RegExMatch(one, '"prerelease":\s*true') > 0, zipUrl: "", zipName: ""})
		if (RegExMatch(one, '"published_at":\s*"(\d{4}-\d\d-\d\d)T(\d\d:\d\d:\d\d)', &m))
			rel.date := m[1] " " m[2]
		;(as UpLatest reads them: GitHub's JSON is indented - (*CRLF) lets . run across its LF lines)
		if (RegExMatch(one, '(*CRLF)"tag_name":.*?"name":\s*"((?:[^"\\]++|\\.)*+)"', &m) && m[1] != "")
			rel.name := UpUnescape(m[1])
		if (RegExMatch(one, '"url":\s*"([^"]+/releases/assets/\d+)",\s*"id":\s*\d+,\s*"node_id":\s*"[^"]*",\s*"name":\s*"([^"]+\.zip)"', &m))
			rel.zipUrl := m[1], rel.zipName := m[2]
		;(nothing to download - v0.01: left out)
		if (rel.zipUrl = "")
			continue
		;(the first few - v0.02 to v0.06 - came before the Wiz-Maxxing.exe launcher, their exes attached one by one
		;without it: Setup can't put one of those in, so it's only downloaded, as a pre-release is)
		rel.early := RegExMatch(one, '"name":\s*"[^"]+\.exe"') > 0 && !RegExMatch(one, '"name":\s*"Wiz-Maxxing\.exe"')
		rels.Push(rel)
		}
	return starts.Length
	}

;The Version list: this folder's version first ("this one"), then the releases (rels) newest first, the newest marked;
;pre-releases last, to download only. why: what it says when rels isn't a list (still looking, or why not)
SuVersionsFill(rels, why := "")
	{
	global SuVerList
	mine := UpVersion()
	SuVerList := [""]
	items := [(mine = "" ? "this folder's" : mine) " - this one"]
	latest := SuLatestTag()
	if (IsObject(rels))
		for each, wantPre in [false, true]
			for i, rel in rels
				if (rel.pre = wantPre && rel.tag != mine)
					{
					SuVerList.Push(rel)
					items.Push(rel.tag " - " (rel.pre || rel.early ? "download only" : rel.tag = latest ? "the latest" : SubStr(rel.date, 1, 10)))
					}
	ddl := Su["SuVer"]
	ddl.Delete()
	ddl.Add(items)
	ddl.Choose(1)
	SuVerPick()
	if (!IsObject(rels))
		Su["SuVerS"].Text := why
	}

;The newest release that isn't a pre-release ("" if the list isn't there)
SuLatestTag()
	{
	if (IsObject(SuRels))
		for i, rel in SuRels
			if (!rel.pre)
				return rel.tag
	return ""
	}

;What the version picked will do (the Version list, or "Install to your Programs folder" ticked or not)
SuVerPick(*)
	{
	local v1Keep := V1Thread() ; (v1: each thread had its own ErrorLevel)
	rel := SuPicked()
	if (!IsObject(rel))
		{
		mine := UpVersion()
		n := IsObject(SuVerList) ? SuVerList.Length - 1 : 0
		Su["SuVerS"].Text := "this folder's" (mine != "" && mine = SuLatestTag() ? " (the latest)" : "") (n ? " - or pick one of " n " more from GitHub" : "")
		return
		}
	if (rel.pre || rel.early)
		{
		Su["SuVerS"].Text := (rel.pre ? "a pre-release" : "too old to install") ": only downloaded, to your Downloads folder"
		return
		}
	target := SuVerTarget()
	have := SuVerOf(target)
	where := SuSamePath(target, A_ScriptDir) ? "into this folder" : SuSamePath(target, SuHome()) ? "into your Programs folder" : "into your install"
	if (SuSamePath(target, A_ScriptDir) && FileExist(A_ScriptDir "\.git") != "")
		Su["SuVerS"].Text := "not into a git checkout - tick the Programs folder"
	else
		Su["SuVerS"].Text := "downloaded, put " where (have = "" ? "" : " over " have) (SuOlder(rel, have) ? " (older: no updating by itself)" : "")
	}

;The release picked in the Version list - "" for this folder's own
SuPicked()
	{
	i := Su["SuVer"].Value
	return (IsObject(SuVerList) && i > 1 && i <= SuVerList.Length) ? SuVerList[i] : ""
	}

;Where a version picked goes: your Programs folder when "Install to your Programs folder" is ticked (and this isn't
;it) - your install somewhere else when the box is "Update your install in place" (SuInstallDir) - else this folder
SuVerTarget()
	{
	dest := SuInstallDir()
	return (Su["SuIn"].Value && !SuSamePath(A_ScriptDir, dest)) ? dest : A_ScriptDir
	}

;The version installed in folder dir ("" none there, or no version.txt)
SuVerOf(dir)
	{
	if (!FileExist(dir "\AutoFarmer\Autofarmer.ahk"))
		return ""
	return Trim(V1FileRead(dir "\version.txt"), " `t`r`n")
	}

;Whether release rel is older than version have (a tag): by when they came out, when have is on GitHub too (the
;numbers went from v0.54.0 back to v0.6.1), else by number
SuOlder(rel, have)
	{
	if (have = "" || rel.tag = have)
		return false
	if (IsObject(SuRels) && rel.date != "")
		for i, r in SuRels
			if (r.tag = have && r.date != "")
				return StrCompare(rel.date, r.date) < 0
	return UpCompare(rel.tag, have) < 0
	}

;Puts the version picked in the Version list (rel, from GitHub) in. Downloaded, then: into your Programs folder when
;"Install to your Programs folder" is ticked (SuInstallHome - Setup starts again from there: 1), else into this folder
;in place of its own, as an update does (0: the rest of what's ticked goes on here). One older than what's there is
;asked about first, and that install's updating by itself switched off - it would put the newest back within minutes;
;the latest puts it back. A pre-release, or one from before the launcher, is only downloaded (SuDownloadOnly). -1 if it
;couldn't (nothing else is done)
SuInstallVersion(rel)
	{
	SuLogLine("== Version " rel.tag)
	if (rel.pre || rel.early)
		return SuDownloadOnly(rel)
	target := SuVerTarget()
	toHome := !SuSamePath(target, A_ScriptDir)
	if (!toHome && FileExist(A_ScriptDir "\.git") != "")
		return SuSay("this is a git checkout - nothing downloaded: git checkout " rel.tag " switches it, or tick `"Install to your Programs folder`" to put " rel.tag " there", -1)
	if (rel.zipUrl = "")
		return SuSay(rel.tag " has no zip on GitHub to download", -1)
	have := SuVerOf(target)
	older := SuOlder(rel, have)
	if (older)
		{
		msgResult := MsgBox("Put " rel.tag " in place of the newer " have "?`n(" target ")`n`nYour settings, learned cards and routes are kept. Its updating by itself gets switched off (Settings: autoupdate 0) - it would put the newest back within minutes. Opening the bot still offers the newest: say No to stay on " rel.tag ". Picking the latest here again switches it back on.", "Wiz-Maxxing setup", 262180)
		if (msgResult = "No")
			return SuSay("not changed - " have " stays", -1)
		}
	if (WatchBotRunning())
		{
		msgResult := MsgBox("The bot is running. Close it to put " rel.tag " in?", "Wiz-Maxxing setup", 262180)
		if (msgResult = "No")
			return SuSay("the bot is running - not changed", -1)
		}
	;(one update at a time: not while the bot's own is downloading or putting one in - kept until Setup closes. Taken only
	;past the questions: a version you said No to doesn't hold it while Setup stays open)
	if (!UpOnlyOne(false))
		return SuSay("the bot is updating itself right now - try again in a minute", -1)
	autoUp := older ? "off" : rel.tag = SuLatestTag() ? "back" : ""
	SuLogLine("downloading " rel.zipName " from GitHub...")
	if (!UpFetch(rel, &tmp, &src))
		return SuSay("couldn't download " rel.tag " (" A_ScriptDir "\updater.log) - nothing changed", -1)
	if (toHome)
		{
		UpProgress("Off")
		res := SuInstallHome(src, autoUp)
		V1Do(DirDelete, tmp, 1)
		return res
		}
	;(into this folder: as an update does - all or nothing, the bot closed, the watcher too, and started again)
	closedWatch := SuCloseWatch()
	ok := UpApply(rel, tmp, src)
	if (closedWatch && WatchIsOn())
		V1Run(WatchLink())
	if (!ok)
		return SuSay("couldn't put " rel.tag " in (" A_ScriptDir "\updater.log) - this folder is as it was", -1)
	SuLogLine("this folder is " rel.tag " now - your settings, learned cards and routes kept")
	if (autoUp = "off")
		SuAutoUpdateOff(A_ScriptDir)
	else if (autoUp = "back")
		SuAutoUpdateBack(A_ScriptDir)
	Su.Title := "Wizard101 bot setup " rel.tag
	SuVersionsFill(SuRels, "this folder's")
	return 0
	}

;A pre-release (alpha-v1: the 2018 original - an AutoHotkey v1.1 script, no exes) or one from before the Wiz-Maxxing.exe
;launcher (v0.02 to v0.06) downloaded and unpacked in your Downloads folder (Wiz-Maxxing-<tag>), and that folder opened
;- never installed. 0: the rest of what's ticked goes on
SuDownloadOnly(rel)
	{
	global ErrorLevel ; (v1 globals it sets)
	if (rel.zipUrl = "")
		return SuSay(rel.tag " has no zip on GitHub to download", -1)
	dest := SuDownloads() "\Wiz-Maxxing-" rel.tag
	if (FileExist(dest))
		SuLogLine("there already: " dest)
	else
		{
		tmp := A_Temp "\wiz-maxxing-download"
		V1Do(DirDelete, tmp, 1)
		V1Do(DirCreate, tmp)
		zip := tmp "\" rel.zipName
		SuLogLine("downloading " rel.zipName " from GitHub...")
		token := UpToken()
		ok := UpDownload(rel.zipUrl, token, zip, &err)
		token := ""
		if (!ok)
			{
			V1Do(DirDelete, tmp, 1)
			return SuSay("the download failed: " err, -1)
			}
		V1RunWait("powershell -NoProfile -ExecutionPolicy Bypass -Command `"try { Expand-Archive -LiteralPath " UpPsQuote(zip) " -DestinationPath " UpPsQuote(dest) " -Force -ErrorAction Stop } catch { exit 1 }`"", , "Hide")
		unzipped := (ErrorLevel = 0)
		V1Do(DirDelete, tmp, 1)
		if (!unzipped)
			{
			V1Do(DirDelete, dest, 1)
			return SuSay("the zip didn't unpack - nothing kept", -1)
			}
		SuLogLine("unpacked in " dest)
		}
	SuLogLine(rel.name " - " (rel.pre ? "a pre-release" : "from before the Wiz-Maxxing.exe launcher (v0.07): Setup can't put it in") ", never installed" (InStr(rel.tag, "alpha") ? " (an AutoHotkey v1.1 script: it runs with AutoHotkey v1.1, not the bot's v2)" : ""))
	V1Run("explorer.exe `"" dest "`"")
	return 0
	}

;Your Downloads folder
SuDownloads()
	{
	dir := SuKnownFolder("{374DE290-123F-4565-9164-39C4925E467B}")
	return dir != "" ? dir : EnvGet("USERPROFILE") "\Downloads"
	}

;An install's updating by itself switched off (an older version put in, SuInstallVersion): autoupdate:0 in its
;PlayerStats.txt, what it was kept in its updater.ini [setup] for the latest to put back (SuAutoUpdateBack)
SuAutoUpdateOff(dir)
	{
	stats := dir "\AutoFarmer\PlayerStats.txt"
	was := SuStat(stats, "autoupdate")
	if (was = "0")
		return SuLogLine("updating by itself is off there already")
	;(the first one kept - an older one picked twice in a row; no line: the bot's default, every 10 minutes)
	if (IniRead(dir "\updater.ini", "setup", "autoupdate", "") = "")
		V1Do(IniWrite, was = "" ? 10 : was, dir "\updater.ini", "setup", "autoupdate")
	SuLogLine(SuStatSet(stats, "autoupdate", 0) ? "updating by itself switched off there (Settings: autoupdate 0), so it stays - picking the latest again switches it back on" : "couldn't write " stats " - switch updating by itself off in the bot's Settings, or it puts the newest back")
	}

;An install's updating by itself put back as it was before an older version was put in (SuAutoUpdateOff) - the latest
;put in again. Nothing when it wasn't switched off here
SuAutoUpdateBack(dir)
	{
	was := IniRead(dir "\updater.ini", "setup", "autoupdate", "")
	if (was = "")
		return
	stats := dir "\AutoFarmer\PlayerStats.txt"
	if (SuStat(stats, "autoupdate") = "0" && !SuStatSet(stats, "autoupdate", was))
		return SuLogLine("couldn't write " stats " - switch updating by itself back on in the bot's Settings")
	V1Do(IniDelete, dir "\updater.ini", "setup", "autoupdate")
	SuLogLine("updating by itself switched back on there (autoupdate " was ", as it was)")
	}

;Your PATH without folder dir (and its App Paths entry, if it's that folder's)
SuRemovePath(dir, envKey := "HKCU\Environment")
	{
	path := V1Try(RegRead, envKey, "Path")
	if (!SuInPath(path, dir))
		return
	keep := ""
	Loop Parse, path, "`;"
		if (Trim(A_LoopField) != "" && RTrim(Trim(A_LoopField), "\") != RTrim(dir, "\"))
			keep .= (keep = "" ? "" : ";") A_LoopField
	V1Do(RegWrite, keep, "REG_EXPAND_SZ", envKey, "Path")
	SuLogLine(ErrorLevel ? "couldn't take the old folder off your PATH" : "the old folder taken off your PATH: " dir)
	}

;The download offered to the Recycle Bin once it's installed: the folder it was unpacked to (the outer
;Wiz-Maxxing-v... one too, when it holds nothing else) and the Wiz-Maxxing zip(s) beside it. Never the install, a
;git checkout, or a folder that isn't the bot's. (Run from the install it went into - your Programs folder's, or your
;install somewhere else updated in place: that's this folder, never offered either)
SuOfferDelete(old)
	{
	home := A_ScriptDir
	old := RTrim(old, "\")
	if (old = "" || !FileExist(old "\AutoFarmer\Autofarmer.ahk") || SuSamePath(old, home) || SuSamePath(old, SuHome())
		|| InStr(home "\", old "\") = 1 || InStr(old "\", home "\") = 1 || InStr(SuHome() "\", old "\") = 1 || InStr(old "\", SuHome() "\") = 1
		|| FileExist(old "\.git") != "" || SuOwnFolder(old) != "")
		return
	top := old
	SplitPath(old, , &parent)
	SplitPath(parent, &parentName, &grand)
	zipDir := parent
	if (RegExMatch(parentName, "i)^Wiz-Maxxing") && grand != "" && SuOnlyChild(parent, old) && SuOwnFolder(parent, false) = "")
		top := parent, zipDir := grand
	zips := []
	Loop Files, zipDir "\Wiz-Maxxing*.zip"
		zips.Push(A_LoopFilePath)
	list := "`n   " top
	for i, z in zips
		list .= "`n   " z
	;(what of it the install hasn't got, by the same path: only a whole folder's copy has it all - a version picked in the
	;Version list, or this one put over an install, took only your settings, learned cards and routes from there
	;(SuCopyMine), not its backups\, logs or made pictures - 2026-11-27. Its backups\ there - the pictures and numbers a
	;learned card took the place of, put back from there: never offered then; anything else named in the question.
	;Setup's and the updater's own files and Explorer's not counted)
	missing := 0, first := "", backups := 0
	Loop Files, old "\*", "FR"
		{
		rel := SubStr(A_LoopFilePath, StrLen(old) + 2)
		if (RegExMatch(rel, "i)(^|\\)(updater\.(ini|log)|desktop\.ini|Thumbs\.db)$|\.old$") || FileExist(home "\" rel))
			continue
		missing++
		if (first = "")
			first := rel
		if (RegExMatch(rel, "i)(^|\\)backups\\"))
			backups++
		}
	if (backups)
		return SuLogLine("the download was left where it is: " backups " file(s) in its backups folder (copies the bot kept there) aren't in the install - delete " top " yourself once you don't need them")
	note := SuMovedSaved = "" ? (missing ? "" : "(Everything was copied over - your settings, learned cards and routes too.)")
		: "(The settings, learned cards and routes in use are in the install; the other copy was saved in`n   " SuMovedSaved ")"
	if (missing)
		note .= (note = "" ? "" : "`n`n") "Not everything there is in the install: " missing " file(s) aren't (" first (missing > 1 ? ", ..." : "") ") - say No to keep them."
	msgResult := MsgBox("Wiz-Maxxing is installed in`n   " home "`n`nMove the download to the Recycle Bin?" list "`n`n" note, "Wiz-Maxxing setup", 262436)
	if (msgResult = "No")
		return SuLogLine("the download was left where it is")
	SuLogLine("== The download to the Recycle Bin")
	for i, f in [top]
		{
		;(the old bot's vision helper can take a few seconds to go after the bot)
		Loop 5
			{
			V1Do(FileRecycle, f)
			if (!FileExist(f))
				break
			Sleep(1500)
			}
		SuLogLine(FileExist(f) ? "couldn't move " f " (still in use? an Explorer window open in it?) - delete it yourself" : "to the Recycle Bin: " f)
		}
	for i, z in zips
		{
		V1Do(FileRecycle, z)
		SuLogLine(FileExist(z) ? "couldn't move " z : "to the Recycle Bin: " z)
		}
	}

;Whether folder parent holds child and nothing else
SuOnlyChild(parent, child)
	{
	n := 0, other := false
	Loop Files, parent "\*", "FD"
		{
		n++
		if (!SuSamePath(A_LoopFilePath, child))
			other := true
		}
	return n = 1 && !other
	}

SuInstallPython()
	{
	SuLogLine("== Python 3")
	if (SuPython() != "")
		return SuLogLine("already installed: " SuPython())
	if (SuWhere("winget.exe") != "")
		{
		SuLogLine("installing with winget (for you only - no admin)...")
		SuRun("winget install --id Python.Python.3.12 -e --scope user --silent --accept-package-agreements --accept-source-agreements")
		}
	if (SuPython() = "")
		{
		url := "https://www.python.org/ftp/python/3.12.7/python-3.12.7-amd64.exe"
		file := A_Temp "\python-3.12.7-amd64.exe"
		SuLogLine("downloading the installer from python.org: " url)
		V1Do(Download, url, file)
		if (ErrorLevel || !FileExist(file))
			return SuLogLine("couldn't download it - check the internet connection, or install Python 3 from https://www.python.org/downloads/ (tick 'Add python.exe to PATH')")
		SuLogLine("installing (for you only)...")
		V1RunWait("`"" file "`" /quiet InstallAllUsers=0 PrependPath=1 Include_launcher=1")
		SuLogLine("installer finished (exit " ErrorLevel ")")
		V1Do(FileDelete, file)
		}
	py := SuPython()
	SuLogLine(py != "" ? "Python is ready: " py : "Python still isn't found - install it from https://www.python.org/downloads/ and run Setup again")
	}

SuInstallPackages()
	{
	SuLogLine("== numpy and Pillow (and katsuba, optional)")
	SuLogLine("numpy and Pillow: the card matching and the zone map. katsuba: a spare reader of the game's zone files")
	py := SuPython()
	if (py = "")
		return SuLogLine("needs Python first")
	SuRun("`"" py "`" -m pip install --user --upgrade numpy pillow")
	ok := SuRun("`"" py "`" -c `"import numpy, PIL; print('numpy', numpy.__version__, '- Pillow', PIL.__version__)`"") = 0
	;(installed but broken - a DLL that won't load, a half-finished update: pip calls that "already satisfied" and leaves
	;it, so the packages are put in again from scratch, once)
	if (!ok)
		{
		SuLogLine("they don't load - installing them again from scratch")
		SuRun("`"" py "`" -m pip install --user --upgrade --force-reinstall --no-cache-dir numpy pillow")
		ok := SuRun("`"" py "`" -c `"import numpy, PIL; print('numpy', numpy.__version__, '- Pillow', PIL.__version__)`"") = 0
		}
	SuLogLine(ok ? "the vision helper's packages load" : "they still don't load - see the messages above")
	;(on its own and optional: the helper reads the zone files itself; katsuba is only its spare)
	SuRun("`"" py "`" -m pip install --user --upgrade katsuba")
	kt := SuRun("`"" py "`" -c `"import katsuba`"") = 0
	SuLogLine(kt ? "katsuba loads" : "katsuba didn't install - that's fine, it's only a spare (nothing needs it)")
	}

SuUnblock()
	{
	SuLogLine("== Unblock the bot's files")
	before := SuMarkedCount()
	SuRun("powershell -NoProfile -ExecutionPolicy Bypass -Command `"Get-ChildItem -LiteralPath " UpPsQuote(A_ScriptDir) " -Recurse -File | Unblock-File`"")
	SuLogLine(before " file(s) were marked; " SuMarkedCount() " still are")
	}

SuShortcut()
	{
	SuLogLine("== Desktop shortcut")
	p := SuBotProgram()
	V1Do(FileCreateShortcut, p.target, A_Desktop "\Wiz-Maxxing.lnk", A_ScriptDir, p.args, "Wiz-Maxxing - the Wizard101 bot (battles and quest walking)")
	SuLogLine(ErrorLevel ? "couldn't make it" : "made: " A_Desktop "\Wiz-Maxxing.lnk -> " p.target (p.args = "" ? "" : " " p.args))
	;(the one an earlier Setup made, by its old name)
	if (FileExist(A_Desktop "\Wizard101 bot.lnk"))
		{
		;(v1: a shortcut it couldn't read - old blank; v2 throws, and leaves it unset)
		if (V1Do(FileGetShortcut, A_Desktop "\Wizard101 bot.lnk", &old))
			old := ""
		if (InStr(old, A_ScriptDir) = 1)
			V1Do(FileDelete, A_Desktop "\Wizard101 bot.lnk")
		}
	}

;Start menu: a Wiz-Maxxing folder with the bot, Setup, the stats reader and the quest walker on its own (only
;the ones that are here). Start-menu search finds them ("Wiz-Maxxing")
SuStartMenu(menuDir := "")
	{
	SuLogLine("== Start menu")
	if (menuDir = "")
		menuDir := A_Programs "\Wiz-Maxxing"
	V1Do(DirCreate, menuDir)
	made := 0
	;(each its exe - or its script when Setup runs as one: Watch.ahk BotProgram)
	for each, e in [["Wiz-Maxxing", "", A_ScriptDir, "The Wizard101 bot: battles and quest walking"]
		, ["Wiz-Maxxing Setup", A_ScriptDir "\Setup", A_ScriptDir, "Installs what the bot needs"]
		, ["Stats reader", A_ScriptDir "\AutoFarmer\StatsReader", A_ScriptDir "\AutoFarmer", "Reads your wizard's stats for the kill check"]
		, ["Quest walker only", A_ScriptDir "\AutoQuester\AutoQuester", A_ScriptDir "\AutoQuester", "Walks to the quest goal, no battles"]]
		{
		p := e[2] = "" ? SuBotProgram() : BotProgram(e[2])
		if (!FileExist(p.target) || (e[2] != "" && !FileExist(e[2] ".exe") && !FileExist(e[2] ".ahk")))
			continue
		V1Do(FileCreateShortcut, p.target, menuDir "\" e[1] ".lnk", e[3], p.args, e[4])
		if (!ErrorLevel)
			made++, SuLogLine("made: " e[1] " -> " p.target (p.args = "" ? "" : " " p.args))
		}
	SuLogLine(made ? made " shortcut(s) in " menuDir " - search the Start menu for Wiz-Maxxing" : "couldn't make any")
	}

;The GitHub token for updates: the page to make one opens, you paste it (hidden), it's tried, then kept in
;Windows Credential Manager. It's never shown or logged
SuToken()
	{
	global ErrorLevel ; (v1 globals it sets)
	SuLogLine("== GitHub updates")
	;(the saved one asked for again only when GitHub says it's no good - not when it can't be checked: offline, GitHub's
	;limit for the hour - a new one couldn't be checked either)
	if (UpToken() != "")
		{
		why := UpTokenTest(UpToken(), &bad)
		if (why = "")
			return SuLogLine("the saved token works")
		if (!bad)
			return SuLogLine("the saved token couldn't be checked: " why " - it's kept (tick GitHub updates and Install again later to check it)")
		SuLogLine("the saved token doesn't work any more: " why " - make a new one")
		}
	Run("https://github.com/settings/personal-access-tokens/new")
	MsgBox("A GitHub page opened (sign in if it asks). Make a token there:`n`n1. Token name: Wiz-Maxxing updates`n2. Expiration: the longest it offers (or No expiration)`n3. Repository access: Only select repositories -> Wiz-Maxxing`n4. Permissions -> Repository permissions -> Contents: Read-only, and Issues: Read and write (for the dashboard's Report a bug)`n5. Generate token, then copy it`n`nClick OK, then paste it into the next box.", "GitHub updates", 64)
	IB := InputBox("Paste the token (it's kept in Windows Credential Manager on this PC only):", "GitHub updates", "Password w560 h150"), token := IB.Value, ErrorLevel := IB.Result="OK" ? 0 : IB.Result="CANCEL" ? 1 : IB.Result="Timeout" ? 2 : "ERROR"
	if (ErrorLevel || Trim(token) = "")
		return SuLogLine("no token entered")
	token := Trim(token)
	why := UpTokenTest(token)
	if (why != "")
		{
		token := ""
		return SuLogLine("not saved: " why)
		}
	saved := UpTokenSave(token)
	token := ""
	SuLogLine(saved ? "saved - Wiz-Maxxing now checks for updates whenever you open it" : "couldn't save it in Credential Manager")
	}

;---- PATH and App Paths (envKey / appKey: other keys for tests) ----

;Whether this folder is on your PATH and Wiz-Maxxing.exe is in App Paths
SuPathOk(envKey := "HKCU\Environment", appKey := "HKCU\Software\Microsoft\Windows\CurrentVersion\App Paths\Wiz-Maxxing.exe")
	{
	;(v1's RegRead of a value that isn't there: blank - v2 throws)
	path := V1Try(RegRead, envKey, "Path")
	app := V1Try(RegRead, appKey)
	return SuInPath(path, A_ScriptDir) && app = A_ScriptDir "\Wiz-Maxxing.exe"
	}

;Whether dir is one of path's folders (any case, with or without a trailing \)
SuInPath(path, dir)
	{
	dir := RTrim(dir, "\")
	Loop Parse, path, "`;"
		if (RTrim(Trim(A_LoopField), "\") = dir)
			return true
	return false
	}

;Adds this folder to your PATH (your own, kept as it is otherwise) and Wiz-Maxxing.exe to App Paths, then
;tells Windows (new terminals and the Run box see it; already open ones don't)
SuAddPath(envKey := "HKCU\Environment", appKey := "HKCU\Software\Microsoft\Windows\CurrentVersion\App Paths\Wiz-Maxxing.exe")
	{
	SuLogLine("== Run box and PATH")
	path := V1Try(RegRead, envKey, "Path")
	if (SuInPath(path, A_ScriptDir))
		SuLogLine("this folder is on your PATH already")
	else
		{
		newPath := (Trim(path) = "" ? "" : RTrim(path, "; ") ";") A_ScriptDir
		V1Do(RegWrite, newPath, "REG_EXPAND_SZ", envKey, "Path")
		SuLogLine(ErrorLevel ? "couldn't add it to your PATH" : "added to your PATH: " A_ScriptDir)
		}
	exe := A_ScriptDir "\Wiz-Maxxing.exe"
	if (!FileExist(exe))
		return SuLogLine("no Wiz-Maxxing.exe here - the Run box entry is skipped")
	;(Setup run as a script - Smart App Control: the exe would be blocked; the shortcuts start the scripts)
	if (!A_IsCompiled)
		return SuLogLine("Setup runs as a script (Smart App Control?) - the Run box entry is skipped: use the Start menu or desktop shortcut")
	V1Do(RegWrite, exe, "REG_SZ", appKey)
	V1Do(RegWrite, A_ScriptDir, "REG_SZ", appKey, "Path")
	SuLogLine(ErrorLevel ? "couldn't add it to App Paths" : "Win+R: type Wiz-Maxxing")
	;(WM_SETTINGCHANGE "Environment" to every window)
	;(v1: result blank - 0; v2's DllCall wants the variable set)
	result := 0
	DllCall("SendMessageTimeout", "Ptr", 0xFFFF, "UInt", 0x1A, "Ptr", 0, "Str", "Environment", "UInt", 2, "UInt", 3000, "Ptr*", &result)
	}

;What starts the bot ({target, args}): the launcher (Wiz-Maxxing - its exe, or its script when Setup runs as one),
;else AutoFarmer\Autofarmer
SuBotProgram()
	{
	if (FileExist(A_ScriptDir "\Wiz-Maxxing.exe") || FileExist(A_ScriptDir "\Wiz-Maxxing.ahk"))
		return BotProgram(A_ScriptDir "\Wiz-Maxxing")
	return BotProgram(A_ScriptDir "\AutoFarmer\Autofarmer")
	}

SuInstallAhk()
	{
	SuLogLine("== AutoHotkey v2")
	if (SuAhk() != "")
		return SuLogLine("already installed: " SuAhk())
	;(v2 port: the scripts are v2 now - v1 downloaded v1.1's installer, ahk-install.exe, and ran it with /S; v2's
	;installer takes /silent /installto, and doesn't ask for admin itself - *RunAs: Windows asks, as it did for v1.1's)
	url := "https://www.autohotkey.com/download/ahk-v2.exe"
	;(it runs as admin: a fresh name each time, not a fixed %TEMP%\ahk-v2-install.exe another program of yours could
	;have put there, or swap in while Windows asks - 2026-11-28)
	file := A_Temp "\ahk-v2-install-" A_TickCount "-" Random(100000, 999999) ".exe"
	SuLogLine("downloading the v2 installer from autohotkey.com...")
	V1Do(FileDelete, file)
	V1Do(Download, url, file)
	if (ErrorLevel || !FileExist(file))
		return SuLogLine("couldn't download it - get it from https://www.autohotkey.com/")
	;(held open from here until it has run - read, no writing or deleting it by anyone else - so the file whose
	;signature is checked is the one Windows runs as admin)
	try
		held := FileOpen(file, "r -wd")
	catch
		held := ""
	if (!IsObject(held))
		{
		V1Do(FileDelete, file)
		return SuLogLine("couldn't hold the downloaded installer (something else has it open) - not run: get it from https://www.autohotkey.com/")
		}
	;(only a validly signed installer runs as admin, and you've seen whose signature - as Cheat Engine's)
	signer := SuSigner(file)
	if (signer = "")
		{
		held.Close()
		V1Do(FileDelete, file)
		V1Run("https://www.autohotkey.com/")
		return SuLogLine("not run: Windows finds no valid signature on the downloaded AutoHotkey installer (AutoHotkey's releases usually carry none - not a sign it was tampered with), and Setup doesn't run an unsigned one as admin - autohotkey.com is open: install AutoHotkey v2 from there yourself (its compiler: AutoHotkey's Dash > Compile)")
		}
	SuLogLine("its installer is signed by: " signer)
	if (MsgBox("AutoHotkey v2's installer is downloaded - signed by:`n" signer "`n`nRun it as admin (Windows asks)? It installs into " A_ProgramFiles "\AutoHotkey.", "Wizard101 bot setup", 36) != "Yes")
		{
		held.Close()
		V1Do(FileDelete, file)
		return SuLogLine("not run - nothing done")
		}
	SuLogLine("installing (Windows asks for admin)...")
	V1RunWait("*RunAs `"" file "`" /silent /installto `"" A_ProgramFiles "\AutoHotkey`"")
	held.Close()
	;(v1: the "exit" below was this FileDelete's ErrorLevel - 0 deleted, 1 not - not the installer's exit code)
	V1Do(FileDelete, file)
	SuLogLine(SuAhk() != "" ? "AutoHotkey v2 is ready - build.cmd can rebuild the exes" : "it isn't found after the installer (exit " ErrorLevel ") - get it from https://www.autohotkey.com/ (its compiler: AutoHotkey's Dash > Compile)")
	}

SuInstallGit()
	{
	SuLogLine("== Git")
	if (SuWhere("git.exe") != "")
		return SuLogLine("already installed")
	if (SuWhere("winget.exe") = "")
		return SuLogLine("no winget here - install Git from https://git-scm.com/download/win")
	SuLogLine("installing with winget (Windows asks for admin)...")
	SuRun("winget install --id Git.Git -e --silent --accept-package-agreements --accept-source-agreements")
	SuLogLine(SuWhere("git.exe") != "" ? "Git is ready (open a new PowerShell window to use it)" : "Git isn't found yet - open a new window, or install it from https://git-scm.com/download/win")
	}

;Cheat Engine for the bot's speedhack: installed if it isn't (SuGetCheatEngine), the bot's script in its autorun folder
;(SuCePut), then - if you say so - the bot's speedhack setting on
SuInstallCe()
	{
	SuLogLine("== Cheat Engine speedhack")
	SuLogLine("Cheat Engine speeds the game up while the bot walks. Risky: KingsIsle may notice")
	text := SuCeScript()
	if (text = "")
		return SuLogLine("CheatEngine\wiz-maxxing.lua isn't in " A_ScriptDir " - download the bot's zip again")
	;(this folder's path with letters beyond plain English and no short name for it - 8.3 names off on that drive: Cheat
	;Engine's Lua opens files by the old code page, so it couldn't read the bot's PlayerStats.txt - its keys and speed -
	;and the speedhack would stay off. Not put in)
	if (RegExMatch(text, "[^\x01-\x7F]"))
		return SuLogLine("not set up: Cheat Engine can't open files in " A_ScriptDir " (letters beyond plain English in its path, and Windows keeps no short name for it) - put the bot in a folder named in plain English letters, then tick Cheat Engine speedhack and Install again")
	ce := CeDir()
	if (ce = "")
		ce := SuGetCheatEngine()
	if (ce = "")
		return
	SuLogLine("Cheat Engine: " ce)
	if (!SuCePut(ce, text))
		return SuLogLine("the bot's script couldn't be put in " ce "\autorun (admin not given?) - nothing else done")
	SuLogLine("the bot's script is in its autorun folder (wiz-maxxing.lua): each time Cheat Engine starts it attaches to Wizard101 by itself (again after the game exits), and the bot's keys set the speed - the walking key speeds up the Wizard101 window in front, so another account's window is never sped up - " SuCeKeys())
	SuLogLine("Cheat Engine's own Settings > Hotkeys entries for those keys aren't needed now (clear them if you set them before)")
	if (CeRunning())
		SuLogLine("Cheat Engine is running - close it and start it again: the script runs when it starts")
	stats := A_ScriptDir "\AutoFarmer\PlayerStats.txt"
	if (SuStat(stats, "speedhack") = "1")
		return SuLogLine("the bot's speedhack setting is on: the bot starts Cheat Engine when it starts")
	if (MsgBox("Cheat Engine is set up for the bot.`n`nSwitch the bot's speedhack on now (its Settings: `"Walk faster with Cheat Engine's speedhack`")? The bot then starts Cheat Engine when it starts.`n`nRisky: KingsIsle may notice.", "Wizard101 bot setup", 36) != "Yes")
		return SuLogLine("the bot's speedhack setting left off - switch it on in its Settings when you want it")
	if (WatchBotRunning())
		return SuLogLine("the bot is running - switch it on in its Settings window (`"Walk faster with Cheat Engine's speedhack`")")
	SuLogLine(SuStatSet(stats, "speedhack", 1) ? "the bot's speedhack setting is on (PlayerStats.txt): the bot starts Cheat Engine when it starts" : "couldn't write " stats " - switch it on in the bot's Settings window")
	}

;Cheat Engine from cheatengine.org: its installer downloaded and opened for you to click through - one of its pages
;recommends other programs: Decline it. Never silently (/VERYSILENT): that takes those offers. Opened only when Windows
;finds a valid signature on it, and you've seen whose; otherwise its download page opens (SuCeByHand). Its folder, "" if not
SuGetCheatEngine()
	{
	page := "https://www.cheatengine.org/downloads.php"
	if (MsgBox("Cheat Engine isn't installed.`n`nSetup downloads its installer from cheatengine.org and opens it for you to click through. One of its pages recommends other programs - Decline them: the bot needs only Cheat Engine. Antivirus programs may warn about Cheat Engine.`n`nUsing its speedhack in Wizard101 is risky: KingsIsle may notice.`n`nDownload Cheat Engine's installer?", "Wizard101 bot setup", 36) != "Yes")
		return SuSay("Cheat Engine not installed - nothing done", "")
	html := A_Temp "\su_ce_downloads.html"
	V1Do(Download, page, html)
	text := V1FileRead(html)
	V1Do(FileDelete, html)
	;(its Windows download: a cloudfront link to an .exe - its name changes with every version. Only that: the page's
	;first other .exe link could be someone else's download offer, signed by them and then shown as Cheat Engine's
	;installer - 2026-11-27. Not found: its download page opens instead)
	url := RegExMatch(text, "i)https://[a-z0-9.-]+\.cloudfront\.net/[^\x22'<>\s]+\.exe", &suM) ? suM[0] : ""
	if (url = "")
		return SuCeByHand(page, "its download link wasn't found on " page)
	;(it asks for admin itself: a fresh name each time, not a fixed %TEMP%\CheatEngineSetup.exe another program of yours
	;could swap while you read whose signature it is - as AutoHotkey's, SuInstallAhk - 2026-11-28)
	file := A_Temp "\CheatEngineSetup-" A_TickCount "-" Random(100000, 999999) ".exe"
	SuLogLine("downloading Cheat Engine's installer: " url)
	V1Do(FileDelete, file)
	V1Do(Download, url, file)
	if (ErrorLevel || !FileExist(file) || FileGetSize(file) < 1000000)
		{
		V1Do(FileDelete, file)
		return SuCeByHand(page, "couldn't download it")
		}
	;(held open from here until its installer has finished - read, no writing or deleting it by anyone else - so the
	;file whose signature you're shown is the one that opens)
	try
		held := FileOpen(file, "r -wd")
	catch
		held := ""
	if (!IsObject(held))
		{
		V1Do(FileDelete, file)
		return SuCeByHand(page, "couldn't hold the downloaded installer (something else has it open) - not opened")
		}
	signer := SuSigner(file)
	if (signer = "")
		{
		held.Close()
		V1Do(FileDelete, file)
		return SuCeByHand(page, "Windows finds no valid signature on the downloaded installer - not opened")
		}
	SuLogLine("its installer is signed by: " signer)
	if (MsgBox("Cheat Engine's installer is downloaded - signed by:`n" signer "`n`nOpen it? Click through it yourself, and Decline the other programs it recommends.", "Wizard101 bot setup", 36) != "Yes")
		{
		held.Close()
		V1Do(FileDelete, file)
		return SuSay("not opened - nothing done", "")
		}
	SuLogLine("opening it - Decline the other programs it recommends...")
	V1RunWait("`"" file "`"")
	SuLogLine("its installer closed (exit " ErrorLevel ")")
	;(an installer that starts another and closes: waited for - still held, as the one it starts may be this file again,
	;asking for admin)
	if (CeDir() = "")
		MsgBox("Press OK once Cheat Engine's installer has finished.", "Wizard101 bot setup", 64)
	held.Close()
	V1Do(FileDelete, file)
	ce := CeDir()
	return ce != "" ? ce : SuCeByHand(page, "Cheat Engine still isn't found")
	}

;Cheat Engine's download page opened instead: why in the log, and what to do. ""
SuCeByHand(page, why)
	{
	SuLogLine(why)
	V1Run(page)
	SuLogLine("its download page is open: install Cheat Engine from there (Decline the other programs its installer recommends), then tick `"Cheat Engine speedhack`" and press Install again")
	return ""
	}

;Whose valid signature an exe carries (Windows' Authenticode check), "" if none. Valid only by PowerShell's exit code
;(7), not by what's in its output file - a file in %TEMP% another program of yours could write a name into; that one a
;fresh name each time - 2026-11-28
SuSigner(file)
	{
	tmp := A_Temp "\su_signer_" A_TickCount "_" Random(100000, 999999) ".txt"
	V1RunWait(A_ComSpec " /c powershell -NoProfile -ExecutionPolicy Bypass -Command `"$s = Get-AuthenticodeSignature -LiteralPath " UpPsQuote(file) "; if ($s.Status -eq 'Valid') { $s.SignerCertificate.GetNameInfo('SimpleName', $false); exit 7 }; exit 1`" > `"" tmp "`" 2>nul", , "Hide")
	valid := (ErrorLevel = 7)
	out := Trim(V1FileRead(tmp), " `t`r`n")
	V1Do(FileDelete, tmp)
	;(valid, but no name in it: still shown as something)
	return !valid ? "" : (out != "" ? out : "(a valid signature with no name in it)")
	}

;The bot's script for Cheat Engine (CheatEngine\wiz-maxxing.lua) with this folder's PlayerStats.txt written in
;(CheatEngine.ahk CeScriptText - the bot builds it the same way, to tell an older copy in Cheat Engine). "" if the file
;isn't here
SuCeScript()
	{
	return CeScriptText(A_ScriptDir)
	}

;The bot's script into Cheat Engine's autorun folder: as you, else - Program Files - Windows asks for admin. True if it's
;there as it should be
SuCePut(ce, text)
	{
	dest := CeScriptPath(ce)
	tmp := A_Temp "\wiz-maxxing.lua"
	V1Do(FileDelete, tmp)
	V1Do(FileAppend, text, tmp, "UTF-8-RAW")
	if (ErrorLevel)
		return SuSay("couldn't write " tmp, false)
	V1Do(DirCreate, ce "\autorun")
	V1Do(FileCopy, tmp, dest, 1)
	if (V1FileRead(dest, "UTF-8") !== text)
		{
		;(the text itself in the admin command, not copied from %TEMP%: a file there anything of yours can change while
		;Windows asks - and Cheat Engine 7.4 / 7.5 run its autorun as admin - 2026-11-27)
		b64 := SuBase64(text)
		ps := "$b = [Convert]::FromBase64String('" b64 "'); New-Item -ItemType Directory -Force -Path " UpPsQuote(ce "\autorun") " | Out-Null; [IO.File]::WriteAllBytes(" UpPsQuote(dest) ", $b)"
		if (b64 = "" || StrLen(ps) > 30000)
			SuLogLine("the script couldn't be put in the admin command (" StrLen(b64) " characters)")
		else
			{
			SuLogLine("putting it in " ce "\autorun (Windows asks for admin)...")
			V1RunWait("*RunAs `"" A_WinDir "\System32\WindowsPowerShell\v1.0\powershell.exe`" -NoProfile -ExecutionPolicy Bypass -Command `"" ps "`"", , "Hide")
			}
		}
	ok := V1FileRead(dest, "UTF-8") == text
	V1Do(FileDelete, tmp)
	return ok
	}

;text as UTF-8 (no BOM - as FileAppend's "UTF-8-RAW" writes it) in base64, on one line. "" if Windows wouldn't
SuBase64(text)
	{
	n := StrPut(text, "UTF-8") - 1
	buf := Buffer(n + 1, 0)
	StrPut(text, buf, "UTF-8")
	size := 0
	;(CRYPT_STRING_BASE64 | CRYPT_STRING_NOCRLF; first its length, then the text)
	if (n < 1 || !DllCall("crypt32\CryptBinaryToStringW", "Ptr", buf, "UInt", n, "UInt", 0x40000001, "Ptr", 0, "UInt*", &size) || !size)
		return ""
	out := Buffer(size * 2, 0)
	if (!DllCall("crypt32\CryptBinaryToStringW", "Ptr", buf, "UInt", n, "UInt", 0x40000001, "Ptr", out, "UInt*", &size))
		return ""
	return StrGet(out, "UTF-16")
	}

;The bot's speed keys and speed for the log, as its Settings have them: "F14 = 2x (walking), F13 = 1x"
SuCeKeys()
	{
	stats := A_ScriptDir "\AutoFarmer\PlayerStats.txt"
	fast := SuStat(stats, "speedkeyfast"), normal := SuStat(stats, "speedkeynormal"), factor := SuStat(stats, "speedfactor")
	fast := (IsInteger(fast) && fast >= 1 && fast <= 12) ? fast : 2
	normal := (IsInteger(normal) && normal >= 1 && normal <= 12) ? normal : 1
	factor := IsNumber(factor) && factor >= 1 ? Min(factor, 50) : 2
	return "F" (12 + fast) " = " factor "x (walking), F" (12 + normal) " = 1x"
	}

;A setting's value in PlayerStats.txt (its plain key:value line, not a school's), "" if it isn't there
SuStat(file, key)
	{
	Loop Parse, V1FileRead(file), "`n", "`r"
		if (RegExMatch(A_LoopField, "i)^\s*\Q" key "\E\s*:\s*([^;\s]*)", &suM))
			return suM[1]
	return ""
	}

;A setting written in PlayerStats.txt as the bot's Settings window writes it (Settings.ahk CfgWrite): its line changed,
;comment kept; else added at the end under that window's heading. True if written
SuStatSet(file, key, value)
	{
	text := V1FileRead(file)
	if (ErrorLevel || !InStr(text, ":"))
		return false
	lines := StrSplit(StrReplace(text, "`r"), "`n")
	if (lines.Length && lines[lines.Length] = "")
		lines.Pop()
	found := false
	for i, line in lines
		if (RegExMatch(line, "i)^(\s*\Q" key "\E\s*:\s*)[^;\s]*(.*)$", &suM))
			lines[i] := suM[1] value suM[2], found := true
	if (!found)
		{
		head := "; ---- Set in the Settings window (the dashboard's Settings menu) ----"
		;(the heading before v1.10.0, naming the dashboard's Settings button, counts too: no second heading)
		oldHead := "; ---- Set in the Settings window (the dashboard's Settings button) ----"
		hasHead := false
		for i, line in lines
			if (line == head || line == oldHead)
				hasHead := true
		if (!hasHead)
			lines.Push(""), lines.Push(head)
		lines.Push(key ":" value)
		}
	out := ""
	for i, line in lines
		out .= line "`r`n"
	V1Do(FileDelete, file ".tmp")
	V1Do(FileAppend, out, file ".tmp")
	if (ErrorLevel)
		return false
	V1Do(FileMove, file ".tmp", file, 1)
	return !ErrorLevel
	}

;---- finding things ----

;python.exe whose pythonw.exe the bot's vision helper will find (Vision.ahk: on the PATH or in
;%LOCALAPPDATA%\Programs\Python\Python3*) - never the Microsoft Store stub (WindowsApps)
SuPython()
	{
	pathVar := EnvGet("PATH")
	Loop Parse, pathVar, "`;"
		{
		dir := Trim(A_LoopField)
		if (dir != "" && !InStr(dir, "WindowsApps") && FileExist(dir "\pythonw.exe") && FileExist(dir "\python.exe"))
			return dir "\python.exe"
		}
	best := ""
	Loop Files, A_AppData "\..\Local\Programs\Python\Python3*", "D"
		if (FileExist(A_LoopFilePath "\pythonw.exe") && FileExist(A_LoopFilePath "\python.exe"))
			best := A_LoopFilePath "\python.exe"
	return best
	}

;Ahk2Exe with a v2 base, i.e. what build.cmd needs ("" if not): v2's AutoHotkey64.exe - in v2\ (a v2.x.y folder
;when several are installed), or the root's when it's v2. (v2 port: the scripts are v2 now - v1 looked for a v1.1 base,
;the v1 installer's Unicode 64-bit.bin or v1.1's AutoHotkeyU64.exe, the same way)
SuAhk()
	{
	for each, root in [A_ProgramFiles "\AutoHotkey", A_AppData "\..\Local\Programs\AutoHotkey"]
		{
		if (!FileExist(root "\Compiler\Ahk2Exe.exe"))
			continue
		if (SubStr(V1Try(FileGetVersion, root "\AutoHotkey64.exe"), 1, 2) = "2.")
			return root
		Loop Files, root "\v2*", "D"
			if (SubStr(V1Try(FileGetVersion, A_LoopFilePath "\AutoHotkey64.exe"), 1, 2) = "2.")
				return root
		}
	return ""
	}

;A program on the PATH (as the system sees it now: after an install the PATH of this process is old)
SuWhere(exe)
	{
	;(v1's RegRead of a value that isn't there: blank - v2 throws)
	sysPath := V1Try(RegRead, "HKLM\SYSTEM\CurrentControlSet\Control\Session Manager\Environment", "Path")
	userPath := V1Try(RegRead, "HKCU\Environment", "Path")
	procPath := EnvGet("PATH")
	all := procPath ";" sysPath ";" userPath
	Loop Parse, all, "`;"
		{
		dir := Trim(A_LoopField)
		if (dir = "")
			continue
		;(%USERPROFILE% and the like, as the registry keeps them)
		if (InStr(dir, "%"))
			{
			buf := Buffer(4096 * 2, 0)
			DllCall("ExpandEnvironmentStrings", "Str", dir, "Ptr", buf, "UInt", 4096)
			dir := StrGet(buf)
			}
		if (FileExist(dir "\" exe))
			return dir "\" exe
		}
	if (exe = "winget.exe" && FileExist(A_AppData "\..\Local\Microsoft\WindowsApps\winget.exe"))
		return A_AppData "\..\Local\Microsoft\WindowsApps\winget.exe"
	return ""
	}

;How many of the bot's files carry the "downloaded from the internet" mark (Zone.Identifier)
SuMarkedCount()
	{
	tmp := A_Temp "\su_marked.txt"
	V1RunWait(A_ComSpec " /c powershell -NoProfile -ExecutionPolicy Bypass -Command `"(Get-ChildItem -LiteralPath " UpPsQuote(A_ScriptDir) " -Recurse -File | Get-Item -Stream Zone.Identifier -ErrorAction SilentlyContinue | Measure-Object).Count`" > `"" tmp "`" 2>nul", , "Hide")
	n := V1FileRead(tmp)
	V1Do(FileDelete, tmp)
	n := Trim(n, " `t`r`n")
	return (n ~= "^\d+$") ? n + 0 : 0
	}

;---- running and the log ----

;Runs a command hidden and puts what it printed in the log (log false: quietly). Its exit code
SuRun(cmd, log := true)
	{
	tmp := A_Temp "\su_out_" A_TickCount ".txt"
	if (log)
		SuLogLine("> " cmd)
	V1RunWait(A_ComSpec " /c `"" cmd " > `"" tmp "`" 2>&1`"", A_ScriptDir, "Hide")
	code := ErrorLevel
	if (log)
		{
		out := V1FileRead(tmp)
		;(progress bars: only what's left after the last carriage return of each line)
		text := ""
		Loop Parse, out, "`n"
			{
			;(a line can also end in two: pip's do)
			line := RegExReplace(RTrim(A_LoopField, "`r"), "s).*\r", "")
			line := RTrim(RegExReplace(line, "[^\x20-\x7E]", ""), " ")
			if (line != "" && !RegExMatch(line, "^[\s\-\\|/]+$"))
				text .= "   " line "`r`n"
			}
		if (text != "")
			SuAppend(text)
		SuLogLine("  (exit code " code ")")
		}
	V1Do(FileDelete, tmp)
	return code
	}

SuLogLine(text)
	{
	SuAppend(text "`r`n")
	}

SuAppend(text)
	{
	len := DllCall("GetWindowTextLength", "Ptr", SuLogHwnd)
	DllCall("SendMessage", "Ptr", SuLogHwnd, "UInt", 0xB1, "Ptr", len, "Ptr", len)
	DllCall("SendMessage", "Ptr", SuLogHwnd, "UInt", 0xC2, "Ptr", 0, "Str", text)
	DllCall("SendMessage", "Ptr", SuLogHwnd, "UInt", 0xB7, "Ptr", 0, "Ptr", 0)
	}

;A long path shortened for the status column
SuShort(path)
	{
	return StrLen(path) > 48 ? "..." SubStr(path, -45) : path
	}

#Include "%A_ScriptDir%\Updater.ahk"
#Include "%A_ScriptDir%\Watch.ahk"
#Include "%A_ScriptDir%\CheatEngine.ahk"
#Include "%A_ScriptDir%\V1Compat.ahk" ; (v2 port: the v1 behaviours it keeps)

;###############  v1's labels, as functions  ###############
SuInstall(A_GuiEvent:="", A_GuiControl:="", Info:="", *) { ; (v1: the label SuInstall - the Install button's, and gosub)
	global
	local v1Keep := V1Thread() ; (v1: each thread had its own ErrorLevel)
	if (SuBusy)
		return
	V1GuiSubmit(Su, false)
	SuBusy := 1
	Su["SuGo"].Enabled := false
	;(first: copied to the Programs folder - Setup starts again from there and does the rest; this one goes. Another
	;version picked in the Version list: downloaded and put there, or in this folder - then the rest goes on here)
	suPick := SuPicked()
	if (IsObject(suPick) || SuIn)
		{
		;(this folder's own put in your Programs folder: the latest switches updating by itself back on there, if
		;an older one put in before switched it off)
		suHomeRes := IsObject(suPick) ? SuInstallVersion(suPick) : SuInstallHome("", UpVersion() != "" && UpVersion() = SuLatestTag() ? "back" : "")
		if (suHomeRes = 1)
			ExitApp()
		if (suHomeRes = -1)
			{
			SuLogLine("")
			SuLogLine(IsObject(suPick) ? "Stopped: nothing else was done (see above). Pick `"" UpVersion() " - this one`" in the Version list to set this folder up as it is." : "Stopped: nothing else was done (see above). Untick `"" Su["SuIn"].Text "`" to set this folder up as it is.")
			Su["SuGo"].Enabled := true
			SuBusy := 0
			return
			}
		}
	if (SuPy)
		SuInstallPython()
	if (SuPk)
		SuInstallPackages()
	if (SuUn)
		SuUnblock()
	if (SuUp)
		SuToken()
	if (SuSm)
		SuStartMenu()
	if (SuSh)
		SuShortcut()
	if (SuPa)
		SuAddPath()
	if (SuWa)
		{
		SuLogLine("== Open with Wizard101")
		SuLogLine(WatchSet(A_ScriptDir, true) ? "on: a watcher starts with Windows (" WatchLink() ") and opens the bot in standby when Wizard101 starts - press " WatchBotKey(A_ScriptDir "\AutoFarmer") " in the game to start it" : "couldn't make the Startup folder's shortcut")
		}
	if (SuCe)
		SuInstallCe()
	if (SuAh)
		SuInstallAhk()
	if (SuGi)
		SuInstallGit()
	SuLogLine("")
	SuLogLine("Done. The statuses above are looked at again.")
	SuCheck()
	Su["SuGo"].Enabled := true
	SuBusy := 0
	return
}
;##############################################
SuStartBot(A_GuiEvent:="", A_GuiControl:="", Info:="", *) { ; (v1: the label SuStartBot - the Start the bot button's)
	global
	local v1Keep := V1Thread() ; (v1: each thread had its own ErrorLevel)
	;(the launcher - its exe, or its script when Setup runs as one: Watch.ahk BotProgram)
	if (FileExist(A_ScriptDir "\Wiz-Maxxing.exe") || FileExist(A_ScriptDir "\Wiz-Maxxing.ahk"))
		{
		BotRun(A_ScriptDir "\Wiz-Maxxing", "", A_ScriptDir)
		return
		}
	if (FileExist(A_ScriptDir "\AutoFarmer\Autofarmer.exe") || SuAhk() != "")
		BotRun(A_ScriptDir "\AutoFarmer\Autofarmer", "", A_ScriptDir "\AutoFarmer")
	else
		MsgBox("There's no AutoFarmer\Autofarmer.exe here - download the zip from the GitHub Releases page (it has the exes), or install AutoHotkey v2 and run build.cmd.", "Wizard101 bot setup", 48)
	return
}
;##############################################
SuGuiClose(A_GuiEvent:="", A_GuiControl:="", Info:="", *) { ; (v1: the labels SuGuiClose and SuGuiEscape - one body; the Close button's)
global
;(v1: the window stayed open when the GuiClose label returned - v2 hides it unless the Close callback returns true)
return SuGuiEscape()
}
;##############################################
SuGuiEscape(*) { ; (v1: the label SuGuiEscape)
	global
	if (SuBusy)
		{
		msgResult := MsgBox("Setup is still installing. Close anyway?", "Wizard101 bot setup", 52)
		if (msgResult = "No")
			return true
		}
	ExitApp()
}

;(v2 port, CONVENTIONS.md "Blank start": v1 started every variable blank; v2 leaves it unset and throws on
;reading it. The entry script calls this first thing: this file's globals start blank, as in v1)
SetupBlank()
	{
	global SuLog := "", SuPyS := "", SuPkS := "", SuUnS := "", SuShS := "", SuAhS := "", SuGiS := "", SuPy := "", SuPk := "", SuUn := "", SuSh := ""
	global SuAh := "", SuGi := "", SuGo := "", SuStart := "", SuSm := "", SuSmS := "", SuUp := "", SuUpS := "", SuPa := "", SuPaS := "", SuWa := ""
	global SuWaS := "", SuIn := "", SuInS := "", SuLogHwnd := "", SuBusy := "", SuMovedFrom := "", SuMovedDo := "", SuMovedPid := ""
	global SuCe := "", SuCeS := ""
	global SuMovedSaved := ""
	global SuVer := "", SuVerS := "", SuVerList := "", SuRels := "", SuRelsErr := ""
	}
