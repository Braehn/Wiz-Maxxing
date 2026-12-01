"""test_dash_look.py - the dashboard (Dashboard.ahk DashInit, the bot's main window) drawn as the Settings window is (the
user asked, 2026-11-30: the main window in the same styling as the settings menu - restyle only, the tabs kept), the
AutoHotkey side read (not run). Standard library only:

    python -m unittest test_dash_look   (from AutoFarmer\\vision)

Pins: the window's grey 3C3C3C and its dark title bar; none of the old look's colours left (111317, 1B1D22, the c000000
of the light buttons and lists, the blue capitals of the headings); each section's heading bold DCDCDC and not in
capitals; each Checkbox and Radio made in the default colour (a colour of its own takes Windows' theme - and with it
NM_CUSTOMDRAW - off it); every Edit, DropDownList and ListView on 242424 in light words; DashLook run once, after the menu
bar's made and before the window's first shown; DashLookOf - each Button and push-like Radio drawn by CfgDrawButton, each
Checkbox by CfgDrawSwitch, the boxes and lists in Windows' dark themes, each list's header DarkMode_ItemsView with light
words (DashListProc), each list framed in one grey line (-E0x200 +Border, as the Settings window's list of pages); each
drop-down list's list, dropped down, dark too - its scroll bar DarkMode_Explorer, its rows 242424 in light words
(DashDropList, DashComboProc's WM_CTLCOLORLISTBOX; COMBOBOXINFO's offsets worked out here) - the dashboard's, a Spells
cell's and the Settings window's; the subclass callbacks fast ones (CallbackCreate "F", 6 parameters) that mask the
message, reach no ErrorLevel, put A_LastError back before every return and hand the rest to DefSubclassProc - taken off
again in DashOnExit, the ones whose window has gone forgotten; the tab row drawn in WM_PAINT / WM_PRINTCLIENT off the
screen first, never over a window beside it, its DC's clipping put back; the menu bar's WM_UAHDRAWMENU /
WM_UAHDRAWMENUITEM and the line under it (WM_NCPAINT, WM_NCACTIVATE), UAHDRAWMENUITEM's and MENUBARINFO's offsets worked
out here from the structs, its items' words in the font Windows put in their DC (no font of its own, made once: it would
stay the old one when Windows' text size changes); the dark menus asked for
through uxtheme's ordinals 135 and 136 only from 1809 on, in a try; Settings.ahk's CfgDrawButton (greyed out, a picked
push-like radio, "&&" as one "&"), CfgDrawSwitch (a small switch with its words after it - the Settings window's
switches, which have none, as they were) and CfgFillRect (edge to edge, not smoothed); the logs on 242424; the Log colours
and map windows dark too; Dashboard.ahk pure ASCII, CRLF, no BOM, no " ;" inside a string."""
import os
import re
import unittest

from test_dashmenu import body, code_of
from test_settings_look import c_layout

HERE = os.path.dirname(os.path.abspath(__file__))
AF = os.path.dirname(HERE)              # the AutoFarmer folder
DASH = os.path.join(AF, 'Dashboard.ahk')
SETTINGS = os.path.join(AF, 'Settings.ahk')
# what reaches ErrorLevel in the port (V1Compat.ahk's wrappers, DebugLog, IniWrite...)
ERRORLEVEL_REACH = re.compile(r'\bErrorLevel\b|(?<![\w.])(?:V1\w+|DebugLog)\(|\bIniWrite\b')
# the colours of the look: the words, the quieter words, the notes' green, the Play for me bar's white, the default
WORDS = {'DCDCDC', 'A8A8A8', 'B9E2B9', 'FFFFFF', 'Default'}
HEADINGS = ['Statistics', 'What it sees', 'Log', 'Dungeon farming', 'Learned spells', 'Bots on your network', 'Keys',
            'Cards cast in battle']


