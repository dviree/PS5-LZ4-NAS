import json
import socket
import sys
import tempfile
import threading
import time
import unittest
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / 'nas-lz4'))
import ps5lz4 as app  # noqa: E402


class FakeDaemon:
    """A JSON-lines server on 127.0.0.1 answering like the PS5Upload installer."""

    def __init__(self, answers):
        self.answers, self.seen = list(answers), []
        self.sk = socket.socket()
        self.sk.bind(('127.0.0.1', 0))
        self.sk.listen(8)
        self.port = self.sk.getsockname()[1]
        threading.Thread(target=self.serve, daemon=True).start()

    def serve(self):
        while True:
            try:
                c, _ = self.sk.accept()
            except OSError:
                return
            with c:
                line = c.makefile('rb').readline()
                req = json.loads(line)
                self.seen.append((line, req))
                ans = {'ok': True, 'version': '1.6.5', 'fw': '12.60', 'state': 'ready'} if req['op'] == 'hello' \
                    else (self.answers.pop(0) if self.answers else {'ok': True, 'job': 'j', 'via': 'url'})
                c.sendall(json.dumps(ans).encode() + b'\n')


class InstallerTests(unittest.TestCase):
    def setUp(self):
        app._inst_queue.clear()

    def daemon(self, answers=()):
        d = FakeDaemon(answers)
        self.addCleanup(d.sk.close)
        for p in (patch.object(app, 'INST_PORT', d.port), patch.object(app, 'get_settings', return_value={'ps5_ftp': '127.0.0.1:2121'}),
                  patch.object(app, 'pkg_history_add', lambda rec: self.history.append(rec))):
            p.start()
            self.addCleanup(p.stop)
        self.history = []
        return d

    def wait_done(self, n):
        for _ in range(200):
            if sum(e['state'] in ('accepted', 'failed') for e in app._inst_queue) >= n:
                return
            time.sleep(0.02)
        self.fail(f'queue not done: {app._inst_queue}')

    def test_the_request_names_the_card_and_waits_by_size(self):
        info = {'category': 'Update', 'title_id': 'ppsa00001', 'name': 'Game Ä ' + 'x' * 200}
        r = app.inst_request(info, 65_000_000_000, 'http://nas:5921/pkgfile/a', False, 'http://nas:5921/api/pkg/icon?id=a')
        self.assertEqual((r['op'], r['url'], r['name_hint'], r['wait_s']), ('install', 'http://nas:5921/pkgfile/a', 'PPSA00001 (Update)', 900 + 20 * 65))
        self.assertLess(len(r['card_name'].encode()), 128)
        self.assertEqual(r['icon_url'], 'http://nas:5921/api/pkg/icon?id=a')
        r = app.inst_request({'category': 'Game', 'title_id': 'CUSA00002'}, 0, '/mnt/usb0/a.pkg', True, '')
        self.assertEqual((r['path'], r['name_hint'], r['wait_s']), ('/mnt/usb0/a.pkg', 'CUSA00002 (Base)', 900))
        self.assertNotIn('icon_url', r)
        self.assertEqual(app.inst_request({}, 10**15, 'http://x', False, '')['wait_s'], 4 * 3600 - 60)

    def test_installs_go_one_at_a_time_and_a_refusal_is_noted(self):
        d = self.daemon([{'ok': True, 'job': 'a1', 'via': 'url'}, {'ok': False, 'code': 2158166019, 'hint': 'param'}])
        self.assertEqual(app.installer_hello()['version'], '1.6.5')
        app.inst_enqueue('a', 'Game A', app.inst_request({'title_id': 'PPSA00001', 'name': 'Game Ä'}, 0, 'http://n/a', False, ''))
        app.inst_enqueue('b', 'Game B', app.inst_request({'title_id': 'PPSA00002'}, 0, 'http://n/b', False, ''))
        self.wait_done(2)
        st = {e['id']: e for e in app.installer_status()['queue']}
        self.assertEqual(st['a']['state'], 'accepted')
        self.assertEqual((st['b']['state'], st['b']['error']), ('failed', 'the PS5 refused it (0x80A30003: param)'))
        self.assertEqual([h['id'] for h in self.history], ['b'])
        line = next(l for l, r in d.seen if r.get('url') == 'http://n/a')
        self.assertIn('Game Ä'.encode(), line)  # plain UTF-8: the daemon reads no \\u escapes

    def test_auto_falls_back_to_pkg_receiver_when_the_installer_cannot_start(self):
        with tempfile.TemporaryDirectory() as t:
            pkg = Path(t) / 'a.pkg'
            pkg.write_bytes(b'x')
            calls = []
            with patch.object(app, 'pkg_path', return_value=pkg), \
                    patch.object(app, 'pkg_info', return_value={'name': 'Game A', 'title_id': 'PPSA00001'}), \
                    patch.object(app, 'get_settings', return_value={'ps5_ftp': '127.0.0.1', 'ps4_dest': '/mnt/usb0'}), \
                    patch.object(app, 'installer_hello', return_value=None), \
                    patch.object(app, 'installer_start', side_effect=ValueError('no ELF loader')), \
                    patch('urllib.request.urlopen', side_effect=lambda *a, **k: calls.append(a) or (_ for _ in ()).throw(OSError('off'))):
                with patch.object(app, 'installer_mode', return_value='auto'):
                    with self.assertRaises(ValueError) as e:
                        app.pkg_install_now('a', 'url', 'nas:5921')
                    self.assertIn('pkg-receiver', str(e.exception))
                with patch.object(app, 'installer_mode', return_value='ps5upload'):
                    with self.assertRaises(ValueError) as e:
                        app.pkg_install_now('a', 'url', 'nas:5921')
                    self.assertIn('PS5Upload installer', str(e.exception))
            self.assertEqual(len(calls), 1)


if __name__ == '__main__':
    unittest.main()
