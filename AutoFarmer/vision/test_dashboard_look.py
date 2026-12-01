"""test_dashboard_look.py - the restyle's contract: the bot's main window (Dashboard.ahk DashInit) in the Settings window's
look (the user asked, 2026-11-30: "the main window for the program in the same styling as the settings menu" - restyle
only, the tabs kept, nothing does anything new), the AutoHotkey side read (not run). Standard library only:

    python -m unittest test_dashboard_look   (from AutoFarmer\\vision)

Pins what the look does, not how the lines are spaced - the colours each state draws are worked out here from the
code's own expressions (a small AutoHotkey expression reader below), the structs' offsets from the structs:
- the window, the Log colours window and the map window on the window's grey 3C3C3C with a dark title bar
  (CfgDarkFrame), the log on 242424; every colour DashInit gives its words, boxes and lists one of the look's, every
  colour the look draws a neutral grey but the keyboard focus's blue rim;
- every control of the dashboard made in DashInit, before DashLook - so DashLookOf, which goes through all of them, sees
  each: every Button and push-like Radio drawn by Settings.ahk CfgDrawButton (greyed out dim, a picked radio in the
  picked tab's face, "&&" shown as one "&"), every Radio push-like (a round one nothing would draw);
- every Checkbox made in the default colour (a colour of its own has AutoHotkey take Windows' theme off it, and
  NM_CUSTOMDRAW with it) and drawn by CfgDrawSwitch as a small switch at its left, in the middle of its height, its
  words after it (dim greyed out) - still a check box: its state read, never set, its Click kept; each wide enough for
  its words (measured) and clear of the controls made next to it;
- every Edit, DropDownList and ListView on 242424 in light words, in Windows' dark themes (DarkMode_CFD /
  DarkMode_Explorer), each list's header DarkMode_ItemsView with light words (DashListProc), each dropped-down list
  dark (DashDropList) - the Settings window's and a Spells cell's too;
- the tab row (the Tab3's tab control, kept as it was made) painted by the tab control itself, subclassed
  (DashTabProc: WM_PAINT, WM_PRINTCLIENT, WM_ERASEBKGND - Windows' own drawing, and with it the owner-drawn tabs'
  WM_DRAWITEM, never runs), the picked tab 373737 in light words, the others 2A2A2A in grey ones;
- the menu bar dark (DashFrameProc: WM_UAHDRAWMENU 0x91, WM_UAHDRAWMENUITEM 0x92 - Windows' light bar when it can't -,
  the light line under it painted over after WM_NCPAINT / WM_NCACTIVATE), its items' words GetMenuStringW's in each
  state; the dark menus asked for once (uxtheme's ordinals 135 and 136, 1809 on, in a try);
- the fast callbacks (CallbackCreate "F") made once and reaching no ErrorLevel through anything they call; the look's
  thread entries keeping ErrorLevel where test_thread_errorlevel requires it; no local of the look named like a global;
- the section headings bold DCDCDC, not in capitals - the ones set again later too; the green notes and the red / green
  Play for me bar kept;
- the files the restyle touched pure ASCII, no BOM, no " ;" inside a string, CRLF (Dungeons.ahk and
  AutoQuester\\Walker.ahk LF throughout, as they already were - not one line of the other kind)."""
import os
import re
import unittest

from test_dashmenu import ahk_files, body, call_args, code_of, strings_in
from test_dashmenu import functions as dm_functions
from test_settings_look import c_layout, split_top, squash
import test_thread_errorlevel as tte

HERE = os.path.dirname(os.path.abspath(__file__))
AF = os.path.dirname(HERE)              # the AutoFarmer folder
ROOT = os.path.dirname(AF)              # the repository
DASH = os.path.join(AF, 'Dashboard.ahk')
SETTINGS = os.path.join(AF, 'Settings.ahk')

# GIMP's dark theme, as the Settings window has it
GREY, BOX, PICKED, FACE, WORDS, QUIET, DIM, NOTES = '3C3C3C', '242424', '373737', '2A2A2A', 'DCDCDC', 'A8A8A8', '7A7A7A', 'B9E2B9'
FOCUS = '8AB4F8'                        # the keyboard focus's rim - the one colour that isn't a grey
# the words' colours DashInit may set: the look's, the notes' green, "Default" (check boxes and radios)
WORD_COLOURS = {WORDS, QUIET, NOTES, 'Default'}
# the Play for me bar: an accent of its own (red off, green on - DashPlayShow), white words
PLAY_BAR, PLAY_WORDS = 'DashPlayBg', 'DashPlayBtn'
# the files the restyle touched (relative to the repository)
TOUCHED = ['AutoFarmer/Dashboard.ahk', 'AutoFarmer/Settings.ahk', 'AutoFarmer/Spells.ahk', 'AutoFarmer/Dungeons.ahk',
           'AutoFarmer/Autofarmer.ahk', 'AutoFarmer/BugReport.ahk', 'AutoFarmer/EnemySpells.ahk',
           'AutoQuester/Walker.ahk', 'Wiz-Maxxing.ahk']
# two of them LF throughout already before the restyle (git keeps every file byte for byte - .gitattributes "* -text"):
# kept so - not one line of another kind in them
LF_ONLY = ('AutoFarmer/Dungeons.ahk', 'AutoQuester/Walker.ahk')
# each check box's words and what they need with the switch before them, in pixels at 100% (Segoe UI 9): measured off
# the screen by the dashboard harness (Wiz-Maxxing-tools\dash-harness, its "words fit" lines). Words changed: measure
# them again there
CHECK_NEEDS = {
    'DgAvoid': ('Keep away from mobs on the way', 209),
    'DgUntilGear': ('Until its gear is swapped (Settings: gearswap)', 269),
    'DeckFWDefault': ('anything else', 98),
    'DeckFWCollect': ('collect goals', 96),
    'DeckFWBoss': ('bosses (', 105),
    'DeckFWDungeon': ('dungeon runs', 101),
    'DeckFWFarm': ('farming (loop)', 106),
    'DeckFPin': ("Use this deck now, whatever's ahead (pinned)", 268),
}
# the look's functions (Dashboard.ahk, then Settings.ahk's drawing it shares)
LOOK_DASH = ('DashLook', 'DashLookOf', 'DashDarkMenus', 'DashSubclass', 'DashTabProc', 'DashTabPaint', 'DashFrameProc',
             'DashMenuBarDraw', 'DashMenuBarRect', 'DashMenuBarLine', 'DashListProc', 'DashDropList', 'DashComboProc')
LOOK_CFG = ('CfgDrawButton', 'CfgDrawSwitch', 'CfgSwitchW', 'CfgSwitchH', 'CfgSwitchGap', 'CfgFillRect', 'CfgRoundRect',
            'CfgCanvas', 'CfgDarkFrame', 'CfgTheme')
# Windows' flags
DT_CENTER, DT_VCENTER, DT_SINGLELINE, DT_NOPREFIX, DT_END_ELLIPSIS, DT_HIDEPREFIX = 0x1, 0x4, 0x20, 0x800, 0x8000, 0x100000
ODS_SELECTED, ODS_GRAYED, ODS_DISABLED, ODS_HOTLIGHT, ODS_NOACCEL = 0x1, 0x2, 0x4, 0x40, 0x100
CDIS_SELECTED, CDIS_DISABLED, CDIS_FOCUS, CDIS_HOT = 0x1, 0x4, 0x10, 0x40


# ---- a small AutoHotkey expression reader: the code's own colours and sizes worked out for a state ----

TOKEN = re.compile(r'\s*(?:(0x[0-9A-Fa-f]+|\d+\.\d+|\d+)|("(?:[^"`]|`.)*")|([A-Za-z_][\w.]*)'
                   r'|(//|&&|\|\||!=|<=|>=|[-+*/&|=<>!?:(),]))')


