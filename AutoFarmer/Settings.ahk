#Warn Unreachable, Off
; Settings.ahk - the Settings window (the dashboard's Settings > Settings..., or the tray menu): the mouse and the bot's
; waits, and how it plays its cards. AHK v1.1, functions and labels only; #Included by Autofarmer.ahk.
;
; Every setting is a line in PlayerStats.txt (key:value) - the window only shows them. Save writes the ones you
; changed there, each in its own line with its comment kept (one the file doesn't have yet goes at its end),
; and the bot uses them from its next click or round on: no restart. Point at a setting to see what it does.
; The dashboard's menu bar and a settings file loaded set them the same way (CfgApply); SettingsFile.ahk writes
; them to a file of your own (File > Save settings as...) and reads one back (File > Load settings from...).
; It looks like GIMP's Preferences (2026-11-30): the pages listed on the left, the page's settings on the right - a
; switch, a number's box with - and +, or a list each - and Help, PlayerStats.txt, Reset, OK and Cancel at the bottom.
; Drag its edge or corner to resize it: it keeps that size, and the page it was on, for the next time it opens
; (dashboard.ini [settingswin]).
;
; Also here: the mouse put back where it was when the bot took it (MouseGrab / MouseLetGo, mousereturn), and your mouse
; locked while the bot uses it (MouseLockOn / MouseLockOff, mouselock).

;The window; its help line and its note by the buttons; each setting's control (key -> hwnd), the value it
;showed (key -> value) and the help for each label and control (hwnd -> text); the help on show
global CfgHwnd, CfgHelpText, CfgNote, CfgCtls, CfgShownVals, CfgHelps, CfgHelpShown
;The view: simple (only the most used settings - CfgSimpleKeys) or all of them; changes not saved yet, kept across a
;switch of view ({key: value}); where the window was (the switch opens it there again)
global CfgSimple, CfgPending, CfgReopenX, CfgReopenY
;The page to open on when it's made again (CfgRemake - else dashboard.ini [settingswin] page); the list of pages (a
;TreeView) and its items (item -> the page's name); the pages (name -> {gui, rows, pos, viewH, contentH...}) and the one
;on show; the window's other parts and sizes (CfgLayout); - and + (and the number boxes): hwnd -> {edit, s, by}, and the
;one held down
global CfgReopenTab, CfgTree, CfgTreeIds, CfgPages, CfgPageOn, CfgParts, CfgSteps, CfgStepHeld
;Where the mouse was when the bot took it (MouseGrab), whether that's kept, and when it was taken
global MouseHomeX, MouseHomeY, MouseHomeSet, MouseHomeAt
;Cards of kinds switched off discarded this round (RoundStart clears it; at most discardmax)
global DiscardOffCount

;The settings seen working in the game on your PCs: a * before their names in the window (CfgShow). Taken from the
;evidence on 2026-11-28 - the bot's logs and battle records, the release notes' checks, the commits and the notes kept
;while watching the bot: each did its job in the game. Not here: no sign yet that it has run in the game, or it ran and
;didn't do its job well (gamefront, mousereturn, fleeon, quicksell, speedhack, puzzles, deckzone...). Add a key once
;you've seen it work
CfgTried()
	{
	static tried := ""
	if (!IsObject(tried))
		{
		tried := Map()
		for each, k in ["handsoffon", "handsoff", "mouselock", "gamehigh", "hungload", "mousespeed", "clickwait", "clickrandom"
			, "clickafter", "roundwait", "discardafter", "discardlook", "healat", "enemyspells", "potionat", "potionwalk"
			, "autoupdate", "collectmem", "mousesteer", "mobavoid", "mobradius", "mobgrow", "cardlogic", "healthocr"
			, "killmargin", "memclicks", "useblades", "usetraps", "usereshuffle", "reboost", "solotraps", "discardunused"
			, "learnupgrade", "planner", "battlerec", "overlay", "overlaymapat", "overlaymapsize", "overlaylogat"
			, "overlaylines", "overlaylogwidth", "overlaytext", "overlayback"]
			tried[k] := 1
		}
	return tried
	}

;Every setting in the window, in order: {key, label, kind: "check" (on/off), "num" (lo to hi) or "pick" (picks:
;1, 2, ...), def: its default, help}. {key: "-"} is a heading - a page of the window: page its name in the list,
;sub what it's about (else ""), icon its icon (a character of Windows' Segoe MDL2 Assets font); {key: "|"} is left out.
;kind: "action" is no setting but a button that opens a window (button: its words - CfgAction): no def, no value, never
;in PlayerStats.txt or a settings file. LoadStats (KillCalc.ahk) takes the defaults from here too, for a PlayerStats.txt
;without the line
CfgList()
	{
	static list := ""
	if (IsObject(list))
		return list
	list := []
	list.Push(V1Obj({key: "-", label: "THE MOUSE AND WAITS", page: "Mouse and waits", sub: "", icon: 0xE962}))
	list.Push(V1Obj({key: "handsoffon", label: "Wait for me while I play", kind: "check", def: 1
		, help: "While you use the keyboard or mouse yourself the bot waits: no battle rounds, no walking, no potions. (The dashboard's Bot menu: Wait for me switches it too.) On again, with 3 seconds, every time the bot starts - it never takes the mouse from you as it starts."}))
	list.Push(V1Obj({key: "handsoff", label: "Wait for me: seconds after you stop", kind: "num", lo: 0, hi: 3600, def: 3
		, help: "How long after your last key press, click or mouse move the bot carries on. 0 = it never waits for you."}))
	list.Push(V1Obj({key: "mouselock", label: "Lock my mouse while the bot uses it", kind: "check", def: 1
		, help: "While the bot has the mouse - a battle round, a click, a mouse turn while walking (the whole walk with Walk with the mouse only), a potion, login or quick sell click - your mouse can't move the pointer, and over Wizard101 its buttons and wheel do nothing (what you do with it then doesn't count as you playing). The keyboard always stays free: {key:bot} stops the bot and frees the mouse, and with Wait for me on any key leaves the round to you. Freed at once when Wizard101 isn't the window in front (Alt+Tab), and if nothing's renewed it for 15 s. Off: your mouse always works - moving it makes the bot wait for you, as Wait for me says."}))
	list.Push(V1Obj({key: "gamefront", label: "Bring Wizard101 to the front when needed", kind: "check", def: 0
		, help: "When the quest arrow shows (walking) or a battle round is up and Wizard101 isn't the window in front, the bot brings it to the front - walking, only once you've left the keyboard and mouse alone 3 s. Off: click into it yourself. Also the dashboard's Bot menu: Bring Wizard101 to the front."}))
	list.Push(V1Obj({key: "gamehigh", label: "Run Wizard101 at High priority", kind: "check", def: 1
		, help: "Each Wizard101 the bot sees (both, with carry mode) is set to High priority in Windows once - as Task Manager's Details tab does with Set priority, High. The game builds a menu, card or enchant it hasn't shown for a while (the spellbook, the backpack, a card click) while you wait, and that freeze is shorter at High priority. A priority you set yourself afterwards is left as it is while the bot runs (a restart of the bot sets it to High again - switch this off to keep your own). Never Realtime. Off: the games it raised go back to Normal."}))
	list.Push(V1Obj({key: "traybot", label: "Put the bot's window in the tray", kind: "check", def: 0
		, help: "On: the dashboard's X (Alt+F4 in it too) and its minimise button put it in the tray instead - the bot plays on. Double-click the tray icon, or {key:dash}, to bring it back - the tray menu's Exit, or {key:quit}, stops the bot. Off: its X stops the bot, as before."}))
	list.Push(V1Obj({key: "traygame", label: "Put Wizard101 in the tray", kind: "check", def: 0
		, help: "On: Alt+F4 in Wizard101, its own X and - windowed - its minimise button hide it in the tray instead: the game keeps running, and the bot is off meanwhile (on again once it's back, if it was on). The tray menu's Show Wizard101 brings it back - so do switching this off and the bot closing or starting. Not with two game windows open or during a reconnect. The taskbar's Close window, the game's own Quit and Task Manager still close it. Off: as ever."}))
	list.Push(V1Obj({key: "hungload", label: "Restart Wizard101 stuck on a loading screen (minutes, 0 = never)", kind: "num", lo: 0, hi: 120, def: 5
		, help: "A zone change that never finishes - the game's log says it began this long ago and has written nothing but its memory notes for 3 minutes, and neither the spellbook nor a battle round has shown since: asks (yes in 60 s if nobody answers), closes Wizard101 and starts it again, logging in with the saved login (the Login page, or the tray menu's Set Wizard101 login...). Needs Auto-reconnect on. 2026-10-23: a defeat's trip back hung 69 minutes."}))
	list.Push(V1Obj({key: "mousereturn", label: "Put the mouse back afterwards", kind: "check", def: 1
		, help: "When the bot takes the mouse - a battle round, a click out of battle - it goes back to where it was once the bot's done (not if you've used the mouse or keys meanwhile). Off: it's left in the middle of the game."}))
	list.Push(V1Obj({key: "mousespeed", label: "Mouse speed (0 = jump there)", kind: "num", lo: 0, hi: 100, def: 1
		, help: "How the mouse moves to what it clicks: 0 jumps straight there, 1 is the fastest glide, higher numbers glide slower (100 is the slowest)."}))
	list.Push(V1Obj({key: "clickwait", label: "Wait before each click (ms)", kind: "num", lo: 0, hi: 5000, def: 40
		, help: "Between the mouse getting there and the click. Raise it if the game misses clicks."}))
	list.Push(V1Obj({key: "clickrandom", label: "...plus a random wait up to (ms)", kind: "num", lo: 0, hi: 5000, def: 0
		, help: "A random 0 to this many ms more before each click, so the clicks aren't evenly timed. 0 = none."}))
	list.Push(V1Obj({key: "clickafter", label: "Wait after clicks (% of the usual)", kind: "num", lo: 0, hi: 1000, def: 50
		, help: "The wait after a card and after its target (300 ms at 100). Lower is faster - raise it if a target click gets missed after a card."}))
	list.Push(V1Obj({key: "roundwait", label: "Wait before playing a round (ms)", kind: "num", lo: 0, hi: 30000, def: 0
		, help: "From a round showing up (its Pass button) to the bot's first look at the hand. 0 = at once."}))
	list.Push(V1Obj({key: "discardafter", label: "Wait after each discard (ms)", kind: "num", lo: 250, hi: 5000, def: 400
		, help: "After each right-click that discards a card from the hand, while the rest slide together (250 at the least)."}))
	list.Push(V1Obj({key: "discardlook", label: "Wait before looking at the hand again (ms)", kind: "num", lo: 0, hi: 5000, def: 700
		, help: "After discarding, while the hand slides together, before the cards are looked at again."}))
	list.Push(V1Obj({key: "-", label: "HEALTH", page: "Health", sub: "", icon: 0xEB51}))
	list.Push(V1Obj({key: "healat", label: "Heal under this % of health (0 = never)", kind: "num", lo: 0, hi: 100, def: 40
		, help: "In battle: a healing card (the heal1 / heal2 pictures) on yourself when your health is under this %. 0 = never."}))
	list.Push(V1Obj({key: "enemyspells", label: "Predict the enemies' spells", kind: "check", def: 1
		, help: "Each round: what each enemy will most likely cast - its spells off the Wizard101 wiki (Fandom), looked up once and kept; its pips guessed from the round; what it was seen casting (the game's own log) - and the chance their hits kill you this round. In debug.log ('enemy spells:') and on the dashboard (Threat; each enemy's every spell on its Cards tab). Needs the vision helper."}))
	list.Push(V1Obj({key: "defendat", label: "...defend first at this % chance to die (0 = never)", kind: "num", lo: 0, hi: 100, def: 30
		, help: "When the chance this round's enemy hits kill you is this % or more and no hit in hand ends the battle: a heal on yourself (heal1 / heal2), else Tower Shield, before anything else. 0 = only show the odds."}))
	list.Push(V1Obj({key: "potionat", label: "Drink a potion under this % (0 = never)", kind: "num", lo: 0, hi: 100, def: 40
		, help: "Out of battle: a potion (Ctrl+O) when your health is under this % - out of potions, the bot buys more with gold. 0 = never."}))
	list.Push(V1Obj({key: "potionwalk", label: "Walk to the potion seller by the map", kind: "check", def: 1
		, help: "Out of potions: to Hilda Brewer in Wizard City's Commons by the zone's map - a Recall to your Mark (anywhere in the Commons) or End in Wizard City - X, Fill All, drink. No recording needed. Off: the recorded ways (tray menu Record potion buying)."}))
	list.Push(V1Obj({key: "fleeon", label: "Flee when out of cards", kind: "check", def: 1
		, help: "Completely out of cards (none in hand, two rounds running): flee and try again with a full deck. Never for no hit in hand or out of mana."}))
	list.Push(V1Obj({key: "-", label: "THE BACKPACK", page: "Backpack", sub: "", icon: 0xE7B8}))
	list.Push(V1Obj({key: "quicksell", label: "Quick sell the backpack when it's full", kind: "check", def: 0
		, help: "After a battle, when the game shows the backpack full (Prospector Zeke's alert on the right - the game's memory, never a picture; the game's own N/M has to read full): B, Quick Sell, each gear group (hats, robes, shoes, weapons, athames, amulets, rings, decks) and the pets' with ALL - No to Crowns Items - and SELL, for gold. Never in a dungeon run or a dungeon zone (between a run's goes, back outside at its start, as after one), and not after one unless ticked below (with the gear pass, gearswap, on: the gear groups are, once it compared them - the Deck and Pet groups stay held) - a dungeon you walked into yourself isn't known as one: switch quick sell off there. A group an Equipment Set's item is in is left out. Locked items are never sold: lock gear you want to keep. Tray menu: Quick sell the backpack now, and a rehearsal that stops at the confirmation (quicksell:2 in PlayerStats.txt does that after battles, at most once an hour)."}))
	list.Push(V1Obj({key: "quicksellpets", label: "...pets too", kind: "check", def: 1
		, help: "On: the Pet group is sold too, with ALL - every pet in the backpack but the locked ones (the game never quick sells a locked item) and the Crowns items (No to the game's 'include Crowns Items?' box); Yes to the game's pets box only when its count is the confirmation's. A Crown-shop pet or an Equipment Set's pet in the backpack keeps the WHOLE group out (no pet is sold then), and so does a pet to keep for the wanted talents in pets.txt (README: Perfect pets - every pet, while the bot can't read their talents yet). Off: pets are kept."}))
	list.Push(V1Obj({key: "quicksellafterdungeon", label: "...even with a dungeon's drops in it", kind: "check", def: 0
		, help: "Off: after a dungeon (a dungeon run, or a zone entered through a sigil) the next full backpack is not sold - you're told, so you can look through it first; it's sold again once 10 items have gone from it (the bot's own sales not counted), or you ask from the tray. With the gear pass (gearswap) on, its gear groups are sold once every piece is compared and none is better - only the Deck and Pet groups stay held, you're told. On: sold like any other. Inside a dungeon it's never sold (a dungeon run, one the bot went into through its sigil and its deeper zones - not one you walked into yourself)."}))
	list.Push(V1Obj({key: "gearswap", label: "Compare gear before selling (advice only)", kind: "check", def: 0
		, help: "On: before a full backpack is quick sold, and after each dungeon run, your worn gear and the backpack's are read from the game's memory (read only - vision\gearmem.py) and, slot by slot (hat, robe, shoes, weapon, athame, amulet, ring - never decks, pets or mounts), a piece better for you is worked out (vision\gearrank.py: your damage, pierce, critical, block, accuracy and health from your stats; the gear's own stats aren't confirmed yet - a piece whose stat sizes aren't read goes by its level) - logged 'Gear: ...', a tray tip for a new one. A REHEARSAL: nothing is equipped or clicked - put the piece on yourself. A better piece in the backpack (or one it couldn't judge - its details not read) holds the quick sell, and you're told; every piece compared and none better: it's sold - after a dungeon too, but without the Deck and Pet groups (decks and pets are never compared): the dungeon's hold keeps them, you're told, till it ends as it would without this ('...even with a dungeon's drops in it' says how). A dungeon run's new pieces are logged in learned\drops\ (its 'Until its gear is swapped' box on the Dungeons tab needs this). Hidden in PlayerStats.txt: gearmargin:2 (the % a piece must be better by), gearweight.off:1, gearweight.def:0.5, gearweight.pip:0.3, gearweight.heal:0 (what counts - one number a line; each left out: your party battle role's), gearlevel:N (your level, if the game's memory doesn't give it). Off: quick sell and dungeon runs as before."}))
	list.Push(V1Obj({key: "gearsets", label: "...plan pieces of an Equipment Set too", kind: "check", def: 0
		, help: "Off: a better piece for a slot whose worn piece is in one of your Equipment Sets is shown as held, and you're asked once (Discord) to re-save that set after you swap it - else the set's Ctrl+N (a deck's Equipment Set) puts the old piece back; a backpack piece that's in a set is kept for it. On: those are planned like any other (you re-save your sets yourself). The bot never saves a set."}))
	list.Push(V1Obj({key: "-", label: "WALKING", page: "Walking", sub: "", icon: 0xE805}))
	list.Push(V1Obj({key: "battlesonly", label: "Battles only - never move the wizard", kind: "check", def: 0
		, help: "For a wizard riding another's mount (the driver takes it everywhere), or wherever the bot must only fight: out of battle it moves nothing - quest walking stays off at every start ({key:walk} says why and doesn't walk), no party following, dungeon run, puzzle try or potion run (a potion is still drunk when health is low; out of potions it only alerts; out of mana it alerts and plays on, no hold), no mob-loop, lore or afk move. It waits for battles and plays them as ever - the party's battle roles too. Quick sell can't tell a dungeon the driver takes it into: keep quick sell off on a passenger. Also the tray menu's Battles only."}))
	list.Push(V1Obj({key: "collectmem", label: "Collect quest items by the game's memory", kind: "check", def: 1
		, help: "A 'Collect N <things>' goal whose things lie about the zone (Piece Of Coral in The Grotto): their places are read from the game's memory (read-only) and the nearest is walked to round walls and mobs and picked up, then the next. None seen: it roams and walks into monsters as before. Off: only that. The dashboard's map shows them as green diamonds."}))
	list.Push(V1Obj({key: "speedhack", label: "Walk faster with Cheat Engine's speedhack", kind: "check", def: 0
		, help: "Cheat Engine speeds the game up: the bot presses its speedhack hotkeys - the walking key while it walks, the 1x key for battles, talking, dialogues, shops, near the goal, getting round an obstacle, when you play, {key:bot}, and when it stops. Setup.exe's 'Cheat Engine speedhack' sets it all up: installs Cheat Engine and puts the bot's script in it - it attaches itself to Wizard101 (again after the game restarts) and the two keys below set the speed - and the bot starts Cheat Engine when this is on. Without that, in Cheat Engine: Settings > Hotkeys - 'Speedhack speed' entries for the two keys below, one at the speed below, one at 1, 'Disable when released' unticked (the tray menu's Speedhack items press a key 3 s after you pick them, to set them there). Not set up by Setup, attach Cheat Engine again after Wizard101 restarts. The bot checks how fast the wizard turns and stops using the speedhack for the run if the game isn't sped up. Risky: KingsIsle may notice."}))
	list.Push(V1Obj({key: "speedfactor", label: "...the speed its walking key sets (2 = twice as fast)", kind: "num", lo: 1, hi: 50, def: 2
		, help: "The speed you gave Cheat Engine's walking key: the bot's turn and wait times are divided by it. 2-5 work best; above 5 turns are made at normal speed."}))
	list.Push(V1Obj({key: "speedkeyfast", label: "...Cheat Engine's walking key", kind: "pick", def: 2, picks: ["F13", "F14", "F15", "F16", "F17", "F18", "F19", "F20", "F21", "F22", "F23", "F24"]
		, help: "The key you set in Cheat Engine for the walking speed."}))
	list.Push(V1Obj({key: "speedkeynormal", label: "...Cheat Engine's 1x key", kind: "pick", def: 1, picks: ["F13", "F14", "F15", "F16", "F17", "F18", "F19", "F20", "F21", "F22", "F23", "F24"]
		, help: "The key you set in Cheat Engine for normal speed (1)."}))
	list.Push(V1Obj({key: "mousesteer", label: "Turn with the mouse while walking", kind: "check", def: 1
		, help: "Walking, the wizard is turned with the mouse (the right button held, the mouse slid) - at once, so it doesn't stop at corners - when you've left the keyboard and mouse alone 3 s, out of battle, by the game's memory, no window open over the game. The mouse goes back where it was. Turns on the spot stay A/D. Off: A/D only, as before."}))
	list.Push(V1Obj({key: "walkmouse", label: "Walk with the mouse only (no movement keys)", kind: "check", def: 0
		, help: "Every walk of the bot's - quests, the potion seller and its recorded ways, dungeon runs (recorded ones too), the party, the mob loop, the afk step - is made with the mouse alone: W, A, S, D, Q, E and the arrow keys are never pressed. Both buttons held in the middle of the scene walk the wizard forward; a turn is the mouse slid with the right button held (as far as A/D would have turned him - standing, the camera turns and a short press of both turns him to it); a back-up is a turn round, a walk and a turn back. Your mouse is held by the bot the whole walk (Lock my mouse applies) and Wizard101 has to be the window in front; nothing's pressed while a window is open over the middle of the game. The buttons are let go at a loading screen and pressed again after it, and at once when the bot stops, walking goes off, a battle starts or you take over. X, Space, Page Up / Down, Home, End and Ctrl+O stay keys. Off: the movement keys, as before."}))
	list.Push(V1Obj({key: "mobavoid", label: "Keep away from mobs (not the quest's)", kind: "check", def: 1
		, help: "Walking (quests, the potion seller): the route goes round the zone's mobs - read from the game's memory, read-only - so no battle starts on the way. Not the mobs the quest is about (named in its goal, or standing at it), and not while collecting. With no way round, it waits for the mob to move off (25 s at most). The dashboard's Map shows them: red dots."}))
	list.Push(V1Obj({key: "mobshape", label: "...what they see", kind: "pick", def: 2, picks: ["A circle all round", "A semi-circle in front", "A cone in front"]
		, help: "The shape round each mob the route keeps out of - a mob notices you there. In front: which way it faces is read from the game (unknown: the whole circle), and a little room is kept all round its body. The dashboard's Map draws it."}))
	list.Push(V1Obj({key: "mobradius", label: "...how far they notice you (game units)", kind: "num", lo: 100, hi: 3000, def: 300
		, help: "How far the shape reaches from a mob. More: safer, but narrow streets may leave no way round (then it waits for the mob to turn or move)."}))
	list.Push(V1Obj({key: "mobcone", label: "...the cone's width (degrees; a cone only)", kind: "num", lo: 5, hi: 180, def: 60
		, help: "With 'A cone in front': how wide the cone is. Players say 50 to 120."}))
	list.Push(V1Obj({key: "mobbody", label: "...their reach all round (semi-circle / cone)", kind: "num", lo: 60, hi: 1500, def: 120
		, help: "With a semi-circle or cone in front: how far round the rest of each mob the route keeps away too - a mob notices you beside or behind it from nearer than in front."}))
	list.Push(V1Obj({key: "mobgrow", label: "...more after each battle a mob not the quest's starts", kind: "check", def: 1
		, help: "Caught by a mob the quest doesn't need (not collecting, not one in the goal line, not right after X at the goal): the reach is raised to where it caught you from, and a bit - its front's (how far they notice you) when it caught you in front, its reach all round when from the side or behind. 1500 at most; set them back in Settings any time."}))
	list.Push(V1Obj({key: "mobshrink", label: "...less after 10 minutes walking without one", kind: "check", def: 1
		, help: "Every 10 minutes of walking without a mob the quest doesn't need catching the wizard, both reaches are made a tenth smaller - never below what you set yourself here (else 300 and 120) - so the routes don't go the long way round for nothing. A catch raises them again (the setting above)."}))
	list.Push(V1Obj({key: "mobwall", label: "...wait at a line of mobs with no way round", kind: "check", def: 0
		, help: "Mobs standing in a line - gaps of less than 250 between what each one sees - count as one wall: the route goes all the way round its end where it can, on or off. With no way round (a street the line stands across): on, the wizard stands still till the line opens (25 s at most, then walks through the gap, still out of their reach and sight); off, it walks through the gap at once, out of their reach and sight, as before. Off by default: the gap's width hasn't been measured in the game yet. The dashboard's Map shades the closed gaps."}))
	list.Push(V1Obj({key: "duelavoid", label: "...and other players' battles", kind: "check", def: 0
		, help: "With 'Keep away from mobs' on: the route also goes round other players' battles - the duel circles read from the game's memory, read-only - so the wizard doesn't walk into one and join it. With no way round, it waits for the battle to end (4 minutes at most), then walks on past it, round its edge where there's room. Off by default: how the game keeps those circles in its memory hasn't been checked in the game yet (vision\bossmem.py --duels). The dashboard's Map shows them: violet circles."}))
	list.Push(V1Obj({key: "routeheat", label: "...prefer the ways that worked before", kind: "check", def: 1
		, help: "Each time the wizard gets to a quest goal (or a zone's way out) and the goal moves on, the way it walked there is kept (AutoFarmer\routes\heat\, one file a zone) - with mob avoidance on and you not playing on the way -, weighed by how well it went: a detour, a wait, standing stuck or a battle on the way count against it; older walks count less. On: of two ways about as long, the route takes the one whose walks went well (8% cheaper at most - never a way more than 9% longer; walls stay walls, and mobs are kept away from as before). Off: kept all the same, not used. The dashboard's Map shades them orange. Delete a zone's file to forget it. quests.jsonl there: how long each quest took."}))
	list.Push(V1Obj({key: "puzzles", label: "Try to open a blocked way (puzzles)", kind: "check", def: 1
		, help: "The way to the goal blocked for good at one spot - a gate or a door that won't open (a door or gate object there by the game's memory, or still stuck there after the usual tries), in a dungeon or a building: before telling you, the bot tries what usually opens one, checking after each try - the enemies standing off to the sides fought (one camp at a time; never a boss, never one beyond the block), things with a prompt nearby X'd (never with Crowns, never a teleporter, sigil or shop), the zone's NPCs talked to. Then the notice, saying what it tried. At most twice an hour at one spot. Off: the notice at once, as before."}))
	list.Push(V1Obj({key: "puzzlelearn", label: "...learn from me when I solve one", kind: "check", def: 1
		, help: "After a 'needs you' notice (or while it waits at a blocked way), what you do to get past is recorded - the enemies you fight (which kind, where), what you press X at or talk to (its name, where), nothing else you type - and saved in learned\puzzles.txt once the way opens or the goal moves on. The next time (any character; copy the file to use it on another PC) the bot does it itself first. Mouse clicks on things aren't seen: press X."}))
	list.Push(V1Obj({key: "puzzlestate", label: "...go by a gate's state in the game's memory", kind: "check", def: 0
		, help: "A gate's or door's state (open / shut) read from the game's memory - its ObjectStateBehavior, read-only (vision\statemem.py). On: a state that changed since a try began counts as the way maybe open (the bot walks through to see; while it waits at the gate it looks once you're away a minute; a recording of what you do ends there), one still the same counts as shut, and a door in an open state (Open, Unlocked...) that isn't its zone file's starting one isn't taken as the block. Off: the state is only written in debug.log - doors and collision walls going from the game's memory decide, as before. Turn it on once python vision\statemem.py --watch at a gate shows its state change when it opens."}))
	list.Push(V1Obj({key: "puzzlelevers", label: "...try levers the game names nowhere", kind: "check", def: 0
		, help: "A lever, pedestal or book the game gives no name, found through the zone's own triggers: an object with no name whose template's name has the words of one of their use events ('PedestalUsed': CL-Pedestal-01 - a guess by the name), at most 2 of the things with a prompt, one whose trigger opens the gate at the block first. On: X'd with the things with a prompt - at any press prompt within 150 of it (never with Crowns on it, never a teleporter or shop), so it can be a neighbour's prompt. Off: only named in debug.log's plan line ('levers (zone's triggers - not tried...)'), the tries as before. Turn it on once python vision\puzzlefile.py --find <zone> <event> has shown which object fires the event."}))
	list.Push(V1Obj({key: "sigilhome", label: "Leave a sigil that won't start, and come back", kind: "check", def: 0
		, help: "Off: a sigil that won't start stops the walking with a notice, nothing pressed. On: the quest's own sigil (the arrow leads to it - not one walked past) whose X doesn't start it - 30 s on, still in the same zone with no loading screen by the game's log - 3 times in a row (2 within 30 minutes of a relog): it's left and come back to - a Mark there (Page Down), Home, the Recall (Page Up) back, X again. Your Mark is never moved when it's the potion seller's (potionmark on, buying recorded at your Mark): the Commons (End) and the walk back instead. The Mark way needs the mana globe read at 20 or more. Once in 30 minutes at a sigil; still not starting: walking off and a notice. A dungeon run: after its second X that didn't load, the Mark way only (once a run)."}))
	list.Push(V1Obj({key: "|"}))
	list.Push(V1Obj({key: "-", label: "HOW IT PLAYS ITS CARDS", page: "Cards", sub: "How it plays its cards", icon: 0xE7FC}))
	list.Push(V1Obj({key: "cardlogic", label: "Card logic", kind: "pick", def: 1, picks: ["Boost first, then hit", "Hit first (fast)", "Boss: boost first - mobs: hit first"]
		, help: "Boost first: traps on the boss, blades, the bubble and aura, then the biggest hit it can cast. Hit first: the biggest hit it can cast as soon as it has one, boosting only in rounds it has none (quick on weak mobs). Boss/mobs: boost first in a boss battle - a boss you've picked ({key:boss}), or one the game's memory shows among the enemies - else hit first."}))
	list.Push(V1Obj({key: "boostmax", label: "Boosts before each hit (0 = all it has)", kind: "num", lo: 0, hi: 20, def: 0
		, help: "Boosting first: at most this many boost cards (blades, traps, bubble, aura) go before a hit it can cast. 0 = every one it has."}))
	list.Push(V1Obj({key: "healthocr", label: "Kill check: hit at once if that kills", kind: "check", def: 1
		, help: "Reads every enemy's health off the nameplates, and if a hit in hand already kills them all it's cast at once instead of more boosts. (Options > 2D Combat Display must be on.)"}))
	list.Push(V1Obj({key: "killmargin", label: "Kill check margin (%)", kind: "num", lo: 0, hi: 200, def: 15
		, help: "A hit only counts as a kill when its least damage is this % more than the health left (covers shields and misreads)."}))
	list.Push(V1Obj({key: "memclicks", label: "Click cards and plates where the game's memory has them", kind: "check", def: 0
		, help: "On: the cards are clicked where the game's memory (read-only) has them in your hand - the pictures only when it can't tell - but only at a window size where the memory's card boxes have been seen lining up with the ones the bot sees on the screen, 3 looks in a row (debug.log: 'Memory card boxes'); and your own plate (when no picture finds it) and the enemies' plates are clicked where the memory has them - the kill check then reads the enemies' health from the memory even with the kill check's OCR off (off the screen still for an Alt+1 boss or a boss whose health the game hides). Off (the default): the cards and plates are found on the screen as before; the memory's card boxes are only compared with the screen's in debug.log, so you can see whether they line up before switching this on. Read from the memory either way: your school, your health, the enemies' health, and in a party your wizards' health (who the healer heals) and the hitter's school (the blader's blades) - the screen's reading when it can't be read. All of it only with one game window open: with two or more the memory may be the other window's wizard, so everything comes off the screen as before."}))
	list.Push(V1Obj({key: "useblades", label: "Use blades (and Sharpen)", kind: "check", def: 1
		, help: "Off: blades and Sharpen aren't played (with Discard cards it never plays on, they're discarded)."}))
	list.Push(V1Obj({key: "usetraps", label: "Use traps and Feint on the boss (and Potent)", kind: "check", def: 1
		, help: "Off: traps, Feint and Potent aren't played (with Discard cards it never plays on, they're discarded). Traps only ever go on a boss you picked ({key:boss})."}))
	list.Push(V1Obj({key: "usebubble", label: "Use the bubble (global)", kind: "check", def: 1
		, help: "Off: your school's bubble isn't played (with Discard cards it never plays on, it's discarded)."}))
	list.Push(V1Obj({key: "useaura", label: "Use the aura", kind: "check", def: 1
		, help: "Off: your school's aura isn't played (with Discard cards it never plays on, it's discarded)."}))
	list.Push(V1Obj({key: "usewand", label: "Use the wand's hit", kind: "check", def: 1
		, help: "Off: the wand's own card (e.g. Minor Clash) isn't played - and isn't counted as a hit without mana when fleeing."}))
	list.Push(V1Obj({key: "usetower", label: "Use Tower Shield", kind: "check", def: 1
		, help: "Off: Tower Shield isn't played (with Discard cards it never plays on, it's discarded)."}))
	list.Push(V1Obj({key: "usereshuffle", label: "Use Reshuffle", kind: "check", def: 1
		, help: "Off: Reshuffle isn't played (with Discard cards it never plays on, it's discarded)."}))
	list.Push(V1Obj({key: "drawenchant", label: "Draw treasure cards for an enchant that kills", kind: "check", def: 0
		, help: "No hit in hand ends the battle, but one would with an enchant on it (any - Strong's +100 counted) and there's none in hand: Draw from your treasure-card deck till one comes. Draw is greyed out with 7 cards, so one card is discarded first - never a treasure card, the hit, or an enchant. Then the kill check again: the hit goes enchanted if it kills; else the enchant's kept. At most 3 draws a round, 6 a battle."}))
	list.Push(V1Obj({key: "reboost", label: "Boost again after each hit", kind: "check", def: 0
		, help: "After each hit its blades and traps may be cast again for the next one - a blade's other copies stay in hand for it (as a Hitter, or with the party off - not with {key:boost}'s pick). Off: each is cast once a battle - its other copies are discarded (below)."}))
	list.Push(V1Obj({key: "solotraps", label: "I fight alone (count my traps)", kind: "check", def: 0
		, help: "Your traps and Feint go on the boss you picked (Alt+1), else - every battle - on the enemy with the most health. On: the kill check counts them on that enemy. Leave it off when others fight with you: their hits use your traps up without the bot seeing it."}))
	list.Push(V1Obj({key: "pipsave", label: "Save pips for a finishing hit (rounds)", kind: "num", lo: 0, hi: 20, def: 3
		, help: "Up to this many rounds, pips are saved for a hit in hand that ends the battle once it's affordable. 0 = never."}))
	list.Push(V1Obj({key: "discardunused", label: "Discard cards it never plays", kind: "check", def: 1
		, help: "Every round, cards in hand the bot doesn't play (and kinds switched off above) are discarded with a right-click so it draws ones it can use. Not treasure cards it learned (discarding one uses it up), nor spells set to Never discard on the dashboard's Spells tab."}))
	list.Push(V1Obj({key: "discardmax", label: "...at most this many a round", kind: "num", lo: 0, hi: 7, def: 3
		, help: "The most cards it never plays that are discarded in one round (not the blade and trap copies it can't cast again)."}))
	list.Push(V1Obj({key: "discardspent", label: "...and blade and trap copies it can't cast again", kind: "check", def: 1
		, help: "With Boost again after each hit off, each blade and trap is cast once a battle (and once more sharpened, or made potent): its other copies in hand can't go, so they're discarded and the hand draws cards it can use. One is kept while a Sharpen (a Potent, for a trap) in hand or still in the deck could make it go. Needs the vision helper's read of the game's hand, and its card boxes seen lining up with the screen's. Never a treasure or item card's copy. Up to 3 copies of one blade or trap a round, not counted in the most a round above. Only as a Hitter (or with the party off), not in dual mode. Off: they wait in hand till a Reshuffle."}))
	list.Push(V1Obj({key: "discardunaffordable", label: "Discard hits it can't cast yet", kind: "check", def: 0
		, help: "A hit you haven't the pips for is discarded instead of kept for a later round."}))
	list.Push(V1Obj({key: "learnupgrade", label: "Make room for stronger learned hits", kind: "check", def: 1
		, help: "A learned hit 15% or more stronger than your weakest in hit1-3 takes its place, out of battle; hit1-3 stay weakest to strongest (the cheapest, your only all-enemies hit, X-pip and hitNkeep:1 slots stay put). Undo: Forget it or change its kind on the Spells tab. One school off: <school>.learnupgrade:0."}))
	list.Push(V1Obj({key: "planner", label: "Plan each round in the simulator (advice only)", kind: "check", def: 0
		, help: "In each round the bot plays itself - after the kill check, defending and the heals - every card in your hand (and a pass) is tried in the battle simulator from that very round on: your hand, pips and health and the enemies' health from the game's memory (read only), the blades, traps and aura the bot counts, the rest of your main deck shuffled and treasure cards drawn the bot's way, the rest of the battle played your settings' way - each play up to 100 times in 0.3 s. debug.log says what it would play and how often that won ('Plan: would play Tempest on all (won 92% in 3 rounds ...)'), and the battle recorder keeps it with what was played. Advice only: the bot still plays its own way - it never changes a card. Learned plays (from the battles recorded: per school, all schools' while yours has few) only tip near-equal plays. Needs navmem on and one game window open; not in dual mode or as a party's blader or healer (but a party leader's with partyorders on). Off: nothing asked."}))
	list.Push(V1Obj({key: "deckzone", label: "Put on the deck that fits the zone's enemies", kind: "check", def: 0
		, help: "Out of battle, with no boss ahead, each in-game deck in an Equipment Set (the Cards tab's From game links them) is fought in the battle simulator against the enemy groups you've fought most in this zone (the battles recorded), each with the settings the bot would play it with (its deck profile's over yours; a deck with no profile: yours and those its cards call for; a group with a boss as a boss fight). Of your decks for the same use as the one the bot picked (collect, farming, dungeon, anything else - never a boss deck), the one that wins clearly more often (5 points, or as often in a round fewer) is put on instead - debug.log says so ('Deck: <name> - the simulator's pick for <zone>'s enemies: 92% won...'). Not the deck pinned on the Cards tab or a dungeon run's. A zone with no battle recorded yet: as now. Off: decks are picked as before."}))
	list.Push(V1Obj({key: "battlerec", label: "Record every battle (to learn from)", kind: "check", def: 1
		, help: "Every battle - yours too - is written down from the game's own log and memory (read only): the enemies, each round's hand, what was played, on whom and why, the damage, the result, your deck. Kept in learned\battles\ (about 5 MB a day of play; old months zipped), never sent anywhere. Off: nothing is recorded."}))
	list.Push(V1Obj({key: "-", label: "NEW SPELLS AND SPELL QUESTS (NOT BUILT YET)", page: "New spells", sub: "Putting new spells in a deck - not built yet", icon: 0xE945}))
	list.Push(V1Obj({key: "deckadd", label: "Put new spells in the deck (not built yet)", kind: "check", def: 0
		, help: "New, NOT BUILT YET - leave it off. What's built either way (with navmem on and the vision helper running): out of battle, about every 10 minutes, the spells your wizard knows are read from the game's memory (read only) and kept in learned\spellbook_<wizard>.txt; a spell that wasn't there is written in debug.log once ('Spells: new spell Thunder Snake (Storm, 1 pip, Damage)') - the first look at a wizard only writes its file. On: a new spell is also announced - a tray tip and the Discord alert, to add it to a deck yourself - and kept for when the bot can put it in a deck itself (stronger hits, heals, blades and shields of your school, within the deck's limits: vision\spellplan.py); that needs the deck page's windows, not seen in the game yet. Treasure and item cards would never be touched."}))
	;(trainspells and spellquests: out of the window for now - hidden: 1, the user asked 2026-11-30 - till they're built;
	;still read from PlayerStats.txt as ever. Take the hidden: 1 away to show them again)
	list.Push(V1Obj({key: "trainspells", label: "Spend training points at the trainers (not built yet)", kind: "check", def: 0, hidden: 1
		, help: "New, NOT BUILT YET - leave it off: on, debug.log says once that it isn't built, nothing else happens. What it's for: the training points spent at the trainers, by a set plan per school (trainplans.txt - a draft, every spell name in it still to be checked in the game; your own copy in learned\trainplans.txt wins): the trainer walked to, the planned spell learned. It needs the training points and the trainer's window read from the game first. python vision\spellplan.py --school <yours> --live says what the plan would train next. Gold only: training points are never bought (that takes Crowns)."}))
	list.Push(V1Obj({key: "spellquests", label: "Take and do spell quests (not built yet)", kind: "check", def: 0, hidden: 1
		, help: "New, NOT BUILT YET - leave it off: on, debug.log says once that it isn't built, nothing else happens. What it's for: a spell quest made the tracked quest in the quest book as soon as one is open - the walker then does it as any other - and the main quest tracked again once it's done. It needs to know what marks a spell quest (the helper's /quests lists every quest with all its properties) and the quest book's windows first. The walker already does the tracked quest; NPCs with a '!' (a quest on offer) aren't talked to."}))
	list.Push(V1Obj({key: "-", label: "NETWORK (THE DASHBOARD'S NETWORK TAB)", page: "Network", sub: "The dashboard's Network tab", icon: 0xE968}))
	list.Push(V1Obj({key: "neton", label: "Show this bot to the others on your home network", kind: "check", def: 0
		, help: "Its state (PC, version, wizard, zone, on/off, Play for me, what it's doing, health, mana, deaths, last log line) goes to every bot on your home network with this on, and theirs shows on the dashboard's Network tab - with their log and game when you pick one (with a network PIN set: only between bots with the same PIN). Windows asks once to let Python through its firewall: allow it on Private networks (your network has to be set to Private). The log lines another PC sees have your Windows account's folder shown as %USERPROFILE%. Off: nothing sent or listened for."}))
	list.Push(V1Obj({key: "netport", label: "...on the port", kind: "num", lo: 1024, hi: 65535, def: 47150
		, help: "The same on every PC. UDP for finding each other, TCP for the log, the picture and commands."}))
	list.Push(V1Obj({key: "netpin", label: "...network PIN for commands, log and game (0 = none)", kind: "num", lo: 0, hi: 99999999, def: 0
		, help: "The Network tab's buttons (bot on, bot off, Play for me off, restart) only work between bots with the same PIN, not 0. Play for me can only be switched off from the network - on only at that PC (its dashboard's button or tray menu). Set (not 0), it also guards this bot's log and game picture: only a bot with the same PIN sees them on its Network tab; 0: any PC on your home network sees them. After 5 wrong PINs from one PC within 10 minutes, that PC's commands are refused till those tries are 10 minutes old; after 20 from all PCs, every PC's are. Wrong PINs on the log or picture count toward the lockout too. Every PC needs this version or newer: an older one can't send commands to it or see its log and game when a PIN is set (it says the other PC's version doesn't match - update both)."}))
	list.Push(V1Obj({key: "-", label: "UPDATES", page: "Updates", sub: "", icon: 0xE896}))
	list.Push(V1Obj({key: "autoupdate", label: "Update by itself: look every (minutes, 0 = never)", kind: "num", lo: 0, hi: 1440, def: 10
		, help: "A new version on GitHub is downloaded while the bot plays on, then installed with no question: the bot closes itself for it once it's out of battle, nothing's loading and you've left the keyboard and mouse alone a minute (Play for me: no wait) - not during a dungeon run or a recording - and starts again as it was: on, off or in standby, Play for me, walking ({key:walk}), auto-reconnect and Learn every card as they were. Your settings, learned cards and routes are kept, as with the dashboard's Help > Check for updates. A version that won't install 3 times is left to that. 0: only when you pick it."}))
	list.Push(V1Obj({key: "-", label: "ALERTS", page: "Alerts", sub: "", icon: 0xEA8F}))
	list.Push(V1Obj({key: "logmirror", label: "Copy the log to OneDrive (help from another PC)", kind: "check", def: 0
		, help: "debug.log is also written to your OneDrive folder (Wiz-Maxxing logs\<this PC's name>), with a picture of the game every 2 minutes and at each alert (the newest 15) - OneDrive syncs it to your other PCs, so the bot can be followed from there. Nothing else is sent anywhere."}))
	list.Push(V1Obj({key: "alertson", label: "Discord alerts when the wizard needs you", kind: "check", def: 1
		, help: "Stuck, out of potions or mana, logged out, a quest that needs you...: a message to your Discord channel - once its webhook is set (Set up... under this, or the tray menu's Discord alerts...). The same alert at most once in 10 minutes."}))
	list.Push(V1Obj({key: "alertsetup", label: "...where they go: your Discord channel's webhook", kind: "action", button: "Set up..."
		, help: "Set the webhook of the Discord channel the alerts go to (Discord: the channel's Edit Channel > Integrations > Webhooks > New Webhook > Copy Webhook URL): paste it in - it's typed hidden and kept only in Windows Credential Manager (never in PlayerStats.txt, a settings file or debug.log) - and a test message is sent. Left empty: a test message to the one set. OFF: it's removed. The same as the tray menu's Discord alerts...."}))
	;(the Login page: what auto-reconnect logs in with - no setting of its own, the button only)
	list.Push(V1Obj({key: "-", label: "WIZARD101 LOGIN", page: "Login", sub: "What auto-reconnect logs back in with", icon: 0xE72E}))
	list.Push(V1Obj({key: "loginsetup", label: "Your Wizard101 username and password", kind: "action", button: "Set...", help: "The login auto-reconnect types into the game's login box when the game has closed, hangs on a loading screen or logs you out: your username and password, asked one after the other - kept only in Windows Credential Manager (the password encrypted), never in a file or debug.log. The same as the tray menu's Set Wizard101 login.... Without it, the bot can't start the game again by itself."}))
	list.Push(V1Obj({key: "-", label: "PARTY (ONE WIZARD PER PC, SAME HOME NETWORK)", page: "Party", sub: "One wizard per PC, same home network", icon: 0xE716}))
	list.Push(V1Obj({key: "partysetup", label: "This wizard's party name, and a follower's leader PC", kind: "action", button: "Set up..."
		, help: "The party window: this wizard's name in the party, its part (Off / Leader / Follower - the setting below), a follower's leader PC address (this PC's own is shown there, to type on the others) and its part in a party battle. OK there keeps the name and the address (party.ini) and sets the two settings at once - shown here too. The same as the tray menu's Party...."}))
	list.Push(V1Obj({key: "partyrole", label: "This wizard in the party", kind: "pick", def: 1, picks: ["Off", "Leader - quests, the others follow", "Follower - goes where the leader goes"]
		, help: "Leader: quests as now, and waits while a follower is far, in another zone or not ready. Follower: goes where the leader goes instead of its own quest - to it, through the door it took, into its battles. Set this wizard's party name, and on a follower the leader PC's address, with Set up... at the top of this page (or the tray menu's Party...). The leader's PC asks once (Windows) to let Python through its firewall - allow it on Private networks."}))
	list.Push(V1Obj({key: "partyport", label: "...the party's port", kind: "num", lo: 1024, hi: 65535, def: 47140
		, help: "The leader's bot listens for its followers on this port of your home network; the same on every PC in the party."}))
	list.Push(V1Obj({key: "partysecret", label: "...the party secret (0 = none)", kind: "num", lo: 0, hi: 999999999, def: 0
		, help: "A number of your own (up to 9 digits), the same on every PC in the party: the bots sign their party messages with it, so no other device on your home network can join the party or take a follower's place. With one PC's secret not the same as another's (or set on one and 0 on the other), they don't party - the party's status and debug.log, on both PCs, say 'the party secret doesn't match - set the same party secret on every PC'. The PCs' clocks have to be right (a minute apart at most). It never goes onto the network itself, nor into debug.log or a settings file. 0: none - any bot on your home network can join, as before."}))
	list.Push(V1Obj({key: "partynear", label: "...a follower stays this near the leader", kind: "num", lo: 80, hi: 2000, def: 250
		, help: "A follower walks to within this many game units of the leader, and walks again once the leader is twice as far."}))
	list.Push(V1Obj({key: "partywaitdist", label: "...the leader waits for one farther than", kind: "num", lo: 300, hi: 10000, def: 800
		, help: "The leader stops while a follower is farther than this (game units), in another zone, loading or not ready."}))
	list.Push(V1Obj({key: "partywaitmax", label: "...but for at most (s, 0 = no waiting)", kind: "num", lo: 0, hi: 900, def: 60
		, help: "How long the leader waits for one follower; after that it walks on without it till it's been near again. 0: it never waits. A follower that says it can't follow - the leader teleported (End, Home, a sigil, a potion run) or went through a door that didn't take it - isn't waited for either, till it's been near again."}))
	list.Push(V1Obj({key: "partytpdoors", label: "...a follower trusts the helper's teleport guess", kind: "check", def: 0
		, help: "The leader's helper tells a door the leader walked through from a teleport (End, Home, a sigil, a potion run - it stood still before its zone changed). On: a follower doesn't walk to where the leader teleported from - it says it can't follow and waits there, and the leader walks on without it. Off: it walks there all the same, as before, and gives the spot up after 3 tries; the guess only goes to debug.log. Not checked in the game yet: leave it off till the helper's log (party: A -> B: walked through a door / a teleport) has been right for your doors."}))
	list.Push(V1Obj({key: "partytp", label: "...a lost follower teleports to the leader", kind: "check", def: 1
		, help: "A follower that can't follow (no door it walked through leads to the leader's zone, or the leader's door didn't take it) or is stuck five times on the way teleports to the leader with the game's Group button (bottom left, shown while you're in a group in the game: invite the follower to the leader's group) and its Teleport. Each click target comes from the game's memory, nothing near the word Crown is clicked, a question it doesn't know is answered No. At most once a minute, not in battle or while you're playing. debug.log: 'Party: lost (...) - teleporting to ...'."}))
	list.Push(V1Obj({key: "partyride", label: "...a follower presses X to ride the leader's mount", kind: "check", def: 1
		, help: "Standing by the leader (partynear), a follower reads the prompt at the bottom of the game and presses X at one to ride the leader's mount (Press X to Ride, Mount, Board or Join, or one with the leader's name), again whenever it shows (after a zone change or a battle). Any other prompt by the leader is logged once and left alone."}))
	list.Push(V1Obj({key: "partybattle", label: "...in a party battle this wizard is the", kind: "pick", def: 1, picks: ["Hitter - plays as now", "Blader - boosts the party's hitter", "Healer - heals the party, else boosts"]
		, help: "A battle with more of the party's wizards on your side: Hitter plays as now. Blader puts its blades on the party's hitter (the wizard set to Hitter, else the leader) and its traps on the enemy the hitter goes for, casting them again after each of its hits, Tower Shield on it, and hits only for a kill or with nothing else to do. Healer heals whichever of you is lowest under 'Heal under this %', shields them, else boosts as a blader. Each wizard's name has to be known: one battle on its own first. One school's wizard its own: <school>.partybattle:2 in PlayerStats.txt. {key:boost} on a plate: the boosts go there (a friend without the bot)."}))
	list.Push(V1Obj({key: "partyhitround", label: "...a blader or healer times its boosts to the hit", kind: "check", def: 0
		, help: "The party's hitter says which round its planned hit goes out in (the earliest its pips allow) and each wizard its place in your side's cast order. On (on the blader's or healer's PC): its blades and traps wait till the hit is due - that very round when it casts before the hitter, else the round before - and meanwhile it plays as with none in hand (Tower Shield, a hit only with nothing else to do). debug.log says so ('party hit round: <hitter>'s hit is due in round 6 ...'). The hitter needs this version too (an older one says nothing: boosts as ever). Off: boosts go on as soon as they can, as before."}))
	list.Push(V1Obj({key: "partyorders", label: "...the leader plans the team's round (advice only)", kind: "check", def: 0
		, help: "On every PC of the party (each on this version), and planner on the leader's. Each follower's bot sends the leader's the hand its helper read from the game's memory (read only), with its pips and health. The leader's planner tries the whole team's round in the battle simulator with those hands (its round takes about 1.5 s longer) and sends each follower the card it would have it play. A follower waits up to 3 s in its round for it and only writes it to debug.log ('Plan: the leader would have you play Stormblade (won 80%, 12 tries) ...') - the battle recorder keeps it with what was played. Advice only: nothing is ever cast from it, the follower plays its own way as ever. A follower whose hand isn't in when the leader plans is played its role's way. A round the leader doesn't plan (a kill, a defence, a heal, its bot off) is told at once. No order (an older bot, the leader too slow): its own way - after two rounds in a row with none it stops waiting that battle, after six till an order comes. A blader or healer leader plans too, in a round a follower's hand is in. Off on a PC: it sends, waits for and writes nothing new."}))
	list.Push(V1Obj({key: "-", label: "TWO CLIENTS ON ONE PC (CARRY MODE)", page: "Carry mode", sub: "Two clients on one PC", icon: 0xE748}))
	list.Push(V1Obj({key: "carrymain", label: "In carry mode's battles the main wizard", kind: "pick", def: 1, picks: ["Plays its own hand", "Blader - boosts the carry", "Healer - heals, else boosts the carry", "Passes - the carry fights alone"]
		, help: "Carry mode ({key:carry}): two Wizard101 clients on this PC - the main wizard (the one picked with {key:main}, else the window in front when carry mode went on) quests, and the other, the carry, rides along and fights with it. Each round the main plays first, then the carry. Plays its own hand: the main is played as the bot plays any wizard - its own cards, deck and school. Blader: its blades and traps go on the carry (the party's Blader, with the carry as the hitter) and it hits only for a kill or with nothing else to do. Healer: heals whichever of the two is lowest under 'Heal under this %', else boosts as a blader. The carry's name is read from its own game client in the first round it plays - till then the main hits. Passes: the main passes at once and the carry fights alone (as before). Each wizard's blades, traps, planned hit and deck are kept apart."}))
	list.Push(V1Obj({key: "-", label: "THE OVERLAY (OVER THE GAME)", page: "Overlay", sub: "Over the game", icon: 0xE81E}))
	list.Push(V1Obj({key: "overlay", label: "Show the map and the log over the game", kind: "check", def: 0
		, help: "The zone map round your wizard and the newest log lines (coloured as on the dashboard), drawn see-through over Wizard101 - borderless or windowed, not exclusive full screen - only while Wizard101 is the window in front and not minimised. Clicks go through it to the game, it never takes the focus, and Windows keeps it out of every screen capture: the bot's own screen reading can't see it (nor can your screenshots or recordings). Each time it's switched on a small pink square shows for a moment on the game - the bot checking that. Needs Windows 10 version 2004 or newer and the vision helper (it draws both) - otherwise it stays off and debug.log says why. {key:overlay} or the tray menu switches it too."}))
	list.Push(V1Obj({key: "overlaymapat", label: "...the map", kind: "pick", def: 2, picks: ["Off", "Top left", "Top right", "Bottom left", "Bottom right"]
		, help: "Where the map goes over the game, or Off: the dashboard's Map - you (the arrow, the way you face), the path, the planned route, the quest goal, mobs and quest items - see-through, its empty parts clear. With the log in the same corner the log goes next to it (under it at the top, above it at the bottom). dashboard.ini [overlay]: mapdx / mapdy move it by pixels, mapspan is how much of the zone it shows (game units across, 4000) - read when it's switched on."}))
	list.Push(V1Obj({key: "overlaymapsize", label: "...the map's size (% of the game's height)", kind: "num", lo: 15, hi: 60, def: 28
		, help: "The map is a square this tall: 28 is a little over a quarter of the game's height."}))
	list.Push(V1Obj({key: "overlaylogat", label: "...the log", kind: "pick", def: 2, picks: ["Off", "Top left", "Top right", "Bottom left", "Bottom right"]
		, help: "Where the log goes over the game, or Off: the newest lines of the dashboard's log in its colours (View > Log colours...), the newest at the bottom, older ones fainter, a line too long cut short. dashboard.ini [overlay]: logdx / logdy move it by pixels."}))
	list.Push(V1Obj({key: "overlaylines", label: "...the log's lines", kind: "num", lo: 3, hi: 30, def: 10
		, help: "How many of the newest lines it shows (fewer when they don't fit)."}))
	list.Push(V1Obj({key: "overlaylogwidth", label: "...the log's width (% of the game's width)", kind: "num", lo: 20, hi: 90, def: 38
		, help: "Longer lines are cut short with ..."}))
	list.Push(V1Obj({key: "overlaytext", label: "...the log's text size (%)", kind: "num", lo: 60, hi: 200, def: 100
		, help: "100 is about 15 pixels on a 1080-high game, bigger on a bigger one."}))
	list.Push(V1Obj({key: "overlayback", label: "...the dark box behind them (%, 0 none)", kind: "num", lo: 0, hi: 90, def: 35
		, help: "How dark the rounded box behind the map and the log is: 0 none (only the map's floor and the text), 90 almost solid."}))
	list.Push(V1Obj({key: "overlayopacity", label: "...how solid it is (%)", kind: "num", lo: 20, hi: 100, def: 90
		, help: "The map and the log as a whole: 100 as drawn, lower lets more of the game through."}))
	return list
	}

;The settings the simple view shows - the most used ones
CfgSimpleKeys()
	{
	static keys := ""
	if (!IsObject(keys))
		{
		keys := V1Obj()
		for each, k in ["handsoffon", "mouselock", "gamefront", "gamehigh", "traybot", "traygame", "healat", "potionat", "potionwalk", "fleeon", "quicksell", "enemyspells", "defendat", "battlesonly", "mobavoid", "mousesteer", "walkmouse", "speedhack"
			, "cardlogic", "healthocr", "drawenchant", "alertson", "partyrole", "partybattle", "carrymain", "overlay"
			, "alertsetup", "partysetup", "loginsetup"]
			keys[k] := 1
		}
	return keys
	}

;CfgList as the view shows it: all of it, or (simple) only CfgSimpleKeys' settings - never one hidden for now (hidden:
;1) -, the headings that have some under them, no "|" column breaks
CfgViewList()
	{
	keys := CfgSimple ? CfgSimpleKeys() : "", out := [], head := ""
	for each, s in CfgList()
		{
		if (s.key = "-")
			head := s
		else if (s.key != "|" && !s.hidden && (!CfgSimple || keys.Has(s.key)))
			{
			if (IsObject(head))
				out.Push(head), head := ""
			out.Push(s)
			}
		}
	return out
	}

