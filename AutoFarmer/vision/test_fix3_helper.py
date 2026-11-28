"""test_fix3_helper.py - the helper group's fixes after the v1.14.7 re-check: a leader's zone change after a gap longer
than a loading screen with none said by the game's log is no door (a Reconnect landing outside the dungeon - py-misc-1);
plan_team keeps to a tiny budget in its first pass (a round that would overrun cut, that wizard unplanned) and a
follower's play ranked on too few rollouts is held back as a 'few' marker, left out of the order| lines, and one it
had no time for gets a 'notime' one (battlesim-1); a slow loading screen seen by zoning reads is a door; a moved objects layout gives
/mobs a why ("can't read"), a small zone's too, and the HUD's names are checked where the hand's reader read
Window.m_sName (x-patchres-3); the game's windows and the GUI root still read when the GameClient signature is missing,
on the game opened for the cards (x-patchres-2):
    python -m unittest test_fix3_helper   (from AutoFarmer\\vision)"""
import os
import struct
import sys
import threading
import time
import types
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import party as P  # noqa: E402
import battlesim as S  # noqa: E402
from test_fix2_helper_server import Clock, Quiet  # noqa: E402


def src(name):
    with open(os.path.join(HERE, name), encoding="utf-8") as f:
        return f.read()


def import_navmem():
    from test_navroute import import_navmem as imp
    return imp()


# ============================================================================ py-misc-1: no door from a relog
class ReconnectGap(unittest.TestCase):
    def setUp(self):
        self.clock, self._time = Clock(), P.time
        P.time = self.clock
        self.logged = []
        self.box = {'r': None}
        self.p = Quiet(lambda: self.box['r'], log=self.logged.append)
        self.p.cfg['role'] = 'leader'
        self.p._serve = lambda: None        # (no LAN server in a test)

    def tearDown(self):
        P.time = self._time

    def at(self, zone, x, y):
        self.box['r'] = {'zone': zone, 'pos': (x, y, 0.0), 'yaw': 0.0, 'source': 'body'}
        self.p._read()
        self.clock.t += 0.4

    def walk(self, zone):
        for i in range(6):
            self.at(zone, 400 * 0.4 * i, 0)

    def gap(self, s, loading_at=None):
        self.box['r'] = None
        end = self.clock.t + s
        while self.clock.t < end:
            if loading_at is not None and abs(self.clock.t - loading_at) < 0.2:
                self.p.update({'role': 'leader', 'loading': '1'})
            self.p._read()
            self.clock.t += 0.4

    def test_a_relog_back_in_40_s_is_no_door(self):
        self.walk('A')
        self.gap(40)
        self.at('B', 0, 0)
        self.assertIsNone(self.p.door)
        self.assertEqual(self.p.doors, [])
        self.assertIn('no loading screen', self.logged[-1])
        self.assertIn('not a door', self.logged[-1])
        self.assertEqual(P.port_advice('A', {'zone': 'B', 'loading': '0', 'zage': 10000, 'doors': self.p.doors,
                                              'at': self.clock.t}, self.clock.t)[0], '1')

    def test_a_slow_loading_screen_said_is_a_door(self):
        self.walk('A')
        t = self.clock.t
        self.gap(40, loading_at=t + 2.0)
        self.at('B', 0, 0)
        self.assertEqual((self.p.door['zone'], self.p.door['walked']), ('A', True))

    def test_a_loading_screen_said_long_before_doesnt_count(self):
        self.p.update({'role': 'leader', 'loading': '1'})
        self.clock.t += 30
        self.walk('A')
        self.gap(40)
        self.at('B', 0, 0)
        self.assertIsNone(self.p.door)

    def test_a_slow_loading_screen_seen_here_is_a_door(self):
        # (a leader played by hand: its AutoFarmer never says loading 1 - but the old zone's last reads were zoning)
        self.walk('A')
        for i in range(3):
            self.box['r'] = {'zone': 'A', 'pos': (800.0, 0.0, 0.0), 'yaw': 0.0, 'source': 'object'}
            self.p._read()
            self.clock.t += 0.4
        self.gap(40)
        self.at('B', 0, 0)
        self.assertIsNotNone(self.p.door, self.logged)
        self.assertEqual(self.p.door['zone'], 'A')

    def test_zoning_long_before_the_gap_doesnt_count(self):
        self.walk('A')
        self.box['r'] = {'zone': 'A', 'pos': (800.0, 0.0, 0.0), 'yaw': 0.0, 'source': 'object'}
        self.p._read()
        self.clock.t += 0.4
        for i in range(15):             # (a body again for 6 s: the old zoning read out of the trail's last seconds)
            self.at('A', 800 + 160 * i, 0)
        self.gap(40)
        self.at('B', 0, 0)
        self.assertIsNone(self.p.door)

    def test_a_short_gap_as_before(self):
        self.walk('A')
        self.gap(10)
        self.at('B', 0, 0)
        self.assertEqual(self.p.door['zone'], 'A')
        self.assertLess(P.DOOR_SURE_GAP, P.DOOR_GAP)