def drawitemstruct(ptr):
    """DRAWITEMSTRUCT's offsets and size with pointers ptr bytes long"""
    return c_layout([('CtlType', 4, 4), ('CtlID', 4, 4), ('itemID', 4, 4), ('itemAction', 4, 4), ('itemState', 4, 4),
                     ('hwndItem', ptr, ptr), ('hDC', ptr, ptr), ('rcItem', 16, 4), ('itemData', ptr, ptr)])


def uahdrawmenuitem(ptr):
    """UAHDRAWMENUITEM's offsets (adzm's win32-darkmode UAHMenuBar.h): a DRAWITEMSTRUCT, a UAHMENU (hmenu, hdc,
    dwFlags), a UAHMENUITEM (iPosition first)"""
    dis_off, dis = drawitemstruct(ptr)
    um_off, um = c_layout([('hmenu', ptr, ptr), ('hdc', ptr, ptr), ('dwFlags', 4, 4)])
    off, _ = c_layout([('dis', dis, ptr), ('um', um, ptr), ('iPosition', 4, 4)])
    return {'itemState': dis_off['itemState'], 'rcItem': dis_off['rcItem'], 'hmenu': off['um'] + um_off['hmenu'],
            'hdc': off['um'] + um_off['hdc'], 'iPosition': off['iPosition']}


def menubarinfo(ptr):
    _, size = c_layout([('cbSize', 4, 4), ('rcBar', 16, 4), ('hMenu', ptr, ptr), ('hwndMenu', ptr, ptr),
                        ('flags', 4, 4)])
    return size


def comboboxinfo(ptr):
    """COMBOBOXINFO's hwndList offset and its size with pointers ptr bytes long"""
    off, size = c_layout([('cbSize', 4, 4), ('rcItem', 16, 4), ('rcButton', 16, 4), ('stateButton', 4, 4),
                          ('hwndCombo', ptr, ptr), ('hwndItem', ptr, ptr), ('hwndList', ptr, ptr)])
    return off['hwndList'], size


