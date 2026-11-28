"""test_decide_party.py - the party secret's checks (standard library only):  python -m unittest test_decide_party
(in AutoFarmer\\vision)

Settings: partysecret - the same on every PC, 0 none. With one, every beat and answer is signed (HMAC-SHA256 with a key
PBKDF2 made from the secret, over the message, its time and a nonce); unsigned, wrongly signed, stale or replayed ones
are refused, and a refused beat never takes a follower's place. A secret on one PC and none (or another) on the other:
they don't party, and say "the party secret doesn't match". 0: the party exactly as before. A real server on 127.0.0.1
for the round trips; no other network."""
import hashlib
import http.client
import os
import sys
import threading
import unittest
import urllib.parse
from http.server import HTTPServer

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import party as P  # noqa: E402
from test_party import Clock, Quiet  # noqa: E402

SECRET = 424242
OTHER = 515151


class SecretCase(unittest.TestCase):
    def setUp(self):
        self._time = P.time
        self.logged = []

    def tearDown(self):
        P.time = self._time

    def make(self, role, secret=0, log=None):
        """a Party with its secret set through update() (role off there - no server started), then its role"""
        p = Quiet(lambda: None, log=log if log is not None else self.logged.append)
        p.update({'role': 'off', 'secret': str(secret)})
        p.cfg['role'] = role
        return p

    def serve(self, L):
        """L's request handler on 127.0.0.1 (a port of its own): its port; shut down at the test's end"""
        srv = HTTPServer(('127.0.0.1', 0), L._handler())
        threading.Thread(target=srv.serve_forever, daemon=True).start()

        def stop():
            srv.shutdown()
            srv.server_close()
        self.addCleanup(stop)
        return srv.server_address[1]

    def point(self, F, port):
        F.cfg.update(leader='127.0.0.1', port=port)

    def get(self, port, path):
        """(status, headers, body) of a GET to the test server"""
        c = http.client.HTTPConnection('127.0.0.1', port, timeout=10)
        try:
            c.request('GET', path)
            r = c.getresponse()
            return r.status, dict(r.getheaders()), r.read()
        finally:
            c.close()


class KeyAndWire(SecretCase):
    def test_key_is_a_slow_kdf_once_per_secret(self):
        self.assertGreaterEqual(P.SECRET_ROUNDS, 100000)
        self.assertEqual(P.party_key(SECRET), hashlib.pbkdf2_hmac('sha256', str(SECRET).encode(), b'wiz-maxxing-party',
                                                                  P.SECRET_ROUNDS))
        self.assertIsNone(P.party_key(0))
        before = P.party_key.cache_info().hits
        P.party_key(SECRET)
        self.assertEqual(P.party_key.cache_info().hits, before + 1)
        self.assertNotEqual(P.party_key(SECRET), P.party_key(OTHER))

    def test_secret_of(self):
        for v, want in (('1234', 1234), ('0', 0), ('', 0), (None, 0), ('12.0', 12), ('-5', 0), ('abc', 0),
                        ('1' * 13, 0), (' 77 ', 77), ('999999999', 999999999)):
            self.assertEqual(P.secret_of(v), want, v)

    def test_signed_beat_and_answer(self):
        key = P.party_key(SECRET)
        qs, n = P.Party.sign_beat('id=ab&name=Ned', key)
        self.assertRegex(qs, r'^id=ab&name=Ned&t=\d+&n=[0-9a-f]{16}&mac=[0-9a-f]{64}$')
        self.assertIn('&n=' + n + '&', qs)
        self.assertLessEqual(len(qs) - len('id=ab&name=Ned'), P.SIG_EXTRA)
        h = P.Party.sign_answer(b'{"v": 1}', n, key)
        self.assertEqual(set(h), {'X-Party-T', 'X-Party-N', 'X-Party-Mac'})
        self.assertEqual(P.Party.sign_answer(b'{}', n, None), {})
        self.assertEqual(P.Party.sign_beat('id=ab', None), ('id=ab', ''))