# ============================================================================ battlesim-1: the budget and the orders
def hand():
    return [S.Card("Storm Lord", "damage", "storm", 7, value=1000),
            S.Card("Thunder Snake", "damage", "storm", 2, value=150),
            S.Card("Storm Shark", "damage", "storm", 3, value=250),
            S.Card("Stormblade", "blade", "storm", 0, value=35),
            S.Card("Storm Trap", "trap", "storm", 0, value=30)]


def team():
    mates = [S.Mate("M%d" % k, 5 + k, S.Me("storm", 3000), "hitter", hand(), [], 3, 0, None) for k in range(3)]
    st = S.State(hand(), [], pips=3, fhp=[5000, 2000, 2000], seat=4, me_first=True, mates=mates)
    foes = [S.Foe("Boss", 5000, boss=True), S.Foe("Mob1", 2000), S.Foe("Mob2", 2000)]
    return st, foes


class TeamTinyBudget(unittest.TestCase):
    def test_a_tiny_budget_kept(self):
        st, foes = team()
        tp = S.plan_team(st, S.Me("storm", 3000), foes, budget_ms=20, seed=3)
        # (before: one round of every wizard's plays - about 60 ms here - whatever the budget)
        self.assertLess(tp["ms"], 20 + 25, tp)
        # (a cold or busy machine may fit no wizard's round in 20 ms: each one planned or named unplanned, never both)
        self.assertEqual(sorted([o["who"] for o in tp["orders"]] + tp["unplanned"]), [0, 1, 2, 3], tp)
        self.assertLess(len(tp["orders"]), 4, tp)
        self.assertTrue(any(w.startswith("no time to plan ") and "no order" in w for w in tp["why"]), tp["why"])
        self.assertTrue(all(o["n"] >= 1 for o in tp["orders"]))
        self.assertIsInstance(S.team_lines(tp, foes), list)

    def test_unplanned_named(self):
        st, foes = team()
        tp = S.plan_team(st, S.Me("storm", 3000), foes, budget_ms=20, seed=3)
        self.assertTrue(tp["unplanned"], tp)
        self.assertEqual(sorted(tp["unplanned"] + [o["who"] for o in tp["orders"]]), [0, 1, 2, 3])

    def test_team_lines_leave_out_held(self):
        st, foes = team()
        tp = S.plan_team(st, S.Me("storm", 3000), foes, n=2, budget_ms=20000, seed=3)
        whos = [ln.split("|")[1] for ln in S.team_lines(tp, foes, {2}) if ln.startswith("order|")]
        self.assertEqual(whos, [w for w in ("0", "1", "3") if w in whos])
        self.assertNotIn("2", whos)
        self.assertEqual(len(whos), 3)

    def test_time_enough_every_wizard(self):
        st, foes = team()
        tp = S.plan_team(st, S.Me("storm", 3000), foes, n=2, budget_ms=20000, seed=3)
        self.assertEqual(len(tp["orders"]), 4)
        self.assertEqual(tp["unplanned"], [])
        self.assertFalse(any(w.startswith("no time to plan") for w in tp["why"]))