def ahk_tokens(text):
    out, i = [], 0
    while i < len(text):
        if not text[i:].strip():
            break
        m = TOKEN.match(text, i)
        if not m or m.end() == i:
            raise ValueError('cannot read %r' % text[i:])
        if m.group(1):
            out.append(('num', float(m.group(1)) if '.' in m.group(1) else int(m.group(1), 0)))
        elif m.group(2):
            out.append(('str', m.group(2)[1:-1]))
        elif m.group(3):
            out.append(('name', m.group(3)))
        else:
            out.append(('op', m.group(4)))
        i = m.end()
    return out


def truthy(v):
    return not (v is False or v is None or v == 0 or v == '' or v == '0')


def ahk_eq(a, b):
    if isinstance(a, str) and isinstance(b, str):
        return a.lower() == b.lower()
    return a == b


class Expr:
    """an AutoHotkey expression (numbers, strings, names, calls, ! - * / // + - & | = != < > && || ?:) evaluated with the
    names' values given: ev(env) - a name not given is an error, a call is env[name](*args)"""
    BIN = [('||',), ('&&',), ('=', '!=', '<', '>', '<=', '>='), ('|',), ('&',), ('+', '-'), ('*', '/', '//')]

    def __init__(self, text):
        self.text, self.toks, self.i = text, ahk_tokens(text), 0
        self.tree = self.ternary()
        if self.i != len(self.toks):
            raise ValueError('left over in %r: %r' % (text, self.toks[self.i:]))

    def peek(self):
        return self.toks[self.i] if self.i < len(self.toks) else (None, None)

    def take(self, op=None):
        t = self.peek()
        if op is not None and t != ('op', op):
            raise ValueError('%r expected in %r' % (op, self.text))
        self.i += 1
        return t

    def ternary(self):
        cond = self.binary(0)
        if self.peek() == ('op', '?'):
            self.take('?')
            a = self.ternary()
            self.take(':')
            b = self.ternary()
            return ('?', cond, a, b)
        return cond

    def binary(self, level):
        if level == len(self.BIN):
            return self.unary()
        left = self.binary(level + 1)
        while self.peek()[0] == 'op' and self.peek()[1] in self.BIN[level]:
            op = self.take()[1]
            left = (op, left, self.binary(level + 1))
        return left

    def unary(self):
        t = self.peek()
        if t == ('op', '!'):
            self.take()
            return ('!', self.unary())
        if t == ('op', '-'):
            self.take()
            return ('neg', self.unary())
        return self.primary()

    def primary(self):
        kind, v = self.take()
        if kind in ('num', 'str'):
            return ('lit', v)
        if kind == 'name':
            if self.peek() == ('op', '('):
                self.take('(')
                args = []
                while self.peek() != ('op', ')'):
                    args.append(self.ternary())
                    if self.peek() == ('op', ','):
                        self.take(',')
                self.take(')')
                return ('call', v, args)
            return ('name', v)
        if (kind, v) == ('op', '('):
            e = self.ternary()
            self.take(')')
            return e
        raise ValueError('cannot read %r in %r' % (v, self.text))

    def ev(self, env, node=None):
        n = self.tree if node is None else node
        op = n[0]
        if op == 'lit':
            return n[1]
        if op == 'name':
            if n[1] not in env:
                raise KeyError('%s not given for %r' % (n[1], self.text))
            return env[n[1]]
        if op == 'call':
            if n[1] not in env:
                raise KeyError('%s() not given for %r' % (n[1], self.text))
            return env[n[1]](*[self.ev(env, a) for a in n[2]])
        if op == '?':
            return self.ev(env, n[2]) if truthy(self.ev(env, n[1])) else self.ev(env, n[3])
        if op == '!':
            return int(not truthy(self.ev(env, n[1])))
        if op == 'neg':
            return -self.ev(env, n[1])
        if op == '&&':
            return int(truthy(self.ev(env, n[1])) and truthy(self.ev(env, n[2])))
        if op == '||':
            return int(truthy(self.ev(env, n[1])) or truthy(self.ev(env, n[2])))
        a, b = self.ev(env, n[1]), self.ev(env, n[2])
        return int({'=': lambda: ahk_eq(a, b), '!=': lambda: not ahk_eq(a, b), '<': lambda: a < b, '>': lambda: a > b,
                    '<=': lambda: a <= b, '>=': lambda: a >= b}[op]()) if op in ('=', '!=', '<', '>', '<=', '>=') else {
            '|': lambda: a | b, '&': lambda: a & b, '+': lambda: a + b, '-': lambda: a - b, '*': lambda: a * b,
            '/': lambda: a / b, '//': lambda: a // b}[op]()


AHK_FUNCS = {'Min': min, 'Max': max, 'CfgPx': lambda n: n}


def ev(text, **env):
    """an AutoHotkey expression's value with these names (Min, Max and CfgPx at 100% given)"""
    full = dict(AHK_FUNCS)
    full.update(env)
    return Expr(text).ev(full)


def hexes(v):
    return '%06X' % (v & 0xFFFFFF)


# ---- reading the source ----

def assigned(code):
    """{name: its expression, whitespace aside} of each 'name := expr' in code (several on a line, split at its top
    commas): the first"""
    out = {}
    for ln in code.split('\n'):
        s = squash(ln).strip()
        if not re.match(r'\w+ ?:=', s):
            continue
        for part in split_top(s):
            m = re.match(r'(\w+)\s*:=\s*(.+)$', part)
            if m and m.group(1) not in out:
                out[m.group(1)] = m.group(2).strip()
    return out


def stmts(text):
    """a block's statements, whitespace aside: its lines but its braces and blank ones"""
    return [s for s in squash(text).split('\n') if s.strip() not in ('', '{', '}')]


def calls(code, name):
    """the arguments of each call of name in code: [[arg, ...]]"""
    out = []
    for m in re.finditer(r'(?<![\w.])%s\(' % re.escape(name), code):
        args, _ = call_args(code, m.end())
        if args is not None:
            out.append(args)
    return out


def dllcalls(code, fn):
    """the arguments after the function's name of each DllCall("fn", ...) in code"""
    return [a[1:] for a in calls(code, 'DllCall') if a and a[0].strip('"').split('\\')[-1] == fn]


def uint_arg(args):
    """a DllCall's last "UInt" argument (a colour, DrawText's flags) - its expression"""
    at = max(i for i, a in enumerate(args) if a == '"UInt"')
    return args[at + 1]


def call_sites(code, name):
    """how many times code calls name - its definition (Name(...) at a line's start, its { next) not counted"""
    n, lines = 0, code.split('\n')
    for i, ln in enumerate(lines):
        for m in re.finditer(r'(?<![\w.])%s\(' % re.escape(name), ln):
            is_def = m.start() == 0 and (ln.rstrip().endswith('{') or (i + 1 < len(lines) and lines[i + 1].strip() == '{'))
            n += 0 if is_def else 1
    return n


def block(b, head):
    """the lines under the first line of body b matching head (a regex, on the line whitespace aside) - everything
    indented deeper than it: an if's braces and statements - '' when no line matches"""
    lines = b.split('\n')
    for i, ln in enumerate(lines):
        if re.search(head, squash(ln).strip()):
            ind = len(ln) - len(ln.lstrip('\t'))
            out = []
            for nxt in lines[i + 1:]:
                if nxt.strip() and len(nxt) - len(nxt.lstrip('\t')) <= ind:
                    break
                out.append(nxt)
            return '\n'.join(out)
    return ''


def gui_adds(code, gui):
    """each gui.Add(...) in code, in order: {type, opts (its option strings joined), name (its v option), words (its
    text argument), font: the colour / weight / size / face its gui.SetFont lines left (one without an option keeps that
    one), at, end, line (the call's whole text)}"""
    out, font = [], {}
    for m in re.finditer(r'(?<![\w.])%s\.(SetFont|Add)\(' % re.escape(gui), code):
        args, end = call_args(code, m.end())
        if args is None:
            continue
        if m.group(1) == 'SetFont':
            for tok in ' '.join(strings_in(args[0]) if args else []).split():
                c = re.fullmatch(r'c(\w+)', tok, re.I)
                sw = re.fullmatch(r'([sw])(\d+)', tok, re.I)
                if c:
                    font['c'] = c.group(1).upper() if c.group(1).lower() != 'default' else 'Default'
                elif sw:
                    font[sw.group(1).lower()] = int(sw.group(2))
            if len(args) > 1:
                font['face'] = ' '.join(strings_in(args[1]))
            continue
        opts = ' '.join(strings_in(args[1])) if len(args) > 1 else ''
        name = re.search(r'(?:^|\s)v(\w+)', opts)
        lend = code.find('\n', end)
        out.append(dict(type=strings_in(args[0])[0], opts=opts, name=name.group(1) if name else '',
                        words=args[2] if len(args) > 2 else '', font=dict(font), at=m.start(), end=end,
                        line=code[m.start():lend if lend >= 0 else len(code)]))
    return out


def rect(opts):
    """(x, y, w, h) of a control's options, None for a part not given as a number"""
    def one(k):
        m = re.search(r'(?:^|\s)%s(\d+)(?=\s|$)' % k, opts)
        return int(m.group(1)) if m else None
    return tuple(one(k) for k in 'xywh')


def ahk_globals(files, defs):
    """the names every file declares global at its top level - not inside a function, whose body may start at the
    line's start too (Name() { ... }) - lower case: AutoHotkey's names aren't case sensitive"""
    inside = {}
    for ds in defs.values():
        for d in ds:
            inside.setdefault(d['rel'], set()).update(range(d['line'], d['line'] + len(d['body'])))
    out = set()
    for rel, lines in files.items():
        for no, ln in enumerate(lines, 1):
            if ln.startswith('global ') and no not in inside.get(rel, ()):
                code = tte.strip_code(ln)[len('global '):]
                for part in split_top(code):
                    m = re.match(r'(\w+)', part.strip())
                    if m:
                        out.add(m.group(1).lower())
    return out


def locals_of(code):
    """the names a function's code makes its own: assigned (:= += -= .= ...), a for loop's, an &out argument's, a
    static's (lower case)"""
    c = re.sub(r'"(?:[^"`\n]|`.)*"', '""', code)
    names = set(re.findall(r'(?<![\w.])([A-Za-z_]\w*)\s*(?::=|\+=|-=|\.=|\*=|/=|\|=|&=|\+\+|--)', c))
    for m in re.finditer(r'(?<![\w.])for\s+(\w+)(?:\s*,\s*(\w+))?\s+in\b', c):
        names.update(n for n in m.groups() if n)
    names.update(re.findall(r'(?<![\w&])&(\w+)', c))
    return {n.lower() for n in names}


class DashboardLook(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.dash = code_of(DASH)
        cls.cfg = code_of(SETTINGS)
        cls.init = body(cls.dash, 'DashInit')
        cls.adds = gui_adds(cls.init, 'Dash')
        cls.files, cls.defs = tte.load()
        cls.graph = tte.Graph(cls.defs)
        cls.entries = tte.entries(cls.files, cls.defs)

    def fn(self, name, code=None):
        b = body(self.dash if code is None else code, name)
        self.assertIsNotNone(b, name + ' not found')
        return b

    def order(self, text, *parts):
        """each part (whitespace aside) found in text, each after the one before"""
        text, at = squash(text), -1
        for p in parts:
            i = text.find(squash(p), at + 1)
            self.assertGreater(i, at, '%r not after the part before it' % p)
            at = i

    def of(self, kind):
        return [a for a in self.adds if a['type'].lower() == kind.lower()]

    def named(self, name):
        hits = [a for a in self.adds if a['name'] == name]
        self.assertEqual(len(hits), 1, name)
        return hits[0]

    def branch(self, b, cond):
        """the lines of b's if / else if whose condition matches cond (a regex) - its statements, whitespace aside"""
        blk = block(b, r'^(?:\}\s*)?(?:else )?if \(%s\)\s*\{?$' % cond)
        self.assertTrue(blk.strip(), 'no branch if (%s)' % cond)
        return squash(blk).strip()

    # ---- the windows: grey, a dark title bar ----

    def test_windows_grey_with_a_dark_title_bar(self):
        self.order(self.init, 'Dash := Gui(', 'Dash.BackColor := "%s"' % GREY, 'CfgDarkFrame(DashHwnd)', 'Dash.Add(',
                   'DashShow()')
        self.order(self.fn('DashLogColorsWindow'), 'LogCol := Gui(', 'LogCol.BackColor := "%s"' % GREY,
                   'CfgDarkFrame(LogColHwnd)', 'LogCol.Add(', 'DashLookOf(LogCol)', 'LogCol.Show(')
        self.order(self.fn('DashMapMake'), 'MapGui := Gui(', 'MapGui.BackColor := "%s"' % GREY, 'CfgDarkFrame(DashMapHwnd)',
                   'MapGui.Add(')
        # (every window Dashboard.ahk makes on the grey)
        backs = re.findall(r'(\w+)\.BackColor\s*:=\s*"(\w+)"', self.dash)
        self.assertEqual(sorted(backs), sorted([('Dash', GREY), ('LogCol', GREY), ('MapGui', GREY)]))
        # (Windows' dark title bar: DWMWA_USE_IMMERSIVE_DARK_MODE 20 - 19 on a Windows 10 older than 20H1)
        frame = dllcalls(self.fn('CfgDarkFrame', self.cfg), 'DwmSetWindowAttribute')
        self.assertEqual([a[3] for a in frame], ['20', '19'])
        self.order(self.fn('CfgDarkFrame', self.cfg), 'if (DllCall("dwmapi\\DwmSetWindowAttribute"', '"UInt", 19')
        # (the log: a rich edit on the lists' grey - EM_SETBKGNDCOLOR)
        self.assertIn('0x443, "Ptr", 0, "Ptr", DashBGR("%s"))' % BOX, squash(self.fn('DashLogInit')))

    def test_words_boxes_and_lists_in_the_looks_colours(self):
        for a in self.adds:
            what = '%s %s' % (a['type'], a['name'] or a['opts'])
            if a['name'] == PLAY_WORDS:
                self.assertEqual(a['font']['c'], 'FFFFFF', what)
                continue
            self.assertIn(a['font'].get('c'), WORD_COLOURS, what)
            for back in re.findall(r'(?:^|\s)Background(\w+)', a['opts']):
                self.assertIn(back.upper(), ({'B71C1C'} if a['name'] == PLAY_BAR else {BOX, 'TRANS'}), what)
            for own in re.findall(r'(?:^|\s)c([0-9A-Fa-f]{6})(?=\s|$)', a['opts']):
                self.assertEqual(own.upper(), WORDS, what)
        # (the Log colours window's words light too)
        for a in gui_adds(self.fn('DashLogColorsWindow'), 'LogCol'):
            self.assertEqual(a['font'].get('c'), WORDS, a['line'])

    def test_every_colour_drawn_a_grey_but_the_focus_rim(self):
        """GIMP's dark theme is greys: each colour the look's drawing uses - GDI+'s 0xAARRGGBB fills and rims, GDI's
        brushes and words - is one (red = green = blue), opaque; the keyboard focus's rim the one colour"""
        seen = set()
        for name, code in [(n, self.dash) for n in ('DashTabPaint', 'DashMenuBarDraw', 'DashMenuBarLine', 'DashListProc',
                                                    'DashComboProc')] + \
                          [(n, self.cfg) for n in ('CfgDrawButton', 'CfgDrawSwitch')]:
            b = self.fn(name, code)
            # (the message masked - msg &= 0xFFFFFFFF - is no colour)
            cols = [(int(h[2:], 16), True) for h in re.findall(r'\b0x[0-9A-Fa-f]{8}\b', b) if h.upper() != '0XFFFFFFFF']
            for fn in ('SetTextColor', 'SetBkColor', 'CreateSolidBrush'):
                for args in dllcalls(b, fn):
                    cols += [(int(h[2:], 16), False) for h in re.findall(r'\b0x[0-9A-Fa-f]{6}\b', uint_arg(args))]
            self.assertTrue(cols, name)
            for v, argb in cols:
                if argb:
                    self.assertEqual(v >> 24, 0xFF, '%s: 0x%08X not opaque' % (name, v))
                rgb = hexes(v)
                seen.add(rgb)
                self.assertTrue(rgb[0:2] == rgb[2:4] == rgb[4:6] or rgb == FOCUS, '%s: %s is no grey' % (name, rgb))
        for c in (GREY, BOX, PICKED, FACE, WORDS, QUIET, DIM, FOCUS):
            self.assertIn(c, seen)

    # ---- every control seen by the look ----

    def test_every_control_made_before_the_look_goes_through_them(self):
        n = 0
        for path in ahk_files():
            code = code_of(path)
            hits = re.findall(r'(?<![\w.])Dash\.Add(\w*)\(', code)
            self.assertEqual([h for h in hits if h], [], path)
            if os.path.normcase(path) != os.path.normcase(DASH):
                self.assertEqual(hits, [], '%s adds to the dashboard - after DashLook: not drawn' % path)
            n += len(hits)
        self.assertEqual(n, len(self.adds), 'every Dash.Add in DashInit')
        self.assertGreater(len(self.adds), 100)
        # (DashLook after the last one, once, before the window's first shown - DashLookOf going through all of them)
        self.assertEqual(len(calls(self.init, 'DashLook')), 1)
        last = self.adds[-1]['end']
        self.order(self.init[last:], 'DashMenuMake()', 'DashLook()', 'DashShow()')
        self.assertIn('DashLookOf(Dash)', squash(self.fn('DashLook')))
        self.assertRegex(squash(self.fn('DashLookOf')), r'(?m)^for hwnd, (\w+) in gui\s*\{?\s*\w+ := \1\.Type$')

    def test_every_button_and_push_like_radio_drawn_as_the_settings_buttons(self):
        lo = self.fn('DashLookOf')
        btn = self.branch(lo, r'dlType = "Button" \|\| \(dlType = "Radio" && \(ControlGetStyle\(hwnd\) & 0x1000\)\)')
        self.assertEqual(stmts(btn), ['dlCtl.OnNotify(-12, CfgDrawButton)'])
        buttons, radios = self.of('Button'), self.of('Radio')
        self.assertGreaterEqual(len(buttons), 30)
        self.assertEqual(len(radios), 2)
        for a in buttons + radios + self.of('Checkbox'):
            # (Windows' visual styles kept: without them a button sends no NM_CUSTOMDRAW)
            self.assertNotRegex(a['opts'], r'(?:^|\s)-Theme\b', a['line'])
        for a in radios:
            # (push-like - BS_PUSHLIKE: a round one nothing would draw, black words on the grey)
            self.assertRegex(a['opts'], r'(?:^|\s)\+0x1000(?:\s|$)', a['line'])
            self.assertEqual(a['font']['c'], 'Default', a['line'] + ' - a colour of its own takes its theme off')
        # (CfgDrawButton: before Windows paints - CDDS_PREPAINT - only, then nothing of Windows' - CDRF_SKIPDEFAULT)
        db = self.fn('CfgDrawButton', self.cfg)
        self.order(db, 'if (NumGet(lp, nmStage, "UInt") != 1)', 'return 0', 'return 4')
        av = assigned(db)
        face, rim = calls(db, 'CfgRoundRect')[0][6:8]
        words = uint_arg(dllcalls(db, 'SetTextColor')[0])

        def state(st, radio=False, checked=False, ui=0):
            env = dict(st=st, ctl=None)
            env['SendMessage'] = lambda m, w, l, c: {0xF0: int(checked), 0x129: ui}[m]
            env['ctl.Type'] = 'Radio' if radio else 'Button'
            for k in ('down', 'hot', 'focus', 'grey', 'picked'):
                env[k] = ev(av[k], **env)
            env['face'] = ev(av['face'], **env)
            return hexes(ev(face, **env)), hexes(ev(rim, **env)) if ev(rim, **env) else None, hexes(ev(words, **env))

        self.assertEqual(state(0), (FACE, '1E1E1E', WORDS))
        self.assertEqual(state(CDIS_HOT)[0], '353535')
        self.assertEqual(state(CDIS_SELECTED)[0], '1E1E1E')
        self.assertEqual(state(CDIS_FOCUS)[1], FOCUS)
        self.assertEqual(state(CDIS_FOCUS, ui=1)[1], '1E1E1E', 'no rim while Windows hides focus')
        grey = state(CDIS_DISABLED)
        self.assertEqual(grey[2], DIM)
        self.assertNotEqual(grey[0], FACE)
        # (a push-like radio picked: the picked tab's face, a light rim; one not picked a button's; a button never "picked")
        self.assertEqual(state(0, radio=True, checked=True)[:2], (PICKED, '9A9A9A'))
        self.assertEqual(state(0, radio=True, checked=False), state(0))
        self.assertEqual(state(0, radio=False, checked=True), state(0))
        flags = ev(uint_arg(dllcalls(db, 'DrawTextW')[0]))
        self.assertEqual(flags & (DT_CENTER | DT_VCENTER | DT_SINGLELINE), DT_CENTER | DT_VCENTER | DT_SINGLELINE)
        self.assertTrue(flags & DT_HIDEPREFIX, '"&&" shown as one "&" - DT_HIDEPREFIX')
        self.assertFalse(flags & DT_NOPREFIX, 'DT_NOPREFIX would show "&&"')
        # (the buttons' words, as Windows would show them: "Hand && enemies" is one "&")
        self.assertTrue(any('&&' in a['words'] for a in radios))

    def test_every_check_box_a_switch_with_its_words(self):
        lo = self.fn('DashLookOf')
        self.assertEqual(stmts(self.branch(lo, r'dlType = "Checkbox"')), ['dlCtl.OnNotify(-12, CfgDrawSwitch)'])
        boxes = self.of('Checkbox')
        self.assertEqual(sorted(a['name'] for a in boxes), sorted(CHECK_NEEDS))
        for a in boxes:
            what = a['name']
            # (made in the default colour: a colour of its own - the font's or its options' - and AutoHotkey takes
            # Windows' theme off it, and with it the NM_CUSTOMDRAW that draws it)
            self.assertEqual(a['font']['c'], 'Default', what)
            self.assertNotRegex(a['opts'], r'(?:^|\s)c[0-9A-Fa-f]{6}(?:\s|$)', what)
            # (still a check box: not push-like, not owner-drawn - its Value, Click and keys Windows' own)
            self.assertNotRegex(a['opts'], r'(?:^|\s)\+?0x(?:1000|B|b)(?:\s|$)', what)
            words, need = CHECK_NEEDS[what]
            self.assertTrue(strings_in(a['words']) and strings_in(a['words'])[0].startswith(words),
                            '%s: its words changed - measure them again (the dashboard harness)' % what)
            x, y, w, h = rect(a['opts'])
            self.assertGreaterEqual(w, need, '%s: %d px for words that need %d' % (what, w, need))
        # (its Click kept - Dungeons' gear pass)
        self.assertIn('.OnEvent("Click", DashGLabel.Bind(DgGearPick, "Normal"))', self.named('DgUntilGear')['line'])
        # (CfgDrawSwitch: its state read - BM_GETCHECK -, never set; the whole box a switch without words - the Settings
        # window's, as they were -, with words a small one at its left, in the middle of its height, the words after it)
        sw = self.fn('CfgDrawSwitch', self.cfg)
        self.assertIn('SendMessage(0xF0, 0, 0, ctl)', squash(sw))
        self.assertNotRegex(sw, r'0xF1\b|\.Value\s*:=')
        self.order(sw, 'if (NumGet(lp, nmStage, "UInt") != 1)', 'return 0', 'return 4')
        av = assigned(sw)
        sizes = dict(CfgSwitchW=lambda: ev(self.ret('CfgSwitchW')), CfgSwitchH=lambda: ev(self.ret('CfgSwitchH')),
                     CfgSwitchGap=lambda: ev(self.ret('CfgSwitchGap')))

        def geometry(words, l, t, r, b):
            env = dict(sizes, words=words, l=l, t=t, r=r, b=b)
            for k in ('tw', 'th', 'tt'):
                env[k] = ev(av[k], **env)
            return env

        g = geometry('Keep away', 312, 182, 538, 200)
        self.assertEqual((g['tw'], g['th']), (24, 14))
        self.assertEqual(g['tt'] - 182, 200 - (g['tt'] + g['th']), 'in the middle of its height')
        self.assertEqual(geometry('', 0, 0, 44, 22)['tw'], 44, "the Settings window's: the whole box")
        self.assertEqual(geometry('', 0, 0, 44, 22)['th'], 22)
        # (the words: from after the switch and its gap to the box's right end, light - dim greyed out)
        put = [a for a in calls(sw, 'NumPut') if a[-1] == 'rc'][0]
        self.assertEqual(ev(put[1], **dict(g, **sizes)), 312 + 24 + 5)
        self.assertEqual(put[5], 'r')
        words = uint_arg(dllcalls(sw, 'SetTextColor')[0])
        self.assertEqual(hexes(ev(words, grey=0)), WORDS)
        self.assertEqual(hexes(ev(words, grey=CDIS_DISABLED)), DIM)
        flags = ev(uint_arg(dllcalls(sw, 'DrawTextW')[0]))
        self.assertEqual(flags & (DT_VCENTER | DT_SINGLELINE | DT_END_ELLIPSIS | DT_HIDEPREFIX),
                         DT_VCENTER | DT_SINGLELINE | DT_END_ELLIPSIS | DT_HIDEPREFIX)
        self.assertFalse(flags & (DT_CENTER | DT_NOPREFIX))
        self.order(sw, 'if (words != "")', 'DrawTextW')

    def ret(self, name):
        m = re.search(r'return (.+)', self.fn(name, self.cfg))
        self.assertIsNotNone(m, name)
        return m.group(1).strip()

    def test_check_boxes_clear_of_the_controls_made_next_to_them(self):
        """each check box, widened for its words, overlaps neither control made right before or after it"""
        for i, a in enumerate(self.adds):
            if a['type'].lower() != 'checkbox':
                continue
            box = rect(a['opts'])
            for nb in (self.adds[i - 1], self.adds[i + 1]):
                other = rect(nb['opts'])
                if None in other or nb['type'] == 'UpDown':
                    continue
                apart = (box[0] + box[2] <= other[0] or other[0] + other[2] <= box[0] or
                         box[1] + box[3] <= other[1] or other[1] + other[3] <= box[1])
                self.assertTrue(apart, '%s %s overlaps %s %s' % (a['name'], box, nb['name'] or nb['type'], other))

    # ---- the boxes and lists ----

    def test_boxes_and_lists_dark_in_windows_dark_themes(self):
        kinds = {}
        for a in self.adds:
            t = a['type']
            if t in ('Edit', 'DropDownList', 'ListView'):
                kinds[t] = kinds.get(t, 0) + 1
                self.assertRegex(a['opts'], r'(?:^|\s)Background%s(?:\s|$)' % BOX, a['line'])
                self.assertEqual(a['font']['c'], WORDS, a['line'])
                if t == 'ListView':
                    self.assertRegex(a['opts'], r'(?:^|\s)c%s(?:\s|$)' % WORDS, a['line'])
        self.assertEqual(kinds, {'Edit': 6, 'DropDownList': 4, 'ListView': 7})
        lo = self.fn('DashLookOf')
        # (a one-line box's frame and arrow DarkMode_CFD; a multi-line one's - ES_MULTILINE: a log - scroll bars
        # DarkMode_Explorer)
        edit = stmts(self.branch(lo, r'dlType = "Edit"'))
        self.assertEqual(len(edit), 1)
        theme = re.fullmatch(r'CfgTheme\(hwnd, (.+)\)', edit[0]).group(1)
        for style, want in ((0x4, 'DarkMode_Explorer'), (0x0, 'DarkMode_CFD')):
            self.assertEqual(ev(theme, hwnd=1, ControlGetStyle=lambda h, s=style: s), want)
        self.assertEqual(stmts(self.branch(lo, r'dlType = "DDL"')), ['CfgTheme(hwnd, "DarkMode_CFD")', 'DashDropList(hwnd)'])
        self.assertEqual(stmts(self.branch(lo, r'dlType = "UpDown" \|\| dlType = "Custom"')),
                         ['CfgTheme(hwnd, "DarkMode_Explorer")'])
        lv = self.branch(lo, r'dlType = "ListView"')
        self.order(lv, 'CfgTheme(hwnd, "DarkMode_Explorer")', ':= SendMessage(0x101F, 0, 0, dlCtl)',
                   'CfgTheme(dlHead, "DarkMode_ItemsView")', 'DashSubclass(hwnd, listCb, dlHead)')
        self.assertIn('static listCb := CallbackCreate(DashListProc, "F", 6)', squash(lo))
        # (the logs: the rich edit a Custom - its scroll bars DarkMode_Explorer -, the other bot's a multi-line Edit)
        self.assertEqual(self.named('DashConsole')['type'], 'Custom')
        self.assertRegex(self.named('DashConsole')['opts'], r'\+0x200000 \+0x100000')
        self.assertRegex(self.named('NetLog')['opts'], r'\+VScroll')

    def test_list_headers_light_words(self):
        """DarkMode_ItemsView draws a header dark in black words: its NM_CUSTOMDRAW - WM_NOTIFY to the list, from the
        header (ref) - asks for each item and sets its words light"""
        lp = self.fn('DashListProc')
        hdr, _ = c_layout([('hwndFrom', 8, 8), ('idFrom', 8, 8), ('code', 4, 4)])
        hdr32, _ = c_layout([('hwndFrom', 4, 4), ('idFrom', 4, 4), ('code', 4, 4)])
        self.assertEqual((hdr['code'], hdr32['code']), (16, 8))
        note = self.branch(lp, r'msg = 0x4E && lParam && NumGet\(lParam, 0, "Ptr"\) = ref && '
                               r'NumGet\(lParam, 2 \* A_PtrSize, "Int"\) = -12')
        self.order(note, 'CfgNm(&nmStage, &nmDc, &nmRc, &nmState, &nmSize)', 'if (dlStage = 1)', 'return 0x20',
                   'if (dlStage = 0x10001)', 'DllCall("SetTextColor", "Ptr", NumGet(lParam, nmDc, "Ptr"), "UInt", 0x%s)' % WORDS,
                   'return 0')

    def test_every_dark_drop_down_lists_list_dark(self):
        """a DropDownList on 242424 anywhere: its list, dropped down, dark too - DashDropList (the dashboard's through
        DashLookOf)"""
        found = 0
        for path in ahk_files():
            code = code_of(path)
            for name, _params, start, end in dm_functions(code):
                b = code[start:end]
                for m in re.finditer(r'(?:(\w+)\s*:=\s*)?(\w+)\.Add\(\s*"DropDownList"\s*,([^\n]*)', b):
                    if 'Background' + BOX not in m.group(3):
                        continue
                    found += 1
                    if m.group(2) == 'Dash':
                        continue
                    self.assertIsNotNone(m.group(1), '%s %s: its list not dark' % (path, name))
                    self.order(b[m.start():], 'CfgTheme(%s.Hwnd, "DarkMode_CFD")' % m.group(1),
                               'DashDropList(%s.Hwnd)' % m.group(1))
        self.assertGreaterEqual(found, 6)
        dd = self.fn('DashDropList')
        off, size = c_layout([('cbSize', 4, 4), ('rcItem', 16, 4), ('rcButton', 16, 4), ('stateButton', 4, 4),
                              ('hwndCombo', 8, 8), ('hwndItem', 8, 8), ('hwndList', 8, 8)])
        off32, size32 = c_layout([('cbSize', 4, 4), ('rcItem', 16, 4), ('rcButton', 16, 4), ('stateButton', 4, 4),
                                  ('hwndCombo', 4, 4), ('hwndItem', 4, 4), ('hwndList', 4, 4)])
        self.order(dd, 'Buffer(A_PtrSize = 8 ? %d : %d, 0)' % (size, size32), 'GetComboBoxInfo',
                   'NumGet(ddCbi, A_PtrSize = 8 ? %d : %d, "Ptr")' % (off['hwndList'], off32['hwndList']),
                   'CfgTheme(ddList, "DarkMode_Explorer")', 'DashSubclass(hwnd, comboCb, ddList)')
        # (WM_CTLCOLORLISTBOX from its list: 242424, light words on it)
        cp = self.branch(self.fn('DashComboProc'), r'msg = 0x134 && lParam = ref')
        self.order(cp, '"SetTextColor", "Ptr", wParam, "UInt", 0x%s' % WORDS, '"SetBkColor", "Ptr", wParam, "UInt", 0x%s' % BOX,
                   'return br')
        self.assertIn('static br := DllCall("CreateSolidBrush", "UInt", 0x%s, "Ptr")' % BOX, squash(self.fn('DashComboProc')))

    # ---- the tab row ----

    def test_the_tabs_kept_their_row_painted_by_the_tab_control(self):
        tabs = self.of('Tab3')
        self.assertEqual(len(tabs), 1)
        self.assertEqual(rect(tabs[0]['opts']), (6, 36, 772, 742))
        self.assertRegex(tabs[0]['opts'], r'\+Buttons -Theme vDashTabs')
        self.assertEqual(strings_in(tabs[0]['words']), ['Bot', 'Dungeons', 'Spells', 'Cards', 'Network', 'Keys', 'Battles'])
        look = self.fn('DashLook')
        self.assertIn('static tabCb := CallbackCreate(DashTabProc, "F", 6)', squash(look))
        self.assertEqual(stmts(self.branch(look, r'dlCtl is Gui\.Tab')), ['DashSubclass(hwnd, tabCb, 0)'])
        # (WM_PAINT, WM_PRINTCLIENT: the row painted; WM_ERASEBKGND: nothing - each answered, Windows' own drawing -
        # its 3-D buttons, the owner-drawn tabs' WM_DRAWITEM - never run)
        tp = self.fn('DashTabProc')
        paint = self.branch(tp, r'msg = 0xF && !wParam')
        self.order(paint, 'DllCall("BeginPaint", "Ptr", hwnd', 'DashTabPaint(hwnd, dtDc, hot)', 'DllCall("EndPaint", "Ptr", hwnd',
                   'return 0')
        printc = self.branch(tp, r'msg = 0x318 \|\| msg = 0xF')
        self.order(printc, 'DashTabPaint(hwnd, wParam, hot)', 'return 0')
        erase = self.branch(tp, r'msg = 0x14')
        self.assertEqual(stmts(erase)[-1], 'return 1')
        for blk in (paint, printc, erase):
            self.assertNotIn('DefSubclassProc', blk)
        self.assertNotRegex(self.dash, r'OnMessage\(0x2B\b', 'no WM_DRAWITEM handler needed - the row is painted whole')
        # (the mouse: TCM_HITTEST, the row drawn again for the tab under it; WM_MOUSELEAVE asked for)
        self.order(self.branch(tp, r'msg = 0x200 \|\| msg = 0x2A3'), 'SendMessage(0x130D, 0, dtHit.Ptr, hwnd)',
                   'DllCall("TrackMouseEvent"', 'DllCall("InvalidateRect", "Ptr", hwnd')

    def test_tab_row_colours(self):
        tp = self.fn('DashTabPaint')
        rr = [a for a in calls(tp, 'CfgRoundRect')]
        self.assertEqual(len(rr), 1)
        face, rim = rr[0][6], rr[0][7]
        self.assertEqual(rr[0][5], 'CfgPx(4)', 'rounded as the buttons')
        words = uint_arg(dllcalls(tp, 'SetTextColor')[0])

        def tab(i, sel, hot=-1, focus=0):
            env = dict(A_Index=i + 1, sel=sel, hot=hot, focus=focus)
            env['on'] = int(i == sel)
            return hexes(ev(face, **env)), hexes(ev(rim, **env)), hexes(ev(words, **env))

        self.assertEqual(tab(2, 2), (PICKED, DIM, WORDS))
        self.assertEqual(tab(2, 2, focus=1)[1], FOCUS)
        self.assertEqual(tab(1, 2), (FACE, FACE, QUIET))
        self.assertEqual(tab(1, 2, hot=1)[0], '333333')
        self.assertEqual(tab(2, 2, hot=2)[0], PICKED)
        # (on the window's grey, off the screen first - then at once; never over a window in the band: the Play for
        # me bar; the DC's clipping put back)
        self.order(tp, 'DllCall("SaveDC", "Ptr", dc, "Int")', 'DllCall("ExcludeClipRect", "Ptr", dc',
                   'DllCall("CreateCompatibleDC", "Ptr", dc, "Ptr")', 'DllCall("CreateSolidBrush", "UInt", 0x%s, "Ptr")' % GREY,
                   'CfgRoundRect(', 'DllCall("BitBlt", "Ptr", dc', 'DllCall("RestoreDC", "Ptr", dc, "Int", saved)')
        self.assertIn('SendMessage(0x130B, 0, 0, hwnd)', squash(tp))
        flags = ev(uint_arg(dllcalls(tp, 'DrawTextW')[0]))
        self.assertEqual(flags, DT_CENTER | DT_VCENTER | DT_SINGLELINE | DT_HIDEPREFIX)
        # (TCM_GETITEMW's TCITEMW: TCIF_TEXT, pszText, cchTextMax where the struct has them)
        off, size = c_layout([('mask', 4, 4), ('dwState', 4, 4), ('dwStateMask', 4, 4), ('pszText', 8, 8),
                              ('cchTextMax', 4, 4), ('iImage', 4, 4), ('lParam', 8, 8)])
        off32, size32 = c_layout([('mask', 4, 4), ('dwState', 4, 4), ('dwStateMask', 4, 4), ('pszText', 4, 4),
                                  ('cchTextMax', 4, 4), ('iImage', 4, 4), ('lParam', 4, 4)])
        self.assertIn('Buffer(A_PtrSize = 8 ? %d : %d, 0)' % (size, size32), squash(tp))
        self.assertIn('item, A_PtrSize = 8 ? %d : %d)' % (off['pszText'], off32['pszText']), squash(tp))
        self.assertIn('item, A_PtrSize = 8 ? %d : %d)' % (off['cchTextMax'], off32['cchTextMax']), squash(tp))

    # ---- the menu bar and the menus ----

    def test_menu_bar_dark_or_windows_own(self):
        look = self.fn('DashLook')
        self.assertIn('frameCb := CallbackCreate(DashFrameProc, "F", 6)', squash(look))
        self.assertIn('DashSubclass(DashHwnd, frameCb, 0)', squash(look))
        fp = self.fn('DashFrameProc')
        # (WM_UAHDRAWMENU, WM_UAHDRAWMENUITEM: drawn - TRUE; not drawn - no bar to measure - Windows' own, light)
        uah = self.branch(fp, r'msg = 0x91 \|\| msg = 0x92')
        self.order(uah, 'dfRes := DashMenuBarDraw(hwnd, msg, lParam)', 'if (dfRes)', 'return 1')
        self.assertNotIn('DefSubclassProc', uah)
        self.assertRegex(squash(fp), r'return 1\s*\}\s*\}\s*else if \(msg = 0x85 \|\| msg = 0x86\)')
        # (WM_NCPAINT, WM_NCACTIVATE: Windows' frame first, then the light line under the bar painted over)
        self.order(self.branch(fp, r'msg = 0x85 \|\| msg = 0x86'), 'dfRes := DllCall("comctl32\\DefSubclassProc"',
                   'DashMenuBarLine(hwnd)', 'return dfRes')
        self.assertEqual(stmts(fp)[-2:], ['A_LastError := dfErr', 'return dfRes'])
        self.assertIn('return false', squash(block(self.fn('DashMenuBarDraw'), r'if \(!DashMenuBarRect\(hwnd, rc\)\)')))

    def test_menu_bar_items(self):
        md = self.fn('DashMenuBarDraw')
        # (UAHDRAWMENUITEM - adzm's win32-darkmode UAHMenuBar.h: a DRAWITEMSTRUCT, a UAHMENU, a UAHMENUITEM)
        def offsets(ptr):
            dis_off, dis = c_layout([('CtlType', 4, 4), ('CtlID', 4, 4), ('itemID', 4, 4), ('itemAction', 4, 4),
                                     ('itemState', 4, 4), ('hwndItem', ptr, ptr), ('hDC', ptr, ptr), ('rcItem', 16, 4),
                                     ('itemData', ptr, ptr)])
            um_off, um = c_layout([('hmenu', ptr, ptr), ('hdc', ptr, ptr), ('dwFlags', 4, 4)])
            top, _ = c_layout([('dis', dis, ptr), ('um', um, ptr), ('iPosition', 4, 4)])
            return dict(itemState=dis_off['itemState'], rcItem=dis_off['rcItem'], hmenu=top['um'] + um_off['hmenu'],
                        hdc=top['um'] + um_off['hdc'], iPosition=top['iPosition'])
        o64, o32 = offsets(8), offsets(4)
        av = assigned(md)
        self.assertEqual(ev(av['x64'], A_PtrSize=8), 1)
        for var, k in (('st', 'itemState'), ('menu', 'hmenu'), ('dc', 'hdc'), ('pos', 'iPosition')):
            where = re.match(r'NumGet\(lParam, (.+), "(?:Ptr|Int|UInt)"\)$', av[var])
            self.assertIsNotNone(where, var)
            self.assertEqual((ev(where.group(1), x64=1), ev(where.group(1), x64=0)), (o64[k], o32[k]), var)
        self.assertIn('lParam + (x64 ? %d : %d)' % (o64['rcItem'], o32['rcItem']), squash(md))
        # (WM_UAHDRAWMENU: a UAHMENU - its DC after its menu; the bar's rectangle filled the window's grey)
        bar = self.branch(md, r'msg = 0x91')
        self.order(bar, 'if (!DashMenuBarRect(hwnd, rc))', 'return false', '"CreateSolidBrush", "UInt", 0x%s' % GREY,
                   '"FillRect", "Ptr", NumGet(lParam, A_PtrSize, "Ptr")', 'return true')
        # (an item's words: the menu's, by position - MF_BYPOSITION)
        self.assertIn('GetMenuStringW", "Ptr", menu, "UInt", pos, "Ptr", words, "Int", 255, "UInt", 0x400', squash(md))
        brush = uint_arg(dllcalls(md, 'CreateSolidBrush')[-1])
        words = uint_arg(dllcalls(md, 'SetTextColor')[0])
        flags = uint_arg(dllcalls(md, 'DrawTextW')[0])
        self.assertEqual(hexes(ev(brush, st=0)), GREY)
        self.assertEqual(hexes(ev(brush, st=ODS_HOTLIGHT)), '4A4A4A')
        self.assertEqual(hexes(ev(brush, st=ODS_SELECTED | ODS_HOTLIGHT)), '2B2B2B')
        self.assertEqual(hexes(ev(words, st=0)), WORDS)
        self.assertEqual(hexes(ev(words, st=ODS_GRAYED)), DIM)
        self.assertEqual(hexes(ev(words, st=ODS_DISABLED)), DIM)
        self.assertEqual(ev(flags, st=0), DT_CENTER | DT_VCENTER | DT_SINGLELINE)
        self.assertEqual(ev(flags, st=ODS_NOACCEL), DT_CENTER | DT_VCENTER | DT_SINGLELINE | DT_HIDEPREFIX)
        # (MENUBARINFO; OBJID_MENU)
        _, mbi = c_layout([('cbSize', 4, 4), ('rcBar', 16, 4), ('hMenu', 8, 8), ('hwndMenu', 8, 8), ('flags', 4, 4)])
        _, mbi32 = c_layout([('cbSize', 4, 4), ('rcBar', 16, 4), ('hMenu', 4, 4), ('hwndMenu', 4, 4), ('flags', 4, 4)])
        mr = self.fn('DashMenuBarRect')
        self.order(mr, 'Buffer(A_PtrSize = 8 ? %d : %d, 0)' % (mbi, mbi32), 'if (!DllCall("GetMenuBarInfo", "Ptr", hwnd, "Int", -3',
                   'return false', 'return true')
        # (the light line: the row of pixels right above the window's inside, in the window's DC, the grey)
        ml = self.fn('DashMenuBarLine')
        self.order(ml, 'if (!DashMenuBarRect(hwnd, rc))', 'return', '"GetClientRect", "Ptr", hwnd', 'top - 1',
                   'DllCall("GetWindowDC", "Ptr", hwnd, "Ptr")', '"CreateSolidBrush", "UInt", 0x%s' % GREY, '"FillRect", "Ptr", dc',
                   'DllCall("ReleaseDC", "Ptr", hwnd, "Ptr", dc)')

    def test_dark_menus_asked_for_once(self):
        n = {}
        for path in ahk_files():
            code = code_of(path)
            for name in ('DashDarkMenus', 'DashLook', 'DashInit'):
                n[name] = n.get(name, 0) + call_sites(code, name)
        self.assertEqual(n, {'DashDarkMenus': 1, 'DashLook': 1, 'DashInit': 1}, 'each called once')
        self.assertEqual(call_sites(self.init, 'DashLook'), 1)
        self.assertEqual(len(calls(self.fn('DashLook'), 'DashDarkMenus')), 1)
        dm = self.fn('DashDarkMenus')
        # (all of it in a try - nothing said, no box, on a Windows without them)
        self.assertRegex(dm, r'^\s*try\s*\n\s*\{')
        self.assertNotRegex(dm, r'\bcatch\b|MsgBox|\bthrow\b')
        self.order(dm, 'if (dmBuild < 17763)', 'return', '"GetProcAddress", "Ptr", dmUx, "Ptr", 135, "Ptr"',
                   '"GetProcAddress", "Ptr", dmUx, "Ptr", 136, "Ptr"', 'if (!dmMode || !dmFlush)', 'return',
                   'DllCall(dmMode,', 'DllCall(dmFlush)')
        mode = re.search(r'DllCall\(dmMode, "Int", (.+), "Int"\)', squash(dm)).group(1)
        # (SetPreferredAppMode(ForceDark) from 1903; on 1809 the ordinal is AllowDarkModeForApp(TRUE))
        self.assertEqual((ev(mode, dmBuild=18362), ev(mode, dmBuild=22631), ev(mode, dmBuild=17763)), (2, 2, 1))

    # ---- callbacks, threads, names ----

    def test_fast_callbacks_made_once_reach_no_errorlevel(self):
        made = []
        for ln in self.dash.split('\n'):
            for m in re.finditer(r'\w+ := CallbackCreate\((\w+), "([^"]*)", (\d+)\)', squash(ln)):
                made.append((ln.strip().startswith('static '), m.group(1), m.group(2), m.group(3)))
        self.assertEqual(sorted(m[1] for m in made), ['DashComboProc', 'DashFrameProc', 'DashListProc', 'DashTabProc'])
        for static, name, opts, n in made:
            self.assertEqual((static, opts, n), (True, 'F', '6'), name + ': made once (a static), fast, a SUBCLASSPROC')
            # (no thread of their own - so nothing they reach, through any call, may touch ErrorLevel)
            self.assertEqual(self.graph.entry_reach(name), [], name)
            self.assertNotIn('V1Thread', self.fn(name))
            self.assertIn('DllCall("comctl32\\DefSubclassProc", "Ptr", hwnd, "UInt", msg, "Ptr", wParam, "Ptr", lParam, "Ptr")',
                          squash(self.fn(name)))
        # (each taken off again as the bot exits)
        self.assertIn('DashSubclass()', squash(self.fn('DashOnExit')))

    def test_look_thread_entries_keep_errorlevel(self):
        """the look's thread entries - OnNotify / OnEvent / OnMessage / timers registered by the look's functions -
        found by test_thread_errorlevel's scan, each starting with its V1Thread line where it can reach ErrorLevel"""
        look_files = {os.path.join('AutoFarmer', f) for f in ('Dashboard.ahk', 'Settings.ahk', 'Spells.ahk')}
        mine = [(k, rel, no, fn) for k, rel, no, fn in self.entries
                if rel in look_files and fn in ('CfgDrawButton', 'CfgDrawSwitch')]
        self.assertIn(('OnNotify', 'CfgDrawButton'), {(k, f) for k, r, n, f in mine if r.endswith('Dashboard.ahk')})
        self.assertIn(('OnNotify', 'CfgDrawSwitch'), {(k, f) for k, r, n, f in mine if r.endswith('Dashboard.ahk')})
        for k, rel, no, fn in mine:
            if self.graph.entry_reach(fn):
                self.assertTrue(self.graph.keeps(fn), '%s:%d %s - needs its V1Thread line' % (rel, no, fn))
        for fn in ('CfgDrawButton', 'CfgDrawSwitch'):
            self.assertTrue(self.graph.keeps(fn), fn)
        # (the dashboard's entries added by the look: in DashLookOf, which runs inside DashInit - no other kind)
        for k, rel, no, fn in self.entries:
            if rel.endswith('Dashboard.ahk') and fn in LOOK_DASH:
                self.fail('%s:%d registers %s as a %s - the look draws through its fast callbacks' % (rel, no, fn, k))

    def test_no_local_named_like_a_global(self):
        """the look keeps what it needs in statics and locals - none named like a global (a local hides it: the global
        never changes, a read of it gets the local)"""
        globs = ahk_globals(self.files, self.defs)
        for g in ('dashhwnd', 'logcolhwnd', 'dashmaphwnd', 'cfghwnd'):
            self.assertTrue(g in globs, g + ' not found declared at a top level')
        for name in LOOK_DASH + LOOK_CFG:
            b = self.fn(name, self.dash if name.startswith('Dash') else self.cfg)
            self.assertNotRegex(b, r'(?m)^\s*global\b', name + ': no globals of its own')
            clash = sorted(locals_of(b) & globs)
            self.assertEqual(clash, [], name)

    # ---- the headings and the accents ----

    def test_headings_bold_light_not_capitals(self):
        heads = [a for a in self.adds if a['type'] == 'Text' and a['font'].get('w', 400) >= 600 and
                 a['font'].get('face') == 'Segoe UI' and strings_in(a['words']) and a['name'] != PLAY_WORDS]
        self.assertGreaterEqual(len(heads), 9)
        firsts = {}
        for a in heads:
            words = strings_in(a['words'])[0]
            self.assertEqual(a['font']['c'], WORDS, words)
            self.assertFalse(re.match(r'[A-Z]{2,}\b', words), words + ' - in capitals')
            if a['name']:
                firsts[a['name']] = words.split()[0]
        for h in ('Statistics', 'What it sees', 'Log', 'Dungeon farming', 'Learned spells', 'Bots on your network', 'Keys',
                  'Cards cast in battle'):
            self.assertIn(h, [strings_in(a['words'])[0] for a in heads])
        # (a heading set again later - the hand's, the enemies' - begins as it began: not in capitals after a round)
        again = 0
        for path in ahk_files():
            for m in re.finditer(r'Dash\["(\w+)"\]\.Text\s*:=\s*"([^"]*)"', code_of(path)):
                if m.group(1) in firsts:
                    again += 1
                    self.assertEqual(m.group(2).split()[0], firsts[m.group(1)], '%s: %s' % (path, m.group(0)))
        self.assertGreaterEqual(again, 2)

    def test_accents_kept(self):
        # (the notes' green: each tab's status line, the deck's damage, the log's words before their colours)
        for name in ('DgStatus', 'SpStatus', 'NetStatus', 'KeyStatus', 'BhStatus', 'DeckFDmg', 'DashConsole'):
            self.assertEqual(self.named(name)['font']['c'], NOTES, name)
        # (Play for me: a red bar - green while on - with white words over it)
        bar = self.named(PLAY_BAR)
        self.assertEqual(bar['type'], 'Progress')
        self.assertRegex(bar['opts'], r'BackgroundB71C1C')
        self.assertRegex(self.named(PLAY_WORDS)['opts'], r'BackgroundTrans')
        ps = self.fn('DashPlayShow')
        col = assigned(ps)['playCol']
        self.assertEqual((ev(col, on=1), ev(col, on=0)), ('2E7D32', 'B71C1C'))
        self.order(ps, 'Dash["%s"].Opt("+Background" playCol)' % PLAY_BAR, 'Dash["%s"].Text :=' % PLAY_WORDS,
                   'Dash["%s"].Redraw()' % PLAY_WORDS)
        # (the log's own colours: each kind's, as they were - the look only its background)
        self.assertIn('DashBGR("DADADA")', squash(self.fn('DashLogInit')))

    # ---- the files ----

    def test_files_ascii_crlf_no_semicolon_in_strings(self):
        for rel in TOUCHED:
            path = os.path.join(ROOT, *rel.split('/'))
            with open(path, 'rb') as f:
                raw = f.read()
            self.assertFalse(raw.startswith(b'\xef\xbb\xbf'), rel + ': a BOM')
            self.assertEqual([i for i, c in enumerate(raw) if c > 127][:3], [], rel + ': not ASCII')
            crlf, lf = raw.count(b'\r\n'), raw.count(b'\n')
            if rel in LF_ONLY:
                self.assertEqual(crlf, 0, rel + ': LF throughout as it was - a CRLF line in it now')
            else:
                self.assertEqual(lf, crlf, rel + ': a line ending in LF only')
            self.assertEqual(raw.count(b'\r'), crlf, rel + ': a bare CR')
            hits = []
            for n, ln in enumerate(raw.decode('ascii').replace('\r\n', '\n').split('\n'), 1):
                if ln.lstrip().startswith(';'):
                    continue
                at, inq = ahk_semi_dq(ln)
                if inq:
                    hits.append(n)
            self.assertEqual(hits, [], '%s: " ;" inside a string on lines %s (merge.py cuts it there)' % (rel, hits))


def ahk_semi_dq(line):
    """where a line's first ' ;' / '\\t;' is, and whether it's inside a string - "..." or '...' (a backtick escapes the
    next character inside one)"""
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
        if c == ';' and i > 0 and line[i - 1] in ' \t':
            return i, bool(q)
        i += 1
    return len(line), False


if __name__ == '__main__':
    unittest.main()