class Leader(SecretCase):
    def test_good_beat_taken(self):
        L = self.make('leader', SECRET)
        qs, n = L.sign_beat('id=ab12&name=Ned&zone=A', P.party_key(SECRET))
        q, nonce, key, why = L.check_beat(qs, '192.168.1.20')
        self.assertIsNone(why)
        self.assertEqual(nonce, n)
        self.assertEqual(q, {'id': 'ab12', 'name': 'Ned', 'zone': 'A'})        # (t, n and mac not in its fields)
        L.beat_in(q, '192.168.1.20')
        self.assertIn('ab12', L.members)

    def test_wrong_secret_unsigned_and_signed_with_none_here(self):
        L = self.make('leader', SECRET)
        wrong, _ = L.sign_beat('id=ab12', P.party_key(OTHER))
        self.assertEqual(L.check_beat(wrong, '192.168.1.20')[3], 'secret')
        self.assertEqual(L.check_beat('id=cd34', '192.168.1.21')[3], 'secret')
        # (a signature cut onto another beat's fields)
        good, _ = L.sign_beat('id=ab12', P.party_key(SECRET))
        self.assertEqual(L.check_beat(good.replace('id=ab12', 'id=ab13'), '192.168.1.22')[3], 'secret')
        self.assertEqual(L.members, {})
        N = self.make('leader', 0)
        self.assertEqual(N.check_beat(good, '192.168.1.23')[3], 'secret')
        self.assertTrue(all(P.SECRET_TEXT in m for m in self.logged if 'a beat from' in m))
        self.assertTrue(any('this one none' in m for m in self.logged))

    def test_stale_and_future(self):
        clock = Clock(5000.0)
        P.time = clock
        L = self.make('leader', SECRET)
        key = P.party_key(SECRET)
        old, _ = L.sign_beat('id=ab12', key)
        clock.t += P.SIG_AGE + 1
        self.assertEqual(L.check_beat(old, '192.168.1.20')[3], 'clock')
        clock.t -= 2 * (P.SIG_AGE + 1)
        self.assertEqual(L.check_beat(old, '192.168.1.21')[3], 'clock')
        clock.t += P.SIG_AGE + 1 - 30                                     # (30 s off: fine)
        self.assertIsNone(L.check_beat(old, '192.168.1.22')[3])

    def test_replay_refused(self):
        L = self.make('leader', SECRET)
        qs, _ = L.sign_beat('id=ab12', P.party_key(SECRET))
        self.assertIsNone(L.check_beat(qs, '192.168.1.20')[3])
        self.assertEqual(L.check_beat(qs, '192.168.1.20')[3], 'replay')

    def test_refused_never_take_a_place(self):
        L = self.make('leader', SECRET)
        for i, fid in enumerate(('aaaa', 'bbbb', 'cccc', 'dddd')):
            q, _, _, why = L.check_beat('id=' + fid, '192.168.1.%d' % (30 + i))
            self.assertEqual(why, 'secret')
            self.assertIsNone(q)
        self.assertEqual(L.members, {})
        qs, _ = L.sign_beat('id=ab12', P.party_key(SECRET))
        q, _, _, why = L.check_beat(qs, '192.168.1.20')
        L.beat_in(q, '192.168.1.20')
        self.assertEqual(list(L.members), ['ab12'])

    def test_refusals_logged_once_a_minute_an_address(self):
        clock = Clock(5000.0)
        P.time = clock
        L = self.make('leader', SECRET)
        for _ in range(20):
            L.check_beat('id=aaaa', '192.168.1.30')
            clock.t += 1
        L.check_beat('id=bbbb', '192.168.1.31')
        said = [m for m in self.logged if 'a beat from' in m]
        self.assertEqual(len(said), 2)
        self.assertIn('192.168.1.30', said[0])
        self.assertIn('192.168.1.31', said[1])
        clock.t += P.LOG_EVERY
        L.check_beat('id=aaaa', '192.168.1.30')
        self.assertEqual(len([m for m in self.logged if 'a beat from' in m]), 3)

    def test_leader_line_says_a_secret_refusal_for_a_minute(self):
        # (review: the leader stayed 'serving' with no why - its status and debug.log never said the secret)
        clock = Clock(5000.0)
        P.time = clock
        L = self.make('leader', SECRET)
        self.assertEqual(L._serving_why(clock.t), '')
        L.check_beat('id=aaaa', '192.168.1.30')
        self.assertIn(P.SECRET_TEXT, L._serving_why(clock.t))
        self.assertIn('party secret', L._serving_why(clock.t + P.LOG_EVERY - 1))   # (what Party.ahk's log looks for)
        self.assertEqual(L._serving_why(clock.t + P.LOG_EVERY + 1), '')
        # (a beat refused for the clock or a replay isn't the secret)
        M = self.make('leader', SECRET)
        qs, _ = M.sign_beat('id=ab12', P.party_key(SECRET))
        M.check_beat(qs, '192.168.1.20')
        self.assertEqual(M.check_beat(qs, '192.168.1.20')[3], 'replay')
        self.assertEqual(M._serving_why(clock.t), '')

    def test_secret_change_clears_members(self):
        L = self.make('leader', 0)
        L.beat_in({'id': 'aaaa'}, '192.168.1.30')
        self.assertIn('aaaa', L.members)
        L.update({'role': 'off', 'secret': str(SECRET)})
        self.assertEqual(L.members, {})
        self.assertIsNotNone(L.key)
        self.assertTrue(any('a party secret is set' in m for m in self.logged))

    def test_secret_never_logged_or_shown(self):
        L = self.make('leader', 987654321)
        out = '\n'.join(L.lines() + L.update({'role': 'off', 'secret': '987654321'}) + self.logged)
        self.assertNotIn('987654321', out)
        self.assertNotIn('987654321', repr(L.cfg))