class OrdersTooFew(unittest.TestCase):
    def leader(self):
        L = Quiet(lambda: None, log=lambda m: None)
        L.cfg.update(role='leader', orders='1', plans='1')
        return L

    def test_few_held_back(self):
        L = self.leader()
        used = [{'fid': 'f1', 'tag': 'd12r5', 'duel': '12', 'name': 'Bob'},
                {'fid': 'f2', 'tag': 'd12r5', 'duel': '12', 'name': 'Ann'}]
        orders = [{'who': 1, 'i': 1, 'tid': 104, 'kind': 'blade', 'aim': None, 'n': 3, 'won': 0.8},
                  {'who': 2, 'i': 0, 'tid': 105, 'kind': 'damage', 'aim': 0, 'n': P.ORDER_MIN_N, 'won': 0.6}]
        few = L.set_orders(orders, used, ['Rat'], 5)
        self.assertEqual(few, [(1, 'Bob')])
        self.assertEqual((L.orders['f1']['tag'], L.orders['f1']['why'], L.orders['f1']['duel']), ('', 'few', '12'))
        self.assertEqual(L.orders['f2']['tid'], 105)
        # (the follower takes the marker and says it in its own words)
        o = P.clean_order({'tag': '', 'duel': '12', 'round': 5, 'why': 'few'})
        self.assertEqual(o['why'], 'few')
        self.assertIn('too few rollouts', P.MARK_TEXT['few'])
        # (not the leader planning: nothing, an empty list)
        L.cfg['plans'] = ''
        self.assertEqual(L.set_orders(orders, used, ['Rat'], 5), [])

    def test_notime_not_noplay(self):
        L = self.leader()
        used = [{'fid': 'f1', 'tag': 'd12r5', 'duel': '12', 'name': 'Bob'},
                {'fid': 'f2', 'tag': 'd12r5', 'duel': '12', 'name': 'Ann'}]
        L.set_orders([], used, ['Rat'], 5, unplanned=[2])
        self.assertEqual((L.orders['f1']['why'], L.orders['f2']['why']), ('noplay', 'notime'))
        self.assertEqual(P.clean_order({'tag': '', 'duel': '12', 'round': 5, 'why': 'notime'})['why'], 'notime')
        self.assertIn('no time', P.MARK_TEXT['notime'])
        self.assertTrue(P.MARK_RE.fullmatch('notime'))
        L.set_orders([], used, ['Rat'], 5, unplanned='junk')        # (junk: never raises, as before)
        self.assertEqual(L.orders['f2']['why'], 'noplay')

    def test_vision_says_which_were_held_back(self):
        s = src("vision.py")
        self.assertIn("few = P.set_orders(", s)
        self.assertIn("not sent - too few rollouts to go by", s)
        # (the orders kept before the order| lines, the held ones left out of them; plan_team's unplanned passed on)
        self.assertLess(s.index("few = P.set_orders("), s.index("out += B.team_lines(tp, foes, held)"))
        self.assertIn("unplanned=tp.get('unplanned')", s)

    def test_planner_line_no_order_not_no_hand(self):
        # (every follower held back - 'few', 'notime': their hands were there, the teamnote| lines say why - the leader's
        # log line no longer says there was no follower's hand. 2026-11-28 re-check)
        with open(os.path.join(os.path.dirname(HERE), "Planner.ahk"), encoding="utf-8-sig") as f:
            pl = f.read().replace("\r\n", "\n")
        f = pl[pl.index("\nPlannerTeamText(ans)"):]
        f = f[:f.index("\n\t}\n")]
        held = f.index('if (!pttOrders.Length && pttNotes != "")\n\t\treturn "Plan: the team\'s round - no follower\'s '
                       'order this round (partyorders) - " pttNotes')
        self.assertLess(held, f.index('if (!pttOrders.Length)\n\t\treturn "Plan: the team\'s round - no follower\'s hand '
                                      'for this round (partyorders)"\n'))


