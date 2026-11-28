"""test_route_helper.py - the helper's side of "the map shows what the walker really does" (2026-11-28): /nav's off and
side (fields 17-18), the trail of where the wizard was, walk_steps.log and its cap, the map drawing the walker's own
answer (and planning its own only without one), the route straightened as walked, and the escape held (a mob just got
out of the reach of planned round wider for a moment) - no game, no zone files:
python -m unittest test_route_helper   (from AutoFarmer\\vision)"""
import http.client
import math
import os
import shutil
import sys
import tempfile
import threading
import time
import unittest
from http.server import ThreadingHTTPServer
from urllib.parse import quote

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import navroute as R  # noqa: E402
from test_navroute import FlatGeo, field, mob, planner, reading, settle  # noqa: E402


def walk_nav_heading(x, y, yaw, tx, ty):
    """Walker.ahk WalkNavHeading before WkNavSign, in Python: degrees from where the wizard faces to (tx, ty), + to the
    right"""
    dx, dy = tx - x, ty - y
    a = (math.atan2(-dx, -dy) - yaw) * 57.29578
    return (a + 180.0) % 360.0 - 180.0


class Geometry(unittest.TestCase):
    def test_poly_dist(self):
        line = [(0.0, 0.0), (100.0, 0.0), (100.0, 100.0)]
        self.assertAlmostEqual(R.poly_dist((50.0, 30.0), line), 30.0)
        self.assertAlmostEqual(R.poly_dist((130.0, 50.0), line), 30.0)
        self.assertAlmostEqual(R.poly_dist((-30.0, -40.0), line), 50.0)          # (past its start: to the start)
        self.assertAlmostEqual(R.poly_dist((3.0, 4.0), [(0.0, 0.0)]), 5.0)
        self.assertIsNone(R.poly_dist((0.0, 0.0), []))

    def test_bend_side(self):
        # (north to (0, 300), then the route bulges east of that line: R - clockwise seen with +y up)
        pts = [(0.0, 0.0), (60.0, 100.0), (60.0, 200.0), (0.0, 300.0)]
        self.assertEqual(R.bend_side(pts, (0.0, 300.0)), 'R')
        self.assertEqual(R.bend_side([(x, -y) for x, y in pts], (0.0, -300.0)), 'L')
        # (the grid's staircase is straight; an escape's two points too; nothing beyond SIDE_ALONG counts)
        self.assertEqual(R.bend_side([(0.0, 0.0), (10.0, 100.0), (0.0, 200.0), (0.0, 300.0)], (0.0, 300.0)), '')
        self.assertEqual(R.bend_side([(0.0, 0.0), (0.0, 500.0)], (0.0, 500.0)), '')
        far = [(0.0, float(y)) for y in range(0, 420, 20)] + [(200.0, 420.0)]
        self.assertEqual(R.bend_side(far, (0.0, 400.0)), '')
        self.assertEqual(R.bend_side([], (0.0, 1.0)), '')
        # (the short aim of a tight spot: a bend beyond it doesn't count - only the way up to the aim)
        short = [(0.0, 0.0), (0.0, 220.0), (150.0, 320.0), (150.0, 500.0)]
        self.assertEqual(R.bend_side(short, (0.0, 220.0)), '')
        self.assertEqual(R.bend_side(short, (150.0, 320.0)), 'L')                # (the corner, west of that line)
        self.assertEqual(R.bend_side(pts, None), '')

    def test_side_is_walk_nav_headings_sign(self):
        # (R: the side WalkNavHeading calls + - the bend point to the right of the wizard facing the aim)
        for ang in range(0, 360, 30):
            a = math.radians(ang)
            ux, uy = math.cos(a), math.sin(a)                 # (to the aim)
            nx, ny = uy, -ux                                   # (clockwise of it, seen with +y up)
            pts = [(0.0, 0.0), (ux * 150 + nx * 80, uy * 150 + ny * 80), (ux * 300, uy * 300)]
            aim = (ux * 300, uy * 300)
            yaw = math.atan2(-ux, -uy)                         # (facing the aim: forward = (-sin yaw, -cos yaw))
            self.assertEqual(R.bend_side(pts, aim), 'R', ang)
            self.assertGreater(walk_nav_heading(0.0, 0.0, yaw, *pts[1]), 0, ang)

    def test_straighten(self):
        p, _, geo = planner(FlatGeo(walls=[(-400.0, 900.0, 200.0, 1100.0)]))
        out = settle(p, reading(), wait=True)
        self.assertIsNotNone(out.get('aim'))
        drawn = p.straighten(out['route'], 'Test/Flat')
        self.assertLess(len(drawn), len(out['route']))
        self.assertEqual(drawn[0], tuple(out['route'][0][:2]))
        self.assertEqual(drawn[-1], tuple(out['route'][-1][:2]))
        f = p.field
        for a, b in zip(drawn, drawn[1:]):                      # (never across the wall's grown squares)
            self.assertTrue(f.seen(a, b, f.blocked), (a, b))
        # (an open field: from the wizard straight to the end)
        q, _, _ = planner()
        out = settle(q, reading(), wait=True)
        self.assertEqual(len(q.straighten(out['route'], 'Test/Flat')), 2)
        # (another zone's field, or none: as given)
        self.assertEqual(q.straighten(out['route'], 'Test/Other'), [tuple(t[:2]) for t in out['route']])
        self.assertEqual(R.Planner().straighten([(0, 0), (1, 1), (2, 2)]), [(0, 0), (1, 1), (2, 2)])


