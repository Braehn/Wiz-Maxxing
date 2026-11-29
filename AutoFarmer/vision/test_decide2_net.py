"""test_decide2_net.py - the network PIN's two decisions (the code review of 2026-11-29): its key PBKDF2 of the PIN, made
once per PIN (one overheard request can't be tried against every PIN quickly), a request signed the old way - or an old
version's answer - said as "the other PC's version doesn't match - update both"; and /net/log and /net/snap signed with
the PIN when one is set (open with none), their wrong PINs counted with the commands'. Over 127.0.0.1 only, no game:
python -m unittest test_decide2_net  (from AutoFarmer\\vision)"""
import hashlib
import os
import shutil
import sys
import tempfile
import threading
import time
import unittest
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from unittest import mock

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

import netmon as N  # noqa: E402


def nonce():
    return '%016x' % int.from_bytes(os.urandom(8), 'big')


class Net(unittest.TestCase):
    def setUp(self):
        self.logged = []
        self.dir = tempfile.mkdtemp(prefix='wm-decide2-net-')
        self.log_file = os.path.join(self.dir, 'debug.log')
        with open(self.log_file, 'w', encoding='utf-8') as f:
            f.write('first line\nsecond line\n')
        self._front, N.GAME_FRONT = N.GAME_FRONT, (lambda: False)
        self.servers = []

    def tearDown(self):
        N.GAME_FRONT = self._front
        for s in self.servers:
            s.shutdown()
            s.server_close()
        shutil.rmtree(self.dir, ignore_errors=True)

    def make(self, pin=1234):
        with mock.patch.object(threading.Thread, 'start'):
            n = N.NetMon(lambda *a: None, self.log_file, log=self.logged.append)
        n.cfg['pin'] = pin
        return n

    def serve(self, handler):
        s = N.NetServer(('127.0.0.1', 0), handler)
        threading.Thread(target=s.serve_forever, daemon=True).start()
        self.servers.append(s)
        return s.server_address[1]

    def peer_of(self, n, port, at_client=None):
        p = {'id': n.id, 'ip': '127.0.0.1', 'port': port, 'pc': 'DESK', 'at': time.monotonic()}
        if at_client is not None:
            at_client.peers['DESK'] = dict(p)
        return p

    def signed(self, n, pin, c, old=False):
        t, nc = '%d' % time.time(), nonce()
        key = N._old_key(pin) if old else N._key(pin)
        return {'to': n.id, 't': t, 'n': nc, 'mac': N._mac(key, c, n.id, t, nc)}


class KeyStretched(Net):
    def test_pbkdf2_of_the_pin_made_once(self):
        self.assertGreaterEqual(N.KEY_ROUNDS, 200000)
        self.assertEqual(N._key(1234), hashlib.pbkdf2_hmac('sha256', b'1234', N.KEY_SALT, N.KEY_ROUNDS))
        self.assertNotEqual(N._key(1234), N._key(1235))
        self.assertNotEqual(N._key(1234), N._old_key(1234))
        N._key(1234)
        hits = N._key.cache_info().hits
        t0 = time.perf_counter()
        N._key(1234)
        self.assertEqual(N._key.cache_info().hits, hits + 1)
        self.assertLess(time.perf_counter() - t0, 0.01)
        # (the PIN as AutoFarmer's /net gives it - an int - or as text: the same key)
        self.assertEqual(N._key('1234'), N._key(1234))

    def test_sign_uses_the_stretched_key(self):
        self.assertEqual(N.sign(1234, 'on', 'a' * 16, '1', 'b' * 16), N._mac(N._key(1234), 'on', 'a' * 16, '1', 'b' * 16))
        self.assertEqual(N.signed_q(0, 'on', 'a' * 16), {})
        q = N.signed_q(1234, 'log', 'a' * 16)
        self.assertEqual(q['mac'], N.sign(1234, 'log', 'a' * 16, q['t'], q['n']))