;A help text's keys ({key:<id>}: {key:boss} -> Alt+1...) as they're set now - the Keys tab's, Hotkeys.ahk (CfgList is
;made once, the window afresh each time it opens)
CfgKeyWords(text)
	{
	while (RegExMatch(text, "\{key:(\w+)\}", &m))
		text := StrReplace(text, m[0], HkText(m[1]))
	return text
	}

;Opens the window - made afresh, with the values in use now - or brings it to the front if it's open. Laid out as GIMP's
;Preferences (the user asked, 2026-11-30): dark; on the left the list of pages, each with its icon (CfgList's headings);
;at the top the page's name in a strip; under it the page's settings - a switch for on / off, a box with - and + for a
;number, a list to pick from - scrolled when they don't all fit; under them the help for what the mouse is over; at the
;bottom Help, PlayerStats.txt, Reset, OK and Cancel. The size you leave it at and its page are kept (dashboard.ini
;[settingswin] width, height, page): it opens so again
CfgShow()
	{
	static hooked := 0
	global CfgCtls, CfgShownVals, CfgHelps, CfgHelpShown, CfgSimple, Cfg, CfgHwnd, CfgReopenX, CfgReopenY, CfgPending ; (v1 globals it sets)
	global CfgTree, CfgTreeIds, CfgPages, CfgPageOn, CfgParts, CfgSteps, CfgReopenTab
	if (CfgHwnd && WinExist("ahk_id " CfgHwnd))
		{
		WinActivate("ahk_id " CfgHwnd)
		return
		}
	;(the help follows the mouse: WM_MOUSEMOVE. A page's scroll bar: WM_VSCROLL; the wheel over a page scrolls it - not a
	;list or number under the mouse: WM_MOUSEWHEEL. - and + held down step on: WM_LBUTTONDOWN, WM_LBUTTONDBLCLK; Up and
	;Down in a number's box step it: WM_KEYDOWN)
	if (!hooked)
		{
		OnMessage(0x200, CfgHover), OnMessage(0x115, CfgVScroll), OnMessage(0x20A, CfgWheel)
		OnMessage(0x201, CfgStepDown), OnMessage(0x203, CfgStepDown), OnMessage(0x100, CfgStepKey)
		hooked := 1
		}
	;(v1: Gui, Cfg:New destroyed a Cfg window still there)
	CfgDestroy()
	CfgCtls := V1Obj(), CfgShownVals := V1Obj(), CfgHelps := V1Obj(), CfgHelpShown := ""
	CfgPages := V1Obj(), CfgTreeIds := V1Obj(), CfgSteps := V1Obj(), CfgParts := V1Obj(), CfgPageOn := ""
	CfgSimple := ViewSimple("settings")
	;(-DPIScale: every place and size here is in pixels - CfgPx turns window units, 96 an inch, into them - as the scroll
	;bars and the switches' and buttons' own drawing are. WS_CLIPCHILDREN: no flicker of the window's own grey over them)
	Cfg := Gui("+Resize -DPIScale +0x2000000", "Wizard101 bot " BotVersion() " - settings"), CfgHwnd := Cfg.Hwnd
	Cfg.OnEvent("Close", CfgGuiClose)
	Cfg.OnEvent("Escape", CfgGuiEscape)
	Cfg.OnEvent("Size", CfgGuiSize)
	Cfg.BackColor := "3C3C3C"
	Cfg.MarginX := 0, Cfg.MarginY := 0
	CfgDarkFrame(CfgHwnd)
	;(the pages: each heading's settings that the view shows. One under the setting before it ("...pets too") goes
	;indented under it, and that one's name is bold - as GIMP's sections)
	cfgOrder := [], cfgPg := ""
	for each, cfgS in CfgViewList()
		{
		if (cfgS.key = "|")
			continue
		if (cfgS.key = "-")
			{
			cfgPg := V1Obj({name: cfgS.page, sub: cfgS.sub, icon: cfgS.icon, rows: [], pos: 0, viewH: 0, contentH: 0, gui: "", lw: "", lh: ""})
			CfgPages[cfgS.page] := cfgPg, cfgOrder.Push(cfgS.page)
			continue
			}
		cfgUnder := SubStr(cfgS.label, 1, 3) = "..."
		if (cfgUnder && cfgPg.rows.Length && !cfgPg.rows[cfgPg.rows.Length].child)
			cfgPg.rows[cfgPg.rows.Length].parent := true
		cfgPg.rows.Push(V1Obj({s: cfgS, child: cfgUnder, parent: false}))
		}
	;(how tall a number's box is in the pages' font - the lists, buttons and switches are made to match - and one line of
	;a setting's name)
	Cfg.SetFont("s10 w400", "Segoe UI")
	cfgProbe := Cfg.Add("Edit", "x0 y0 w" CfgPx(60) " r1 Hidden", "0")
	cfgEh := 0
	cfgProbe.GetPos(, , , &cfgEh)
	CfgParts.ctlH := cfgEh, CfgParts.lineH := CfgTextH(cfgProbe, CfgPx(1000), "Ag")
	;(the list of pages, on the left: each with its icon, drawn from Windows' own Segoe MDL2 Assets font; rows 28 high,
	;drawn off the screen first, in GIMP's colours - CfgTreeDraw)
	cfgIl := IL_Create(cfgOrder.Length + 1, 1, false), CfgParts.il := cfgIl
	Cfg.SetFont("s10 w400 cDCDCDC", "Segoe UI")
	CfgTree := Cfg.Add("TreeView", "x0 y0 w100 h100 -Lines -Buttons -HScroll +0x1020 -E0x200 +Border Background242424 cDCDCDC ImageList" cfgIl)
	SendMessage(0x111B, CfgPx(28), 0, CfgTree)
	SendMessage(0x112C, 0x4, 0x4, CfgTree)
	CfgTree.OnNotify(-12, CfgTreeDraw)
	CfgTree.OnEvent("ItemSelect", CfgTreePick)
	cfgWant := CfgReopenTab != "" ? CfgReopenTab : IniRead(A_ScriptDir "\dashboard.ini", "settingswin", "page", "")
	CfgReopenTab := "", cfgPick := 0
	for each, cfgName in cfgOrder
		{
		cfgHi := CfgGlyphIcon(CfgPages[cfgName].icon, SysGet(49))
		cfgN := cfgHi ? IL_Add(cfgIl, "HICON:" cfgHi) : 0
		cfgId := CfgTree.Add(cfgName, 0, "Icon" cfgN)
		CfgTreeIds[cfgId] := cfgName
		if (!cfgPick || cfgName = cfgWant)
			cfgPick := cfgId
		}
	;(under it: Show all settings - every one, or only the most used ones. A switch in the default colour, as the pages')
	Cfg.SetFont("cDefault")
	CfgParts.all := Cfg.Add("Checkbox", "x0 y0 w" CfgPx(40) " h" CfgPx(20) (CfgSimple ? "" : " Checked"))
	CfgParts.all.OnNotify(-12, CfgDrawSwitch)
	CfgParts.all.OnEvent("Click", CfgViewToggle.Bind("Normal"))
	Cfg.SetFont("s9 w400 cDCDCDC", "Segoe UI")
	CfgParts.allText := Cfg.Add("Text", "x0 y0 w10 h10 +0x380", "Show all settings")
	CfgParts.allText.OnEvent("Click", CfgViewToggle.Bind("Normal"))
	cfgAllHelp := "On: every setting. Off: only the most used ones - the others keep their values. (Changes not saved yet to one it would hide are saved first.)"
	CfgHelps[CfgParts.all.Hwnd + 0] := cfgAllHelp, CfgHelps[CfgParts.allText.Hwnd + 0] := cfgAllHelp
	;(the strip at the top: the page's name, what it's about under it when it says, its icon on the right -
	;CfgHeadLayout. Tiles side by side, none over another)
	CfgParts.headPad := Cfg.Add("Text", "x0 y0 w10 h10 Background373737")
	Cfg.SetFont("s13 w600 cDCDCDC", "Segoe UI")
	CfgParts.headTitle := Cfg.Add("Text", "x0 y0 w10 h10 +0x280 Background373737")
	Cfg.SetFont("s9 w400 cA8A8A8", "Segoe UI")
	CfgParts.headSub := Cfg.Add("Text", "x0 y0 w10 h10 +0x280 Background373737")
	Cfg.SetFont("s20 w400 cDCDCDC", "Segoe MDL2 Assets")
	CfgParts.headIcon := Cfg.Add("Text", "x0 y0 w10 h10 +0x281 Background373737")
	;(each page: a window of its own inside this one, with its scroll bar - CfgPageLayout places its rows, CfgPageScroll
	;scrolls them. Made before the buttons: Tab goes from the list of pages to the page, then to the buttons)
	for each, cfgName in cfgOrder
		{
		cfgPg := CfgPages[cfgName]
		cfgG := Gui("-Caption -DPIScale +Parent" CfgHwnd " +0x200000 +E0x10000")
		cfgG.BackColor := "3C3C3C", cfgG.MarginX := 0, cfgG.MarginY := 0
		cfgG.OnEvent("Escape", CfgGuiEscape)
		cfgPg.gui := cfgG
		CfgTheme(cfgG.Hwnd, "DarkMode_Explorer")
		for each, cfgR in cfgPg.rows
			{
			cfgS := cfgR.s
			cfgV := Stats.Has(cfgS.key) ? Stats[cfgS.key] : cfgS.def
			;(a wizard's own value - storm.killmargin... - is used when it fights as that school; the window doesn't
			;change it, so the help says where it is)
			cfgHelp := CfgKeyWords(cfgS.help)
			for each, cfgSch in ["storm", "fire", "ice", "life", "death", "myth", "balance"]
				if (Stats.Has(cfgSch "." cfgS.key))
					cfgHelp .= "  Your " cfgSch " wizard has its own: " cfgSch "." cfgS.key ":" Stats[cfgSch "." cfgS.key] " in PlayerStats.txt (change it there)."
			;(its name: a * before the ones seen working in the game - CfgTried; one under the setting before it without
			;its "..." - "...pets too": "Pets too"; a number's unit - "(ms)" - after its box instead)
			cfgText := (CfgTried().Has(cfgS.key) ? "* " : "") cfgS.label
			cfgText := RegExReplace(cfgText, "^(\* )?\.\.\.\s*(.)", "$1$U2")
			cfgUnit := ""
			if (cfgS.kind = "num" && RegExMatch(cfgText, "\s*\((ms|%|s|minutes|degrees|game units|rounds)(?:[,;]\s*([^)]*))?\)$", &cfgM))
				cfgUnit := cfgM[1], cfgText := SubStr(cfgText, 1, cfgM.Pos[0] - 1) (cfgM[2] != "" ? " (" cfgM[2] ")" : "")
			;(a label the mouse can be over - SS_NOTIFY -, one line centred in its row - SS_CENTERIMAGE, CfgPageLayout
			;takes it off for two -, an & in it shown as one - SS_NOPREFIX)
			cfgG.SetFont("s10 " (cfgR.parent ? "w600" : "w400") " cDCDCDC", "Segoe UI")
			cfgR.label := cfgG.Add("Text", "x0 y0 w10 h10 +0x380", cfgText)
			cfgG.SetFont("s10 w400 cDCDCDC", "Segoe UI")
			;(a change not saved before the view was switched: shown, still to be saved - cfgV stays what's in use)
			cfgNew := (IsObject(CfgPending) && CfgPending.Has(cfgS.key)) ? CfgPending[cfgS.key] : ""
			if (cfgS.kind = "check")
				{
				cfgV := cfgV ? 1 : 0
				;(a check box drawn as a switch - CfgDrawSwitch. In the default colour: one of its own would have AutoHotkey
				;take Windows' theme off it, and with it the drawing it lets the switch do)
				cfgG.SetFont("cDefault")
				cfgC := cfgG.Add("Checkbox", "x0 y0 w" CfgPx(44) " h" CfgPx(22) " Checked" (cfgNew != "" ? cfgNew : cfgV))
				cfgC.OnNotify(-12, CfgDrawSwitch)
				}
			else if (cfgS.kind = "pick")
				{
				cfgV := Max(1, Min(cfgS.picks.Length, Round(cfgV)))
				cfgC := cfgG.Add("DropDownList", "x0 y0 w" CfgPx(200) " R" Min(12, cfgS.picks.Length) " AltSubmit Background242424 Choose" (cfgNew != "" ? cfgNew : cfgV), cfgS.picks)
				CfgTheme(cfgC.Hwnd, "DarkMode_CFD")
				;(its list, dropped down, dark too - Dashboard.ahk DashDropList)
				DashDropList(cfgC.Hwnd)
				;(its list, dropped down, wide enough for its longest picks - CB_SETDROPPEDWIDTH; never narrower than it)
				SendMessage(0x160, CfgPx(330), 0, cfgC)
				;(as tall as a number's box: CB_SETITEMHEIGHT of its shown part)
				cfgDh := 0
				cfgC.GetPos(, , , &cfgDh)
				if (cfgDh != CfgParts.ctlH)
					SendMessage(0x153, -1, SendMessage(0x154, -1, 0, cfgC) + CfgParts.ctlH - cfgDh, cfgC)
				}
			else if (cfgS.kind = "action")
				{
				;(a button that opens a window - CfgAction - drawn as the window's other buttons)
				cfgC := cfgG.Add("Button", "x0 y0 w" CfgPx(120) " h" CfgParts.ctlH, cfgS.button)
				cfgC.OnNotify(-12, CfgDrawButton)
				cfgC.OnEvent("Click", CfgAction.Bind(cfgS.key))
				}
			else
				{
				cfgV := Round(cfgV)
				;(no more digits than its range's top has - Limit: a number typed past it - a network PIN of 9 digits -
				;never brought down to the top silently as OK closes the window)
				cfgC := cfgG.Add("Edit", "x0 y0 w" CfgPx(84) " h" CfgParts.ctlH " Number Limit" StrLen(cfgS.hi) " Background242424", cfgNew != "" ? cfgNew : cfgV)
				CfgTheme(cfgC.Hwnd, "DarkMode_CFD")
				;(- and + by it: a step down or up within its range - CfgStepDown; not in Tab's way: Up and Down in the box
				;do the same)
				cfgG.SetFont("s11 w400 cDCDCDC", "Segoe UI")
				cfgR.minus := cfgG.Add("Button", "x0 y0 w10 h10 -Tabstop", Chr(0x2212))
				cfgR.plus := cfgG.Add("Button", "x0 y0 w10 h10 -Tabstop", "+")
				cfgG.SetFont("s9 w400 cA8A8A8", "Segoe UI")
				cfgR.unit := cfgG.Add("Text", "x0 y0 w10 h10 +0x380", cfgUnit)
				for each, cfgB in [cfgR.minus, cfgR.plus]
					{
					cfgB.OnNotify(-12, CfgDrawButton)
					CfgSteps[cfgB.Hwnd + 0] := V1Obj({edit: cfgC, s: cfgS, by: each = 1 ? -1 : 1})
					CfgHelps[cfgB.Hwnd + 0] := cfgHelp
					}
				CfgSteps[cfgC.Hwnd + 0] := V1Obj({edit: cfgC, s: cfgS, by: 0})
				CfgHelps[cfgR.unit.Hwnd + 0] := cfgHelp
				}
			cfgC.OnEvent("Focus", CfgSeen)
			cfgR.ctl := cfgC
			;(an action row has no value: not one of the settings Save looks at)
			if (cfgS.kind != "action")
				CfgCtls[cfgS.key] := cfgC.Hwnd, CfgShownVals[cfgS.key] := cfgV
			CfgHelps[cfgR.label.Hwnd + 0] := cfgHelp, CfgHelps[cfgC.Hwnd + 0] := cfgHelp
			}
		;(shown once, hidden, at a size of its own: a later Show doesn't size it to its controls - CfgLayout places it)
		cfgG.Show("Hide x0 y0 w" CfgPx(100) " h" CfgPx(100))
		}
	CfgPending := ""
	;(under the pages: the help for what the mouse is over - a long one scrolls)
	Cfg.SetFont("s9 w400 cA8A8A8", "Segoe UI")
	cfgHelpBox := Cfg.Add("Edit", "x0 y0 w10 h10 vCfgHelpText ReadOnly Multi -E0x200 +VScroll -Tabstop Background3C3C3C", "* = seen working in the game. Point at a setting to see what it does. Each is a line in PlayerStats.txt: OK writes the ones you changed there and the bot uses them at once." (CfgSimple ? " These are the most used ones - Show all settings shows the rest." : ""))
	CfgTheme(cfgHelpBox.Hwnd, "DarkMode_Explorer")
	;(the buttons, drawn dark - CfgDrawButton: Help and PlayerStats.txt on the left, Reset, OK and Cancel on the right)
	Cfg.SetFont("s9 w400 cDCDCDC", "Segoe UI")
	CfgParts.help := Cfg.Add("Button", "x0 y0 w10 h10", "Help")
	CfgParts.help.OnEvent("Click", CfgReadMe)
	CfgParts.file := Cfg.Add("Button", "x0 y0 w10 h10", "PlayerStats.txt")
	CfgParts.file.OnEvent("Click", CfgOpenFile.Bind("Normal"))
	CfgParts.reset := Cfg.Add("Button", "x0 y0 w10 h10", "Reset")
	CfgParts.reset.OnEvent("Click", CfgDefaults.Bind("Normal"))
	CfgParts.ok := Cfg.Add("Button", "x0 y0 w10 h10 Default", "OK")
	CfgParts.ok.OnEvent("Click", CfgSave.Bind("Normal"))
	CfgParts.cancel := Cfg.Add("Button", "x0 y0 w10 h10", "Cancel")
	CfgParts.cancel.OnEvent("Click", CfgGuiClose.Bind("Normal"))
	for each, cfgB in [CfgParts.help, CfgParts.file, CfgParts.reset, CfgParts.ok, CfgParts.cancel]
		cfgB.OnNotify(-12, CfgDrawButton)
	CfgHelps[CfgParts.help.Hwnd + 0] := "The bot's README.txt in Notepad - what each part of the bot does."
	CfgHelps[CfgParts.file.Hwnd + 0] := "PlayerStats.txt in Notepad: every setting is a line in it."
	CfgHelps[CfgParts.reset.Hwnd + 0] := "Every setting back to its default in the window - OK saves them, Cancel leaves them as they were."
	CfgHelps[CfgParts.ok.Hwnd + 0] := "Saves the settings you changed to PlayerStats.txt - the bot uses them at once - and closes the window."
	CfgHelps[CfgParts.cancel.Hwnd + 0] := "Closes the window - changes you haven't saved are left out."
	Cfg.SetFont("s9 w400 cB9E2B9", "Segoe UI")
	;(the note - what OK, Reset... did: one line, ... at its end when it's cut short - SS_ENDELLIPSIS; pointed at, the
	;whole of it in the help - CfgHover)
	Cfg.Add("Text", "x0 y0 w10 h10 vCfgNote +0x4380")
	;(its size: as you left it (dashboard.ini [settingswin] width, height - window units), else 900 x 580; no bigger than
	;its monitor. Next to the dashboard when it's up, else in the middle of the main monitor)
	cfgW := IniRead(A_ScriptDir "\dashboard.ini", "settingswin", "width", "")
	cfgH := IniRead(A_ScriptDir "\dashboard.ini", "settingswin", "height", "")
	cfgW := CfgPx(IsInteger(cfgW) && cfgW >= 640 ? cfgW : 900), cfgH := CfgPx(IsInteger(cfgH) && cfgH >= 420 ? cfgH : 580)
	cfgPos := "", cfgAtX := A_ScreenWidth // 2, cfgAtY := A_ScreenHeight // 2
	if (DashHwnd && DashShown)
		{
		;(not a minimised dashboard's place: -32000)
		;(v1: WinGet MinMax / WinGetPos of a window not found gave blanks - no place taken from it; v2 throws, and its
		;WinGetPos unsets the output variables first - the blanks are set in the catch)
		cfgMm := V1Try(WinGetMinMax, "ahk_id " DashHwnd)
		try WinGetPos(&cfgDx, &cfgDy, , , "ahk_id " DashHwnd)
		catch
			cfgDx := "", cfgDy := ""
		if (cfgDx != "" && cfgMm != -1)
			cfgPos := "x" cfgDx + 30 " y" cfgDy + 60 " ", cfgAtX := cfgDx + 30, cfgAtY := cfgDy + 60
		}
	;(the view switched: where the window was)
	if (CfgReopenX != "")
		cfgPos := "x" CfgReopenX " y" CfgReopenY " ", cfgAtX := CfgReopenX, cfgAtY := CfgReopenY, CfgReopenX := ""
	DashMonitorAt(cfgAtX, cfgAtY, &cfgML, &cfgMT, &cfgMR, &cfgMB)
	;(never so short that the list of pages needs a scroll bar - Windows' light one in the dark window: every page's
	;row, 28 high, its border, the switch under it, the buttons, the gaps - when its monitor has the room)
	cfgMinH := Max(CfgPx(420), cfgOrder.Length * CfgPx(28) + 2 + 3 * CfgPx(12) + CfgPx(30) + CfgPx(34))
	cfgW := Max(CfgPx(320), Min(cfgW, cfgMR - cfgML - CfgPx(16))), cfgH := Max(CfgPx(240), Min(Max(cfgH, cfgMinH), cfgMB - cfgMT - CfgPx(48)))
	if (cfgPos = "")
		cfgPos := "x" cfgML + (cfgMR - cfgML - cfgW) // 2 " y" cfgMT + (cfgMB - cfgMT - cfgH) // 2 " "
	Cfg.Opt("+MinSize" Min(cfgW, CfgPx(640)) "x" Min(cfgH, cfgMinH))
	CfgLayout(cfgW, cfgH)
	if (cfgPick)
		{
		CfgTree.Modify(cfgPick, "Select")
		CfgPageShow(CfgTreeIds[cfgPick])
		}
	Cfg.Show(cfgPos "w" cfgW " h" cfgH)
	;(all of it on that monitor - its OK button too: moved up and left as far as it needs)
	;(v1: WinGetPos of a window not found - hidden, DetectHiddenWindows off - gave blanks: no move; v2 throws, and
	;unsets the output variables first - the blanks are set in the catch)
	try WinGetPos(&cfgWx, &cfgWy, &cfgWw, &cfgWh, "ahk_id " CfgHwnd)
	catch
		cfgWx := "", cfgWy := "", cfgWw := "", cfgWh := ""
	if (cfgWx != "")
		{
		cfgNx := Max(cfgML, Min(cfgWx, cfgMR - cfgWw)), cfgNy := Max(cfgMT, Min(cfgWy, cfgMB - cfgWh))
		if (cfgNx != cfgWx || cfgNy != cfgWy)
			try WinMove(cfgNx, cfgNy, , , "ahk_id " CfgHwnd)  ; (v1: WinMove on a window gone did nothing)
		}
	}

;n window units (96 an inch) in pixels on this screen - the window is made without AutoHotkey's own scaling (-DPIScale)
CfgPx(n)
	{
	return Round(n * A_ScreenDPI / 96)
	}

;Everything in the window placed for its inside's size w x h (pixels): the list of pages and its switch on the left, the
;strip at the top, the page on show under it (the others when they're shown - CfgPageShow), the help under that, the
;buttons along the bottom
CfgLayout(w, h)
	{
	m := CfgPx(12), lw := CfgPx(210), gap := CfgPx(14), headH := CfgPx(60), bh := CfgPx(30), helpH := CfgPx(60), allH := CfgPx(34)
	by := h - m - bh
	CfgTree.Move(m, m, lw, Max(CfgPx(60), by - m - allH - m))
	sy := by - m - allH + (allH - CfgPx(20)) // 2
	CfgParts.all.Move(m + CfgPx(2), sy, CfgPx(40), CfgPx(20))
	CfgParts.allText.Move(m + CfgPx(50), sy, lw - CfgPx(50), CfgPx(20))
	rx := m + lw + gap, rw := Max(CfgPx(200), w - rx - m)
	CfgParts.hx := rx, CfgParts.hy := m, CfgParts.hw := rw, CfgParts.hh := headH
	CfgHeadLayout()
	py := m + headH + CfgPx(8), ph := Max(CfgPx(60), by - m - helpH - CfgPx(8) - py)
	Cfg["CfgHelpText"].Move(rx, py + ph + CfgPx(8), rw, helpH)
	CfgHelpFit()
	bw := CfgPx(84), bg := CfgPx(8), fw := CfgPx(120)
	CfgParts.help.Move(m, by, bw, bh)
	CfgParts.file.Move(m + bw + bg, by, fw, bh)
	CfgParts.cancel.Move(w - m - bw, by, bw, bh)
	CfgParts.ok.Move(w - m - 2 * bw - bg, by, bw, bh)
	CfgParts.reset.Move(w - m - 3 * bw - 2 * bg, by, bw, bh)
	nx := m + bw + bg + fw + CfgPx(14)
	Cfg["CfgNote"].Move(nx, by, Max(0, w - m - 3 * bw - 2 * bg - CfgPx(14) - nx), bh)
	CfgParts.pw := rw, CfgParts.ph := ph
	for name, pg in CfgPages
		DllCall("MoveWindow", "Ptr", pg.gui.Hwnd, "Int", rx, "Int", py, "Int", rw, "Int", ph, "Int", 1)
	;(all of it to be drawn again - RDW_INVALIDATE, RDW_ERASE, RDW_ALLCHILDREN - before the page on show is laid out:
	;its own drawing at once - CfgPageLayout's RDW_UPDATENOW - is then its only one, not one more after it)
	DllCall("RedrawWindow", "Ptr", CfgHwnd, "Ptr", 0, "Ptr", 0, "UInt", 0x85)
	if (CfgPages.Has(CfgPageOn))
		CfgPageLayout(CfgPages[CfgPageOn])
	}

;The strip at the top placed: the page's name - over what the page is about, when it says - and its icon on the right
CfgHeadLayout()
	{
	x := CfgParts.hx, y := CfgParts.hy, w := CfgParts.hw, h := CfgParts.hh
	if (x = "")
		return
	sub := CfgPages.Has(CfgPageOn) ? CfgPages[CfgPageOn].sub : ""
	pad := CfgPx(14), iw := CfgPx(60), th := sub = "" ? h : CfgPx(38)
	CfgParts.headPad.Move(x, y, pad, h)
	CfgParts.headTitle.Move(x + pad, y, w - pad - iw, th)
	CfgParts.headSub.Move(x + pad, y + th, w - pad - iw, h - th)
	CfgParts.headSub.Visible := sub != ""
	CfgParts.headIcon.Move(x + w - iw, y, iw, h)
	}

;A page shown in the window, the one on show before hidden; its name and icon in the strip at the top. Laid out first
;when the window's size changed since it last was
CfgPageShow(name)
	{
	global CfgPageOn ; (v1 globals it sets)
	if (!IsObject(CfgPages) || !CfgPages.Has(name) || name == CfgPageOn)
		return
	pg := CfgPages[name]
	if (pg.lw != CfgParts.pw || pg.lh != CfgParts.ph)
		CfgPageLayout(pg)
	if (CfgPages.Has(CfgPageOn))
		CfgPages[CfgPageOn].gui.Hide()
	CfgPageOn := name
	CfgParts.headTitle.Value := name
	CfgParts.headSub.Value := pg.sub
	CfgParts.headIcon.Value := pg.icon ? Chr(pg.icon) : ""
	CfgHeadLayout()
	pg.gui.Show("NA")
	}

;A page's rows placed for the pages' size now (CfgParts.pw x ph): the names on the left - wrapped onto more lines when
;they don't fit one -, the switches, boxes and lists in a column on the right, as GIMP has them. The scroll bar's room is
;kept whether it shows or not
CfgPageLayout(pg)
	{
	w := CfgParts.pw, h := CfgParts.ph
	;(not drawn while its rows move: once, at the end)
	DllCall("SendMessage", "Ptr", pg.gui.Hwnd, "UInt", 0xB, "Ptr", 0, "Ptr", 0)
	ctlH := CfgParts.ctlH, inner := w - SysGet(2) - CfgPx(14)
	;(the column at least a box, its - and +, and the longest unit - "game units" - wide: a narrow window wraps the
	;names instead of cutting the units off. Not far from the names in a wide one: no further right than GIMP has it)
	colW := Max(CfgPx(230), Min(CfgPx(300), inner * 45 // 100))
	cx := Min(inner - colW, CfgPx(420)), ew := CfgPx(84), bw := CfgPx(30)
	y := CfgPx(6) - pg.pos
	for each, r in pg.rows
		{
		ind := r.child ? CfgPx(18) : 0
		lw := Max(CfgPx(60), cx - CfgPx(14) - ind)
		th := CfgTextH(r.label, lw)
		one := th <= CfgParts.lineH
		rh := Max(CfgPx(40), th + CfgPx(14))
		r.label.Opt(one ? "+0x200" : "-0x200")
		r.label.Move(ind, one ? y : y + (rh - th) // 2, lw, one ? rh : th)
		cy := y + (rh - ctlH) // 2
		if (r.s.kind = "check")
			r.ctl.Move(cx, y + (rh - CfgPx(22)) // 2)
		else if (r.s.kind = "pick")
			r.ctl.Move(cx, cy, colW)
		else if (r.s.kind = "action")
			r.ctl.Move(cx, cy, CfgPx(120), ctlH)
		else
			{
			r.ctl.Move(cx, cy, ew, ctlH)
			r.minus.Move(cx + ew + CfgPx(4), cy, bw, ctlH)
			r.plus.Move(cx + ew + CfgPx(6) + bw, cy, bw, ctlH)
			ux := cx + ew + CfgPx(16) + 2 * bw
			r.unit.Move(ux, cy, Max(CfgPx(10), inner - ux), ctlH)
			}
		y += rh
		}
	pg.contentH := y + pg.pos + CfgPx(6), pg.viewH := h, pg.lw := w, pg.lh := h
	DllCall("SendMessage", "Ptr", pg.gui.Hwnd, "UInt", 0xB, "Ptr", 1, "Ptr", 0)
	CfgPageScroll(pg, pg.pos)
	DllCall("RedrawWindow", "Ptr", pg.gui.Hwnd, "Ptr", 0, "Ptr", 0, "UInt", 0x585)
	}

;A page scrolled to pos (pixels from its top, kept within its rows) and its scroll bar set to show where
CfgPageScroll(pg, pos)
	{
	pos := Max(0, Min(Round(pos), pg.contentH - pg.viewH))
	if (pos != pg.pos)
		{
		DllCall("ScrollWindow", "Ptr", pg.gui.Hwnd, "Int", 0, "Int", pg.pos - pos, "Ptr", 0, "Ptr", 0)
		pg.pos := pos
		DllCall("UpdateWindow", "Ptr", pg.gui.Hwnd)
		}
	;(SCROLLINFO: its range, a page's height, where it is)
	si := Buffer(28, 0)
	NumPut("UInt", 28, "UInt", 0x7, "Int", 0, "Int", Max(0, pg.contentH - 1), "UInt", pg.viewH, "Int", pos, si)
	DllCall("SetScrollInfo", "Ptr", pg.gui.Hwnd, "Int", 1, "Ptr", si, "Int", 1)
	}

;The page whose window hwnd is, or that a control hwnd is on (else "")
CfgPageOf(hwnd)
	{
	if (!CfgHwnd || !IsObject(CfgPages))
		return ""
	Loop 3
		{
		;(a page whose window is gone - the window closed while this thread waited - read as none: its Hwnd throws)
		for name, pg in CfgPages
			try
				{
				if (IsObject(pg.gui) && pg.gui.Hwnd = hwnd)
					return pg
				}
		hwnd := DllCall("GetParent", "Ptr", hwnd, "Ptr")
		if (!hwnd)
			return ""
		}
	return ""
	}

;A page's scroll bar used (WM_VSCROLL): a row, a page, the thumb dragged, the top or the end
CfgVScroll(wParam, lParam, msg, hwnd)
	{
	local v1Keep := V1Thread() ; (v1: each thread had its own ErrorLevel)
	pg := CfgPageOf(hwnd)
	if (!IsObject(pg) || pg.gui.Hwnd != hwnd || lParam)
		return
	code := wParam & 0xFFFF, step := CfgPx(40), page := Max(step, pg.viewH - step)
	if (code = 4 || code = 5)
		{
		;(the thumb: where it's dragged to - SIF_TRACKPOS, all 32 bits of it)
		si := Buffer(28, 0), NumPut("UInt", 28, "UInt", 0x10, si)
		DllCall("GetScrollInfo", "Ptr", hwnd, "Int", 1, "Ptr", si)
		pos := NumGet(si, 24, "Int")
		}
	else
		pos := code = 0 ? pg.pos - step : code = 1 ? pg.pos + step : code = 2 ? pg.pos - page : code = 3 ? pg.pos + page : code = 6 ? 0 : code = 7 ? pg.contentH : pg.pos
	CfgPageScroll(pg, pos)
	return 0
	}

;The wheel turned over a page (WM_MOUSEWHEEL): the page scrolled - three rows a notch - and not a list or number under
;the mouse changed by it. A list dropped down scrolls itself
CfgWheel(wParam, lParam, msg, hwnd)
	{
	local v1Keep := V1Thread() ; (v1: each thread had its own ErrorLevel)
	if (!CfgHwnd || CfgClassOf(hwnd) = "ComboLBox")
		return
	pg := CfgPageOf(hwnd)
	if (!IsObject(pg))
		return
	d := (wParam >> 16) & 0xFFFF
	d := d > 0x7FFF ? d - 0x10000 : d
	CfgPageScroll(pg, pg.pos - d * CfgPx(40) * 3 // 120)
	return 0
	}

;A window's class name
CfgClassOf(hwnd)
	{
	buf := Buffer(128, 0)
	DllCall("GetClassNameW", "Ptr", hwnd, "Ptr", buf, "Int", 64)
	return StrGet(buf, "UTF-16")
	}

;A setting's switch, box or list got the keyboard's focus (Tab): its page scrolled to show it
CfgSeen(ctl, *)
	{
	local v1Keep := V1Thread() ; (v1: each thread had its own ErrorLevel)
	pg := CfgPageOf(ctl.Hwnd)
	if (!IsObject(pg))
		return
	x := 0, y := 0, w := 0, h := 0
	ctl.GetPos(&x, &y, &w, &h)
	if (y < CfgPx(6))
		CfgPageScroll(pg, pg.pos + y - CfgPx(12))
	else if (y + h > pg.viewH - CfgPx(6))
		CfgPageScroll(pg, pg.pos + y + h - pg.viewH + CfgPx(12))
	}

;A page picked in the list of pages
CfgTreePick(ctl, item)
	{
	local v1Keep := V1Thread() ; (v1: each thread had its own ErrorLevel)
	if (CfgHwnd && IsObject(CfgTreeIds) && CfgTreeIds.Has(item))
		CfgPageShow(CfgTreeIds[item])
	}

;- or + pressed (WM_LBUTTONDOWN, or WM_LBUTTONDBLCLK - a quick second press): its number a step down or up at once, then
;again every 60 ms while it's held, after the first 400 (CfgStepOn)
CfgStepDown(wParam, lParam, msg, hwnd)
	{
	local v1Keep := V1Thread() ; (v1: each thread had its own ErrorLevel)
	global CfgStepHeld ; (v1 globals it sets)
	if (!CfgHwnd || !IsObject(CfgSteps) || !CfgSteps.Has(hwnd + 0) || !CfgSteps[hwnd + 0].by)
		return
	CfgStep(CfgSteps[hwnd + 0])
	CfgStepHeld := hwnd + 0
	SetTimer(CfgStepOn, -400)
	}

;- or + still held down (the mouse's button, on it): a step more
CfgStepOn()
	{
	local v1Keep := V1Thread() ; (v1: each thread had its own ErrorLevel)
	global CfgStepHeld ; (v1 globals it sets)
	if (!CfgHwnd || !IsObject(CfgSteps) || !CfgSteps.Has(CfgStepHeld) || !GetKeyState("LButton", "P"))
		{
		CfgStepHeld := ""
		return
		}
	over := ""
	try MouseGetPos(, , , &over, 2)
	if (over = CfgStepHeld)
		CfgStep(CfgSteps[CfgStepHeld])
	SetTimer(CfgStepOn, -60)
	}

;Up or Down in a number's box (WM_KEYDOWN): the number a step up or down
CfgStepKey(wParam, lParam, msg, hwnd)
	{
	local v1Keep := V1Thread() ; (v1: each thread had its own ErrorLevel)
	if ((wParam != 0x26 && wParam != 0x28) || !CfgHwnd || !IsObject(CfgSteps) || !CfgSteps.Has(hwnd + 0))
		return
	CfgStep(CfgSteps[hwnd + 0], wParam = 0x26 ? 1 : -1)
	return 0
	}

;st.edit's number a step on - by (else st.by: -1 or 1) - within its setting's range; a box that isn't a number starts
;from the setting's default
CfgStep(st, by := "")
	{
	by := by != "" ? by : st.by
	v := Trim(st.edit.Value)
	v := IsInteger(v) ? v + by : st.s.def
	st.edit.Value := Max(st.s.lo, Min(st.s.hi, v))
	}

;The help for what the mouse is over: a label (SS_NOTIFY) or a control in the window or on one of its pages
CfgHover(wParam, lParam, msg, hwnd)
	{
	global CfgHelpShown ; (v1 globals it sets)
	if (!CfgHwnd || !IsObject(CfgHelps))
		return
	;(GA_ROOT: the window it's in - the Settings window, for its pages' controls too)
	if (DllCall("GetAncestor", "Ptr", hwnd, "UInt", 2, "Ptr") != CfgHwnd)
		return
	;(the note by the buttons: the whole of it - it may be cut short there)
	cfgNote := Cfg["CfgNote"]
	cfgT := (hwnd = cfgNote.Hwnd) ? cfgNote.Value : CfgHelps.Has(hwnd + 0) ? CfgHelps[hwnd + 0] : ""
	if (cfgT = "" || cfgT == CfgHelpShown)
		return
	CfgHelpShown := cfgT
	Cfg["CfgHelpText"].Value := cfgT
	CfgHelpFit()
	}

;The help box's scroll bar shown only when its text doesn't fit it
CfgHelpFit()
	{
	cfgBox := Cfg["CfgHelpText"]
	w := 0, h := 0
	cfgBox.GetPos(, , &w, &h)
	DllCall("ShowScrollBar", "Ptr", cfgBox.Hwnd, "Int", 1, "Int", CfgTextH(cfgBox, w - SysGet(2) - CfgPx(6)) > h - CfgPx(4))
	}

;Help: the bot's README.txt in Notepad (as the dashboard's Help > Read me) - the note says why when it can't
CfgReadMe(*)
	{
	local v1Keep := V1Thread() ; (v1: each thread had its own ErrorLevel)
	rmFile := A_ScriptDir "\README.txt"
	if (!FileExist(rmFile))
		Cfg["CfgNote"].Value := "No README.txt in the bot's AutoFarmer folder"
	else if (V1Run("notepad.exe `"" rmFile "`""))
		Cfg["CfgNote"].Value := "Notepad couldn't be started for README.txt"
	}

;An action row's button (CfgList kind "action"): the window it opens - the Discord webhook, the party window, the
;Wizard101 login (as the tray menu's items open them) - its boxes in front of the Settings window (owned by it)
CfgAction(key, *)
	{
	local v1Keep := V1Thread() ; (v1: each thread had its own ErrorLevel)
	DebugLog("Settings: " key " picked")
	try Cfg.Opt("+OwnDialogs")
	if (key = "alertsetup")
		{
		if (V1IsFunc("AlertSetup"))
			AlertSetup.Call()
		}
	else if (key = "loginsetup")
		{
		if (V1IsFunc("ReconnectSetLogin"))
			ReconnectSetLogin.Call()
		}
	else if (key = "partysetup" && V1IsFunc("PartySetup"))
		{
		;(an error opening it logged and said in a tray tip, not a box - Party.ahk PartyWinFailed, as the tray menu's)
		try PartySetup.Call()
		catch Any as caErr
			{
			if (V1IsFunc("PartyWinFailed"))
				PartyWinFailed.Call(caErr)
			}
		}
	}

;The window's size and page kept for the next time it opens (dashboard.ini [settingswin]: its inside in window units -
;not a maximised or minimised one's)
CfgKeepSize()
	{
	if (!CfgHwnd || !WinExist("ahk_id " CfgHwnd))
		return
	if (V1Try(WinGetMinMax, "ahk_id " CfgHwnd) = 0)
		{
		w := 0, h := 0
		try Cfg.GetClientPos(, , &w, &h)
		if (w > 0 && h > 0)
			{
			V1Do(IniWrite, Round(w * 96 / A_ScreenDPI), A_ScriptDir "\dashboard.ini", "settingswin", "width")
			V1Do(IniWrite, Round(h * 96 / A_ScreenDPI), A_ScriptDir "\dashboard.ini", "settingswin", "height")
			}
		}
	if (CfgPageOn != "")
		V1Do(IniWrite, CfgPageOn, A_ScriptDir "\dashboard.ini", "settingswin", "page")
	}

;The window gone (closed, or made again): its pages' windows and the list's icons let go of too
CfgDestroy()
	{
	global CfgHwnd, CfgPages, CfgPageOn, CfgTreeIds, CfgSteps, CfgStepHeld ; (v1 globals it sets)
	;(the window forgotten first: a wheel, scroll or timer thread that runs while its windows go finds none - not a
	;page already gone, which would throw. The list's icons forgotten as they go: never let go of twice - the next
	;image list made, a file dialog's or the load window's, may have their place by then)
	cdPages := CfgPages, cdIl := IsObject(CfgParts) ? CfgParts.il : 0
	if (IsObject(CfgParts))
		CfgParts.il := 0
	CfgHwnd := 0, CfgPages := "", CfgPageOn := "", CfgTreeIds := "", CfgSteps := "", CfgStepHeld := ""
	if (IsObject(cdPages))
		for name, pg in cdPages
			if (IsObject(pg.gui))
				try pg.gui.Destroy()
	try Cfg.Destroy()
	;(after the window: AutoHotkey doesn't let go of a TreeView's image list itself)
	if (cdIl)
		try IL_Destroy(cdIl)
	}

;---- The window's look: GIMP's dark theme, drawn ----

;The window's title bar dark too (Windows 10 20H1 and newer: DWMWA_USE_IMMERSIVE_DARK_MODE 20; before it, 19)
CfgDarkFrame(hwnd)
	{
	v := Buffer(4, 0), NumPut("Int", 1, v)
	if (DllCall("dwmapi\DwmSetWindowAttribute", "Ptr", hwnd, "UInt", 20, "Ptr", v, "UInt", 4))
		DllCall("dwmapi\DwmSetWindowAttribute", "Ptr", hwnd, "UInt", 19, "Ptr", v, "UInt", 4)
	}

;A window or control in one of Windows' dark themes - DarkMode_Explorer (dark scroll bars), DarkMode_CFD (a dark box's
;or list's frame and arrow)
CfgTheme(hwnd, name)
	{
	DllCall("uxtheme\SetWindowTheme", "Ptr", hwnd, "Str", name, "Ptr", 0)
	}

;How tall text (else ctl's own) is in ctl's font, wrapped at width pixels (DT_CALCRECT, DT_WORDBREAK, DT_NOPREFIX)
CfgTextH(ctl, width, text := "")
	{
	text := text != "" ? text : ctl.Text
	dc := DllCall("GetDC", "Ptr", ctl.Hwnd, "Ptr")
	old := DllCall("SelectObject", "Ptr", dc, "Ptr", SendMessage(0x31, 0, 0, ctl), "Ptr")
	rc := Buffer(16, 0), NumPut("Int", width, rc, 8)
	DllCall("DrawTextW", "Ptr", dc, "WStr", text, "Int", -1, "Ptr", rc, "UInt", 0xC10)
	DllCall("SelectObject", "Ptr", dc, "Ptr", old)
	DllCall("ReleaseDC", "Ptr", ctl.Hwnd, "Ptr", dc)
	return NumGet(rc, 12, "Int")
	}

;Where NMCUSTOMDRAW's parts are in a 64- or 32-bit AutoHotkey: its draw stage, DC, rectangle, item state - and its size
;(a TreeView's NMTVCUSTOMDRAW has its text's colours right after it)
CfgNm(&stage, &dc, &rc, &state, &size)
	{
	x64 := A_PtrSize = 8
	stage := x64 ? 24 : 12, dc := x64 ? 32 : 16, rc := x64 ? 40 : 20, state := x64 ? 64 : 40, size := x64 ? 80 : 48
	}

;The list of pages' rows in GIMP's colours (NM_CUSTOMDRAW): light grey text, the page on show on a lighter grey across
;the whole row
CfgTreeDraw(ctl, lp)
	{
	local v1Keep := V1Thread() ; (v1: each thread had its own ErrorLevel)
	CfgNm(&nmStage, &nmDc, &nmRc, &nmState, &nmSize)
	stage := NumGet(lp, nmStage, "UInt")
	;(CDDS_PREPAINT: CDRF_NOTIFYITEMDRAW - each row asked for)
	if (stage = 1)
		return 0x20
	;(CDDS_ITEMPREPAINT: clrText, clrTextBk - greys, the same as BGR; CDIS_SELECTED)
	if (stage = 0x10001)
		NumPut("UInt", 0xDCDCDC, "UInt", (NumGet(lp, nmState, "UInt") & 0x1) ? 0x373737 : 0x242424, lp, nmSize)
	return 0
	}

;A check box drawn as a switch (NM_CUSTOMDRAW): on - a light track, its dark knob on the right; off - a dark track with
;a rim, its knob on the left; a little lighter under the mouse; its rim light with the keyboard's focus. One with words
;(the dashboard's - Dashboard.ahk DashLookOf): a smaller switch at its left, in the middle of its height, and its words
;after it; greyed out (CDIS_DISABLED), the switch and the words dim
CfgDrawSwitch(ctl, lp)
	{
	local v1Keep := V1Thread() ; (v1: each thread had its own ErrorLevel)
	CfgNm(&nmStage, &nmDc, &nmRc, &nmState, &nmSize)
	if (NumGet(lp, nmStage, "UInt") != 1)
		return 0
	dc := NumGet(lp, nmDc, "Ptr"), st := NumGet(lp, nmState, "UInt")
	l := NumGet(lp, nmRc, "Int"), t := NumGet(lp, nmRc + 4, "Int"), r := NumGet(lp, nmRc + 8, "Int"), b := NumGet(lp, nmRc + 12, "Int")
	;(BM_GETCHECK; CDIS_HOT; CDIS_FOCUS, when Windows shows focus - WM_QUERYUISTATE's UISF_HIDEFOCUS not set; CDIS_DISABLED)
	on := SendMessage(0xF0, 0, 0, ctl) = 1
	hot := st & 0x40, focus := (st & 0x10) && !(SendMessage(0x129, 0, 0, ctl) & 1), grey := st & 0x4
	words := ctl.Text
	;(the switch: the whole box - or, with words, CfgSwitchW() x CfgSwitchH() at its left, in the middle of its height)
	tw := words = "" ? r - l : Min(r - l, CfgSwitchW()), th := words = "" ? b - t : Min(b - t, CfgSwitchH())
	tt := t + (b - t - th) // 2, pad := words = "" ? CfgPx(4) : CfgPx(3)
	g := CfgCanvas(dc)
	CfgFillRect(g, l, t, r - l, b - t, 0xFF3C3C3C)
	if (grey)
		CfgRoundRect(g, l + 0.5, tt + 0.5, tw - 1, th - 1, (th - 1) / 2, on ? 0xFF6A6A6A : 0xFF2E2E2E, on ? 0 : 0xFF4A4A4A)
	else
		CfgRoundRect(g, l + 0.5, tt + 0.5, tw - 1, th - 1, (th - 1) / 2, on ? (hot ? 0xFFEDEDED : 0xFFDCDCDC) : (hot ? 0xFF303030 : 0xFF262626), focus ? 0xFF8AB4F8 : on ? 0 : 0xFF6E6E6E)
	kd := th - 2 * pad
	CfgEllipse(g, on ? l + tw - pad - kd : l + pad, tt + (th - kd) / 2, kd, kd, grey ? (on ? 0xFF3C3C3C : 0xFF5A5A5A) : on ? 0xFF393939 : 0xFFA8A8A8)
	DllCall("gdiplus\GdipDeleteGraphics", "Ptr", g)
	;(its words after it, in its own font: DT_VCENTER, DT_SINGLELINE, DT_END_ELLIPSIS, DT_HIDEPREFIX - "&&" one "&")
	if (words != "")
		{
		rc := Buffer(16, 0), NumPut("Int", l + tw + CfgSwitchGap(), "Int", t, "Int", r, "Int", b, rc)
		old := DllCall("SelectObject", "Ptr", dc, "Ptr", SendMessage(0x31, 0, 0, ctl), "Ptr")
		DllCall("SetBkMode", "Ptr", dc, "Int", 1)
		DllCall("SetTextColor", "Ptr", dc, "UInt", grey ? 0x7A7A7A : 0xDCDCDC)
		DllCall("DrawTextW", "Ptr", dc, "WStr", words, "Int", -1, "Ptr", rc, "UInt", 0x108024)
		DllCall("SelectObject", "Ptr", dc, "Ptr", old)
		}
	;(CDRF_SKIPDEFAULT: nothing more drawn)
	return 4
	}

;A switch with words (CfgDrawSwitch): its width and height, and the gap before its words - pixels on this screen
CfgSwitchW()
	{
	return CfgPx(24)
	}

CfgSwitchH()
	{
	return CfgPx(14)
	}

CfgSwitchGap()
	{
	return CfgPx(5)
	}

;A button drawn dark, as GIMP's (NM_CUSTOMDRAW): its rounded face lighter under the mouse and darker held down, its rim
;light with the keyboard's focus; greyed out (CDIS_DISABLED), its face flat and its words dim; a push-like radio button
;that's picked (the dashboard's Cards tab row) a lighter face with a light rim, as the tab picked has. Its text in the
;middle, in its own font - "&&" shown as one "&", as Windows shows it on a button
CfgDrawButton(ctl, lp)
	{
	local v1Keep := V1Thread() ; (v1: each thread had its own ErrorLevel)
	CfgNm(&nmStage, &nmDc, &nmRc, &nmState, &nmSize)
	if (NumGet(lp, nmStage, "UInt") != 1)
		return 0
	dc := NumGet(lp, nmDc, "Ptr"), st := NumGet(lp, nmState, "UInt")
	l := NumGet(lp, nmRc, "Int"), t := NumGet(lp, nmRc + 4, "Int"), r := NumGet(lp, nmRc + 8, "Int"), b := NumGet(lp, nmRc + 12, "Int")
	;(CDIS_SELECTED: held down; CDIS_HOT; CDIS_FOCUS, when Windows shows focus; CDIS_DISABLED; a radio button picked -
	;BM_GETCHECK)
	down := st & 0x1, hot := st & 0x40, focus := (st & 0x10) && !(SendMessage(0x129, 0, 0, ctl) & 1), grey := st & 0x4
	picked := ctl.Type = "Radio" && SendMessage(0xF0, 0, 0, ctl) = 1
	face := grey ? 0xFF303030 : down ? 0xFF1E1E1E : picked ? (hot ? 0xFF3E3E3E : 0xFF373737) : hot ? 0xFF353535 : 0xFF2A2A2A
	g := CfgCanvas(dc)
	CfgFillRect(g, l, t, r - l, b - t, 0xFF3C3C3C)
	CfgRoundRect(g, l + 0.5, t + 0.5, r - l - 1, b - t - 1, CfgPx(4), face, focus ? 0xFF8AB4F8 : picked ? 0xFF9A9A9A : grey ? 0xFF2A2A2A : 0xFF1E1E1E)
	DllCall("gdiplus\GdipDeleteGraphics", "Ptr", g)
	;(DT_CENTER, DT_VCENTER, DT_SINGLELINE, DT_HIDEPREFIX - a pixel lower held down)
	rc := Buffer(16, 0), NumPut("Int", l, "Int", t + (down ? 1 : 0), "Int", r, "Int", b + (down ? 1 : 0), rc)
	old := DllCall("SelectObject", "Ptr", dc, "Ptr", SendMessage(0x31, 0, 0, ctl), "Ptr")
	DllCall("SetBkMode", "Ptr", dc, "Int", 1)
	DllCall("SetTextColor", "Ptr", dc, "UInt", grey ? 0x7A7A7A : 0xDCDCDC)
	DllCall("DrawTextW", "Ptr", dc, "WStr", ctl.Text, "Int", -1, "Ptr", rc, "UInt", 0x100025)
	DllCall("SelectObject", "Ptr", dc, "Ptr", old)
	return 4
	}

;GDI+ started for the window's drawing - once (PicScale.ahk's PicRead starts its own)
CfgGdip()
	{
	static token := 0
	if (!token)
		{
		DllCall("LoadLibrary", "Str", "gdiplus", "Ptr")
		si := Buffer(A_PtrSize = 8 ? 24 : 16, 0), NumPut("UInt", 1, si, 0)
		DllCall("gdiplus\GdiplusStartup", "Ptr*", &token, "Ptr", si, "Ptr", 0)
		}
	return token
	}

;A GDI+ canvas on dc, its edges smoothed - GdipDeleteGraphics when done
CfgCanvas(dc)
	{
	CfgGdip()
	g := 0
	DllCall("gdiplus\GdipCreateFromHDC", "Ptr", dc, "Ptr*", &g)
	DllCall("gdiplus\GdipSetSmoothingMode", "Ptr", g, "Int", 4)
	return g
	}

;A rectangle filled with argb (0xAARRGGBB) - edge to edge, not smoothed: smoothed, its outer pixels were only half
;covered, and a light line of what was under them showed along a button's top and left edges
CfgFillRect(g, x, y, w, h, argb)
	{
	br := 0
	DllCall("gdiplus\GdipCreateSolidFill", "UInt", argb, "Ptr*", &br)
	DllCall("gdiplus\GdipSetSmoothingMode", "Ptr", g, "Int", 3)
	DllCall("gdiplus\GdipFillRectangle", "Ptr", g, "Ptr", br, "Float", x, "Float", y, "Float", w, "Float", h)
	DllCall("gdiplus\GdipSetSmoothingMode", "Ptr", g, "Int", 4)
	DllCall("gdiplus\GdipDeleteBrush", "Ptr", br)
	}

;An ellipse filled with argb
CfgEllipse(g, x, y, w, h, argb)
	{
	br := 0
	DllCall("gdiplus\GdipCreateSolidFill", "UInt", argb, "Ptr*", &br)
	DllCall("gdiplus\GdipFillEllipse", "Ptr", g, "Ptr", br, "Float", x, "Float", y, "Float", w, "Float", h)
	DllCall("gdiplus\GdipDeleteBrush", "Ptr", br)
	}

;A rectangle with corners rounded by rad, filled with fill and its rim drawn in edge (either 0: not)
CfgRoundRect(g, x, y, w, h, rad, fill, edge)
	{
	p := 0, d := Max(1, rad * 2)
	DllCall("gdiplus\GdipCreatePath", "Int", 0, "Ptr*", &p)
	DllCall("gdiplus\GdipAddPathArc", "Ptr", p, "Float", x, "Float", y, "Float", d, "Float", d, "Float", 180, "Float", 90)
	DllCall("gdiplus\GdipAddPathArc", "Ptr", p, "Float", x + w - d, "Float", y, "Float", d, "Float", d, "Float", 270, "Float", 90)
	DllCall("gdiplus\GdipAddPathArc", "Ptr", p, "Float", x + w - d, "Float", y + h - d, "Float", d, "Float", d, "Float", 0, "Float", 90)
	DllCall("gdiplus\GdipAddPathArc", "Ptr", p, "Float", x, "Float", y + h - d, "Float", d, "Float", d, "Float", 90, "Float", 90)
	DllCall("gdiplus\GdipClosePathFigure", "Ptr", p)
	if (fill)
		{
		br := 0
		DllCall("gdiplus\GdipCreateSolidFill", "UInt", fill, "Ptr*", &br)
		DllCall("gdiplus\GdipFillPath", "Ptr", g, "Ptr", br, "Ptr", p)
		DllCall("gdiplus\GdipDeleteBrush", "Ptr", br)
		}
	if (edge)
		{
		;(1 pixel wide: UnitPixel)
		pen := 0
		DllCall("gdiplus\GdipCreatePen1", "UInt", edge, "Float", 1, "Int", 2, "Ptr*", &pen)
		DllCall("gdiplus\GdipDrawPath", "Ptr", g, "Ptr", pen, "Ptr", p)
		DllCall("gdiplus\GdipDeletePen", "Ptr", pen)
		}
	DllCall("gdiplus\GdipDeletePath", "Ptr", p)
	}

;A glyph of Windows' Segoe MDL2 Assets font (code: its character) as a px x px icon, light grey on clear - for the
;list of pages. 0 when it can't be made (the font missing: no icon)
CfgGlyphIcon(code, px)
	{
	if (!code || !CfgGdip())
		return 0
	bmp := 0, g := 0, fam := 0, font := 0, br := 0, fmt := 0, hi := 0
	;(32 bpp with alpha: PixelFormat32bppARGB)
	DllCall("gdiplus\GdipCreateBitmapFromScan0", "Int", px, "Int", px, "Int", 0, "Int", 0x26200A, "Ptr", 0, "Ptr*", &bmp)
	if (!bmp)
		return 0
	DllCall("gdiplus\GdipGetImageGraphicsContext", "Ptr", bmp, "Ptr*", &g)
	;(TextRenderingHintAntiAlias: grey smoothing, right on a clear background - ClearType isn't)
	DllCall("gdiplus\GdipSetTextRenderingHint", "Ptr", g, "Int", 4)
	if (!DllCall("gdiplus\GdipCreateFontFamilyFromName", "WStr", "Segoe MDL2 Assets", "Ptr", 0, "Ptr*", &fam) && fam)
		{
		;(its size in pixels - UnitPixel -, centred both ways)
		DllCall("gdiplus\GdipCreateFont", "Ptr", fam, "Float", px * 0.85, "Int", 0, "Int", 2, "Ptr*", &font)
		DllCall("gdiplus\GdipCreateSolidFill", "UInt", 0xFFDCDCDC, "Ptr*", &br)
		DllCall("gdiplus\GdipCreateStringFormat", "Int", 0, "Int", 0, "Ptr*", &fmt)
		DllCall("gdiplus\GdipSetStringFormatAlign", "Ptr", fmt, "Int", 1)
		DllCall("gdiplus\GdipSetStringFormatLineAlign", "Ptr", fmt, "Int", 1)
		rc := Buffer(16, 0), NumPut("Float", 0, "Float", 0, "Float", px, "Float", px, rc)
		DllCall("gdiplus\GdipDrawString", "Ptr", g, "WStr", Chr(code), "Int", -1, "Ptr", font, "Ptr", rc, "Ptr", fmt, "Ptr", br)
		DllCall("gdiplus\GdipDeleteStringFormat", "Ptr", fmt)
		DllCall("gdiplus\GdipDeleteBrush", "Ptr", br)
		DllCall("gdiplus\GdipDeleteFont", "Ptr", font)
		DllCall("gdiplus\GdipDeleteFontFamily", "Ptr", fam)
		}
	DllCall("gdiplus\GdipDeleteGraphics", "Ptr", g)
	DllCall("gdiplus\GdipCreateHICONFromBitmap", "Ptr", bmp, "Ptr*", &hi)
	DllCall("gdiplus\GdipDisposeImage", "Ptr", bmp)
	return hi
	}

;The window's size changed - its edge or corner dragged, maximised, snapped: everything placed again for it, a moment
;after the last change (CfgLayoutDue)
CfgGuiSize(guiObj, minMax, w, h)
	{
	local v1Keep := V1Thread() ; (v1: each thread had its own ErrorLevel)
	if (minMax != -1)
		SetTimer(CfgLayoutDue, -15)
	}

;The window laid out for its size now (CfgLayout)
CfgLayoutDue()
	{
	local v1Keep := V1Thread() ; (v1: each thread had its own ErrorLevel)
	if (!CfgHwnd || !WinExist("ahk_id " CfgHwnd))
		return
	w := 0, h := 0
	try Cfg.GetClientPos(, , &w, &h)
	if (w > 0 && h > 0)
		CfgLayout(w, h)
	}

;The changes in the window not saved yet: {key: the value it shows}
CfgUnsaved()
	{
	out := V1Obj()
	for key, hwnd in CfgCtls
		{
		;(v1: GuiControlGet by the control's hwnd)
		v := GuiCtrlFromHwnd(hwnd).Value
		if (v != CfgShownVals[key])
			out[key] := v
		}
	return out
	}

;The window made again where it is (CfgShow: in the view set now, at its size), on the page it was on, with pending -
;the changes not saved yet (CfgUnsaved) - shown, still to be saved (CfgPending)
CfgRemake(pending)
	{
	global CfgPending, CfgReopenX, CfgReopenY, CfgReopenTab ; (v1 globals it sets)
	;(v1: WinGetPos of a window not found gave blanks - CfgShow then took no place from them; v2 throws, and unsets
	;the output variables first - the blanks are set in the catch)
	try WinGetPos(&CfgReopenX, &CfgReopenY, , , "ahk_id " CfgHwnd)
	catch
		CfgReopenX := "", CfgReopenY := ""
	CfgPending := pending, CfgReopenTab := CfgPageOn
	CfgKeepSize()
	CfgDestroy()
	CfgShow()
	if (pending.Count)
		Cfg["CfgNote"].Value := pending.Count " change(s) not saved yet - OK saves them"
	}

;Writes the settings changed in the window to PlayerStats.txt and reads them all again (used from now on) - CfgApply.
;A number outside its range is brought into it; one that isn't a number is left as it was. 1: saved (or nothing to
;save), as shown; 2: saved, but a number was put right - the note says which; 0: PlayerStats.txt couldn't be written
CfgSaveNow()
	{
	cfgPairs := CfgCollect(&cfgFixed)
	if (!cfgPairs.Count)
		{
		Cfg["CfgNote"].Value := "Nothing changed" (cfgFixed = "" ? "" : " - " cfgFixed)
		return cfgFixed = "" ? 1 : 2
		}
	if (!CfgApply(cfgPairs, "Settings", cfgFixed))
		{
		Cfg["CfgNote"].Value := "Couldn't write PlayerStats.txt - nothing was saved"
		return 0
		}
	;(each as the window shows it now - one CfgApply didn't need to write too: the tray menu had set it meanwhile)
	for cfgK, cfgV in cfgPairs
		CfgShownVals[cfgK] := cfgV
	Cfg["CfgNote"].Value := "Saved " cfgPairs.Count " change" (cfgPairs.Count = 1 ? "" : "s") " - used from now on" (cfgFixed = "" ? "" : " (" cfgFixed ")")
	return cfgFixed = "" ? 1 : 2
	}

;The Settings window's settings not as it showed them (CfgShownVals): {key: value} - a checkbox's 0 / 1, a list's
;position, a number. One outside its range is brought into it, one that isn't a number put back as it was - both said
;in fixed ("key (...), ...", for the window's note and the log - a network PIN brought into its range not)
CfgCollect(&fixed)
	{
	ccPairs := V1Obj(), fixed := ""
	for each, ccS in CfgList()
		{
		if (!CfgCtls.Has(ccS.key))
			continue
		ccC := CfgCtls[ccS.key]
		;(v1: GuiControlGet by the control's hwnd - an Edit's text, a checkbox's 0 / 1, an AltSubmit list's position)
		ccV := GuiCtrlFromHwnd(ccC).Value
		if (ccS.kind = "num")
			{
			ccV := Trim(ccV)
			if !IsInteger(ccV)
				{
				fixed .= ", " ccS.key " (not a number - left as it was)"
				GuiCtrlFromHwnd(ccC).Value := CfgShownVals[ccS.key]
				continue
				}
			if (ccV < ccS.lo || ccV > ccS.hi)
				{
				ccV := Max(ccS.lo, Min(ccS.hi, ccV))
				;(not the network PIN, nor the party secret: fixed goes into debug.log, whose end goes into a bug report -
				;its box shows it. Their boxes take no more digits than the top of the range has, so only one already
				;outside it in PlayerStats.txt gets here)
				if (ccS.key != "partysecret")
					if (ccS.key != "netpin")
						fixed .= ", " ccS.key " (" ccS.lo " to " ccS.hi ": " ccV ")"
				GuiCtrlFromHwnd(ccC).Value := ccV
				}
			}
		ccV := V1N(ccV) + 0
		if (ccV != CfgShownVals[ccS.key])
			ccPairs[ccS.key] := ccV
		}
	fixed := SubStr(fixed, 3)
	return ccPairs
	}

;Settings set - pairs: a Map, CfgList key -> its new number - by the Settings window's Save (CfgSaveNow), the
;dashboard's menu bar, a settings file loaded (SettingsFile.ahk). The ones not as they're set now (Stats) are written to
;PlayerStats.txt (CfgWrite) and used from now on: the tray menu's ticks, the dashboard's menu bar, battles
;only, the battle recorder, the speedhack's Cheat Engine and the tray settings told; an open Settings window shows
;them. One debug.log line - source ": key old -> new, ..." (note after it). True (also with nothing to change), or
;false if PlayerStats.txt couldn't be written - nothing changed then. Works with the Settings window closed too
CfgApply(pairs, source, note := "")
	{
	capWas := A_IsCritical
	;(not halfway through while the bot writes PlayerStats.txt itself: StatsSet is Critical too)
	Critical()
	if !(pairs is Map)
		return CfgUncritical(capWas, false)
	capList := [], capSaid := "", capBy := V1Obj(), capFloor := []
	for each, capS in CfgList()
		{
		if (!capS.Has("def") || !pairs.Has(capS.key) || !V1IsNum(pairs[capS.key]))
			continue
		capV := pairs[capS.key] + 0
		capOld := Stats.Has(capS.key) ? Stats[capS.key] : capS.def
		if (V1IsNum(capOld) && capOld + 0 = capV)
			{
			;(the mobs' reach set to what the bot widened it to meanwhile: the reach stays, the least it shrinks back
			;to is yours now - Vision.ahk MobShrinkTick)
			if ((capS.key = "mobradius" || capS.key = "mobbody") && !(Stats.Has(capS.key "floor") && V1IsNum(Stats[capS.key "floor"]) && Stats[capS.key "floor"] + 0 = capV))
				capFloor.Push([capS.key "floor", capV]), capSaid .= ", " capS.key "floor -> " capV
			continue
			}
		;(the network PIN said changed, never its numbers: debug.log's end goes into a bug report - BugReport.ahk)
		capList.Push([capS.key, capV]), capSaid .= ", " capS.key (capS.key = "netpin" ? " changed" : " " capOld " -> " capV), capBy[capS.key] := capS
		}
	;(the party secret said changed too, never its numbers - as the network PIN)
	capSaid := RegExReplace(capSaid, "(?<=, )partysecret [^,]* -> [^,]*", "partysecret changed")
	if (!capList.Length && !capFloor.Length)
		return CfgUncritical(capWas, true)
	;(the mobs' reach you set yourself: the least the shrink after quiet walking comes back down to - Vision.ahk
	;MobShrinkTick)
	capWrite := capList.Clone()
	for each, capKv in capFloor
		capWrite.Push(capKv)
	for each, capKv in capList
		if (capKv[1] = "mobradius" || capKv[1] = "mobbody")
			capWrite.Push([capKv[1] "floor", capKv[2]])
	if (!CfgWrite(capWrite))
		{
		DebugLog(source ": couldn't write PlayerStats.txt - nothing was saved")
		return CfgUncritical(capWas, false)
		}
	DebugLog(source ": " SubStr(capSaid, 3) (note = "" ? "" : " | " note))
	;(the Settings window open: it shows what's set now - its Save won't take it back; as Party.ahk's PartyWinOk)
	if (CfgIsOpen())
		for each, capKv in capList
			if (CfgCtls.Has(capKv[1]))
				{
				capS := capBy[capKv[1]]
				capShow := (capS.kind = "check") ? (capKv[2] ? 1 : 0) : (capS.kind = "pick") ? Max(1, Min(capS.picks.Length, Round(capKv[2]))) : Round(capKv[2])
				try
					{
					if (capS.kind = "pick")
						GuiCtrlFromHwnd(CfgCtls[capKv[1]]).Choose(capShow)
					else
						GuiCtrlFromHwnd(CfgCtls[capKv[1]]).Value := capShow
					}
				CfgShownVals[capKv[1]] := capShow
				}
	;(the tray menu's ticks and the Bot menu's: Wait for me, Bring Wizard101 to the front - Autofarmer.ahk)
	if (V1IsFunc("HandsOffShow"))
		HandsOffShow.Call()
	if (V1IsFunc("GameFrontShow"))
		GameFrontShow.Call()
	;(battles only switched: said, walking off - Autofarmer.ahk BattlesOnlyTick, the tray menu's tick)
	if (V1IsFunc("BattlesOnlyTick"))
		BattlesOnlyTick.Call()
	;(the battle recorder switched on or off at once, the helper told out of a round - BattleRec.ahk BrecHello)
	if (V1IsFunc("BrecHello"))
		BrecHello.Call("later")
	;(the speedhack switched on: Cheat Engine started, when Setup set it up - Autofarmer.ahk SpeedCheatEngine)
	for each, capKv in capList
		if (capKv[1] = "speedhack" && capKv[2] = 1 && V1IsFunc("SpeedCheatEngine"))
			SpeedCheatEngine.Call("the speedhack switched on " (source = "Settings" ? "in Settings" : "- " source))
	;(the tray settings: the tray menu's items and double-click, Alt+F4's hotkey in Wizard101, the watch on its window -
	;traygame off: a Wizard101 in the tray shown again - Autofarmer.ahk TrayWinTick)
	if (V1IsFunc("TrayWinTick"))
		TrayWinTick.Call()
	;(Run Wizard101 at High priority switched: the games raised, or put back to Normal, at once - Autofarmer.ahk
	;GamePriorityTick)
	if (V1IsFunc("GamePriorityTick"))
		GamePriorityTick.Call()
	;(the dashboard's menu bar: its ticks - Dashboard.ahk)
	if (V1IsFunc("DashMenuTicks"))
		DashMenuTicks.Call()
	return CfgUncritical(capWas, true)
	}

;The Settings window open now - its controls and what they showed known: 1, else 0
CfgIsOpen()
	{
	return (CfgHwnd && WinExist("ahk_id " CfgHwnd) && IsObject(CfgCtls) && IsObject(CfgShownVals)) ? 1 : 0
	}

;Every setting's default in the window (saved only with Save)
CfgFillDefaults()
	{
	for each, cfgS in CfgList()
		{
		if (!CfgCtls.Has(cfgS.key))
			continue
		cfgC := CfgCtls[cfgS.key]
		if (cfgS.kind = "pick")
			GuiCtrlFromHwnd(cfgC).Choose(cfgS.def)
		else
			GuiCtrlFromHwnd(cfgC).Value := cfgS.def
		}
	Cfg["CfgNote"].Value := "Defaults filled in - OK saves them"
	}

;Sets key:value lines in PlayerStats.txt - in their own lines (every one, if a key is in more than one), their
;comments kept; one the file doesn't have yet at its end, under a heading - and reads the settings again.
;False if the file couldn't be written
CfgWrite(pairs)
	{
	cfgWas := A_IsCritical
	Critical()
	cfgPath := A_WorkingDir "\PlayerStats.txt"
	cfgText := ""
	if (FileExist(cfgPath))
		{
		cfgText := V1FileRead(cfgPath)
		if (ErrorLevel)
			return CfgUncritical(cfgWas, false)
		}
	cfgLines := StrSplit(StrReplace(cfgText, "`r"), "`n")
	if (cfgLines.Length && cfgLines[cfgLines.Length] = "")
		cfgLines.Pop()
	cfgHead := "; ---- Set in the Settings window (the dashboard's Settings menu) ----"
	;(the heading before v1.10.0, naming the dashboard's Settings button, counts too: no second heading)
	cfgOldHead := "; ---- Set in the Settings window (the dashboard's Settings button) ----"
	for each, cfgKv in pairs
		{
		cfgFound := false
		for cfgI, cfgLn in cfgLines
			if (RegExMatch(cfgLn, "i)^(\s*\Q" cfgKv[1] "\E\s*:\s*)[^;\s]*(.*)$", &cfgM))
				cfgLines[cfgI] := cfgM[1] cfgKv[2] cfgM[2], cfgFound := true
		if (cfgFound)
			continue
		cfgHas := false
		for cfgI, cfgLn in cfgLines
			if (cfgLn == cfgHead || cfgLn == cfgOldHead)
				cfgHas := true
		if (!cfgHas)
			cfgLines.Push(""), cfgLines.Push(cfgHead)
		cfgLines.Push(cfgKv[1] ":" cfgKv[2])
		}
	cfgOut := ""
	for cfgI, cfgLn in cfgLines
		cfgOut .= cfgLn "`r`n"
	V1Do(FileDelete, cfgPath ".tmp")
	V1Do(FileAppend, cfgOut, cfgPath ".tmp")
	if (ErrorLevel)
		return CfgUncritical(cfgWas, false)
	V1Do(FileMove, cfgPath ".tmp", cfgPath, 1)
	;(once more after a moment: a program reading it just then - Cheat Engine's script reads it every 2 s for the
	;speedhack's keys - can keep it from being replaced)
	if (ErrorLevel)
		{
		Sleep(200)
		V1Do(FileMove, cfgPath ".tmp", cfgPath, 1)
		}
	if (ErrorLevel)
		{
		V1Do(FileDelete, cfgPath ".tmp")
		return CfgUncritical(cfgWas, false)
		}
	LoadStats(true)
	return CfgUncritical(cfgWas, true)
	}

;Critical off again unless it was on before (wasOn); returns result
CfgUncritical(wasOn, result)
	{
	if (!wasOn)
		Critical("Off")
	return result
	}

;---- The mouse back where it was ----

;Remembers where the mouse is as the bot takes it (a battle round, a click out of battle) - unless that's
;remembered already: it goes back once, when the bot's done (MouseLetGo). True if it was taken now. Not with
;mousereturn:0 (the Settings window's "Put the mouse back afterwards")
MouseGrab()
	{
	global MouseHomeX, MouseHomeY, MouseHomeSet, MouseHomeAt ; (v1 globals it sets)
	;(one taken over 10 minutes ago and never given back is stale: taken afresh)
	if ((MouseHomeSet && A_TickCount - MouseHomeAt < 600000) || !Stat("mousereturn"))
		return false
	MouseGetPos(&MouseHomeX, &MouseHomeY)
	MouseHomeSet := 1, MouseHomeAt := A_TickCount
	return true
	}

;Puts the mouse back where MouseGrab found it - not if you've used the keyboard or mouse since (you're there:
;it's yours) - and forgets it. 1 if it's back there, -1 if it was left to you, 0 if nothing was taken (or
;mousereturn:0)
MouseLetGo()
	{
	global MouseHomeSet ; (v1 globals it sets)
	if (!MouseHomeSet)
		return 0
	MouseHomeSet := 0
	if (!Stat("mousereturn"))
		return 0
	if (UserIdle() < A_TickCount - MouseHomeAt)
		return -1
	MouseGetPos(&mouseNowX, &mouseNowY)
	;(on the game, going off it: over the scene first - Wizard101 keeps showing the button the mouse last left it from
	;as hovered (Pass: white, and the next round's Pass isn't known by its picture)
	if ((mouseNowX != MouseHomeX || mouseNowY != MouseHomeY) && MouseOnGame(mouseNowX, mouseNowY) && !MouseOnGame(MouseHomeX, MouseHomeY))
		{
		MouseMove(ScreenX, GameTop + Round(GameH * 0.4), 0)
		Sleep(60)
		}
	if (mouseNowX != MouseHomeX || mouseNowY != MouseHomeY)
		MouseMove(MouseHomeX, MouseHomeY, 0)
	return 1
	}

;Whether screen point x, y is on the game's picture (GameLeft.. - its client area)
MouseOnGame(x, y)
	{
	;(v1: the game's place still blank - not found yet - compared as text, its sums blank: never on the game)
	return V1Ge(x, GameLeft) && V1Lt(x, V1Add(GameLeft, GameW)) && V1Ge(y, GameTop) && V1Lt(y, V1Add(GameTop, GameH))
	}

;---- Your mouse locked while the bot uses it ----

;While the bot has the mouse - a battle round (its first look to "Round done"), a click, a mouse turn while walking, the
;potion route's clicks, a login click - your own mouse is held off it (mouselock, on unless 0 - the Settings window's
;"Lock my mouse while the bot uses it"): its moves (BlockInput MouseMove) and, with the pointer over Wizard101 in front,
;its buttons and wheel (hook hotkeys that swallow them, on only while it's locked - not #If, which every click anywhere
;would wait on the busy bot for, and which a busy bot lets through after a second). The bot's own clicks and moves go
;through: a script's own input never sets off its hotkeys (SendLevel 0). The keyboard is never locked ({key:bot} stops
;the bot). Who has it: MouseLockOn / MouseLockOff by why (nested - each Off gives back one On). Let go at once, whoever
;has it (MouseLockRelease): the bot off, an error (OnError), the bot closing (OnExit), you playing, the round over (the
;main loop); not held while Wizard101 isn't in front (locked again if it comes back while still held), while you pick a
;boss or a plate (MouseLockPause) or record a route; the watchdog lets go once nobody's renewed it for 15 s, and of any
;one hold not renewed for 15 s - an Off that never came - whatever else holds it (MouseLockOn renews its own hold;
;MouseLockRenew - the bot's card and battle moves - every hold; MouseLockOn's ttl for longer). Whether your clicks are
;swallowed is looked at again after each of the bot's own moves (MouseLockMoved - onto the game or off it) and four times
;a second. Quick sell's moves, clicks and B (QuickSell.ahk's input block) hold it too - a run from the tray with the bot
;off as well (QsManual). mouselock:0: none of it
;Who has it ({why: how many}), when it was last renewed and how long it may go unrenewed, whether it's on now (moves held)
;and its clicks too, the span your mouse input isn't you (opened as it locks, kept through a pause: from, to - and your
;last mouse input before it), open now, the pauses, what's been said when, the first who took it, set up, locked since,
;the watchdog's timer running, each hold's own last taking and how long it may go unrenewed ({why: ms}), the last
;MouseLockRenew (every hold's renewal)
global MouseLockOwners, MouseLockAt, MouseLockTtl, MouseLocked, MouseLockClicks, MouseLockFrom, MouseLockTo, MouseLockPre
global MouseLockSpan, MouseLockHold, MouseLockSaid, MouseLockWhy, MouseLockReady, MouseLockOnAt, MouseLockTicking
global MouseLockOwnAt, MouseLockOwnTtl, MouseLockRenewAt

;(once, at the first lock: the failsafes for closing and errors)
MouseLockInit()
	{
	global MouseLockReady, MouseLockOwners, MouseLockAt, MouseLockTtl, MouseLocked, MouseLockClicks, MouseLockFrom, MouseLockTo ; (v1 globals it sets)
	global MouseLockPre, MouseLockSpan, MouseLockHold, MouseLockSaid, MouseLockWhy, MouseLockOnAt, MouseLockTicking ; (v1 globals it sets)
	global MouseLockOwnAt, MouseLockOwnTtl, MouseLockRenewAt ; (v1 globals it sets)
	if (MouseLockReady)
		return
	MouseLockReady := 1
	MouseLockOwners := V1Obj(), MouseLockAt := 0, MouseLockTtl := 15000, MouseLocked := 0, MouseLockClicks := 0
	MouseLockFrom := 0, MouseLockTo := 0, MouseLockPre := 0, MouseLockSpan := 0, MouseLockHold := 0, MouseLockSaid := V1Obj()
	MouseLockWhy := "", MouseLockOnAt := 0, MouseLockTicking := 0, MouseLockOwnAt := V1Obj(), MouseLockOwnTtl := V1Obj(), MouseLockRenewAt := 0
	OnExit(MouseLockOnExit, -1)
	OnError(MouseLockOnError, -1)
	}

;The bot takes the mouse for why ("round", "click", "turn"... - MouseLockWhat): your mouse held off it while it's held.
;Nested: each MouseLockOff(why) gives back one. ttl: how long it may go unrenewed (ms) before the watchdog lets go
MouseLockOn(why := "bot", ttl := 15000)
	{
	global MouseLockAt, MouseLockTtl, MouseLockWhy, MouseLockTicking ; (v1 globals it sets)
	MouseLockInit()
	;(its own hold's taking and ttl too - the watchdog lets go of it alone if it isn't renewed, whoever else takes the
	;mouse; counted on the same line as its times are set, so the watchdog's tick never sees it counted with old ones)
	mlHeld := MouseLockOwners.Has(why) ? MouseLockOwners[why] : 0
	mlTtl := mlHeld > 0 && MouseLockOwnTtl.Has(why) ? Max(MouseLockOwnTtl[why], ttl) : ttl
	MouseLockOwnTtl[why] := mlTtl, MouseLockOwnAt[why] := A_TickCount, MouseLockAt := A_TickCount, MouseLockTtl := Max(MouseLockTtl, ttl), MouseLockOwners[why] := mlHeld + 1
	if (MouseLockWhy = "")
		MouseLockWhy := why
	;(started once - SetTimer again would start its countdown over, and clicks a moment apart would keep it from ever
	;running)
	if (!MouseLockTicking)
		{
		MouseLockTicking := 1
		SetTimer(MouseLockTick,250)
		}
	MouseLockApply(why)
	}

;Gives back one MouseLockOn(why) - none held by why (let go already: a failsafe, the watchdog): nothing
MouseLockOff(why := "bot")
	{
	global MouseLockTtl, MouseLockWhy ; (v1 globals it sets)
	if (!IsObject(MouseLockOwners) || !MouseLockOwners.Has(why))
		return
	MouseLockOwners[why] -= 1
	if (MouseLockOwners[why] <= 0)
		MouseLockOwners.Delete(why)
	if (!MouseLockOwners.Count)
		MouseLockTtl := 15000
	MouseLockApply(why)
	;(who has it now, for the log: one still holding it, or nobody)
	if (!MouseLockOwners.Has(MouseLockWhy))
		{
		MouseLockWhy := ""
		for mlWho in MouseLockOwners
			{
			MouseLockWhy := mlWho
			break
			}
		}
	}

;Every hold let go at once (the failsafes) - because: for debug.log (only said when it was locked)
MouseLockRelease(because)
	{
	global MouseLockOwners, MouseLockTtl, MouseLockHold, MouseLockWhy ; (v1 globals it sets)
	if (!IsObject(MouseLockOwners))
		return
	MouseLockOwners := V1Obj(), MouseLockTtl := 15000, MouseLockHold := 0
	MouseLockApply("", because)
	MouseLockWhy := ""
	}

;Still at it (a long action - a battle round's card and target moves, lore farming): the watchdog's 15 s start again for
;every hold (one line: the watchdog's tick never sees half of it); and the bot's move just made: whether your clicks are
;swallowed (MouseLockMoved)
MouseLockRenew()
	{
	global MouseLockAt, MouseLockRenewAt ; (v1 globals it sets)
	if (IsObject(MouseLockOwners) && MouseLockOwners.Count)
		MouseLockAt := A_TickCount, MouseLockRenewAt := A_TickCount
	MouseLockMoved()
	}

;The bot's own move just put the pointer onto the game or off it: your clicks and wheel swallowed or let through now -
;not at the watchdog's next tick, which never comes in a Critical mouse turn. Renews nothing (a walk's clicks and turns
;don't keep a forgotten hold)
MouseLockMoved()
	{
	if (MouseLocked && MouseLockClicks != MouseLockOverGame())
		MouseLockApply()
	}

;You picking a boss or a plate (Alt+1, Alt+2, Windows+3 - pause 1): the lock let go meanwhile; pause 0: held again if
;it still is. Your click for it isn't you playing (the span stays open)
MouseLockPause(pause)
	{
	global MouseLockHold ; (v1 globals it sets)
	MouseLockInit()
	MouseLockHold := pause ? MouseLockHold + 1 : Max(0, MouseLockHold - 1)
	MouseLockApply("", pause ? "your pick (" HkText("boss") "...)" : "")
	}

;Whether your mouse is to be held off now; whyNot: why not ("free" - nobody has it)
MouseLockWanted(&whyNot)
	{
	whyNot := ""
	if (!IsObject(MouseLockOwners) || !MouseLockOwners.Count)
		whyNot := "free"
	else if (MouseLockHold > 0)
		whyNot := "your pick"
	else if (!StatOr("mouselock", 1))
		whyNot := "Lock my mouse is off (Settings)"
	else if (PotionRecording || DgRecording)
		whyNot := "a recording is on"
	;(the bot on, a potion run from the tray - BotIsOn - or a quick sell from the tray: QuickSell.ahk QsManual)
	else if (!BotIsOn() && !QsManual)
		whyNot := "the bot's off"
	else if (!GameActive())
		whyNot := "Wizard101 isn't in front"
	return whyNot = ""
	}

;The lock as it should be now - on (your moves held off; your clicks and wheel too while the pointer's over the game) or
;off - said in debug.log when it changes (a battle round's each time, the rest once a minute). why: who just took it or
;gave it back; because: why it's let go (a failsafe)
MouseLockApply(why := "", because := "")
	{
	global MouseLockPre, MouseLockFrom, MouseLockSpan, MouseLockClicks, MouseLocked, MouseLockOnAt, MouseLockTo ; (v1 globals it sets)
	;(not interrupted half done - by the watchdog's tick, F6; Critical's SetBatchLines -1 put back after - v2 has no
	;SetBatchLines: it always runs at full speed)
	mlCrit := A_IsCritical
	Critical()
	MouseLockInit()
	mlWant := MouseLockWanted(&mlNot)
	mlClicks := mlWant && MouseLockOverGame()
	if (mlWant && !MouseLocked)
		{
		;(the span your mouse input isn't you: from now - a pause's kept open; your last mouse input before it)
		if (!MouseLockSpan)
			MouseLockPre := MouseLockLastMouse(), MouseLockFrom := A_TickCount, MouseLockSpan := 1
		;(the hotkeys first: a Hotkey command after BlockInput could take the mouse hook it needs off)
		if (mlClicks)
			MouseLockKeys(1)
		MouseLockClicks := mlClicks
		MouseLockBlock(1)
		MouseLocked := 1, MouseLockOnAt := A_TickCount
		mlWho := MouseLockWhat(MouseLockWhy != "" ? MouseLockWhy : why)
		MouseLockSay("on " mlWho, "Mouse locked - " mlWho " (your keyboard stays free: " HkText("bot") " stops the bot)", mlWho = MouseLockWhat("round") ? 0 : 60000)
		}
	else if (!mlWant && MouseLocked)
		{
		MouseLockBlock(0)
		if (MouseLockClicks)
			MouseLockKeys(0)
		MouseLockClicks := 0, MouseLocked := 0
		mlHeld := Round((A_TickCount - MouseLockOnAt) / 1000, 1)
		mlBy := because != "" ? because : mlNot = "free" ? "" : mlNot
		if (mlBy != "")
			MouseLockSay("off " mlBy, "Mouse unlocked - " mlBy " (locked " mlHeld " s)", InStr(mlBy, "in front") || InStr(mlBy, "pick") ? 60000 : 0)
		else if (why = "round")
			MouseLockSay("off round", "Mouse unlocked - the round's done (locked " mlHeld " s)", 0)
		}
	else if (mlWant && mlClicks != MouseLockClicks)
		{
		;(the pointer onto the game or off it: its clicks swallowed or let through; the moves' block kept on)
		MouseLockKeys(mlClicks)
		MouseLockClicks := mlClicks
		MouseLockBlock(1)
		}
	;(the span closed once it's let go - not during a pause)
	if (!mlWant && MouseLockSpan && MouseLockHold <= 0)
		MouseLockSpan := 0, MouseLockTo := A_TickCount
	if (!mlCrit)
		Critical("Off")
	}

;Four times a second while anyone has it: Wizard101 still in front, the pointer still over it, the watchdog. Stops itself
;once nobody has it
MouseLockTick()
	{
	global MouseLockTicking ; (v1 globals it sets)
	local v1Keep := V1Thread() ; (v1: each thread had its own ErrorLevel)
	if (!IsObject(MouseLockOwners) || !MouseLockOwners.Count)
		{
		SetTimer(MouseLockTick,0)
		MouseLockTicking := 0
		MouseLockApply()
		return
		}
	if (A_TickCount - MouseLockAt > MouseLockTtl)
		{
		mlList := ""
		for mlWho, mlN in MouseLockOwners
			mlList .= (mlList = "" ? "" : ", ") MouseLockWhat(mlWho) (mlN > 1 ? " x" mlN : "")
		MouseLockRelease("nobody renewed it for " Round((A_TickCount - MouseLockAt) / 1000) " s (the watchdog - held by " mlList ")")
		return
		}
	;(a hold not renewed for its own ttl - its Off never came: that one let go, however often the others take the mouse)
	mlStale := [], mlList := ""
	for mlWho, mlN in MouseLockOwners
		{
		mlOwn := Max(MouseLockOwnAt.Has(mlWho) ? MouseLockOwnAt[mlWho] : MouseLockAt, MouseLockRenewAt ? MouseLockRenewAt : 0)
		if (A_TickCount - mlOwn > (MouseLockOwnTtl.Has(mlWho) ? MouseLockOwnTtl[mlWho] : 15000))
			mlStale.Push(mlWho), mlList .= (mlList = "" ? "" : ", ") MouseLockWhat(mlWho) (mlN > 1 ? " x" mlN : "") " (" Round((A_TickCount - mlOwn) / 1000) " s)"
		}
	if (mlStale.Length)
		{
		mlMsg := "the watchdog let go of " mlList ": not renewed, never given back"
		if (mlStale.Length = MouseLockOwners.Count)
			{
			MouseLockRelease(mlMsg)
			return
			}
		DebugLog("Mouse lock: " mlMsg " - the others still hold it")
		for mlI, mlWho in mlStale
			MouseLockOwners[mlWho] := 1, MouseLockOff(mlWho)
		}
	MouseLockApply()
	}

;Your mouse's moves held off (on) or let through again - the bot's own moves aren't held (BlockInput MouseMove)
MouseLockBlock(on)
	{
	if (on)
		BlockInput("MouseMove")
	else
		BlockInput("MouseMoveOff")
	}

;Your mouse's buttons and wheel swallowed while Wizard101 is in front (on) - hook hotkeys (the hook decides, not the busy
;script) made the first time - or let through again. (A wheel spun hard is many hotkeys a second: the "hotkeys received"
;warning box only past 1000 in 2 s)
;(v1: #MaxHotkeysPerInterval 1000, a directive - in force from the start. v2's A_MaxHotkeysPerInterval := 1000 here, after
;the auto-execute section, would never run: set in MouseLockKeys, before any of its hotkeys is made; v1's from-the-start
;is the entry script's to set, at its start)
MouseLockKeys(on)
	{
	static made := 0, failSaid := 0
	A_MaxHotkeysPerInterval := 1000
	if (!on && !made)
		return
	HotIfWinActive("ahk_class Wizard Graphical Client ahk_exe WizardGraphicalClient.exe")
	for mlI, mlKey in MouseLockKeyList()
		{
		if (on)
			{
			;(v1: Hotkey, ..., On UseErrorLevel - HkTry, Hotkeys.ahk: ErrorLevel v1's number, no throw)
			HkTry(mlKey, MouseLockSwallow, "On")
			;(one the Hotkey command won't make: said once a run - that button isn't swallowed, the rest are)
			if (ErrorLevel && !failSaid)
				failSaid := 1, DebugLog("Mouse lock: " mlKey " couldn't be made a hotkey (ErrorLevel " ErrorLevel ") - that button isn't held off")
			}
		else
			HkTry(mlKey, "Off")
		}
	HotIfWinActive()
	made := 1
	}

;A button of the bot's pressed as a raw mouse_event - btn RButton: MouseSteer.ahk MouseSteerButton, its own press didn't
;reach the game; LButton: walking with the mouse only, the walk's left one pressed the way its right one is (MouseWalkLeft):
;the lock's hotkey for that button off while it's down (free 1 - it would take that press for yours and swallow it), on
;again once it's up (0). Only while the lock swallows clicks; the rest of the lock - your moves held, the other buttons and
;the wheel swallowed, the watchdog, the keyboard free (F6) - as it was
MouseLockButtonFree(btn, free)
	{
	if (!MouseLockClicks)
		return
	HotIfWinActive("ahk_class Wizard Graphical Client ahk_exe WizardGraphicalClient.exe")
	if (free)
		HkTry("*" btn, "Off")
	else
		HkTry("*" btn, MouseLockSwallow, "On")
	HotIfWinActive()
	}

;The right button's (MouseLockButtonFree)
MouseLockRightFree(free)
	{
	MouseLockButtonFree("RButton", free)
	}

MouseLockKeyList()
	{
	return ["*LButton", "*RButton", "*MButton", "*XButton1", "*XButton2", "*WheelUp", "*WheelDown", "*WheelLeft", "*WheelRight"]
	}

;Was that hotkey (A_ThisHotkey...) one of the lock's - a click or wheel turn of yours it swallowed?
MouseLockIsKey(hk)
	{
	return RegExMatch(hk, "i)^~?\*(LButton|RButton|MButton|XButton1|XButton2|WheelUp|WheelDown|WheelLeft|WheelRight)$")
	}

;(a click or wheel turn of yours while it's locked: nothing done - swallowed. *: v2 passes the hotkey's name)
MouseLockSwallow(*)
	{
	}

;The pointer over the game's picture (where the lock swallows your clicks - elsewhere, the tray, the dashboard and your
;other windows get them)
MouseLockOverGame()
	{
	MouseGetPos(&mlX, &mlY)
	return MouseOnGame(mlX, mlY)
	}

;When your last mouse input was (A_TickCount) that counts as you: what came while it was locked doesn't - the time
;before it does. (Nothing since the last lock let go: the time before that lock - MouseLockPre, taken as it locked,
;already leaves out what an earlier lock swallowed; a move swallowed in one mouse turn isn't you once the next one locks)
MouseLockLastMouse()
	{
	mlLast := A_TickCount - A_TimeIdleMouse
	if (MouseLockFrom && (MouseLockSpan || mlLast <= MouseLockTo + 100))
		return MouseLockPre
	return mlLast
	}

;How long you've left the keyboard and mouse alone (ms - Walker.ahk UserIdle; the bot's own input never counts): what
;the lock swallowed (your mouse moved, clicked or turned while it was locked) isn't you; your keys always are. Never
;locked this run: A_TimeIdlePhysical, as ever
MouseLockIdle()
	{
	if (!MouseLockFrom)
		return A_TimeIdlePhysical
	return A_TickCount - Max(A_TickCount - A_TimeIdleKeyboard, MouseLockLastMouse())
	}

;Who has it, in words (debug.log)
MouseLockWhat(why)
	{
	mlNames := V1Obj({round: "a battle round", click: "a click", turn: "a mouse turn while walking", route: "the potion route's click"
		, login: "a login click", walker: "a walker click", stats: "a click in the spellbook", lore: "lore farming"
		, dev: "dev mode's loop", quicksell: "quick selling the backpack", walkmouse: "walking with the mouse"})
	return mlNames.Has(why) ? mlNames[why] : why
	}

;A line in debug.log - each kind at most once in every ms (0: each time)
MouseLockSay(kind, msg, every := 0)
	{
	if (every && MouseLockSaid.Has(kind) && A_TickCount - MouseLockSaid[kind] < every)
		return
	MouseLockSaid[kind] := A_TickCount
	DebugLog(msg (every ? " (said once a minute)" : ""))
	}

;The bot closing (OnExit): your mouse let go first
MouseLockOnExit(reason, code)
	{
	local v1Keep := V1Thread() ; (v1: each thread had its own ErrorLevel)
	if (MouseLocked)
		MouseLockRelease("the bot is closing")
	BlockInput("MouseMoveOff")
	BlockInput("Off")
	}

;An error the script didn't expect (OnError): your mouse let go before its box shows (and the bot's thread stops).
;Run first (-1); 0 on to the next: Autofarmer.ahk BotOnError - registered at the start - lets go of the walking keys,
;the right mouse button and the game's speed, and logs it. (*: v2 passes the error's Mode too)
MouseLockOnError(e, *)
	{
	global MouseLockOwners, MouseLockHold, MouseLockClicks ; (v1 globals it sets)
	local v1Keep := V1Thread() ; (v1: each thread had its own ErrorLevel)
	;(each step tried on its own: one that throws here doesn't keep the rest - nor BotOnError after it - from running)
	try
		{
		if (MouseLocked)
			MouseLockRelease("an error in the script (" (IsObject(e) ? e.Message " at line " e.Line : e) ")")
		else if (IsObject(MouseLockOwners))
			MouseLockOwners := V1Obj(), MouseLockHold := 0
		}
	try BlockInput("MouseMoveOff")
	try BlockInput("Off")
	try
		{
		if (MouseLockClicks)
			MouseLockKeys(0), MouseLockClicks := 0
		}
	return 0
	}

;---- How it plays its cards ----

;Hit first this round, before any boost? (cardlogic: 2 = hit first, 3 = hit first unless it's a boss battle)
CardHitFirst()
	{
	cardWay := Stat("cardlogic")
	return (cardWay = 2 || (cardWay = 3 && !CardBossBattle()))
	}

;(cardlogic 3) A boss in this battle: your Alt+1 pick, or (v1.14.1) a boss among the enemies by the game's memory - its boss
;flag or title, read this round (Autofarmer.ahk RoundBattleMem), or the decks' boss for the battle (Decks.ahk DeckFoe).
;Only the Alt+1 pick counted before: Terri on PC_B, 2026-11-15, cast Tempest first every round against Luska Charmbeak,
;a rank 12 boss, her blades and Sharpen still in hand
CardBossBattle()
	{
	global RoundMemBoss, DeckFoe
	if (BossChoosen = 1)
		return true
	if (IsSet(RoundMemBoss) && RoundMemBoss = 1)
		return true
	return IsSet(DeckFoe) && IsObject(DeckFoe) && DeckFoe.kind = "boss"
	}

;May a boost card go this round? Not once boostmax of them have gone since the last hit while a hit can be
;cast (boostmax 0: no limit; nothing to hit with: boosting is all it can do)
CardBoostOk()
	{
	cardMax := Stat("boostmax")
	if (cardMax <= 0 || V1Lt(BoostRun, cardMax) || !CardHitReady()) ; (v1: BoostRun blank till the first look out of battle - a bot started in a battle - compared as text: "" < 2 true)
		return true
	DebugLog("  " BoostRun " boost" (BoostRun = 1 ? "" : "s") " since the last hit (boostmax " cardMax "): hitting now")
	return false
	}

;A hit in hand (hit4 only on a picked boss) you can pay for and aren't saving pips against (not the wand's)
CardHitReady()
	{
	return (hit4 == 1 && BossChoosen = 1 && CardHitCanGo("hit4")) || (hit3 == 1 && CardHitCanGo("hit3"))
		|| (hit2 == 1 && CardHitCanGo("hit2")) || (hit1 == 1 && CardHitCanGo("hit1"))
		;(a learned hit in no slot: cast when none of these can go - CastLearnedHit)
		|| (PipsNow >= 0 && PipSaveFor = "" && LearnHitReady())
	}

;(pips unknown - your nameplate not found - isn't "can pay": boosting isn't held back for a hit that may not go)
CardHitCanGo(name)
	{
	return PipsNow >= 0 && Affordable(name) && (PipSaveFor = "" || PipSaveFor = name)
	}

;The biggest hit in hand it can cast (hit4 only on a picked boss) - not the wand's - else a learned hit in no slot
;(CastLearnedHit). True if one was cast. With the game's hand read this look, the planned hit first (KillCalc.ahk
;BoostPick - the one dealing the most with the boosts in hand and on, the user 2026-10-24), then the others as ever
CastBestHit()
	{
	global
	;(_title: the temporary a literal goes to UseHit's ByRef in - v1's was no variable at all, not a global)
	local cbhP, _title
	cbhP := PlanHit
	if (BoostMemOk && RegExMatch(cbhP, "^hit[1-4]$") && (cbhP != "hit4" || BossChoosen = 1))
		;(&%cbhP%: v1 passed the slot's own variable - hit1..hit4 - to UseHit's ByRef, not a copy)
		if (%cbhP% == 1 && UseHit(&cbhP, &%cbhP%, &hitschool))
			{
			BoostRun := 0
			return true
			}
	if ((hit4 == 1) && (BossChoosen = 1) && UseHit(&_title := "hit4", &hit4, &hitschool))
		|| ((hit3 == 1) && UseHit(&_title := "hit3", &hit3, &hitschool))
		|| ((hit2 == 1) && UseHit(&_title := "hit2", &hit2, &hitschool))
		|| ((hit1 == 1) && UseHit(&_title := "hit1", &hit1, &hitschool))
		|| CastLearnedHit()
		{
		BoostRun := 0
		return true
		}
	return false
	}

;Cards of a kind switched off in the Settings window (useblades, usetraps...) are never played: with
;discardunused on they're discarded like the others it never plays - at most discardmax a round, and not while
;you play. Returns how many were
DiscardSwitchedOff()
	{
	global
	local did := 0, dsoK
	;(V1Ge: DiscardOffCount is blank till the first round's start sets it - v1 compared that as text: not >= )
	if (Stat("discardunused") != 1 || V1Ge(DiscardOffCount, Stat("discardmax")) || PlayerActing())
		return 0
	;(each school's blades and traps found, the group's - KillCalc.ahk BoostSearch: SbFound, GbFound)
	if (!Stat("useblades"))
		{
		for dsoK in SbFound
			if (BoostKind(dsoK) = "blade")
				did += DiscardOffOne("blade", SubStr(dsoK, 1, InStr(dsoK, "/") - 1))
		for dsoK in GbFound
			if (BoostKind(dsoK) = "blade")
				did += DiscardOffOne(dsoK, "resources")
		if (blade3 == 1)
			did += DiscardOffOne("blade3", "resources")
		if (blade4 == 1)
			did += DiscardOffOne("blade4", "resources")
		if (sharpen == 1)
			did += DiscardOffOne("sharpen", "resources")
		}
	if (!Stat("usetraps"))
		{
		for dsoK in SbFound
			if (BoostKind(dsoK) = "trap")
				did += DiscardOffOne("trap", SubStr(dsoK, 1, InStr(dsoK, "/") - 1))
		for dsoK in GbFound
			if (BoostKind(dsoK) = "trap")
				did += DiscardOffOne(dsoK, "resources")
		if (trap3 == 1)
			did += DiscardOffOne("trap3", "resources")
		if (feint == 1)
			did += DiscardOffOne("feint", "resources")
		if (potent == 1)
			did += DiscardOffOne("potent", "resources")
		}
	if (!Stat("usebubble") && bubble == 1)
		did += DiscardOffOne("bubble", hitschool)
	if (!Stat("useaura") && aura == 1)
		did += DiscardOffOne("aura", hitschool)
	if (!Stat("usetower") && tower == 1)
		did += DiscardOffOne("tower", "resources")
	if (!Stat("usereshuffle") && reshuffle == 1)
		did += DiscardOffOne("reshuffle", "resources")
	if (did)
		DebugLog("  (discarded " did " card" (did = 1 ? "" : "s") " of kinds switched off in the Settings window)")
	return did
	}

;One card of a kind switched off discarded, while the round's discardmax allows (DiscardOffCount)
DiscardOffOne(title, dir)
	{
	global DiscardOffCount ; (v1 globals it sets)
	if (V1Ge(DiscardOffCount, Stat("discardmax")))
		return 0
	n := DiscardCard(title, dir)
	;(v1's DiscardOffCount += n on a line of its own: a blank counted as 0)
	DiscardOffCount := V1N(DiscardOffCount) + V1N(n)
	return n
	}

CfgSave:
CfgSave()
	return

CfgDefaults:
CfgDefaults()
	return

CfgOpenFile:
CfgOpenFile()
	return

;Simple / all settings (dashboard.ini [view] settings): the window made again in the other view, where it was - changes
;not saved yet kept (CfgPending), still to be saved; to the simple view with changes to settings it hides: saved first
CfgViewToggle:
CfgViewToggle()
	return

CfgGuiClose:
CfgGuiClose()
return
CfgGuiEscape:
CfgGuiEscape()
	return

;###############  V1toV2 FUNCS  ###############
CfgSave(A_GuiEvent:="", A_GuiControl:="", Info:="", *) { ; V1toV2: Lbl->Func
	global
	local v1Keep := V1Thread() ; (v1: each thread had its own ErrorLevel)
	;(not halfway through while the bot writes PlayerStats.txt itself: StatsSet is Critical too)
	Critical()
	;(OK: saved as shown - the window closes; else it stays open, its note saying what was put right or why not)
	if (CfgSaveNow() = 1)
		CfgGuiEscape()
	return
}
;##############################################
CfgDefaults(A_GuiEvent:="", A_GuiControl:="", Info:="", *) { ; V1toV2: Lbl->Func
	global
	CfgFillDefaults()
	return
}
;##############################################
CfgOpenFile(A_GuiEvent:="", A_GuiControl:="", Info:="", *) { ; V1toV2: Lbl->Func
	global
	Run("notepad.exe `"" A_WorkingDir "\PlayerStats.txt`"")
	return
}
;##############################################
CfgViewToggle(A_GuiEvent:="", A_GuiControl:="", Info:="", *) { ; V1toV2: Lbl->Func
	global
	local v1Keep := V1Thread() ; (v1: each thread had its own ErrorLevel)
	local v1Own := V1Thread()  ; (v1: a button's thread had its own ErrorLevel - V1Do's IniWrite, CfgShow set it)
	local vtSaid := ""
	CfgVPending := CfgUnsaved()
	;(to the simple view with changes to settings it doesn't show: they'd be lost)
	CfgVHid := 0
	if (!CfgSimple)
		for CfgVKey in CfgVPending
			CfgVHid += CfgSimpleKeys().HasKey(CfgVKey) ? 0 : 1
	if (CfgVHid)
		{
		;(saved first, all of them, as OK saves them - OK closes the window, so the switch can't wait for it. Not saved
		;as shown - a number put right, PlayerStats.txt not written: not switched, the note says why, its switch back
		;as it was)
		;(not halfway through while the bot writes PlayerStats.txt itself: StatsSet is Critical too)
		Critical()
		if (CfgSaveNow() != 1)
			{
			try CfgParts.all.Value := CfgSimple ? 0 : 1
			return
			}
		Critical("Off")
		vtSaid := Cfg["CfgNote"].Value
		CfgVPending := CfgUnsaved()
		}
	V1Do(IniWrite, CfgSimple ? 0 : 1, A_ScriptDir "\dashboard.ini", "view", "settings")
	CfgRemake(CfgVPending)
	;(what was saved, in the window made again - "Saved 2 changes - used from now on")
	if (vtSaid != "" && !CfgVPending.Count)
		Cfg["CfgNote"].Value := vtSaid
	return
}
;##############################################
CfgGuiClose(A_GuiEvent:="", A_GuiControl:="", Info:="", *) { ; V1toV2: Lbl->Func
	global
	local v1Keep := V1Thread() ; (v1: each thread had its own ErrorLevel)
	CfgGuiEscape()
}
;##############################################
CfgGuiEscape(*) { ; V1toV2: Lbl->Func
	global
	local v1Keep := V1Thread() ; (v1: each thread had its own ErrorLevel)
	;(its size and page kept for the next time it opens)
	CfgKeepSize()
	CfgDestroy()
	return
}

;(v2 port, CONVENTIONS.md "Blank start": v1 started every variable blank; v2 leaves it unset and throws on
;reading it. The entry script calls this first thing: this file's globals start blank, as in v1)
SettingsBlank()
	{
	global CfgHwnd := "", CfgHelpText := "", CfgNote := "", CfgCtls := "", CfgShownVals := "", CfgHelps := "", CfgHelpShown := "", CfgSimple := ""
	global CfgPending := "", CfgReopenX := "", CfgReopenY := "", MouseHomeX := "", MouseHomeY := "", MouseHomeSet := "", MouseHomeAt := ""
	global DiscardOffCount := "", MouseLockOwners := "", MouseLockAt := "", MouseLockTtl := "", MouseLocked := "", MouseLockClicks := ""
	global MouseLockFrom := "", MouseLockTo := "", MouseLockPre := "", MouseLockSpan := "", MouseLockHold := "", MouseLockSaid := ""
	global MouseLockWhy := "", MouseLockReady := "", MouseLockOnAt := "", MouseLockTicking := "", MouseLockOwnAt := "", MouseLockOwnTtl := ""
	global MouseLockRenewAt := "", PlanHit := "", BoostMemOk := "", BossChoosen := "", hit4 := "", hit3 := "", hit2 := "", hit1 := "", SbFound := ""
	global GbFound := "", blade3 := "", blade4 := "", sharpen := "", trap3 := "", feint := "", potent := "", bubble := "", hitschool := "", aura := ""
	global tower := "", reshuffle := "", CfgReopenTab := "", CfgTree := "", CfgTreeIds := "", CfgPages := "", CfgPageOn := ""
	global CfgParts := "", CfgSteps := "", CfgStepHeld := ""
	}
