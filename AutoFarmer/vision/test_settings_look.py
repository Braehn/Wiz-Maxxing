"""test_settings_look.py - the Settings window laid out as GIMP's Preferences (the user asked, 2026-11-30: Settings.ahk
CfgShow), the AutoHotkey side read (not run). Standard library only:

    python -m unittest test_settings_look   (from AutoFarmer\\vision)

Pins the window's contract: each CfgList heading is a page (page, sub, icon - a Segoe MDL2 Assets character), the pages
listed in a TreeView with an ImageList of their icons, each page a scrolling window of its own inside the window; a row
per setting - a Checkbox drawn as a switch (OnNotify(-12, CfgDrawSwitch)), a number's Edit with - and + Buttons
registered in CfgSteps and stepped within lo..hi by CfgStep (Up / Down in the box too), a DropDownList in DarkMode_CFD;
CfgCtls still key -> the control's hwnd, read through GuiCtrlFromHwnd (.Value, a list's .Choose) by CfgApply, CfgCollect,
CfgFillDefaults, CfgUnsaved and Party.ahk; OK closes the window only when CfgSaveNow() is 1; Cancel, the X and Esc go
through CfgGuiEscape - CfgKeepSize, then CfgDestroy - and save nothing; dashboard.ini [settingswin] width / height / page
written and read back; every callback the window registers (OnMessage / OnNotify / OnEvent / SetTimer) starts with its
V1Thread line (three old ones that reach no ErrorLevel aside); NMCUSTOMDRAW's offsets in CfgNm (x64 24/32/40/64/80,
x86 12/16/20/40/48 - worked out here from the struct too) and SCROLLINFO's; the unit taken off a number's name (CfgShow's
own regex, ported: "Wait before each click (ms)" -> "Wait before each click" and "ms") sensible for every number in
CfgList, and the "..." of a setting under another ("...pets too" -> "Pets too", indented, the one above it bold); no V1Obj
data key named like a Map member; the window's new globals declared, blanked and declared global where they're set; the
file pure ASCII, CRLF, no BOM, no " ;" inside a string."""
import os
import re
import unittest
from collections import Counter

HERE = os.path.dirname(os.path.abspath(__file__))
AF = os.path.dirname(HERE)              # the AutoFarmer folder
ROOT = os.path.dirname(AF)              # the repository
SETTINGS = os.path.join(AF, 'Settings.ahk')
PARTY = os.path.join(AF, 'Party.ahk')

ESC = {'n': '\n', 'r': '\r', 't': '\t', '"': '"', "'": "'", '`': '`', ';': ';', 's': ' ', 'b': '\b'}
# (a Map's - and every Object's - own members: a V1Obj data key named like one is the member, not the data - CONVENTIONS)
MAP_MEMBERS = {n.lower() for n in (
    'Count', 'Capacity', 'CaseSense', 'Default', 'Clear', 'Clone', 'Delete', 'Get', 'Has', 'Set', 'HasKey', 'Base',
    '__Item', '__Enum', '__New', 'OwnProps', 'HasOwnProp', 'HasProp', 'HasMethod', 'GetMethod', 'DefineProp',
    'DeleteProp', 'GetOwnPropDesc', 'OwnPropCount')}
# (what a name's last brackets hold when they're only its unit: one the window must show by the box, not in the name)
UNIT_WORDS = {'ms', '%', 's', 'sec', 'secs', 'second', 'seconds', 'min', 'mins', 'minute', 'minutes', 'hour', 'hours',
              'day', 'days', 'degrees', 'deg', 'game units', 'units', 'rounds', 'pixels', 'px', 'kb', 'mb'}
# the callbacks the window had before 2026-11-30 that reach no ErrorLevel - no V1Thread line needed (all others: one)
QUIET_OLD = {'CfgHover', 'CfgDefaults', 'CfgOpenFile'}
# the callbacks GIMP's look brought or rewrote: each must be found registered, and starts with its V1Thread line
NEW_CALLBACKS = {'CfgVScroll', 'CfgWheel', 'CfgStepDown', 'CfgStepOn', 'CfgStepKey', 'CfgTreeDraw', 'CfgTreePick',
                 'CfgDrawSwitch', 'CfgDrawButton', 'CfgSeen', 'CfgReadMe', 'CfgLayoutDue', 'CfgGuiSize', 'CfgGuiClose',
                 'CfgGuiEscape', 'CfgSave', 'CfgViewToggle'}
# what reaches ErrorLevel in the port (V1Compat.ahk's wrappers, DebugLog, IniWrite...)
ERRORLEVEL_REACH = re.compile(r'\bErrorLevel\b|(?<![\w.])(?:V1Do|V1Run|V1Try|V1FileRead|DebugLog)\(|\bIniWrite\b')
# the window's globals the new look brought (CfgReopenTab: the tab it reopened on, a page now)
NEW_GLOBALS = ('CfgReopenTab', 'CfgTree', 'CfgTreeIds', 'CfgPages', 'CfgPageOn', 'CfgParts', 'CfgSteps', 'CfgStepHeld')
STR = r'"(?:[^"`]|`.)*"'


def read_bytes(path=SETTINGS):
    with open(path, 'rb') as f:
        return f.read()


def read(path=SETTINGS):
    return read_bytes(path).decode('utf-8-sig', errors='replace').replace('\r\n', '\n')


def strip_comment(line):
    """a line's code: up to its ; comment (a ; first on the line, or after a space or tab - not in a string)"""
    q, i = None, 0
    while i < len(line):
        c = line[i]
        if q:
            if c == '`':
                i += 2
                continue
            if c == q:
                q = None
        elif c in '"\'':
            q = c
        elif c == ';' and (i == 0 or line[i - 1] in ' \t'):
            return line[:i].rstrip()
        i += 1
    return line.rstrip()


def code_of(text):
    """the source with its comments gone (a /* */ block's lines blank) - the lines where they were"""
    out, block = [], False
    for ln in text.split('\n'):
        s = ln.lstrip()
        if block:
            block = '*/' not in s
            out.append('')
        elif s.startswith('/*'):
            block = '*/' not in s[2:]
            out.append('')
        else:
            out.append(strip_comment(ln))
    return '\n'.join(out)


def functions(code):
    """{name: its body} of each top-level function: 'Name(...)' then '\\t{' ... '\\t}', or 'Name(...) {' ... '}'"""
    lines, out, i = code.split('\n'), {}, 0
    while i < len(lines):
        m = re.match(r'^([A-Za-z_]\w*)\((.*)\)[ \t]*(\{)?[ \t]*$', lines[i])
        if m and (m.group(3) or (i + 1 < len(lines) and lines[i + 1].rstrip() == '\t{')):
            end, j = ('}', i + 1) if m.group(3) else ('\t}', i + 2)
            start = j
            while j < len(lines) and lines[j].rstrip() != end:
                j += 1
            out[m.group(1)] = '\n'.join(lines[start:j])
            i = j + 1
            continue
        i += 1
    return out


def headers(code):
    """{name: its parameters' text} of each top-level function"""
    out = {}
    lines = code.split('\n')
    for i, ln in enumerate(lines):
        m = re.match(r'^([A-Za-z_]\w*)\((.*)\)[ \t]*(\{)?[ \t]*$', ln)
        if m and (m.group(3) or (i + 1 < len(lines) and lines[i + 1].rstrip() == '\t{')):
            out[m.group(1)] = m.group(2)
    return out