class NoSecret(SecretCase):
    def test_zero_is_the_old_behaviour(self):
        L = self.make('leader', 0)
        self.assertIsNone(L.key)
        self.assertEqual(self.logged, [])                                  # (no secret from the start: nothing said)
        qs = urllib.parse.urlencode({'id': 'ab12', 'name': 'Ned', 'hold': ''})
        q, nonce, key, why = L.check_beat(qs, '192.168.1.20')
        self.assertEqual((q, nonce, key, why), ({k: v[0] for k, v in urllib.parse.parse_qs(qs).items()}, '', None, None))
        F = self.make('follower', 0)
        self.assertIsNone(F.check_answer(lambda k: None, b'{}', '', None))

    def test_round_trip_unsigned(self):
        L = self.make('leader', 0)
        port = self.serve(L)
        st, head, _ = self.get(port, '/party/beat?id=ab12')
        self.assertEqual(st, 200)
        self.assertNotIn('X-Party-Mac', head)
        F = self.make('follower', 0)
        self.point(F, port)
        F._beat_out()
        self.assertEqual(F.state, 'following')
        self.assertIn(F.id, L.members)


class RoundTrip(SecretCase):
    def test_same_secret(self):
        L = self.make('leader', SECRET)
        F = self.make('follower', SECRET)
        self.point(F, self.serve(L))
        F._beat_out()
        self.assertEqual((F.state, F.why), ('following', ''))
        self.assertIn(F.id, L.members)
        F._beat_out()                                                      # (a second beat, a fresh nonce)
        self.assertEqual(F.state, 'following')

    def test_wrong_secret(self):
        L = self.make('leader', SECRET)
        F = self.make('follower', OTHER)
        self.point(F, self.serve(L))
        F._beat_out()
        self.assertEqual((F.state, F.why), ('unreachable', P.SECRET_TEXT))
        self.assertEqual(L.members, {})
        self.assertTrue(any(P.SECRET_TEXT in m for m in self.logged))

    def test_secret_on_the_leader_only(self):
        L = self.make('leader', SECRET)
        F = self.make('follower', 0)
        self.point(F, self.serve(L))
        F._beat_out()
        self.assertEqual((F.state, F.why), ('unreachable', P.SECRET_TEXT))
        self.assertEqual(L.members, {})

    def test_secret_on_the_follower_only(self):
        L = self.make('leader', 0)
        F = self.make('follower', SECRET)
        self.point(F, self.serve(L))
        F._beat_out()
        self.assertEqual(F.state, 'unreachable')
        self.assertTrue(F.why.startswith(P.SECRET_TEXT))
        self.assertEqual(L.members, {})

    def test_unsigned_answer_refused(self):
        """an older leader's answer (no signature) to a follower with a secret: not taken"""
        F = self.make('follower', SECRET)
        why = F.check_answer(lambda k: None, b'{"v": 1}', 'ab' * 8, F.key)
        self.assertTrue(why.startswith(P.SECRET_TEXT))
        self.assertIn('unsigned', why)

    def test_answer_bound_to_its_beat_stale_and_replayed(self):
        clock = Clock(5000.0)
        P.time = clock
        F = self.make('follower', SECRET)
        key = F.key
        body = b'{"v": 1, "leader": {}, "others": []}'
        h = P.Party.sign_answer(body, '1' * 16, key)
        self.assertTrue(F.check_answer(h.get, body, '2' * 16, key).startswith(P.SECRET_TEXT))   # (another beat's)
        self.assertTrue(F.check_answer(h.get, body + b' ', '1' * 16, key).startswith(P.SECRET_TEXT))
        clock.t += P.SIG_AGE + 1
        self.assertIn('clocks', F.check_answer(h.get, body, '1' * 16, key))
        clock.t -= P.SIG_AGE + 1
        self.assertIsNone(F.check_answer(h.get, body, '1' * 16, key))
        self.assertIn('replay', F.check_answer(h.get, body, '1' * 16, key))

    def test_a_long_signed_beat_fits(self):
        """a beat as long as the server takes unsigned, signed: still taken (SIG_EXTRA)"""
        L = self.make('leader', SECRET)
        port = self.serve(L)
        qs = 'id=ab12&hold=' + 'x' * (P.MAX_PATH - len('/party/beat?id=ab12&hold='))
        self.assertEqual(len('/party/beat?' + qs), P.MAX_PATH)
        signed, _ = L.sign_beat(qs, P.party_key(SECRET))
        st, head, _ = self.get(port, '/party/beat?' + signed)
        self.assertEqual(st, 200)
        self.assertIn('X-Party-Mac', head)
        st, head, _ = self.get(port, '/party/beat?' + qs)
        self.assertEqual((st, head.get('X-Party-Refused')), (403, 'secret'))


if __name__ == '__main__':
    unittest.main()