class OldVersion(Net):
    def test_command_signed_the_old_way_refused_not_counted(self):
        n = self.make()
        for _ in range(N.BAD_PIN_IP + 2):
            code, why = n.take({'c': 'on', 'from': 'OLD', **self.signed(n, 1234, 'on', old=True)}, '192.168.1.9')
            self.assertEqual((code, why), (403, N.OLD_VERSION))
        self.assertIn("version doesn't match - update both", N.OLD_VERSION)
        self.assertEqual(n.bad, [])
        self.assertEqual(n.cmds, [])
        self.assertEqual(len([x for x in self.logged if 'older version' in x]), 1)
        # (the same PC updated: taken at once)
        self.assertEqual(n.take({'c': 'on', 'from': 'NEW', **self.signed(n, 1234, 'on')}, '192.168.1.9'), (200, 'taken: on'))
        # (old way, wrong PIN: a wrong PIN, counted)
        code, why = n.take({'c': 'on', **self.signed(n, 9999, 'on', old=True)}, '192.168.1.9')
        self.assertEqual(code, 403)
        self.assertIn('wrong network PIN', why)
        self.assertEqual(len(n.bad), 1)

    def test_an_old_servers_wrong_pin_said_as_the_version(self):
        class Old(BaseHTTPRequestHandler):
            def log_message(self, *a):
                pass

            def do_GET(self):
                b = b'wrong network PIN (it has to be the same on both PCs)'
                self.send_response(403)
                self.send_header('Content-Length', str(len(b)))
                self.end_headers()
                self.wfile.write(b)
        s = ThreadingHTTPServer(('127.0.0.1', 0), Old)
        threading.Thread(target=s.serve_forever, daemon=True).start()
        try:
            srv, me = self.make(), self.make()
            self.peer_of(srv, s.server_address[1], at_client=me)
            out = me.command(srv.id, 'on')
            self.assertTrue(out.startswith('ERR '), out)
            self.assertIn(N.OLD_VERSION, out)
        finally:
            s.shutdown()
            s.server_close()

    def test_an_old_servers_lockout_said_as_the_version_too(self):
        # (an old version counts every command from this one as a wrong PIN: after 5 it answers its lockout - which has
        # 'wrong network PIN' in it too, so the hint stays)
        old = (b'too many wrong network PINs lately - no command is taken for 10 more minutes (the PIN has to be the '
               b'same on both PCs)')

        class Old(BaseHTTPRequestHandler):
            def log_message(self, *a):
                pass

            def do_GET(self):
                self.send_response(403)
                self.send_header('Content-Length', str(len(old)))
                self.end_headers()
                self.wfile.write(old)
        s = ThreadingHTTPServer(('127.0.0.1', 0), Old)
        threading.Thread(target=s.serve_forever, daemon=True).start()
        try:
            srv, me = self.make(), self.make()
            self.peer_of(srv, s.server_address[1], at_client=me)
            out = me.command(srv.id, 'on')
            self.assertTrue(out.startswith('ERR '), out)
            self.assertIn(N.OLD_VERSION, out)
        finally:
            s.shutdown()
            s.server_close()

    def test_a_new_servers_wrong_pin_said_as_it_is(self):
        srv, me = self.make(1234), self.make(4321)
        port = self.serve(srv._handler())
        self.peer_of(srv, port, at_client=me)
        out = me.command(srv.id, 'on')
        self.assertIn('wrong network PIN', out)
        self.assertNotIn(N.OLD_VERSION, out)
        me.cfg['pin'] = 1234
        self.assertEqual(me.command(srv.id, 'restart'), 'ok|taken: restart')
        self.assertEqual(srv.cmds, [('restart', '127.0.0.1')])     # (no PC name said here: its address)