def squash(text):
    """the code pinned, not its whitespace: each line without its indent; outside its strings, runs of spaces and tabs
    one space, none inside brackets' ends, one after a comma and none before it"""
    out = []
    for ln in text.split('\n'):
        parts = re.split(r'("(?:[^"`]|`.)*")', ln)
        for i in range(0, len(parts), 2):
            p = re.sub(r'[ \t]+', ' ', parts[i])
            p = re.sub(r' ?, ?', ', ', p)
            p = re.sub(r'([(\[{]) ', r'\1', p)
            parts[i] = re.sub(r' ([)\]}])', r'\1', p)
        out.append(''.join(parts).strip())
    return '\n'.join(out)


def closing(text, i):
    """where the bracket is that closes the one at text[i] - strings skipped"""
    depth, q, j = 0, None, i
    while j < len(text):
        c = text[j]
        if q:
            if c == '`':
                j += 2
                continue
            if c == q:
                q = None
        elif c in '"\'':
            q = c
        elif c in '([{':
            depth += 1
        elif c in ')]}':
            depth -= 1
            if depth == 0:
                return j
        j += 1
    raise ValueError('nothing closes ' + text[i:i + 60])


def split_top(text):
    """text split at its commas outside strings and brackets, each part stripped"""
    out, depth, q, cur, i = [], 0, None, '', 0
    while i < len(text):
        c = text[i]
        if q:
            cur += c
            if c == '`' and i + 1 < len(text):
                cur += text[i + 1]
                i += 2
                continue
            if c == q:
                q = None
        elif c in '"\'':
            q, cur = c, cur + c
        elif c in '([{':
            depth, cur = depth + 1, cur + c
        elif c in ')]}':
            depth, cur = depth - 1, cur + c
        elif c == ',' and depth == 0:
            out.append(cur.strip())
            cur = ''
        else:
            cur += c
        i += 1
    if cur.strip():
        out.append(cur.strip())
    return out


def ahk_string(lit):
    """an AutoHotkey string literal's text ("..." - its `-escapes)"""
    assert lit[0] == lit[-1] and lit[0] in '"\'', lit
    s, i, inner = '', 0, lit[1:-1]
    while i < len(inner):
        if inner[i] == '`':
            s += ESC.get(inner[i + 1], inner[i + 1])
            i += 2
        else:
            s += inner[i]
            i += 1
    return s


def ahk_value(text):
    """a literal's value: a string, a whole number (0x.. too) or an array of them - anything else raises"""
    text = text.strip()
    if text[:1] in '"\'':
        return ahk_string(text)
    if text.startswith('['):
        return [ahk_value(t) for t in split_top(text[1:-1])]
    if re.fullmatch(r'-?0x[0-9A-Fa-f]+', text):
        return int(text, 16)
    if re.fullmatch(r'-?\d+', text):
        return int(text)
    raise ValueError('not a literal: ' + text)


def obj_keys(inner):
    """the keys of an object literal's inside ({key: value, ...} without its braces)"""
    return [re.match(r'(\w+)\s*:', p).group(1) for p in split_top(inner)]


def obj_literal(inner):
    """an object literal's inside as a dict (every value a literal)"""
    out = {}
    for p in split_top(inner):
        m = re.match(r'(\w+)\s*:\s*(.*)$', p, re.S)
        out[m.group(1)] = ahk_value(m.group(2))
    return out


def cfg_list(funcs):
    """CfgList's entries in order, each as a dict ({key: "-"}: a heading, a page; {key: "|"} left out of the window)"""
    b, out = funcs['CfgList'], []
    for m in re.finditer(r'list\.Push\(V1Obj\(\{', b):
        j = closing(b, m.end() - 1)
        out.append(obj_literal(b[m.end():j]))
    return out


def view_list(entries, simple, simple_keys):
    """a port of CfgViewList: all of CfgList, or (simple) the simple keys' settings - never one hidden for now
    (hidden: 1) - and the headings that have some"""
    out, head = [], None
    for s in entries:
        if s['key'] == '-':
            head = s
        elif s['key'] != '|' and not s.get('hidden') and (not simple or s['key'] in simple_keys):
            if head is not None:
                out.append(head)
                head = None
            out.append(s)
    return out


def pages(view):
    """a port of CfgShow's pages: [(heading, [{s, child, parent}])] - one under the setting before it ("...") a child,
    that one (not a child itself) its parent"""
    out = []
    for s in view:
        if s['key'] == '|':
            continue
        if s['key'] == '-':
            out.append((s, []))
            continue
        rows = out[-1][1]
        under = s['label'][:3] == '...'
        if under and rows and not rows[-1]['child']:
            rows[-1]['parent'] = True
        rows.append({'s': s, 'child': under, 'parent': False})
    return out


def ahk_replacement(rep):
    """an AutoHotkey RegExReplace replacement ($1, $U1 upper case, $L1 lower case, $T1 title case) as a function of a
    Python match"""
    def fn(m):
        def one(t):
            g = m.group(int(t.group(2))) or ''
            return {'U': g.upper(), 'L': g.lower(), 'T': g.title(), '': g}[t.group(1)]
        return re.sub(r'\$([ULT]?)(\d)', one, rep)
    return fn


def ahk_re(pattern):
    """an AutoHotkey (PCRE) pattern as Python's - its "i)"-style options taken off the front, ASCII \\w \\s \\d"""
    flags = re.ASCII
    m = re.match(r'^([imsx]+)\)', pattern)
    if m:
        for o in m.group(1):
            flags |= {'i': re.I, 'm': re.M, 's': re.S, 'x': re.X}[o]
        pattern = pattern[m.end():]
    return re.compile(pattern, flags)