class DashLook(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.dash = code_of(DASH)
        cls.cfg = code_of(SETTINGS)
        with open(DASH, 'rb') as f:
            cls.raw = f.read()

    def fn(self, name, code=None):
        b = body(self.dash if code is None else code, name)
        self.assertIsNotNone(b, name + ' not found')
        return b

    def order(self, text, *parts):
        at = -1
        for p in parts:
            i = text.find(p, at + 1)
            self.assertGreater(i, at, '%r not after the part before it' % p)
            at = i

    def adds(self, weight=False):
        """DashInit's controls in order: [(type, options, text after the options, the words' colour at the time)] - the
        colour followed through its SetFont lines (one without a c option keeps it); weight: the font's weight (w...)
        last in each"""
        init = self.fn('DashInit')
        out, colour, w = [], None, None
        for m in re.finditer(r'Dash\.SetFont\("([^"]*)"|Dash\.Add\("(\w+)", ("(?:[^"`]|`.)*"(?:[^,\n]*?))(?:, ([^\n]*))?\)', init):
            if m.group(1) is not None:
                c = re.search(r'(?:^|\s)c(\w+)', m.group(1))
                if c:
                    colour = c.group(1)
                ww = re.search(r'(?:^|\s)w(\d+)', m.group(1))
                if ww:
                    w = int(ww.group(1))
            else:
                out.append((m.group(2), m.group(3), m.group(4) or '', colour) + ((w,) if weight else ()))
        return out

    # ---- the window ----

    def test_window_grey_and_dark_title_bar(self):
        init = self.fn('DashInit')
        self.order(init, 'Dash := Gui(', 'Dash.BackColor := "3C3C3C"', 'CfgDarkFrame(DashHwnd)', 'Dash.Add(')
        self.assertEqual(init.count('Dash.BackColor :='), 1)

    def test_no_old_colour_left(self):
        for old in ('111317', '1B1D22', 'c000000', 'cF2F2F2', 'cDADADA', 'c8AB4F8'):
            self.assertNotIn(old, self.fn('DashInit'), old)
        for name in ('DashLogInit', 'DashLogColorsWindow'):
            for old in ('111317', '1B1D22', 'c000000', 'cF2F2F2'):
                self.assertNotIn(old, self.fn(name), '%s: %s' % (name, old))
        self.assertIn('DashBGR("242424")', self.fn('DashLogInit'))
        # (every colour DashInit's words take is one of the look's)
        for t, opts, rest, colour in self.adds():
            self.assertIn(colour, WORDS, '%s %s' % (t, opts))

    def test_headings_bold_light_not_capitals(self):
        init = self.fn('DashInit')
        for h in HEADINGS:
            m = re.search(r'Dash\.SetFont\("([^"]*)", "Segoe UI"\)\n\s*Dash\.Add\("Text", "[^"]*", "%s"\)' % re.escape(h), init)
            self.assertIsNotNone(m, h)
            self.assertIn('w600', m.group(1))
            self.assertIn('cDCDCDC', m.group(1))
        # (every bold Text's words: not in capitals - its first word not one)
        bold = 0
        for t, opts, rest, colour, w in self.adds(weight=True):
            if t == 'Text' and w >= 600:
                words = re.match(r'"([^"]*)"', rest)
                if words:
                    bold += 1
                    self.assertIsNone(re.match(r'[A-Z]{2,}\b', words.group(1)), words.group(1))
        self.assertGreaterEqual(bold, len(HEADINGS))
        self.assertIn('Dash["DashHandHead"].Text := "Your hand "', self.fn('DashHandSeen'))
        self.assertIn('Dash["DashFoeHead"].Text := "Enemies "', self.fn('DashFoesSeen'))

    def test_check_boxes_and_radios_in_the_default_colour(self):
        n = 0
        for t, opts, rest, colour in self.adds():
            if t in ('Checkbox', 'Radio'):
                n += 1
                self.assertEqual(colour, 'Default', '%s %s - a colour of its own takes its theme, and the drawing, off' % (t, opts))
        self.assertGreaterEqual(n, 10)

    def test_boxes_and_lists_dark_with_light_words(self):
        kinds = {}
        for t, opts, rest, colour in self.adds():
            if t in ('Edit', 'DropDownList', 'ListView'):
                kinds[t] = kinds.get(t, 0) + 1
                self.assertIn('Background242424', opts, '%s %s' % (t, opts))
                self.assertEqual(colour, 'DCDCDC', '%s %s' % (t, opts))
                if t == 'ListView':
                    self.assertIn('cDCDCDC', opts)
                    # (one grey line round it, as the Settings window's list of pages - not Windows' sunken edge,
                    # light blue-grey in its dark theme)
                    self.assertIn('-E0x200 +Border', opts)
        self.assertEqual(kinds, {'Edit': 6, 'DropDownList': 4, 'ListView': 7})
        # (the other bot's log: no frame, as the Bot tab's log)
        self.assertRegex(self.fn('DashInit'), r'Dash\.Add\("Edit", "[^"]*-E0x200 Background242424 vNetLog"\)')

    # ---- DashLook ----

    def test_look_once_after_the_menu_bar_before_the_first_show(self):
        init = self.fn('DashInit')
        self.assertEqual(init.count('DashLook()'), 1)
        self.order(init, 'DashMenuMake()', 'DashLook()', 'DashApplyView()', 'DashShow()')
        look = self.fn('DashLook')
        self.order(look, 'DashDarkMenus()', 'DashLookOf(Dash)', 'if (dlCtl is Gui.Tab)', 'DashSubclass(hwnd, tabCb, 0)',
                   'DashSubclass(DashHwnd, frameCb, 0)')

    def test_look_of_each_control(self):
        lo = self.fn('DashLookOf')
        self.assertRegex(lo, r'if \(dlType = "Button" \|\| \(dlType = "Radio" && \(ControlGetStyle\(hwnd\) & 0x1000\)\)\)\s*'
                             r'dlCtl\.OnNotify\(-12, CfgDrawButton\)')
        self.assertRegex(lo, r'else if \(dlType = "Checkbox"\)\s*dlCtl\.OnNotify\(-12, CfgDrawSwitch\)')
        self.assertIn('CfgTheme(hwnd, (ControlGetStyle(hwnd) & 0x4) ? "DarkMode_Explorer" : "DarkMode_CFD")', lo)
        self.assertRegex(lo, r'else if \(dlType = "DDL"\)\s*\{\s*CfgTheme\(hwnd, "DarkMode_CFD"\)\s*'
                             r'DashDropList\(hwnd\)\s*\}')
        self.assertRegex(lo, r'else if \(dlType = "UpDown" \|\| dlType = "Custom"\)\s*CfgTheme\(hwnd, "DarkMode_Explorer"\)')
        self.order(lo, 'else if (dlType = "ListView")', 'CfgTheme(hwnd, "DarkMode_Explorer")', 'SendMessage(0x101F, 0, 0, dlCtl)',
                   'CfgTheme(dlHead, "DarkMode_ItemsView")', 'DashSubclass(hwnd, listCb, dlHead)')
        # (the Log colours window too, before it's shown; the map window dark)
        self.order(self.fn('DashLogColorsWindow'), 'LogCol.BackColor := "3C3C3C"', 'CfgDarkFrame(LogColHwnd)',
                   'DashLookOf(LogCol)', 'LogCol.Show(')
        self.order(self.fn('DashMapMake'), 'MapGui.BackColor := "3C3C3C"', 'CfgDarkFrame(DashMapHwnd)')

    def test_fast_subclass_callbacks(self):
        made = re.findall(r'(\w+) := CallbackCreate\((\w+), "([^"]*)", (\d+)\)',
                          self.fn('DashLook') + self.fn('DashLookOf') + self.fn('DashDropList'))
        self.assertEqual(sorted(m[1] for m in made), ['DashComboProc', 'DashFrameProc', 'DashListProc', 'DashTabProc'])
        for var, name, opts, n in made:
            self.assertEqual((opts, n), ('F', '6'), name)
            self.assertRegex(self.dash, r'(?m)^%s\(hwnd, msg, wParam, lParam, id, ref\)$' % name)
            b = self.fn(name)
            self.assertRegex(b, r'^\s*(static [^\n]*\n\s*)?msg &= 0xFFFFFFFF\n', name)
            err = re.search(r'(\w+) := A_LastError', b)
            self.assertIsNotNone(err, name)
            self.assertIn('DllCall("comctl32\\DefSubclassProc", "Ptr", hwnd, "UInt", msg, "Ptr", wParam, "Ptr", lParam, "Ptr")', b)
            # (Windows' last error back as it was before every return)
            lines = [ln.strip() for ln in b.split('\n') if ln.strip()]
            for i, ln in enumerate(lines):
                if ln.startswith('return'):
                    self.assertEqual(lines[i - 1], 'A_LastError := %s' % err.group(1), '%s: %s' % (name, ln))
        # (no thread of their own: nothing they reach touches ErrorLevel)
        for name in ('DashTabProc', 'DashTabPaint', 'DashFrameProc', 'DashMenuBarDraw', 'DashMenuBarRect', 'DashMenuBarLine',
                     'DashListProc', 'DashComboProc'):
            self.assertIsNone(ERRORLEVEL_REACH.search(self.fn(name)), name)
        for name in ('CfgCanvas', 'CfgGdip', 'CfgFillRect', 'CfgRoundRect', 'CfgPx', 'CfgNm'):
            self.assertIsNone(ERRORLEVEL_REACH.search(self.fn(name, self.cfg)), name)

    def test_subclasses_taken_off_as_the_bot_exits(self):
        ds = self.fn('DashSubclass')
        self.assertIn('DllCall("comctl32\\SetWindowSubclass", "Ptr", hwnd, "Ptr", cb, "UPtr", 1, "UPtr", ref)', ds)
        self.assertIn('DllCall("comctl32\\RemoveWindowSubclass", "Ptr", dsOne[1], "Ptr", dsOne[2], "UPtr", 1)', ds)
        self.assertRegex(ds, r'static on := \[\]')
        # (the ones whose window has gone - a Spells cell's list, a Settings window's - forgotten before one's added)
        self.order(ds, 'if (hwnd)', 'for each, dsOne in on', 'if (DllCall("IsWindow", "Ptr", dsOne[1]))',
                   'dsLive.Push(dsOne)', 'on := dsLive', 'DllCall("comctl32\\SetWindowSubclass"')
        self.assertIn('DashSubclass()', self.fn('DashOnExit'))
        self.assertIn('OnExit(DashOnExit)', self.fn('DashInit'))

    # ---- the tab row ----

    def test_tab_row(self):
        tp = self.fn('DashTabProc')
        self.order(tp, 'if (msg = 0xF && !wParam)', 'DllCall("BeginPaint"', 'DashTabPaint(hwnd, dtDc, hot)', 'DllCall("EndPaint"',
                   'if (msg = 0x318 || msg = 0xF)', 'DashTabPaint(hwnd, wParam, hot)')
        self.assertRegex(tp, r'if \(msg = 0x14\)\s*\{\s*A_LastError := dtErr\s*return 1')
        self.assertIn('SendMessage(0x130D, 0, dtHit.Ptr, hwnd)', tp)
        self.assertIn('DllCall("TrackMouseEvent", "Ptr", dtTme)', tp)
        paint = self.fn('DashTabPaint')
        self.order(paint, 'SendMessage(0x1328, 0, rc.Ptr, hwnd)', 'DllCall("SaveDC", "Ptr", dc, "Int")', 'DllCall("ExcludeClipRect"',
                   'DllCall("CreateCompatibleDC"', 'DllCall("FillRect", "Ptr", mdc', 'CfgRoundRect(', 'SendMessage(0x133C,',
                   'DllCall("BitBlt", "Ptr", dc', 'DllCall("RestoreDC", "Ptr", dc, "Int", saved)')
        # (the look's colours: picked 373737 with light words, the others 2A2A2A - 333333 under the mouse - with grey ones)
        for c in ('0xFF373737', '0xFF2A2A2A', '0xFF333333', '0xDCDCDC', '0xA8A8A8', '0xFF8AB4F8'):
            self.assertIn(c, paint)
        # (TCITEMW: mask, pszText and cchTextMax where the struct has them)
        off, size = c_layout([('mask', 4, 4), ('dwState', 4, 4), ('dwStateMask', 4, 4), ('pszText', 8, 8), ('cchTextMax', 4, 4),
                              ('iImage', 4, 4), ('lParam', 8, 8)])
        off32, size32 = c_layout([('mask', 4, 4), ('dwState', 4, 4), ('dwStateMask', 4, 4), ('pszText', 4, 4),
                                  ('cchTextMax', 4, 4), ('iImage', 4, 4), ('lParam', 4, 4)])
        self.assertIn('Buffer(A_PtrSize = 8 ? %d : %d, 0)' % (size, size32), paint)
        self.assertIn('item, A_PtrSize = 8 ? %d : %d)' % (off['pszText'], off32['pszText']), paint)
        self.assertIn('item, A_PtrSize = 8 ? %d : %d)' % (off['cchTextMax'], off32['cchTextMax']), paint)

    # ---- the menu bar and the menus ----

    def test_menu_bar(self):
        fp = self.fn('DashFrameProc')
        self.assertIn('if (msg = 0x91 || msg = 0x92)', fp)
        self.order(fp, 'else if (msg = 0x85 || msg = 0x86)', 'DefSubclassProc', 'DashMenuBarLine(hwnd)')
        md = self.fn('DashMenuBarDraw')
        o64, o32 = uahdrawmenuitem(8), uahdrawmenuitem(4)
        self.assertIn('st := NumGet(lParam, %d, "UInt")' % o64['itemState'], md)
        self.assertEqual(o64['itemState'], o32['itemState'])
        for k in ('hmenu', 'hdc', 'iPosition', 'rcItem'):
            self.assertIn('x64 ? %d : %d' % (o64[k], o32[k]), md, k)
        self.assertEqual((o64['hmenu'], o64['hdc'], o64['iPosition'], o64['rcItem']), (64, 72, 88, 40))
        # (WM_UAHDRAWMENU: UAHMENU's hdc after its hmenu)
        self.assertIn('NumGet(lParam, A_PtrSize, "Ptr")', md)
        self.assertIn('GetMenuStringW", "Ptr", menu, "UInt", pos, "Ptr", words, "Int", 255, "UInt", 0x400', md)
        # (its words in the font Windows put in the item's DC - its menu font as it is now, the bar measured in it: no
        # font of its own, made once and kept, that would stay the old one after Windows' text size is changed)
        for no in ('static', 'CreateFontIndirectW', 'SystemParametersInfoW', 'SelectObject', 'font'):
            self.assertNotIn(no, md, no)
        self.order(md, 'dc := NumGet(lParam, x64 ? 72 : 52, "Ptr")', 'DllCall("SetBkMode", "Ptr", dc, "Int", 1)',
                   'DllCall("DrawTextW", "Ptr", dc, "Ptr", words, "Int", n, "Ptr", rc,', 'return true')
        # (its states: open 2B2B2B, under the mouse 4A4A4A, else the window's grey; greyed out words 7A7A7A; the & letter
        # underlined only while Windows shows them - ODS_NOACCEL: DT_HIDEPREFIX)
        self.assertIn('(st & 0x1) ? 0x2B2B2B : (st & 0x40) ? 0x4A4A4A : 0x3C3C3C', md)
        self.assertIn('(st & 0x6) ? 0x7A7A7A : 0xDCDCDC', md)
        self.assertIn('0x25 | ((st & 0x100) ? 0x100000 : 0)', md)
        self.assertIn('Buffer(A_PtrSize = 8 ? %d : %d, 0)' % (menubarinfo(8), menubarinfo(4)), self.fn('DashMenuBarRect'))
        self.assertIn('DllCall("GetWindowDC", "Ptr", hwnd, "Ptr")', self.fn('DashMenuBarLine'))

    def test_dark_menus_only_where_windows_has_them(self):
        dm = self.fn('DashDarkMenus')
        self.assertRegex(dm, r'^\s*try\s*\{')
        self.assertNotIn('catch', dm)
        self.order(dm, 'if (dmBuild < 17763)', 'return', '"Ptr", 135, "Ptr"', '"Ptr", 136, "Ptr"', 'if (!dmMode || !dmFlush)',
                   'DllCall(dmMode, "Int", dmBuild >= 18362 ? 2 : 1, "Int")', 'DllCall(dmFlush)')

    def test_list_headers_light_words(self):
        lp = self.fn('DashListProc')
        self.order(lp, 'if (msg = 0x4E && lParam && NumGet(lParam, 0, "Ptr") = ref && NumGet(lParam, 2 * A_PtrSize, "Int") = -12)',
                   'CfgNm(&nmStage, &nmDc, &nmRc, &nmState, &nmSize)', 'if (dlStage = 1)', 'return 0x20',
                   'if (dlStage = 0x10001)', 'DllCall("SetTextColor", "Ptr", NumGet(lParam, nmDc, "Ptr"), "UInt", 0xDCDCDC)',
                   'return 0')

    def test_dropped_lists_dark(self):
        dd = self.fn('DashDropList')
        off64, size64 = comboboxinfo(8)
        off32, size32 = comboboxinfo(4)
        self.assertEqual((off64, size64, off32, size32), (56, 64, 48, 52))
        self.order(dd, 'static comboCb := CallbackCreate(DashComboProc, "F", 6)',
                   'ddCbi := Buffer(A_PtrSize = 8 ? %d : %d, 0), NumPut("UInt", ddCbi.Size, ddCbi, 0)' % (size64, size32),
                   'if (!DllCall("GetComboBoxInfo", "Ptr", hwnd, "Ptr", ddCbi))', 'return',
                   'ddList := NumGet(ddCbi, A_PtrSize = 8 ? %d : %d, "Ptr")' % (off64, off32), 'if (!ddList)', 'return',
                   'CfgTheme(ddList, "DarkMode_Explorer")', 'DashSubclass(hwnd, comboCb, ddList)')
        # (WM_CTLCOLORLISTBOX for its list - lParam the list, ref - answered 242424 in light words; the box's own colours
        # - lParam the box - left to AutoHotkey)
        cp = self.fn('DashComboProc')
        self.assertIn('static br := DllCall("CreateSolidBrush", "UInt", 0x242424, "Ptr")', cp)
        self.order(cp, 'if (msg = 0x134 && lParam = ref)', 'DllCall("SetTextColor", "Ptr", wParam, "UInt", 0xDCDCDC)',
                   'DllCall("SetBkColor", "Ptr", wParam, "UInt", 0x242424)', 'return br', 'DefSubclassProc')
        # (a Spells cell's list - dropped down at once - and the Settings window's lists dark too)
        sp = body(code_of(os.path.join(AF, 'Spells.ahk')), 'SpCellPick')
        self.assertIsNotNone(sp)
        self.order(sp, 'CfgTheme(scDdl.Hwnd, "DarkMode_CFD")', 'DashDropList(scDdl.Hwnd)', 'SpSendMsg(0x14F, 1, 0,')
        self.order(self.fn('CfgShow', self.cfg), 'CfgTheme(cfgC.Hwnd, "DarkMode_CFD")', 'DashDropList(cfgC.Hwnd)',
                   'SendMessage(0x160, CfgPx(330), 0, cfgC)')

    # ---- Settings.ahk's drawing, shared ----

    def test_settings_drawing_for_the_dashboard(self):
        db = self.fn('CfgDrawButton', self.cfg)
        self.assertIn('grey := st & 0x4', db)
        self.assertIn('picked := ctl.Type = "Radio" && SendMessage(0xF0, 0, 0, ctl) = 1', db)
        self.assertIn('"UInt", 0x100025)', db)
        self.assertNotIn('0x825', db)
        self.assertIn('grey ? 0x7A7A7A : 0xDCDCDC', db)
        sw = self.fn('CfgDrawSwitch', self.cfg)
        self.order(sw, 'words := ctl.Text', 'tw := words = "" ? r - l : Min(r - l, CfgSwitchW())',
                   'th := words = "" ? b - t : Min(b - t, CfgSwitchH())', 'if (words != "")',
                   'NumPut("Int", l + tw + CfgSwitchGap()', '"UInt", 0x108024)', 'return 4')
        fr = self.fn('CfgFillRect', self.cfg)
        self.order(fr, 'GdipSetSmoothingMode", "Ptr", g, "Int", 3)', 'GdipFillRectangle', 'GdipSetSmoothingMode", "Ptr", g, "Int", 4)')

    # ---- the file ----

    def test_ascii_crlf(self):
        self.assertFalse(self.raw.startswith(b'\xef\xbb\xbf'), 'a BOM')
        self.assertEqual([i for i, c in enumerate(self.raw) if c > 127][:5], [])
        self.assertEqual(self.raw.count(b'\n'), self.raw.count(b'\r\n'), 'a line ending in LF only')
        hits = []
        for n, ln in enumerate(self.raw.decode('ascii').split('\r\n'), 1):
            q, i = None, 0
            while i < len(ln):
                c = ln[i]
                if c == ';' and (i == 0 or ln[i - 1] in ' \t'):
                    if q:
                        hits.append(n)
                    break
                if q:
                    if c == '`':
                        i += 2
                        continue
                    if c == q:
                        q = None
                elif c in '"\'':
                    q = c
                i += 1
        self.assertEqual(hits, [], '" ;" inside a string on lines %s' % hits)


if __name__ == '__main__':
    unittest.main()