class EscapeHold(unittest.TestCase):
    def test_hold_after_an_escape(self):
        p, logs, _ = planner()
        m = mob(0.0, 1000.0, gid=9, name='Gorilla Spider Witch')
        # (a ring all round, no sight - the user's mobshape 1: inside it, out of it - and the mob held from then on)
        ring = dict(cone=(0.0, 0.0))
        r = reading(pos=(0.0, 850.0, 0.0))
        out = settle(p, r, wait=True, mobs=[m], **ring)
        self.assertEqual(out.get('escape'), 'Gorilla Spider Witch')
        self.assertIn(9, p.held)
        self.assertIsNone(p.held[9]['out'])
        self.assertTrue(any('planning round it' in s for s in logs))
        # (the next field has it 200 wider - its real reach still what's escaped)
        # (a field made for mobs that changed no sooner than MOB_REPLAN after the last: as the walker's steps space them)
        p.field.made -= R.MOB_REPLAN
        r2 = reading(pos=(0.0, 450.0, 0.0))
        out = settle(p, r2, wait=True, mobs=[m], **ring)
        self.assertNotIn('escape', out)
        h = p.held[9]
        self.assertIsNotNone(h['out'])
        held = [t for t in p.field.mobs if t[6] == 9][0]
        self.assertEqual((held[8], held[9]), (R.HOLD_MARGIN, 1.0))
        j, i = p.field.cell((0.0, 1000.0 - R.MOB_NEAR - R.HOLD_MARGIN / 2))
        # (inside the wider band: dearer - but not in the mask, which is the real reach: is the wizard in a ring, the
        # aim's look, the lines of mobs' gaps)
        self.assertFalse(p.field.mob_mask[j, i])
        plain = field([(0.0, 1000.0, 0.0, None, True, None, 9, True)], pos=(0.0, 450.0, 0.0), cone=(0.0, 0.0))
        self.assertAlmostEqual(p.field.cost[j, i] - plain.cost[plain.cell((0.0, 1000.0 - R.MOB_NEAR - R.HOLD_MARGIN / 2))],
                               R.HOLD_COST)
        # (the route on goes round the wider ring)
        self.assertGreater(min(math.hypot(q[0], q[1] - 1000.0) for q in out['route'][3:]), R.MOB_NEAR + R.HOLD_MARGIN - 2 * R.CELL)
        # (HOLD_S after he's out of it: over - the mob as it is)
        h['out'] -= R.HOLD_S + 0.1
        got = p._held([m], time.time())
        self.assertNotIn('hold', got[0])

    def test_escape_and_wait_taking_turns(self):
        p, logs, _ = planner()
        m = mob(0.0, 1000.0, gid=4, name='Blackback Soldier')
        now = time.time()
        p._hold_escape(m, now)
        p._held_out(None, (0.0, 500.0, 0.0), [m], 300.0, (0.0, 0.0), now)
        self.assertIsNotNone(p.held[4]['out'])
        p._hold_wait(m, now + 3.0)
        self.assertGreater(p.held[4]['alt'], now + 3.0)
        got = p._held([m], now + 10.0)[0]
        self.assertEqual((got['hold'], got['dear']), (R.HOLD_MARGIN, R.HOLD_DEAR))
        self.assertTrue(any('take turns' in s for s in logs))
        # (logged once a minute a mob)
        n = len(logs)
        p._hold_wait(m, now + 5.0)
        p._hold_escape(m, now + 6.0)
        self.assertEqual(sum('take turns' in s for s in logs[n:]), 0)
        # (dearer in the field: its ring's squares HOLD_DEAR times the cost)
        f = field([(0.0, 1000.0, 0.0, None, True, None, 4, True, R.HOLD_MARGIN, R.HOLD_DEAR)])
        g = field([(0.0, 1000.0, 0.0, None, True, None, 4, True)])
        j, i = f.cell((0.0, 1000.0))
        self.assertAlmostEqual(f.cost[j, i] - 1.0, R.HOLD_DEAR * (g.cost[j, i] - 1.0))
        # (a wait alone holds nothing)
        q, _, _ = planner()
        q._hold_wait(mob(0.0, 1000.0, gid=5), now)
        self.assertNotIn('hold', q._held([mob(0.0, 1000.0, gid=5)], now + 0.1)[0])
        # (all over HOLD_TURNS_S on: forgotten)
        p._held([m], now + 6.0 + R.HOLD_TURNS_S + R.HOLD_S + 1.0)
        self.assertNotIn(4, p.held)

    def test_hold_keeps_the_real_reach(self):
        # (a held mob with a neighbour, a gap between their rings the only way - walls either side: the mask, the
        # gaps closed and the way through as without the hold - not pushed onto the neighbour's ring)
        from test_navroute import FlatGeo, route_pts
        for near, gap in ((300.0, 300.0), (1080.0, 350.0)):
            ax, bx = -(near + gap / 2), near + gap / 2
            geo = FlatGeo(walls=[(-6000.0, 900.0, ax, 1100.0), (bx, 900.0, 6000.0, 1100.0)])
            start = (ax + near + 40.0, 1000.0 - near - 300.0)
            got = []
            for hold in (0.0, R.HOLD_MARGIN):
                f = field([(ax, 1000.0, 0.0, None, True, None, 1, True, hold, 1.0), (bx, 1000.0, 0.0, None, True, None, 2, True)],
                          pos=start + (0.0,), carrot=(0.0, 2500.0), mob_near=near, geo=geo)
                pts = route_pts(f, start)
                got.append((f.mob_mask.copy(), getattr(f, 'fill', None),
                            min(math.hypot(q[0] - bx, q[1] - 1000.0) for q in pts) - near))
            (m0, f0, b0), (m1, f1, b1) = got
            self.assertTrue((m0 == m1).all(), near)
            self.assertEqual(f0 is None, f1 is None)
            # (no nearer the neighbour's ring than the middle of the gap - the grid's square either way)
            self.assertGreaterEqual(b1, b0 - R.CELL - 1.0, near)
            self.assertGreater(b1, gap / 2 - R.CELL - 1.0, near)
        # (the wizard in the held band - just out of its real ring: not "in a ring" - the aim still looks round the others)
        f = field([(0.0, 1000.0, 0.0, None, True, None, 1, True, R.HOLD_MARGIN, 1.0)], pos=(0.0, 1000.0 - R.MOB_NEAR - 40.0, 0.0))
        j0, i0 = f.cell((0.0, 1000.0 - R.MOB_NEAR - 40.0))
        self.assertFalse(f.mob_mask[j0, i0])

    def test_hold_in_a_pack(self):
        # (mobradius 1080: a neighbour 2300 off - its soft edge over the held one's band. The band kept on the held
        # mob's side of the gap, not dropped wherever another's costs reach; not on the neighbour's side, nor in its ring)
        near = 1080.0
        mobs = [(0.0, 0.0, 0.0, None, True, None, 1, False, R.HOLD_MARGIN, 1.0), (2300.0, 0.0, 0.0, None, True, None, 2, False)]
        plain = [mobs[0][:8], mobs[1]]
        f = field(mobs, pos=(1150.0, -1500.0, 0.0), carrot=(1150.0, 1500.0), mob_near=near)
        g = field(plain, pos=(1150.0, -1500.0, 0.0), carrot=(1150.0, 1500.0), mob_near=near)
        for q, want in (((near + 30.0, 0.0), R.HOLD_COST), ((700.0, 900.0), R.HOLD_COST), ((1210.0, 0.0), 0.0),
                        ((1300.0, 0.0), 0.0)):
            j, i = f.cell(q)
            self.assertAlmostEqual(f.cost[j, i] - g.cost[j, i], want, msg=q)

    def test_dear_only_inside_the_ring(self):
        # (escapes and waits taking turns: the ring HOLD_DEAR times dearer, its soft edge as ever - not pushing the
        # cheapest line sideways toward a neighbour)
        f = field([(0.0, 1000.0, 0.0, None, True, None, 4, True, 0.0, R.HOLD_DEAR)])
        g = field([(0.0, 1000.0, 0.0, None, True, None, 4, True)])
        j, i = f.cell((0.0, 1000.0 - R.MOB_NEAR - 60.0))
        self.assertGreater(g.cost[j, i], 1.0)
        self.assertAlmostEqual(f.cost[j, i], g.cost[j, i])

    def test_no_hold_no_change(self):
        # (no mob held: the field's mobs and costs exactly as before)
        a = field([(0.0, 1000.0, 0.0, None, True)])
        b = field([(0.0, 1000.0, 0.0, None, True, None, None, True, 0.0, 1.0)])
        self.assertTrue((a.cost == b.cost).all())
        self.assertEqual(a.mobs, b.mobs)