def c_layout(fields):
    """a C struct's fields' offsets and its size: fields [(name, size, alignment)] - each field on its alignment, the
    size a multiple of the largest"""
    off, align, out = 0, 1, {}
    for name, size, al in fields:
        off = -(-off // al) * al
        out[name] = off
        off += size
        align = max(align, al)
    return out, -(-off // align) * align


def nmcustomdraw(ptr):
    """NMCUSTOMDRAW's offsets and size with pointers ptr bytes long (and NMTVCUSTOMDRAW's clrText)"""
    _, hdr = c_layout([('hwndFrom', ptr, ptr), ('idFrom', ptr, ptr), ('code', 4, 4)])
    off, size = c_layout([('hdr', hdr, ptr), ('dwDrawStage', 4, 4), ('hdc', ptr, ptr), ('rc', 16, 4),
                          ('dwItemSpec', ptr, ptr), ('uItemState', 4, 4), ('lItemlParam', ptr, ptr)])
    tv, _ = c_layout([('nmcd', size, ptr), ('clrText', 4, 4), ('clrTextBk', 4, 4), ('iLevel', 4, 4)])
    return off, size, tv['clrText']


def tokens(text):
    """a name's words (and %, =, numbers) - lower case, whatever brackets and stops are round them"""
    return Counter(re.findall(r'[^\s(),;.:*]+', text.lower()))


class Source(unittest.TestCase):
    """Settings.ahk read once - its code, functions and CfgList - and the helpers the tests share (no test here)"""

    @classmethod
    def setUpClass(cls):
        cls.raw = read_bytes()
        cls.src = read()
        cls.code = code_of(cls.src)
        cls.funcs = functions(cls.code)
        cls.heads = headers(cls.code)
        cls.entries = cfg_list(cls.funcs)
        cls.settings = [e for e in cls.entries if e['key'] not in ('-', '|')]
        cls.tried = set(re.findall(r'"([a-z0-9.]+)"', cls.funcs['CfgTried']))
        cls.simple_keys = set(re.findall(r'"([a-z0-9.]+)"', cls.funcs['CfgSimpleKeys']))
        cls.show = squash(cls.fn_raw('CfgShow'))
        # (the name shown for a setting: CfgShow's own regexes - the "..." taken off, then a number's unit - as written)
        show = cls.fn_raw('CfgShow')
        m = re.search(r'cfgText\s*:=\s*RegExReplace\(\s*cfgText\s*,\s*(%s)\s*,\s*(%s)\s*\)' % (STR, STR), show)
        cls.child_re, cls.child_rep = ahk_re(ahk_string(m.group(1))), ahk_string(m.group(2))
        m = re.search(r'cfgS\.kind\s*=\s*"num"\s*&&\s*RegExMatch\(\s*cfgText\s*,\s*(%s)\s*,\s*&cfgM\s*\)' % STR, show)
        cls.unit_re = ahk_re(ahk_string(m.group(1)))
        cls.units = re.search(r'\\\(\(([^()]*)\)', ahk_string(m.group(1))).group(1).split('|')

    @classmethod
    def fn_raw(cls, name):
        assert name in cls.funcs, name + ' not found in Settings.ahk'
        return cls.funcs[name]

    def fn(self, name):
        self.assertIn(name, self.funcs, name + ' not found in Settings.ahk')
        return squash(self.funcs[name])

    def has(self, text, *needles):
        for n in needles:
            self.assertIn(squash(n), text)

    def order(self, text, *parts):
        """each part found in text, each after the one before"""
        at = -1
        for p in parts:
            i = text.find(squash(p), at + 1)
            self.assertGreater(i, at, '%r not after the part before it' % p)
            at = i

    def shown(self, label, kind='num', star=False):
        """a port of CfgShow's name for a setting: (its name in the window, the unit by its box)"""
        text = ('* ' if star else '') + label
        text = self.child_re.sub(ahk_replacement(self.child_rep), text)
        unit = ''
        if kind == 'num':
            m = self.unit_re.search(text)
            if m:
                unit = m.group(1)
                text = text[:m.start()] + (' (%s)' % m.group(2) if m.group(2) else '')
        return text, unit


class SettingsLook(Source):
    """the window: its pages, rows, buttons, what it keeps, how it's drawn"""

    # ---- the pages ----

    def test_each_heading_a_page(self):
        heads = [e for e in self.entries if e['key'] == '-']
        self.assertGreaterEqual(len(heads), 8)
        names, icons = set(), set()
        for h in heads:
            for f in ('page', 'sub', 'icon', 'label'):
                self.assertIn(f, h, '%s heading %r has no %s' % (h.get('page'), h.get('label'), f))
            page, sub, icon = h['page'], h['sub'], h['icon']
            self.assertIsInstance(page, str)
            self.assertTrue(page and page == page.strip() and '\n' not in page, repr(page))
            self.assertNotIn(page.lower(), names, 'two pages named ' + page)
            names.add(page.lower())
            self.assertIsInstance(sub, str)
            self.assertEqual(sub, sub.strip(), page)
            self.assertNotEqual(sub.lower(), page.lower(), page + ': its sub only says its name again')
            # (a character of Segoe MDL2 Assets: its icons are in the private use area)
            self.assertIsInstance(icon, int, page)
            self.assertTrue(0xE000 <= icon <= 0xF8FF, '%s: icon %#x not a Segoe MDL2 Assets glyph' % (page, icon))
            self.assertNotIn(icon, icons, page + ': its icon is another page\'s')
            icons.add(icon)
        # (no page without a setting on it, in either view)
        for simple in (False, True):
            for h, rows in pages(view_list(self.entries, simple, self.simple_keys)):
                self.assertTrue(rows, '%s: an empty page (simple view: %s)' % (h['page'], simple))
        self.assertEqual(self.entries[0]['key'], '-', 'CfgList starts with a setting before any page')

    def test_actions(self):
        """Discord alerts..., Party... and Wizard101 login... in the window (the user asked, 2026-11-30): action rows -
        no def or value (never in PlayerStats.txt, a settings file, CfgCtls), a button CfgAction answers for each, shown
        in both views; the Alerts one under alertson, the Party one first on its page, the Login page its own"""
        acts = [e for e in self.entries if e.get('kind') == 'action']
        self.assertEqual([e['key'] for e in acts], ['alertsetup', 'loginsetup', 'partysetup'])
        for e in acts:
            self.assertNotIn('def', e)
            self.assertTrue(e.get('button') and e.get('help') and e.get('label'), e['key'])
            self.assertIn(e['key'], self.simple_keys)
            self.assertRegex(self.funcs['CfgAction'], r'key = "%s"' % e['key'])
        for simple in (False, True):
            rows = dict((h['page'], [r['s']['key'] for r in rs])
                        for h, rs in pages(view_list(self.entries, simple, self.simple_keys)))
            self.assertEqual(rows['Login'], ['loginsetup'])
            self.assertEqual(rows['Party'][0], 'partysetup')
            al = rows['Alerts']
            self.assertEqual(al[al.index('alertson') + 1], 'alertsetup')
        # (CfgShow: a button drawn as the others, its click CfgAction; not one of Save's settings)
        self.has(self.show, 'else if (cfgS.kind = "action")', 'cfgC.OnNotify(-12, CfgDrawButton)',
                 'cfgC.OnEvent("Click", CfgAction.Bind(cfgS.key))')
        self.assertRegex(self.show, r'if \(cfgS\.kind != "action"\)\s*CfgCtls\[cfgS\.key\] := cfgC\.Hwnd')
        self.assertRegex(self.funcs['CfgAction'], r'^\s*local v1Keep := V1Thread\(\)')
        self.assertIn('Cfg.Opt("+OwnDialogs")', self.funcs['CfgAction'])

    def test_hidden_for_now(self):
        """trainspells and spellquests (not built yet) out of the window for now (the user asked, 2026-11-30): still
        in CfgList - their defaults, PlayerStats.txt, Training.ahk -, in neither view; the New spells page keeps deckadd"""
        hidden = sorted(e['key'] for e in self.entries if e.get('hidden'))
        self.assertEqual(hidden, ['spellquests', 'trainspells'])
        self.assertRegex(self.funcs['CfgViewList'], r'else if \(s\.key != "\|" && !s\.hidden && \(!CfgSimple \|\| keys\.Has\(s\.key\)\)\)')
        for simple in (False, True):
            shown = {s['key'] for s in view_list(self.entries, simple, self.simple_keys)}
            self.assertFalse(shown & set(hidden), 'simple view: %s' % simple)
        rows = dict((h['page'], [r['s']['key'] for r in rs]) for h, rs in pages(view_list(self.entries, False, self.simple_keys)))
        self.assertEqual(rows['New spells'], ['deckadd'])

    def test_pages_from_the_headings(self):
        self.has(self.show,
                 'V1Obj({name: cfgS.page, sub: cfgS.sub, icon: cfgS.icon,',
                 'CfgPages[cfgS.page] := cfgPg, cfgOrder.Push(cfgS.page)',
                 'for each, cfgS in CfgViewList()')
        # (each page a window of its own inside the window: no caption, no scaling, a vertical scroll bar -
        # WS_VSCROLL - and Tab into its controls - WS_EX_CONTROLPARENT)
        m = re.search(r'cfgG := Gui\("([^"]*)" CfgHwnd "([^"]*)"\)', self.show)
        self.assertTrue(m, 'a page\'s Gui with +Parent CfgHwnd')
        opts = (m.group(1) + ' ' + m.group(2)).split()
        for o in ('-Caption', '-DPIScale', '+Parent', '+0x200000', '+E0x10000'):
            self.assertIn(o, opts)
        self.has(self.show, 'cfgPg.gui := cfgG', 'cfgG.OnEvent("Escape", CfgGuiEscape)')

    def test_pages_in_a_treeview_with_icons(self):
        s = self.show
        self.has(s, 'cfgIl := IL_Create(cfgOrder.Length', 'CfgParts.il := cfgIl',
                 'CfgTree.OnNotify(-12, CfgTreeDraw)', 'CfgTree.OnEvent("ItemSelect", CfgTreePick)')
        self.assertRegex(s, r'CfgTree := Cfg\.Add\("TreeView", "[^"]*ImageList" cfgIl\)')
        # (each page: its glyph made an icon the small icons' size - SM_CXSMICON, IL_Create's small list - added to the
        # list, its row with that icon, the row's item known as the page)
        self.assertRegex(s, r'IL_Create\(cfgOrder\.Length \+ 1, 1, false\)')
        self.order(s, 'for each, cfgName in cfgOrder',
                   'cfgHi := CfgGlyphIcon(CfgPages[cfgName].icon, SysGet(49))',
                   'IL_Add(cfgIl, "HICON:" cfgHi)',
                   'cfgId := CfgTree.Add(cfgName, 0, "Icon" cfgN)',
                   'CfgTreeIds[cfgId] := cfgName')
        self.has(self.fn('CfgTreePick'), 'CfgPageShow(CfgTreeIds[item])')
        gi = self.fn('CfgGlyphIcon')
        self.has(gi, '"Segoe MDL2 Assets"', 'Chr(code)', 'GdipCreateHICONFromBitmap')
        # (the strip at the top: the page's name, its sub, its icon in the same font)
        self.assertRegex(s, r'SetFont\("[^"]*", "Segoe MDL2 Assets"\)\nCfgParts\.headIcon := Cfg\.Add\("Text"')
        ps = self.fn('CfgPageShow')
        self.has(ps, 'CfgParts.headTitle.Value := name', 'CfgParts.headSub.Value := pg.sub',
                 'CfgParts.headIcon.Value := pg.icon ? Chr(pg.icon) : ""')

    def test_dark_as_gimp(self):
        s = self.show
        self.has(s, 'Cfg.BackColor := "3C3C3C"', 'cfgG.BackColor := "3C3C3C"', 'CfgDarkFrame(CfgHwnd)')
        self.assertRegex(s, r'Cfg := Gui\("\+Resize -DPIScale[^"]*"')
        self.assertRegex(s, r'Add\("TreeView", "[^"]*Background242424[^"]*"')
        self.assertRegex(s, r'CfgParts\.headTitle := Cfg\.Add\("Text", "[^"]*Background373737"\)')
        self.assertEqual(self.fn('CfgPx'), 'return Round(n * A_ScreenDPI / 96)')

    # ---- the rows ----

    def branches(self):
        """CfgShow's three kinds of row: (check, pick, num) - each branch's code"""
        s = self.show
        i_check = s.index('if (cfgS.kind = "check")')
        i_pick = s.index('else if (cfgS.kind = "pick")', i_check)
        i_num = s.index('\nelse\n', i_pick)
        i_end = s.index('cfgC.OnEvent("Focus", CfgSeen)', i_num)
        return s[i_check:i_pick], s[i_pick:i_num], s[i_num:i_end]

    def test_switch_rows(self):
        check, _, _ = self.branches()
        # (in the default colour - a colour of its own takes Windows' theme, and the drawing it lets the switch do, off)
        self.order(check, 'cfgG.SetFont("cDefault")', 'cfgC := cfgG.Add("Checkbox",', 'cfgC.OnNotify(-12, CfgDrawSwitch)')
        # (Show all settings: a switch too, that switches the view)
        self.order(self.show, 'Cfg.SetFont("cDefault")', 'CfgParts.all := Cfg.Add("Checkbox",',
                   'CfgParts.all.OnNotify(-12, CfgDrawSwitch)', 'CfgParts.all.OnEvent("Click", CfgViewToggle')

    def test_list_rows(self):
        _, pick, _ = self.branches()
        m = re.search(r'(?m)^cfgC := cfgG\.Add\("DropDownList", (.*), cfgS\.picks\)$', pick)
        self.assertTrue(m, 'a pick setting\'s DropDownList')
        # (AltSubmit: its .Value the pick's number, as CfgCollect, CfgUnsaved and PlayerStats.txt have it)
        self.assertIn('AltSubmit', ' '.join(ahk_string(t) for t in re.findall(STR, m.group(1))).split())
        self.has(pick, 'CfgTheme(cfgC.Hwnd, "DarkMode_CFD")')
        self.assertEqual(self.fn('CfgTheme'), 'DllCall("uxtheme\\SetWindowTheme", "Ptr", hwnd, "Str", name, "Ptr", 0)')
        for e in self.settings:
            if e.get('kind') == 'pick':
                self.assertTrue(e['picks'], e['key'])
                self.assertTrue(1 <= e['def'] <= len(e['picks']), e['key'] + ': its default isn\'t one of its picks')

    def test_number_rows(self):
        _, _, num = self.branches()
        m = re.search(r'(?m)^cfgC := cfgG\.Add\("Edit", (.*)\)$', num)
        self.assertTrue(m, 'a number\'s Edit')
        # (digits only, no more of them than its range's top has)
        self.assertIn('Number', ' '.join(ahk_string(t) for t in re.findall(STR, m.group(1))).split())
        self.assertRegex(m.group(1), r'Limit" StrLen\(cfgS\.hi\)')
        self.has(num, 'CfgTheme(cfgC.Hwnd, "DarkMode_CFD")')
        self.assertRegex(num, r'cfgR\.minus := cfgG\.Add\("Button", "[^"]*-Tabstop", (?:"-"|Chr\(0x2212\))\)')
        self.assertRegex(num, r'cfgR\.plus := cfgG\.Add\("Button", "[^"]*-Tabstop", "\+"\)')
        # (- steps down, + up, the box itself not: each known by its hwnd in CfgSteps)
        self.order(num, 'for each, cfgB in [cfgR.minus, cfgR.plus]',
                   'cfgB.OnNotify(-12, CfgDrawButton)',
                   'CfgSteps[cfgB.Hwnd + 0] := V1Obj({edit: cfgC, s: cfgS, by: each = 1 ? -1 : 1})',
                   'CfgSteps[cfgC.Hwnd + 0] := V1Obj({edit: cfgC, s: cfgS, by: 0})')
        for e in self.settings:
            if e.get('kind') != 'num':
                continue
            k, lo, hi, d = e['key'], e['lo'], e['hi'], e['def']
            # (Number: no - sign can be typed; its default and range within the digits Limit lets in)
            self.assertTrue(0 <= lo <= d <= hi, '%s: %s <= %s <= %s' % (k, lo, d, hi))
            self.assertGreaterEqual(len(str(hi)), len(str(d)), k)

    def test_silent_numbers_cant_be_typed_past_their_top(self):
        """the network PIN and the party secret are brought into range without a word (never in debug.log): their
        boxes' Limit has to keep every number typed in range - a top of all 9s, a bottom of 0"""
        cc = self.fn('CfgCollect')
        silent = re.findall(r'if \(ccS\.key != "(\w+)"\)', cc)
        self.assertEqual(set(silent), {'netpin', 'partysecret'})
        by = {e['key']: e for e in self.settings}
        for k in silent:
            self.assertEqual(by[k]['kind'], 'num', k)
            self.assertEqual(by[k]['lo'], 0, k)
            self.assertEqual(by[k]['hi'], 10 ** len(str(by[k]['hi'])) - 1, k + ': a number of its digits can be over it')

    def step(self, value, s, by):
        """a port of CfgStep: value (the box's text) a step on, within s's range; not a number: s's default"""
        v = value.strip()
        v = int(v, 0) + by if re.fullmatch(r'[+-]?\d+', v) else s['def']
        return max(s['lo'], min(s['hi'], v))

    def test_steps(self):
        st = self.fn('CfgStep')
        self.has(st, 'by := by != "" ? by : st.by', 'v := Trim(st.edit.Value)', 'v := IsInteger(v) ? v + by : st.s.def',
                 'st.edit.Value := Max(st.s.lo, Min(st.s.hi, v))')
        for s in self.settings:
            if s.get('kind') != 'num':
                continue
            lo, hi = s['lo'], s['hi']
            self.assertEqual(self.step(str(lo), s, -1), lo, s['key'] + ': - at its bottom')
            self.assertEqual(self.step(str(hi), s, 1), hi, s['key'] + ': + at its top')
            self.assertEqual(self.step(str(hi + 7), s, -1), hi, s['key'] + ': - from over the top')
            self.assertEqual(self.step('', s, 1), s['def'], s['key'] + ': an empty box')
            if lo < hi:
                self.assertEqual(self.step(str(lo), s, 1), lo + 1, s['key'])
        # (pressed: a step at once, then on every 60 ms after 400 while it's held over it; the box itself never steps)
        sd = self.fn('CfgStepDown')
        self.has(sd, '!CfgSteps[hwnd + 0].by', 'CfgStep(CfgSteps[hwnd + 0])', 'CfgStepHeld := hwnd + 0',
                 'SetTimer(CfgStepOn, -400)')
        so = self.fn('CfgStepOn')
        self.has(so, '!GetKeyState("LButton", "P")', 'if (over = CfgStepHeld)', 'SetTimer(CfgStepOn, -60)')
        # (Up / Down in a box: VK_UP a step up, VK_DOWN down - the key eaten, only for a box or button of CfgSteps)
        sk = self.fn('CfgStepKey')
        self.has(sk, '(wParam != 0x26 && wParam != 0x28)', '!CfgSteps.Has(hwnd + 0)',
                 'CfgStep(CfgSteps[hwnd + 0], wParam = 0x26 ? 1 : -1)', 'return 0')

    def test_messages(self):
        got = re.findall(r'OnMessage\((0x[0-9A-Fa-f]+|\d+), (\w+)\)', self.show)
        self.assertEqual(sorted((int(n, 0), f) for n, f in got),
                         sorted([(0x200, 'CfgHover'), (0x115, 'CfgVScroll'), (0x20A, 'CfgWheel'),
                                 (0x201, 'CfgStepDown'), (0x203, 'CfgStepDown'), (0x100, 'CfgStepKey')]))
        # (hooked once - the window's made afresh each time it opens)
        self.order(self.show, 'static hooked := 0', 'if (!hooked)', 'OnMessage(0x200, CfgHover)', 'hooked := 1')
        # (the wheel: the page under the mouse scrolled - an open list's own drop-down scrolls itself; the message
        # eaten, so a list or number under the mouse isn't changed by it)
        wh = self.fn('CfgWheel')
        self.has(wh, 'CfgClassOf(hwnd) = "ComboLBox"', 'pg := CfgPageOf(hwnd)', 'd := (wParam >> 16) & 0xFFFF',
                 'd := d > 0x7FFF ? d - 0x10000 : d', 'CfgPageScroll(pg, pg.pos - d *')
        self.assertTrue(wh.endswith('return 0'), 'CfgWheel lets the wheel through to a list under the mouse')
        vs = self.fn('CfgVScroll')
        for part in ('code = 0 ? pg.pos - step', 'code = 1 ? pg.pos + step', 'code = 2 ? pg.pos - page',
                     'code = 3 ? pg.pos + page', 'code = 6 ? 0', 'code = 7 ? pg.contentH', 'if (code = 4 || code = 5)'):
            self.has(vs, part)
        # (the help: whatever the mouse is over in the window - its pages' controls too: GA_ROOT)
        self.has(self.fn('CfgHover'), 'DllCall("GetAncestor", "Ptr", hwnd, "UInt", 2, "Ptr") != CfgHwnd')

    def test_scroll_clamped(self):
        sc = self.fn('CfgPageScroll')
        self.has(sc, 'pos := Max(0, Min(Round(pos), pg.contentH - pg.viewH))')
        off, size = c_layout([(n, 4, 4) for n in ('cbSize', 'fMask', 'nMin', 'nMax', 'nPage', 'nPos', 'nTrackPos')])
        self.has(sc, 'si := Buffer(%d, 0)' % size,
                 'NumPut("UInt", %d, "UInt", 0x7, "Int", 0, "Int", Max(0, pg.contentH - 1), "UInt", pg.viewH, "Int", pos, si)'
                 % size, 'DllCall("SetScrollInfo", "Ptr", pg.gui.Hwnd, "Int", 1, "Ptr", si, "Int", 1)')
        vs = self.fn('CfgVScroll')
        self.has(vs, 'si := Buffer(%d, 0), NumPut("UInt", %d, "UInt", 0x10, si)' % (size, size),
                 'pos := NumGet(si, %d, "Int")' % off['nTrackPos'])

    # ---- CfgCtls: key -> the control's hwnd ----

    def test_ctls_key_to_hwnd(self):
        """CfgCtls[key] is the control's hwnd (the one assignment, in CfgShow); every reader goes through
        GuiCtrlFromHwnd - .Value, or .Choose for a list - here and in Party.ahk"""
        sets = []
        for d, ds, fs in os.walk(ROOT):
            ds[:] = [x for x in ds if not x.startswith('.')]
            for f in fs:
                if f.lower().endswith('.ahk'):
                    p = os.path.join(d, f)
                    for ln in code_of(read(p)).split('\n'):
                        if re.search(r'(?<![\w.])CfgCtls\[[^\]]*\]\s*:=', ln):
                            sets.append((os.path.basename(p), squash(ln)))
        self.assertEqual(sets, [('Settings.ahk', 'CfgCtls[cfgS.key] := cfgC.Hwnd, CfgShownVals[cfgS.key] := cfgV')])
        for name in ('CfgApply', 'CfgCollect', 'CfgFillDefaults'):
            b = self.fn(name)
            reads = re.findall(r'(?<![\w.(])CfgCtls\[[^\]]*\]', b)
            var = re.findall(r'(\w+) := CfgCtls\[[^\]]*\]', b)
            for v in var:
                self.assertIn('GuiCtrlFromHwnd(%s)' % v, b, name)
            self.assertEqual(len(reads), len(var), name + ': CfgCtls[...] read without GuiCtrlFromHwnd')
        self.has(self.fn('CfgApply'), 'GuiCtrlFromHwnd(CfgCtls[capKv[1]]).Choose(capShow)',
                 'GuiCtrlFromHwnd(CfgCtls[capKv[1]]).Value := capShow')
        self.has(self.fn('CfgFillDefaults'), 'GuiCtrlFromHwnd(cfgC).Choose(cfgS.def)', 'GuiCtrlFromHwnd(cfgC).Value := cfgS.def')
        self.has(self.fn('CfgCollect'), 'ccV := GuiCtrlFromHwnd(ccC).Value')
        self.has(self.fn('CfgUnsaved'), 'for key, hwnd in CfgCtls', 'v := GuiCtrlFromHwnd(hwnd).Value')
        # (Party.ahk's window: its two picks shown in an open Settings window - lists there, so .Choose works)
        party = code_of(read(PARTY))
        ok = squash(functions(party)['PartyWinOk'])
        self.has(ok, 'GuiCtrlFromHwnd(CfgCtls[pwKv[1]]).Choose(pwKv[2])')
        keys = re.findall(r'\["(\w+)", pwRole\]|\["(\w+)", pwBattle\]', ok)
        keys = {a or b for a, b in keys}
        self.assertEqual(keys, {'partyrole', 'partybattle'})
        kinds = {e['key']: e.get('kind') for e in self.settings}
        for k in keys:
            self.assertEqual(kinds.get(k), 'pick', k + ' is no list in the Settings window: .Choose on it would throw')

    # ---- OK, Cancel, the X and Esc ----

    def test_buttons(self):
        got = dict(re.findall(r'CfgParts\.(\w+) := Cfg\.Add\("Button", "[^"]*", "([^"]*)"\)', self.show))
        self.assertEqual(got, {'help': 'Help', 'file': 'PlayerStats.txt', 'reset': 'Reset', 'ok': 'OK', 'cancel': 'Cancel'})
        self.assertRegex(self.show, r'CfgParts\.ok := Cfg\.Add\("Button", "[^"]*\bDefault\b[^"]*", "OK"\)')
        clicks = dict(re.findall(r'CfgParts\.(\w+)\.OnEvent\("Click", (\w+)', self.show))
        self.assertEqual({k: clicks.get(k) for k in got},
                         {'help': 'CfgReadMe', 'file': 'CfgOpenFile', 'reset': 'CfgDefaults', 'ok': 'CfgSave',
                          'cancel': 'CfgGuiClose'})
        self.order(self.show, 'for each, cfgB in [CfgParts.help, CfgParts.file, CfgParts.reset, CfgParts.ok, CfgParts.cancel]',
                   'cfgB.OnNotify(-12, CfgDrawButton)')
        # (Reset: the defaults in the window - saved only by OK)
        self.assertEqual(self.fn('CfgDefaults').split('\n')[:2], ['global', 'CfgFillDefaults()'])
        self.assertNotRegex(self.fn('CfgFillDefaults'), r'CfgApply\(|CfgWrite\(|CfgSaveNow\(')

    def test_ok_closes_only_when_saved_as_shown(self):
        sv = self.fn('CfgSave')
        self.assertRegex(sv, r'(?m)^if \(CfgSaveNow\(\) = 1\)\nCfgGuiEscape\(\)$')
        self.assertEqual(len(re.findall(r'CfgGuiEscape\(|CfgDestroy\(|CfgGuiClose\(', sv)), 1, 'CfgSave closes it otherwise too')
        # (CfgSaveNow: 1 saved as shown, 2 saved but a number put right, 0 not written)
        sn = self.fn('CfgSaveNow')
        rets = re.findall(r'(?m)^return (.*)$', sn)
        self.assertEqual(set(rets), {'0', 'cfgFixed = "" ? 1 : 2'})
        self.assertRegex(sn, r'if \(!CfgApply\(cfgPairs, "Settings", cfgFixed\)\)\n\{\n[^}]*return 0\n\}')
        # (the view switched with a change it would hide: saved first - not switched unless that's 1)
        vt = self.fn('CfgViewToggle')
        self.order(vt, 'if (CfgSaveNow() != 1)', 'try CfgParts.all.Value := CfgSimple ? 0 : 1', 'return',
                   'CfgRemake(CfgVPending)')

    def test_cancel_x_esc_save_nothing(self):
        self.has(self.show, 'Cfg.OnEvent("Close", CfgGuiClose)', 'Cfg.OnEvent("Escape", CfgGuiEscape)',
                 'cfgG.OnEvent("Escape", CfgGuiEscape)', 'CfgParts.cancel.OnEvent("Click", CfgGuiClose')
        self.assertIn('CfgGuiEscape()', self.fn('CfgGuiClose'))
        self.order(self.fn('CfgGuiEscape'), 'CfgKeepSize()', 'CfgDestroy()')
        for name in ('CfgGuiClose', 'CfgGuiEscape', 'CfgKeepSize', 'CfgDestroy'):
            self.assertNotRegex(self.fn(name), r'(?<![\w.])(?:CfgSaveNow|CfgSave|CfgApply|CfgCollect|CfgWrite)\(',
                                name + ' saves')
        # (the window forgotten first - a handler that runs meanwhile finds none -, the icons let go of once, after it)
        d = self.fn('CfgDestroy')
        self.order(d, 'CfgParts.il := 0', 'CfgHwnd := 0', 'pg.gui.Destroy()', 'try Cfg.Destroy()', 'IL_Destroy(cdIl)')

    # ---- dashboard.ini [settingswin] ----

    def test_size_and_page_kept(self):
        # (each IniRead(file, section, key, default) / IniWrite(value, file, section, key) - V1Do(IniWrite, ...) too)
        calls = []
        for m in re.finditer(r'(?<![\w.])Ini(Read|Write)\b', self.code):
            if self.code[m.end():m.end() + 1] == '(':
                i = m.end()
                args = split_top(self.code[i + 1:closing(self.code, i)])
            else:
                i = self.code.rfind('(', 0, m.start())
                args = split_top(self.code[i + 1:closing(self.code, i)])
                self.assertEqual(args[0], 'Ini' + m.group(1), 'Ini%s passed to something other than V1Do' % m.group(1))
                args = args[1:]
            args = [squash(a) for a in args]
            if '"settingswin"' in args:
                calls.append((m.group(1), args))
        reads = {ahk_string(a[2]): a for k, a in calls if k == 'Read'}
        writes = {ahk_string(a[3]): a for k, a in calls if k == 'Write'}
        self.assertEqual(set(reads), {'width', 'height', 'page'})
        self.assertEqual(set(writes), set(reads))
        for k, a in reads.items():
            self.assertEqual(a[:2], ['A_ScriptDir "\\dashboard.ini"', '"settingswin"'], k)
            # (a default: v2's IniRead throws on a key not there yet - the first time it opens)
            self.assertEqual(len(a), 4, k + ': IniRead with no default')
        for k, a in writes.items():
            self.assertEqual(a[1:3], ['A_ScriptDir "\\dashboard.ini"', '"settingswin"'], k)
            self.assertEqual(len(a), 4, k)
        # (its inside kept in window units - 96 an inch -, made pixels again as it opens; not a maximised one's)
        self.assertEqual(writes['width'][0], 'Round(w * 96 / A_ScreenDPI)')
        self.assertEqual(writes['height'][0], 'Round(h * 96 / A_ScreenDPI)')
        self.assertEqual(writes['page'][0], 'CfgPageOn')
        ks = self.fn('CfgKeepSize')
        self.has(ks, 'if (V1Try(WinGetMinMax, "ahk_id " CfgHwnd) = 0)', 'Cfg.GetClientPos(, , &w, &h)')
        self.has(self.show, 'cfgW := CfgPx(IsInteger(cfgW) && cfgW >= 640 ? cfgW : 900)',
                 'cfgH := CfgPx(IsInteger(cfgH) && cfgH >= 420 ? cfgH : 580)')
        # (the page: picked in the list as it opens - else the first; the view switched: the page it was on)
        self.has(self.show, 'cfgWant := CfgReopenTab != "" ? CfgReopenTab : IniRead(', 'if (!cfgPick || cfgName = cfgWant)',
                 'CfgTree.Modify(cfgPick, "Select")', 'CfgPageShow(CfgTreeIds[cfgPick])')
        self.order(self.fn('CfgRemake'), 'CfgReopenTab := CfgPageOn', 'CfgKeepSize()', 'CfgDestroy()', 'CfgShow()')

    def test_laid_out_live(self):
        self.has(self.show, 'Cfg.OnEvent("Size", CfgGuiSize)')
        self.has(self.fn('CfgGuiSize'), 'if (minMax != -1)', 'SetTimer(CfgLayoutDue, -15)')
        self.has(self.fn('CfgLayoutDue'), 'Cfg.GetClientPos(, , &w, &h)', 'CfgLayout(w, h)')
        for name in ('CfgGuiSize', 'CfgLayoutDue', 'CfgLayout'):
            self.assertNotIn('CfgRemake(', self.fn(name), name + ': made again for a new size')
        self.order(self.fn('CfgLayout'), 'for name, pg in CfgPages', 'DllCall("RedrawWindow", "Ptr", CfgHwnd',
                   'if (CfgPages.Has(CfgPageOn))', 'CfgPageLayout(CfgPages[CfgPageOn])')
        self.has(self.fn('CfgPageShow'), 'if (pg.lw != CfgParts.pw || pg.lh != CfgParts.ph)', 'CfgPageLayout(pg)')
        self.has(self.fn('CfgPageLayout'), 'pg.lw := w, pg.lh := h', 'CfgPageScroll(pg, pg.pos)')
        # (the tabs and the made-again-on-resize window gone for good)
        for ahk in ('CfgResizeDone', 'CfgPlace', 'CfgTabsTop', 'CfgTabCtl', 'CfgMadeW', 'CfgMadeH', 'CfgMGui'):
            self.assertNotRegex(self.code, r'\b%s\b' % ahk)

    # ---- the port's rules ----

    def callbacks(self):
        """{name} of each Cfg... function the file registers: OnMessage, a control's OnNotify / OnEvent, SetTimer"""
        pats = (r'(?<![\w.])OnMessage\(\s*[^,()]+,\s*(\w+)', r'\.OnNotify\(\s*-?\w+,\s*(\w+)',
                r'\.OnEvent\(\s*"[^"]*",\s*(\w+)', r'(?<![\w.])SetTimer\(\s*(\w+)')
        return {n for p in pats for n in re.findall(p, self.code) if n.startswith('Cfg')}

    def test_callbacks_keep_errorlevel(self):
        found = self.callbacks()
        self.assertFalse((NEW_CALLBACKS | QUIET_OLD) - found, 'not found registered')
        for name in sorted(found - QUIET_OLD):
            lines = [ln for ln in self.fn(name).split('\n')
                     if ln and not re.match(r'(?:global|static)\b', ln)]
            self.assertTrue(lines and re.fullmatch(r'local \w+ := V1Thread\(\)', lines[0]),
                            name + " doesn't start with local v1Keep := V1Thread()")
        # (the three old ones without it still reach no ErrorLevel - through what they call here either)
        for name in QUIET_OLD:
            seen, todo = set(), [name]
            while todo:
                n = todo.pop()
                if n in seen or n not in self.funcs:
                    continue
                seen.add(n)
                b = self.funcs[n]
                self.assertNotRegex(b, ERRORLEVEL_REACH, '%s (through %s) reaches ErrorLevel: it needs a V1Thread' % (name, n))
                todo += re.findall(r'(?<![\w.])(Cfg\w+)\(', b)

    def test_nmcustomdraw(self):
        nm = self.fn('CfgNm')
        self.has(nm, 'x64 := A_PtrSize = 8')
        got = {k: (int(a), int(b)) for k, a, b in re.findall(r'(\w+) := x64 \? (\d+) : (\d+)', nm)}
        self.assertEqual(got, {'stage': (24, 12), 'dc': (32, 16), 'rc': (40, 20), 'state': (64, 40), 'size': (80, 48)})
        o64, s64, tv64 = nmcustomdraw(8)
        o32, s32, tv32 = nmcustomdraw(4)
        self.assertEqual(got, {'stage': (o64['dwDrawStage'], o32['dwDrawStage']), 'dc': (o64['hdc'], o32['hdc']),
                               'rc': (o64['rc'], o32['rc']), 'state': (o64['uItemState'], o32['uItemState']),
                               'size': (s64, s32)})
        # (NMTVCUSTOMDRAW's text colours right after it)
        self.assertEqual((tv64, tv32), (s64, s32))
        self.assertEqual([p.strip().lstrip('&') for p in self.heads['CfgNm'].split(',')],
                         ['stage', 'dc', 'rc', 'state', 'size'])
        for name in ('CfgTreeDraw', 'CfgDrawSwitch', 'CfgDrawButton'):
            b = self.fn(name)
            self.has(b, 'CfgNm(&nmStage, &nmDc, &nmRc, &nmState, &nmSize)', 'NumGet(lp, nmStage, "UInt")')
            self.assertRegex(self.heads[name], r'^ctl, lp$')
        for name in ('CfgDrawSwitch', 'CfgDrawButton'):
            b = self.fn(name)
            # (CDDS_PREPAINT only - the rest Windows' -, its DC, rectangle and state; CDRF_SKIPDEFAULT when drawn)
            self.has(b, 'if (NumGet(lp, nmStage, "UInt") != 1)', 'dc := NumGet(lp, nmDc, "Ptr"), st := NumGet(lp, nmState, "UInt")',
                     'l := NumGet(lp, nmRc, "Int"), t := NumGet(lp, nmRc + 4, "Int"), r := NumGet(lp, nmRc + 8, "Int"), '
                     'b := NumGet(lp, nmRc + 12, "Int")', 'DllCall("gdiplus\\GdipDeleteGraphics", "Ptr", g)')
            self.assertTrue(b.endswith('return 4'), name)
        td = self.fn('CfgTreeDraw')
        # (CDDS_PREPAINT: CDRF_NOTIFYITEMDRAW; CDDS_ITEMPREPAINT: clrText and clrTextBk set)
        self.order(td, 'if (stage = 1)', 'return 0x20', 'if (stage = 0x10001)', 'lp, nmSize)')

    def test_v1obj_keys_not_map_members(self):
        bad = []
        for m in re.finditer(r'V1Obj\(\{', self.code):
            j = closing(self.code, m.end() - 1)
            bad += [k for k in obj_keys(self.code[m.end():j]) if k.lower() in MAP_MEMBERS]
        # (and the keys set or read on the window's V1Obj's by dot: its parts, pages, rows, steps, settings)
        for m in re.finditer(r'(?<![\w.])(?:CfgParts|cfgPg|pg|cfgR|r|st|cfgS|s|ccS|capS)\.(\w+)\b(?!\s*\()', self.code):
            if m.group(1).lower() in MAP_MEMBERS:
                bad.append(m.group(0))
        self.assertEqual(bad, [])

    def test_new_globals(self):
        top = ' '.join(ln for ln in self.code.split('\n') if ln.startswith('global '))
        blank = self.fn('SettingsBlank')
        for g in NEW_GLOBALS:
            self.assertRegex(top, r'\b%s\b' % g, g + ': no top-level global line')
            self.assertRegex(blank, r'\b%s := ""' % g, g + ': not blanked in SettingsBlank')
            for name, b in self.funcs.items():
                if name == 'SettingsBlank' or not re.search(r'(?<![\w.])(?:%s\s*(?::=|\+=|-=|\.=|\+\+|--)|&%s\b)' % (g, g), b):
                    continue
                decl = [ln for ln in squash(b).split('\n') if re.match(r'global\b', ln)]
                self.assertTrue(any(ln == 'global' or re.search(r'\b%s\b' % g, ln) for ln in decl),
                                '%s sets %s without declaring it global' % (name, g))

    def test_ascii_crlf(self):
        self.assertFalse(self.raw.startswith(b'\xef\xbb\xbf'), 'a BOM')
        high = sorted({self.raw.count(b'\n', 0, i) + 1 for i, c in enumerate(self.raw) if c > 127})
        self.assertEqual(high, [], 'not ASCII on lines %s' % high[:10])
        self.assertEqual(self.raw.count(b'\n'), self.raw.count(b'\r\n'), 'a line ending in LF only')
        self.assertEqual(self.raw.count(b'\r'), self.raw.count(b'\r\n'), 'a CR on its own')
        # (the build's merge.py cuts a line at " ;" - inside a string too)
        hits = []
        for n, ln in enumerate(self.src.split('\n'), 1):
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


class SettingsNames(Source):
    """a setting's name in the window: the "..." of one under another, a number's unit by its box"""

    def test_names_made_in_this_order(self):
        # (the * of one seen working first, then the "..." taken off, then the unit)
        self.order(self.show, 'cfgText := (CfgTried().Has(cfgS.key) ? "* " : "") cfgS.label',
                   'cfgText := RegExReplace(cfgText,', 'if (cfgS.kind = "num" && RegExMatch(cfgText,',
                   'cfgUnit := cfgM[1], cfgText := SubStr(cfgText, 1, cfgM.Pos[0] - 1) (cfgM[2] != "" ? " (" cfgM[2] ")" : "")',
                   'cfgR.label := cfgG.Add("Text",', 'cfgR.unit := cfgG.Add("Text",')
        self.assertRegex(self.show, r'cfgR\.unit := cfgG\.Add\("Text", "[^"]*", cfgUnit\)')
        # (a name the mouse can be over: SS_NOTIFY - the help follows it)
        m = re.search(r'cfgR\.label := cfgG\.Add\("Text", "[^"]*\+0x([0-9A-Fa-f]+)", cfgText\)', self.show)
        self.assertTrue(m and int(m.group(1), 16) & 0x100, 'a setting\'s name without SS_NOTIFY')
        self.has(self.show, 'CfgHelps[cfgR.label.Hwnd + 0] := cfgHelp, CfgHelps[cfgC.Hwnd + 0] := cfgHelp')

    def test_units(self):
        self.assertTrue(self.units and set(self.units) <= UNIT_WORDS, self.units)
        for raw, star, want in (
                ('Wait before each click (ms)', False, ('Wait before each click', 'ms')),
                ('...but for at most (s, 0 = no waiting)', False, ('But for at most (0 = no waiting)', 's')),
                ('...plus a random wait up to (ms)', True, ('* Plus a random wait up to', 'ms')),
                ('Restart Wizard101 stuck on a loading screen (minutes, 0 = never)', False,
                 ('Restart Wizard101 stuck on a loading screen (0 = never)', 'minutes')),
                ("...the cone's width (degrees; a cone only)", False, ("The cone's width (a cone only)", 'degrees')),
                ('...how far they notice you (game units)', True, ('* How far they notice you', 'game units')),
                ('Kill check margin (%)', False, ('Kill check margin', '%')),
                ('...the dark box behind them (%, 0 none)', False, ('The dark box behind them (0 none)', '%')),
                ('Save pips for a finishing hit (rounds)', False, ('Save pips for a finishing hit', 'rounds')),
                ('Wait after clicks (% of the usual)', False, ('Wait after clicks (% of the usual)', '')),
                ('Mouse speed (0 = jump there)', False, ('Mouse speed (0 = jump there)', '')),
                ('Wait for me: seconds after you stop', False, ('Wait for me: seconds after you stop', '')),
                ('Wait (ms) before it', False, ('Wait (ms) before it', ''))):
            self.assertEqual(self.shown(raw, 'num', star), want, raw)
        # (only a number's: a switch's or list's name keeps its brackets)
        self.assertEqual(self.shown('Use the bubble (ms)', 'check'), ('Use the bubble (ms)', ''))
        self.assertEqual(self.shown('...the map (%)', 'pick'), ('The map (%)', ''))

    def check_sensible(self, raw, kind, star):
        text, unit = self.shown(raw, kind, star)
        what = '%r -> %r, %r' % (raw, text, unit)
        core = text[2:] if star else text
        self.assertTrue(core, what)
        self.assertTrue(core[0].isupper() or core[0].isdigit(), what + ': not a capital first')
        self.assertFalse(core.startswith('.') or core.startswith(' '), what)
        self.assertEqual(text, text.strip(), what)
        self.assertNotIn('  ', text, what)
        self.assertIn(unit, self.units + [''], what)
        depth = 0
        for c in text:
            depth += {'(': 1, ')': -1}.get(c, 0)
            self.assertGreaterEqual(depth, 0, what + ': ) before its (')
        self.assertEqual(depth, 0, what + ': brackets not closed')
        for bad in ('()', '( ', ' )', '(,', '(;', ' ,', ' ;', ',)', ';)'):
            self.assertNotIn(bad, text, what)
        # (nothing lost but the dots, the unit's brackets and the comma after it: every word in the name or the unit)
        self.assertEqual(tokens(text) + tokens(unit), tokens(raw), what)
        if unit:
            # (the unit was the name's last brackets' first word)
            self.assertRegex(raw, r'\(%s(?:[,;][^)]*)?\)$' % re.escape(unit), what)
        else:
            # (no unit left in the name's last brackets that the window should have shown by the box)
            m = re.search(r'\(([^()]*)\)$', text)
            if m and kind == 'num':
                self.assertNotIn(re.split(r'[,;]', m.group(1))[0].strip().lower(), UNIT_WORDS, what + ': a unit missed')

    def test_every_name_sensible(self):
        n = 0
        for e in self.settings:
            self.check_sensible(e['label'], e.get('kind'), e['key'] in self.tried)
            n += e.get('kind') == 'num'
        self.assertGreater(n, 25)

    def test_under_another(self):
        for raw, kind, star, want in (('...pets too', 'check', False, 'Pets too'),
                                      ('...pets too', 'check', True, '* Pets too'),
                                      ('... spaced out', 'pick', False, 'Spaced out'),
                                      ('Wait... then go', 'check', False, 'Wait... then go'),
                                      ('Pets too', 'check', True, '* Pets too')):
            self.assertEqual(self.shown(raw, kind, star)[0], want, raw)
        self.has(self.show, 'cfgUnder := SubStr(cfgS.label, 1, 3) = "..."',
                 'if (cfgUnder && cfgPg.rows.Length && !cfgPg.rows[cfgPg.rows.Length].child)',
                 'cfgPg.rows[cfgPg.rows.Length].parent := true',
                 'cfgPg.rows.Push(V1Obj({s: cfgS, child: cfgUnder, parent: false}))',
                 'cfgG.SetFont("s10 " (cfgR.parent ? "w600" : "w400") " cDCDCDC", "Segoe UI")')
        self.has(self.fn('CfgPageLayout'), 'ind := r.child ? CfgPx(18) : 0', 'r.label.Move(ind,')
        # (in either view a page never starts with one under another; each one above them is bold)
        for simple in (False, True):
            for h, rows in pages(view_list(self.entries, simple, self.simple_keys)):
                self.assertFalse(rows[0]['child'], '%s (simple: %s) starts with %s' % (h['page'], simple, rows[0]['s']['key']))
                for i, r in enumerate(rows):
                    if r['parent']:
                        self.assertTrue(rows[i + 1]['child'], r['s']['key'])
                    if r['child']:
                        self.assertTrue(any(x['parent'] for x in rows[:i]), r['s']['key'])
        full = {r['s']['key']: r for h, rows in pages(self.entries) for r in rows}
        self.assertTrue(full['quicksell']['parent'] and full['quicksellpets']['child'])
        self.assertEqual(self.shown(full['quicksellpets']['s']['label'], 'check')[0], 'Pets too')
        self.assertTrue(self.simple_keys and self.simple_keys <= set(full), self.simple_keys - set(full))


if __name__ == '__main__':
    unittest.main()