class LogAndSnap(Net):
    def test_open_with_no_pin(self):
        srv, me = self.make(0), self.make(0)
        port = self.serve(srv._handler())
        g = me._fetch_one(self.peer_of(srv, port))
        self.assertEqual(g['log'], ['first line', 'second line'])
        self.assertIn('window in front', g['why'])                 # (the picture asked for: no game here - 409)
        # (a PC with a PIN asking one with none: answered too)
        me.cfg['pin'] = 1234
        self.assertEqual(me._fetch_one(self.peer_of(srv, port))['log'], ['first line', 'second line'])

    def test_signed_with_the_pin_when_set(self):
        srv, me = self.make(1234), self.make(1234)
        port = self.serve(srv._handler())
        g = me._fetch_one(self.peer_of(srv, port))
        self.assertEqual(g['log'], ['first line', 'second line'])
        self.assertIn('window in front', g['why'])                 # (the signed snap past its PIN: 409, not 403)
        self.assertEqual(srv.bad, [])
        self.assertEqual(len(srv.nonces), 2)

    def test_unsigned_refused_not_counted(self):
        srv, me = self.make(1234), self.make(0)
        port = self.serve(srv._handler())
        for _ in range(N.BAD_PIN_IP + 2):
            g = me._fetch_one(self.peer_of(srv, port))
            self.assertEqual(g['log'], [])
            self.assertIn('the network PIN is needed', g['why'])
            self.assertIn(N.OLD_VERSION, g['why'])                 # (all of it shown: an old version's 120 too)
        self.assertLessEqual(len(N.NEED_PIN), 120)
        self.assertEqual(srv.bad, [])
        for c in ('log', 'snap'):
            self.assertEqual(srv.asked({}, '192.168.1.9', c), (403, N.NEED_PIN))
        self.assertEqual(srv.take({'c': 'on', **self.signed(srv, 1234, 'on')}, '127.0.0.1'), (200, 'taken: on'))

    def test_wrong_pin_counted_and_locks_all_three(self):
        srv, me = self.make(1234), self.make(4321)
        port = self.serve(srv._handler())
        g = me._fetch_one(self.peer_of(srv, port))
        self.assertIn('wrong network PIN', g['why'])
        self.assertEqual(len(srv.bad), 1)                           # (the picture not asked for after the log's 403)
        for _ in range(N.BAD_PIN_IP - 1):
            me._fetch_one(self.peer_of(srv, port))
        self.assertEqual(len(srv.bad), N.BAD_PIN_IP)
        self.assertTrue(any('a log request from 127.0.0.1 with the wrong network PIN' in x for x in self.logged))
        # (locked: the right PIN refused too - a command, the log and the picture alike)
        me.cfg['pin'] = 1234
        g = me._fetch_one(self.peer_of(srv, port))
        self.assertIn('too many wrong network PINs', g['why'])
        self.assertIn('too many', srv.take({'c': 'on', **self.signed(srv, 1234, 'on')}, '127.0.0.1')[1])
        self.assertIn('too many', srv.asked(self.signed(srv, 1234, 'snap'), '127.0.0.1', 'snap')[1])
        self.assertEqual(len(srv.bad), N.BAD_PIN_IP)               # (tries while locked not counted)
        srv.bad = [(at - N.BAD_PIN_S - 1, ip) for at, ip in srv.bad]
        self.assertEqual(me._fetch_one(self.peer_of(srv, port))['log'], ['first line', 'second line'])

    def test_each_signed_request_once_and_for_its_own_path(self):
        srv = self.make(1234)
        q = self.signed(srv, 1234, 'log')
        self.assertIsNone(srv.asked(q, '192.168.1.9', 'log'))
        self.assertIn('taken already', srv.asked(q, '192.168.1.9', 'log')[1])
        # (a log request's signature isn't a picture's, nor a command's)
        q = self.signed(srv, 1234, 'log')
        self.assertIn('wrong network PIN', srv.asked(q, '192.168.1.9', 'snap')[1])
        code, why = srv.take({'c': 'on', **q}, '192.168.1.9')
        self.assertIn('wrong network PIN', why)
        # (for another bot, or malformed: 400, not counted)
        n_bad = len(srv.bad)
        self.assertEqual(srv.asked(dict(q, to='0' * 16), '192.168.1.9', 'log')[0], 400)
        self.assertEqual(srv.asked(dict(q, t='soon'), '192.168.1.9', 'log')[0], 400)
        self.assertEqual(len(srv.bad), n_bad)
        # (signed the old way: the version, not a wrong PIN)
        self.assertEqual(srv.asked(self.signed(srv, 1234, 'log', old=True), '192.168.1.9', 'log'), (403, N.OLD_VERSION))

    def test_the_lines_asked_for_signed_or_not(self):
        with open(self.log_file, 'w', encoding='utf-8') as f:
            f.write(''.join('line %d\n' % i for i in range(150)))
        for pin in (1234, 0):
            srv, me = self.make(pin), self.make(pin)
            port = self.serve(srv._handler())
            g = me._fetch_one(self.peer_of(srv, port))
            self.assertEqual(len(g['log']), 80, pin)
            self.assertEqual(g['log'][-1], 'line 149')
        # (a version before 'lines': its n= still the count; a signed request's n - its nonce - never)
        import http.client
        srv = self.make(0)
        port = self.serve(srv._handler())
        for q, want in (('n=30', 30), ('n=0000000000000099&mac=x', 60), ('lines=12&n=50', 12)):
            c = http.client.HTTPConnection('127.0.0.1', port, timeout=5)
            c.request('GET', '/net/log?' + q)
            self.assertEqual(len(c.getresponse().read().decode().splitlines()), want, q)
            c.close()

    def test_wrong_pin_fetches_held_till_the_user_asks(self):
        srv, me = self.make(1234), self.make(4321)
        port = self.serve(srv._handler())
        p = self.peer_of(srv, port, at_client=me)
        me.sel = srv.id
        long_ago = time.monotonic() - 60
        self.assertTrue(me._due(srv.id, False, long_ago))          # (nothing fetched yet)
        me.sel_got = me._fetch_one(p)
        self.assertEqual(me.sel_got.get('held'), 4321)
        self.assertIn('asked again on Refresh or a new PIN', me.sel_got['why'])
        self.assertLessEqual(len('%s says: %s' % ('x' * 32, 'wrong network PIN (it has to be the same on both PCs)')
                                 + ' (asked again on Refresh or a new PIN)'), 160)
        self.assertEqual(len(srv.bad), 1)
        # (not asked again by itself, however long - so the PIN being changed on both PCs never locks this one out)
        self.assertFalse(me._due(srv.id, False, long_ago))
        # (Refresh - or the bot picked again: one more try)
        self.assertTrue(me._due(srv.id, True, time.monotonic()))
        self.assertTrue(me._due('0' * 16, False, time.monotonic()))
        # (this PC's PIN changed: asked again, once it's 6 s since the last)
        me.cfg['pin'] = 1234
        self.assertFalse(me._due(srv.id, False, time.monotonic()))
        self.assertTrue(me._due(srv.id, False, long_ago))
        me.sel_got = me._fetch_one(p)
        self.assertNotIn('held', me.sel_got)
        self.assertEqual(me.sel_got['log'], ['first line', 'second line'])
        self.assertTrue(me._due(srv.id, False, long_ago))

    def test_the_fetch_thread_stops_on_a_wrong_pin(self):
        srv, me = self.make(1234), self.make(4321)
        port = self.serve(srv._handler())
        self.peer_of(srv, port, at_client=me)
        me.sel = srv.id
        clock = [1000.0]
        sleeps = [0]

        def sleep(s):
            sleeps[0] += 1
            clock[0] += 7.0                                         # (each turn: more than the 6 s between fetches)
            if sleeps[0] > 12:
                raise SystemExit
        with mock.patch.object(N.time, 'sleep', sleep), mock.patch.object(N.time, 'monotonic', lambda: clock[0]):
            me.peers['DESK']['at'] = clock[0] + 1000                # (heard from all along)
            with self.assertRaises(SystemExit):
                me._fetch_loop()
        self.assertEqual(len(srv.bad), 1)                           # (one wrong try, not one every 6 s)
        self.assertEqual(me.sel_got.get('held'), 4321)
        # (a lockout's answer - not counted - asked again by itself: it ends on its own)
        with mock.patch.object(me, '_get', return_value=(403, b'too many wrong network PINs lately - no command, log '
                                                               b'or picture for 3 more minutes')):
            g = me._fetch_one(self.peer_of(srv, port))
        self.assertNotIn('held', g)

    def test_every_answer_carries_the_version(self):
        import http.client
        srv = self.make(1234)
        port = self.serve(srv._handler())
        for path in ('/net/log', '/net/snap', '/net/cmd', '/nothing'):
            c = http.client.HTTPConnection('127.0.0.1', port, timeout=5)
            c.request('GET', path)
            r = c.getresponse()
            r.read()
            self.assertEqual(r.getheader(N.NET_HEADER), N.NET_VER, path)
            c.close()


if __name__ == '__main__':
    unittest.main()