class Helper(unittest.TestCase):
    """vision's side: its log silenced, the walker's memory and steps file put somewhere of the test's own"""

    @classmethod
    def setUpClass(cls):
        import vision
        cls.V = vision
        cls.log = vision.log
        vision.log = lambda *a, **kw: None

    @classmethod
    def tearDownClass(cls):
        cls.V.log = cls.log

    def setUp(self):
        V = self.V
        self.dir = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, self.dir, True)
        saved = {k: getattr(V, k) for k in ('WALK_STEPS', 'router', 'ROUTER_MAP', 'map_route', 'nav_reader', 'mobs_now',
                                             'items_now', 'places_want', 'goal_now', 'route_heat', 'walk_writer')}
        shown = {k: dict(getattr(V, k)) for k in ('MOBS_SHOWN', 'DUELS_SHOWN', 'ITEMS_SHOWN')}

        def restore():
            for k, v in saved.items():
                setattr(V, k, v)
            for k, v in shown.items():
                getattr(V, k).clear()
                getattr(V, k).update(v)
            V.walk_forget()
        self.addCleanup(restore)
        # (what another test's asks left shown - test_navroute's duels, run just before: not drawn on these maps)
        for k in shown:
            getattr(V, k).clear()
        V.WALK_STEPS = os.path.join(self.dir, 'walk_steps.log')
        V.walk_forget()

    def test_trail(self):
        V = self.V
        t0 = 1000.0
        for k in range(20):
            V.walk_saw({'pos': (k * 5.0, 0.0, 0.0), 'zone': 'Test/A'}, now=t0 + k * 0.1)
        # (a step apart: 15 units, or a second)
        self.assertEqual(V.walk_trail('Test/A', now=t0 + 2), [(0.0, 0.0), (15.0, 0.0), (30.0, 0.0), (45.0, 0.0), (60.0, 0.0),
                                                              (75.0, 0.0), (90.0, 0.0)])
        V.walk_saw({'pos': (90.0, 0.0, 0.0), 'zone': 'Test/A'}, now=t0 + 3.5)
        self.assertEqual(len(V.walk_trail('Test/A', now=t0 + 3.6)), 8)
        # (the last 90 s only)
        V.walk_saw({'pos': (500.0, 0.0, 0.0), 'zone': 'Test/A'}, now=t0 + 95.0)
        self.assertEqual(V.walk_trail('Test/A', now=t0 + 95.0), [(500.0, 0.0)])
        # (another zone: begun again; no position: nothing)
        V.walk_saw({'pos': (1.0, 1.0, 0.0), 'zone': 'Test/B'}, now=t0 + 96.0)
        V.walk_saw({'pos': None, 'zone': 'Test/B'}, now=t0 + 97.0)
        self.assertEqual(V.walk_trail('Test/A', now=t0 + 96.0), [])
        self.assertEqual(V.walk_trail('Test/B', now=t0 + 97.0), [(1.0, 1.0)])

    def test_off(self):
        V = self.V
        now = time.time()
        last = {'at': now - 1.0, 'src': 'nav', 'zone': 'Test/A', 'route': [(0.0, 0.0), (0.0, 1000.0)],
                'drawn': [(0.0, 0.0), (0.0, 1000.0)]}
        r = {'pos': (35.4, 400.0, 0.0), 'zone': 'Test/A'}
        self.assertEqual(V.walk_off(r, last, 'nav', now), 35)
        self.assertIsNone(V.walk_off(r, dict(last, at=now - V.WALK_OFF_AGE - 1), 'nav', now))
        self.assertIsNone(V.walk_off(r, dict(last, zone='Test/B'), 'nav', now))
        self.assertIsNone(V.walk_off(r, last, 'navto', now))
        self.assertIsNone(V.walk_off(r, dict(last, route=[], drawn=[]), 'nav', now))
        self.assertIsNone(V.walk_off(r, {}, 'nav', now))

    def fake_router(self, res):
        class Fake:
            field = None

            def route(self, r, **kw):
                return dict(res)

            def blind(self, *a, **kw):
                return '', '', ''

            def arc_clear(self, *a):
                return None

            def straighten(self, pts, zone=None):
                return [pts[0], pts[-1]]
        return Fake()

    def test_route_line_off_side(self):
        V = self.V
        res = {'aim': (0.0, 300.0), 'left': 900.0, 'why': '',
               'route': [(0.0, 0.0), (60.0, 100.0), (60.0, 200.0), (0.0, 300.0), (0.0, 900.0)]}
        fake = self.fake_router(res)
        V.router = lambda game_dir='': fake
        r = {'pos': (0.0, 0.0, 0.0), 'yaw': 0.0, 'zone': 'Test/A'}
        keep = {}
        f = V.route_lines(r, '', None, 300.0, (0.0, 0.0), keep=keep)[0].split('|')
        self.assertEqual(len(f), 18)
        self.assertEqual(f[16:18], ['', 'R'])
        self.assertEqual(keep['side'], 'R')
        V.walk_note(r, 'nav', 'route', keep['res'], keep['off'], keep['side'], fake)
        w = V.walk_last()
        self.assertEqual((w['mode'], w['aim'], w['drawn'], w['side']), ('route', (0.0, 300.0), [(0.0, 0.0), (0.0, 900.0)], 'R'))
        # (the next step: the wizard 40 off the line he was given)
        r2 = dict(r, pos=(40.0, 300.0, 0.0))
        f = V.route_lines(r2, '', None, 300.0, (0.0, 0.0), last=V.walk_last())[0].split('|')
        self.assertEqual(f[16], '40')
        # (an older walker's ask - no mode: told from the answer)
        V.walk_note(r2, 'nav', None, dict(res, escape='Crab'), 40, 'R', fake)
        self.assertEqual(V.walk_last()['mode'], 'escape')
        self.assertEqual(V.walk_label(V.walk_last()), 'escaping Crab')
        V.walk_note(r2, 'nav', None, dict(res, mob=3.0, mob_name='Crab'), 40, 'R', fake)
        self.assertEqual((V.walk_last()['mode'], V.walk_label(V.walk_last())), ('mobwait', 'waiting for Crab'))
        V.walk_note(r2, 'nav', 'unstuck', res, 40, 'R', fake)
        self.assertEqual(V.walk_label(V.walk_last()), 'getting unstuck')
        V.walk_note(r2, 'navto', 'own', res, None, None, fake)
        self.assertEqual(V.walk_label(V.walk_last()), 'own walk')
        V.walk_note(r2, 'nav', 'arrow', {'why': 'no way from here'}, None, '', fake)
        w = V.walk_last()
        self.assertEqual((w['aim'], w['route'], V.walk_label(w)), (None, [], 'following the arrow'))
        # (the walker's other waits: another player's battle on the way, a mob's reach ahead on the arrow's way)
        V.walk_note(r2, 'nav', 'mobwait', dict(res, duel=12.0, duel_at=(0.0, 500.0)), 40, 'R', fake)
        self.assertEqual(V.walk_label(V.walk_last()), 'waiting for a battle')
        V.walk_note(r2, 'nav', 'mobwait', {'why': 'no way from here'}, None, '', fake, blind='Crab')
        self.assertEqual(V.walk_label(V.walk_last()), 'waiting for Crab')
        V.walk_note(r2, 'nav', 'mobwait', res, 40, 'R', fake)
        self.assertEqual(V.walk_label(V.walk_last()), 'route')

    def test_walk_mode(self):
        V = self.V
        self.assertIsNone(V.walk_mode({}))
        self.assertEqual(V.walk_mode({'mode': 'MobWait'}), 'mobwait')
        self.assertEqual(V.walk_mode({'mode': ''}), '')
        self.assertEqual(V.walk_mode({'mode': 'dance'}), '')
        # (a bare mode= - parse_qs leaves it out of q: "" not walking, not an older walker)
        self.assertEqual(V.walk_mode({}, 'route=1&mode='), '')
        self.assertEqual(V.walk_mode({}, 'mode=&route=1'), '')
        self.assertIsNone(V.walk_mode({}, 'route=1&nomode=x'))

    def test_off_against_an_older_route(self):
        # (off against the route given about WALK_OFF_LAG before - not only the last ask's, which begins a step back)
        V = self.V
        now = time.time()
        r = {'pos': (0.0, 0.0, 0.0), 'zone': 'Test/A'}
        fake = self.fake_router({})
        V.walk_note(r, 'nav', 'route', {'aim': (0.0, 900.0), 'left': 900.0, 'route': [(0.0, 0.0), (0.0, 900.0)]},
                    None, '', fake, now=now - 2.0)
        for k in range(1, 8):
            x = 40.0 * k                                       # (drifting 40 a step off the course given 2 s ago)
            V.walk_note(dict(r, pos=(x, 100.0 * k, 0.0)), 'nav', 'route',
                        {'aim': (x, 900.0), 'left': 900.0, 'route': [(x, 100.0 * k), (x, 900.0)]}, None, '', fake,
                        now=now - 1.4 + 0.2 * (k - 1))
        ref = V.walk_ref('nav', 'Test/A', now)
        self.assertLessEqual(ref['at'], now - V.WALK_OFF_LAG)
        self.assertEqual(V.walk_off(dict(r, pos=(320.0, 800.0, 0.0)), ref, 'nav', now), 320)
        # (only the last ask's: the step since it)
        self.assertLess(V.walk_off(dict(r, pos=(320.0, 800.0, 0.0)), V.walk_last(), 'nav', now), 50)
        self.assertEqual(V.walk_ref('nav', 'Test/B', now), {})
        self.assertEqual(V.walk_ref('navto', 'Test/A', now), {})

    def test_steps_log_moved_or_not(self):
        # (walk_steps.log can't be moved - held open by a tail of it: its lines appended all the same)
        V = self.V
        path = os.path.join(self.dir, 'walk_steps.log')
        rec = {'at': time.time(), 'pos': (1.0, 2.0), 'yaw': None, 'mode': 'route', 'aim': None, 'left': None, 'off': None,
               'side': '', 'zone': 'Test/A'}
        line = V.walk_step_line(rec)
        V.walk_write([line] * 30, path, cap=1000)
        old = V.os.replace

        def stuck(*a, **kw):
            raise PermissionError(13, 'in use')
        V.os.replace = stuck
        try:
            self.assertTrue(V.walk_write([line] * 30, path, cap=1000))
        finally:
            V.os.replace = old
        with open(path, encoding='utf-8') as f:
            self.assertEqual(f.read().count('|route|'), 60)
        # (moved with the next lines once it can be)
        self.assertTrue(V.walk_write([line], path, cap=1000))
        self.assertTrue(os.path.exists(os.path.join(self.dir, 'walk_steps.previous.log')))

    def test_steps_log_cap(self):
        V = self.V
        path = os.path.join(self.dir, 'walk_steps.log')
        rec = {'at': time.time(), 'pos': (1234.4, -56.6), 'yaw': math.pi, 'mode': 'route', 'aim': (1300.0, -60.0),
               'left': 9195.2, 'off': 35, 'side': 'L', 'zone': 'WizardCity/WC_Hub'}
        line = V.walk_step_line(rec)
        self.assertEqual(line.split('|')[1:], ['1234', '-57', '180', 'route', '1300', '-60', '9195', '35', 'L',
                                               'WizardCity/WC_Hub', 'step', '', '\n'])
        # (the answer's own escape and mob wait - the ask's mode is the step before's - and a fresh ask told apart)
        line3 = V.walk_step_line(dict(rec, ask='fresh', escape='Crab', mob='Gorilla'))
        self.assertEqual(line3.split('|')[11:], ['fresh', 'Crab', 'Gorilla\n'])
        self.assertEqual(V.walk_step_line(dict(rec, mob='')).split('|')[13], 'a mob\n')
        self.assertEqual(V.WALK_STEPS_HEAD.count('|'), line.count('|'))
        line2 = V.walk_step_line(dict(rec, yaw=None, aim=None, left=None, off=None, side=''))
        self.assertEqual(line2.split('|')[3:10], ['', 'route', '', '', '', '', ''])
        self.assertTrue(V.walk_write([line] * 10, path, cap=4000))
        with open(path, encoding='utf-8') as f:
            body = f.read()
        self.assertTrue(body.startswith('# '))
        self.assertEqual(body.count('|route|'), 10)
        # (past the cap: moved to walk_steps.previous.log - one kept - and begun again with its first line)
        for _ in range(40):
            V.walk_write([line] * 5, path, cap=4000)
            self.assertLessEqual(os.path.getsize(path), 4000)
        prev = os.path.join(self.dir, 'walk_steps.previous.log')
        self.assertTrue(os.path.exists(prev))
        self.assertLessEqual(os.path.getsize(prev), 4000)
        self.assertEqual(sorted(os.listdir(self.dir)), ['walk_steps.log', 'walk_steps.previous.log'])
        with open(path, encoding='utf-8') as f:
            self.assertTrue(f.read().startswith('# '))

    def test_steps_written_to_the_file_asked(self):
        # (each line goes to the file walk_steps.log was when it was queued - not the one it is when the writer gets
        # round to it: a test's lines never land in the real one)
        V = self.V
        rec = {'at': time.time(), 'pos': (1.0, 2.0), 'yaw': None, 'mode': 'route', 'aim': None, 'left': None, 'off': None,
               'side': '', 'zone': 'Test/A'}
        mine = V.WALK_STEPS
        V.walk_step(rec)
        V.WALK_STEPS = os.path.join(self.dir, 'other.log')
        t0 = time.time()
        while not os.path.exists(mine) and time.time() - t0 < 5:
            time.sleep(0.01)
        self.assertTrue(os.path.exists(mine))
        self.assertFalse(os.path.exists(V.WALK_STEPS))

    def test_steps_never_wait(self):
        # (queued for the writer's thread - a writer that never writes doesn't hold the step)
        V = self.V
        stop = threading.Event()
        V.walk_writer = lambda: stop.wait(5)
        self.addCleanup(stop.set)
        old_t = V.WALK_STEPS_T
        V.WALK_STEPS_T = None
        self.addCleanup(setattr, V, 'WALK_STEPS_T', old_t)
        t0 = time.perf_counter()
        for _ in range(1000):
            V.walk_step({'at': time.time(), 'pos': (0.0, 0.0), 'yaw': None, 'mode': 'route', 'aim': None, 'left': None,
                         'off': None, 'side': '', 'zone': 'Test/A'})
        self.assertLess(time.perf_counter() - t0, 1.0)
        self.assertLessEqual(len(V.WALK_STEPS_Q), V.WALK_STEPS_Q.maxlen)
        with V.WALK_STEPS_CV:
            V.WALK_STEPS_Q.clear()

    def map_stubs(self, r):
        V = self.V

        class Reader:
            game_dir = ''

            def read(self, path=False, wait=0.0):
                return dict(r), ''
        V.nav_reader = lambda: Reader()
        V.mobs_now = lambda *a, **k: ([], '')
        V.items_now = lambda *a, **k: ([], '')
        asked = []
        V.map_route = lambda *a, **k: asked.append(a) or None
        return asked

    def test_map_draws_the_walkers_answer(self):
        V = self.V
        r = {'pos': (0.0, 0.0, 0.0), 'yaw': 0.5, 'zone': 'Test/NoSuchZone', 'goal': None, 'hops': None, 'target': None,
             'path': []}
        asked = self.map_stubs(r)
        # (no walker's answer: the map plans its own - as before)
        plain, _ = V.map_picture(200, 160, 3000.0)
        self.assertEqual(len(asked), 1)
        # (the walker's answer of the last 5 s: drawn - no plan of the map's own)
        fake = self.fake_router({})
        V.walk_note(r, 'nav', 'route', {'aim': (0.0, 600.0), 'left': 900.0, 'route': [(0.0, 0.0), (300.0, 300.0), (0.0, 600.0)]},
                    None, '', fake)
        V.walk_saw({'pos': (-300.0, -300.0, 0.0), 'zone': 'Test/NoSuchZone'}, now=time.time() - 3)
        img, _ = V.map_picture(200, 160, 3000.0)
        self.assertEqual(len(asked), 1)
        self.assertNotEqual(img.tobytes(), plain.tobytes())
        want = V.render_navmap(r, 200, 160, '', 3000.0, None, [], False, [], None, None, walker=V.walk_last(),
                               trail=V.walk_trail('Test/NoSuchZone'))
        self.assertEqual(img.tobytes(), want.tobytes())
        # (the green line: the walker's straightened one, from where he was - a pixel of it green)
        px = img.load()
        q = (100 + round(0.0 / (3000.0 / 160)), 80 - round(300.0 / (3000.0 / 160)))
        self.assertTrue(any(px[q[0] + dx, q[1] + dy][1] > 150 for dx in (-1, 0, 1) for dy in (-1, 0, 1)))
        # (another zone's, or older than WALK_FRESH: the map's own again)
        with V.WALK_LOCK:
            V.WALK_LAST['at'] -= V.WALK_FRESH + 1
        V.map_picture(200, 160, 3000.0)
        self.assertEqual(len(asked), 2)
        # (every walker's mode drawn without a fault, the overlay's too)
        for mode, extra in (('route', {}), ('mobwait', {'mob': 1.0, 'mob_name': 'Crab'}), ('escape', {'escape': 'Crab'}),
                            ('unstuck', {}), ('arrow', {}), ('own', {}), ('', {})):
            V.walk_note(r, 'nav', mode, dict({'aim': (0.0, 600.0), 'left': 900.0, 'route': [(0.0, 0.0), (0.0, 600.0)]}, **extra),
                        None, '', fake)
            for clear in (False, True):
                img, why = V.map_picture(200, 160, 3000.0, clear=clear)
                self.assertEqual((img.size, why), ((200, 160), ''))