# ============================================================================ x-patchres-3: /mobs's why, the HUD's names
class LayoutWhy(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.N = import_navmem()

    def setUp(self):
        N = self.N
        self.consts = (N.OBJ_QUICK, N.OBJ_IDLE, N.OBJ_FULL, N.OBJ_SETTLE)
        N.OBJ_QUICK, N.OBJ_IDLE, N.OBJ_FULL, N.OBJ_SETTLE = 0.0, 0.9, 0.0, 0.0

    def tearDown(self):
        N = self.N
        N.OBJ_QUICK, N.OBJ_IDLE, N.OBJ_FULL, N.OBJ_SETTLE = self.consts

    def world(self, hits, me=0x900000):
        """hits places holding the zone's pointer, none a live object (their vtable isn't a ClientObject's)"""
        N = self.N
        CZ = 0x200000
        mem = {}
        for i in range(hits):
            raw = bytearray(N.OBJ_SPAN)
            struct.pack_into("<Q", raw, 0, 0x7FF600002000)
            mem[0x500000 + i * 0x1000] = bytes(raw)

        class St:
            o = {}
            p = types.SimpleNamespace(try_read=lambda a, n: mem.get(a, b"")[:n] or None, u64=lambda a: 0)
            m = types.SimpleNamespace(in_section=lambda v, s: True)
            tn = types.SimpleNamespace(of_vtable=lambda v: "PropertyClass")

            def gameclient(self):
                return 0x100000

            def zone_ptr(self, gc):
                return CZ

            def zone(self, gc):
                return "Test/Zone"

            def scan_objects(self, cz, regions=None):
                return list(mem), [(0x500000, 0x10000)]

            def template_kind(self, tpl, names, cache):
                return None

            def player_obj(self, gc):
                return me
        return St()

    def run_looks(self, nm):
        nm._obj_asked = time.monotonic()
        nm._objects_run()               # (two looks or so, then nobody's asked: it ends)

    def test_moved_layout_answers_why(self):
        N = self.N
        nm = N.NavMem(log=lambda m: None)
        nm.st = self.world(30)
        nm._names = lambda: {}
        self.run_looks(nm)
        self.assertTrue(nm._obj_layout_why)
        nm._obj_asked = time.monotonic()
        nm._obj_thread = types.SimpleNamespace(is_alive=lambda: True)
        mobs, why = nm.mobs()
        self.assertIsNone(mobs)
        self.assertIn("don't read in this build", why)
        self.assertEqual(nm.blockers()[0], None)

    def test_a_small_zone_by_the_wizards_object(self):
        N = self.N
        nm = N.NavMem(log=lambda m: None)
        nm.st = self.world(3)
        nm._names = lambda: {}
        self.run_looks(nm)
        self.assertTrue(nm._obj_layout_why)
        # (no wizard's object to go by: a small zone isn't flagged - as before)
        nm = N.NavMem(log=lambda m: None)
        nm.st = self.world(3, me=0)
        nm._names = lambda: {}
        self.run_looks(nm)
        self.assertEqual(nm._obj_layout_why, "")
        nm._obj_asked = time.monotonic()
        nm._obj_thread = types.SimpleNamespace(is_alive=lambda: True)
        self.assertEqual(nm.mobs(), ([], ""))

    def test_quest_hud_name_where_reflection_says(self):
        N = self.N
        base, NAME = 0x140000000, 0x58           # (Window.m_sName moved from DATA's +0x50 to +0x58)
        G, HUD, QHH, TH = 0x1000000, 0x2000000, 0x3000000, 0x4000000
        ptrs = {base + 0x10: G, G + 0x20: HUD, HUD + 0x30: QHH, QHH + 0x40: TH}
        strs = {HUD + NAME: "windowHUD", QHH + NAME: "QuestHelperHud", TH + N.DATA["thread_name"]: "QuestHelper"}
        at = object.__new__(N._Attached)
        at.p = types.SimpleNamespace(try_read=lambda a, n: struct.pack("<Q", ptrs[a]) if a in ptrs else None,
                                     try_string=lambda a, stable=False: strs.get(a))
        at.m = types.SimpleNamespace(base=base, build=N.KNOWN_BUILD)
        at.o = {"gm": (0x10, 0x20), "hud_qhh": 0x30, "qhh_thread": 0x40, "th_enabled": None, "th_quest": None,
                "th_goalid": None, "th_zone": None}
        at.how = {}
        self.assertEqual(at.quest("Z", False), (None, "no HUD (not in the game world)"))
        r, why = at.quest("Z", False, NAME)
        self.assertIsInstance(r, dict)
        self.assertIn("still on zone", why)

    def test_read_passes_the_reflected_name(self):
        N = self.N
        got = []

        class St:
            def gameclient(self):
                return 0x100000

            def zone(self, gc):
                return "Z"

            def player(self, gc):
                return None, "x"

            def quest(self, zone, path, window_name=None):
                got.append(window_name)
                return None, "no HUD (not in the game world)"
        st = St()
        nm = N.NavMem(log=lambda m: None)
        nm._ensure = lambda wait: (st, "")
        nm._hand = types.SimpleNamespace(st=st, off=lambda c, k: 0x58 if (c, k) == ("Window", "m_sName") else None)
        nm.read()
        self.assertEqual(got, [0x58])
        # (no hand's reader yet: DATA's, and the hand's reader started - not waited for)
        nm._hand = None
        asked = []
        nm._hand_reader = lambda s, wait: asked.append((s, wait)) or (None, "being made")
        nm.read()
        self.assertEqual(got[-1], None)
        self.assertEqual(asked, [(st, 0)])

    def test_goal_and_quests_pass_the_reflected_name(self):
        N = self.N
        got = []

        class St:
            def gameclient(self):
                return 0x100000

            def zone(self, gc):
                return "Z"

            def player(self, gc):
                return None, "x"

            def quest(self, zone, path, window_name=None):
                got.append(window_name)
                return None, "no HUD (not in the game world)"
        st = St()
        nm = N.NavMem(log=lambda m: None)
        nm.st = st
        nm._ensure = lambda wait: (st, "")
        qm = types.SimpleNamespace(st=st, snapshot=lambda ids: None, resolve=lambda snap, block=False: {"why": "none"},
                                   quest_ids=lambda: (None, "no quests"))
        nm._quest_reader = lambda s, wait: (qm, "")
        nm._hand = types.SimpleNamespace(st=st, off=lambda c, k: 0x58 if (c, k) == ("Window", "m_sName") else None)
        nm.goal()
        nm.quests()
        self.assertEqual(got, [0x58, 0x58])
        # (a hand's reader of a game gone: DATA's)
        nm._hand = types.SimpleNamespace(st=object(), off=lambda c, k: 0x58)
        nm.goal()
        self.assertEqual(got[-1], None)


# ============================================================================ x-patchres-2: windows without the GameClient
class WindowsOnTheLight(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.N = import_navmem()

    def test_gui_and_root_on_the_light_handle(self):
        N = self.N
        nm = N.NavMem(log=lambda m: None)
        light = types.SimpleNamespace(alive=lambda: True, close=lambda: None)
        nm._ensure = lambda wait: (None, "the GameClient signature isn't in this game build (B)")
        nm._failed_sig = True

        def cards_light(why):
            nm._light = light
            return light, ""
        nm._cards_light = cards_light
        hm = types.SimpleNamespace(st=light, root=lambda: 0x5000, rect=lambda r: (0, 0, 1827, 1027),
                                   lang_text=lambda k: None)
        bm = types.SimpleNamespace(st=light, gui=lambda h, paths: ({"root": (1827, 1027), "wins": {}, "box": None,
                                                                    "walked": 3}, ""),
                                   bag=lambda h: (None, "no GameClient (x)"))
        nm._hand_reader = lambda st, wait: (hm, "") if st is light else (None, "?")
        nm._bag_reader = lambda st, wait=0.0: (bm, "") if st is light else (None, "?")
        g, why = nm.gui(["LoginWindow/Account"])
        self.assertEqual((g["root"], why), ((1827, 1027), ""))
        self.assertEqual(nm.ui_root(), ((1827, 1027), ""))
        self.assertEqual(nm.bag(), (None, "no GameClient (x)"))
        # (attached in full: that game's readers, the light one's "changed")
        nm.st = types.SimpleNamespace(alive=lambda: True)
        nm._ensure = lambda wait: (nm.st, "")
        nm._hand_reader = lambda st, wait: (hm, "")
        nm._bag_reader = lambda st, wait=0.0: (bm, "")
        self.assertEqual(nm.gui(["X"]), (None, "the game changed"))

    def test_light_has_no_gameclient(self):
        from test_handmem_boxes import H
        lt = object.__new__(H.LightAttach)
        with self.assertRaises(H.N.ReadError) as cm:
            lt.gameclient()
        self.assertIn("GameClient signature", str(cm.exception))


if __name__ == "__main__":
    unittest.main()