class NavAsk(Helper):
    """/nav?route=1&mode=... and /navto through a real server (vision.Handler) - the game's readers and the planner
    stood in for"""

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.srv = ThreadingHTTPServer(('127.0.0.1', 0), cls.V.Handler)
        cls.srv.daemon_threads = True
        cls.port = cls.srv.server_address[1]
        threading.Thread(target=cls.srv.serve_forever, daemon=True).start()

    @classmethod
    def tearDownClass(cls):
        cls.srv.shutdown()
        cls.srv.server_close()
        super().tearDownClass()

    def ask(self, path):
        c = http.client.HTTPConnection('127.0.0.1', self.port, timeout=30)
        try:
            c.request('GET', path)
            res = c.getresponse()
            return res.status, res.read().decode('utf-8')
        finally:
            c.close()

    def test_nav_route_ask(self):
        V = self.V
        r = {'pos': (0.0, 0.0, 0.0), 'yaw': 0.0, 'zone': 'Test/A', 'target': (0.0, 900.0, 0.0), 'goal': (0.0, 900.0, 0.0),
             'hops': 0, 'dist': 900.0, 'enabled': 1, 'quest': 1, 'goalid': 2, 'path': [], 'noplace': None,
             'noplace_held': None}
        state = {'r': r}

        class Reader:
            game_dir = ''

            def read(self, path=False, wait=0.0):
                return dict(state['r']), ''
        V.nav_reader = lambda: Reader()
        V.places_want = lambda *a, **k: None
        V.goal_now = lambda *a, **k: (None, '')
        V.route_heat = lambda *a, **k: None
        res = {'aim': (0.0, 300.0), 'left': 900.0, 'why': '', 'route': [(0.0, 0.0), (60.0, 100.0), (60.0, 200.0), (0.0, 300.0)]}
        fake = self.fake_router(res)
        V.router = lambda game_dir='': fake
        code, text = self.ask('/nav?path=1&route=1&mode=route')
        self.assertEqual(code, 200)
        line = [s for s in text.split('\n') if s.startswith('route|')][0].split('|')
        self.assertEqual(len(line), 18)
        self.assertEqual(line[16:18], ['', 'R'])
        # (kept once the answer's gone - and on the steps log by its thread)
        t0 = time.time()
        while not V.walk_last() and time.time() - t0 < 5:
            time.sleep(0.01)
        w = V.walk_last()
        self.assertEqual((w['mode'], w['src'], w['zone']), ('route', 'nav', 'Test/A'))
        # (the next step 25 off the line given: field 17)
        state['r'] = dict(r, pos=(25.0, 150.0, 0.0))
        code, text = self.ask('/nav?path=1&route=1&mode=mobwait&fresh=1')
        line = [s for s in text.split('\n') if s.startswith('route|')][0].split('|')
        self.assertEqual(line[16], '25')
        t0 = time.time()
        while time.time() - t0 < 5:
            try:
                with open(V.WALK_STEPS, encoding='utf-8') as f:
                    body = f.read()
                if body.count('\n') >= 3:
                    break
            except OSError:
                pass
            time.sleep(0.02)
        rows = [s.split('|') for s in body.split('\n')[1:] if s]
        self.assertEqual([row[4] for row in rows], ['route', 'mobwait'])
        self.assertEqual(rows[1][8], '25')
        self.assertEqual([row[11] for row in rows], ['step', 'fresh'])
        # (a bare mode= - the walker not walking: "" kept, not told from the answer as an older walker's)
        self.ask('/nav?path=1&route=1&mode=')
        t0 = time.time()
        while V.walk_last().get('mode') != '' and time.time() - t0 < 5:
            time.sleep(0.01)
        self.assertEqual(V.walk_last()['mode'], '')
        # (a plain /nav - the dashboard's - on the trail, not a step)
        V.walk_forget()
        self.ask('/nav')
        self.assertEqual(V.walk_trail('Test/A'), [(25.0, 150.0)])
        self.assertEqual(V.walk_last(), {})


if __name__ == '__main__':
    unittest.main()
