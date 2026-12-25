import http.server
import json
import sys
import threading
import unittest
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / 'nas-lz4'))
import ps5lz4 as app  # noqa: E402


def server(answer):
    """A local HTTP server; answer(path, body) -> (code, dict)."""
    class H(http.server.BaseHTTPRequestHandler):
        def do_POST(self):
            body = json.loads(self.rfile.read(int(self.headers.get('Content-Length') or 0)) or b'{}')
            code, obj = answer(self.path, body)
            raw = json.dumps(obj).encode()
            self.send_response(code)
            self.send_header('Content-Length', str(len(raw)))
            self.end_headers()
            self.wfile.write(raw)

        def log_message(self, *a):
            pass
    s = http.server.ThreadingHTTPServer(('127.0.0.1', 0), H)
    threading.Thread(target=s.serve_forever, daemon=True).start()
    return s


def kraken(path, body):
    route = path.removeprefix('/api/v1/')
    if route == 'version':
        return 200, {'status': 0, 'api_version': 1, 'kraken_mount_version': '0.6.3'}
    if route == 'games':
        return 200, {'status': 0, 'count': 1, 'games': [{'title_id': 'PPSA00001', 'name': 'Game A', 'source_type': 'folder'}]}
    if route == 'games/uninstall' and body.get('title_id') == 'PPSA00009':
        return 409, {'status': 16, 'error': 'a game is running'}
    return 404, {'status': 2, 'error': 'unknown route'}


class KrakenTests(unittest.TestCase):
    def setUp(self):
        app._smp_via.update(who='', missed=0.0)
        p = patch.object(app, 'get_settings', return_value={'ps5_ftp': '127.0.0.1:2121'})
        p.start()
        self.addCleanup(p.stop)

    def use(self, kraken_srv=None, recv_srv=None):
        for name, s in (('KRAKEN_PORT', kraken_srv), ('RECV_PORT', recv_srv)):
            if s:
                self.addCleanup(s.shutdown)
            p = patch.object(app, name, s.server_address[1] if s else 1)  # port 1: nothing answers
            p.start()
            self.addCleanup(p.stop)

    def test_kraken_mount_answers_the_shadowmount_calls(self):
        self.use(server(kraken))
        self.assertEqual(app.smp('/api/v1/version')['kraken_mount_version'], '0.6.3')
        self.assertEqual(app.smp('/api/v1/games')['games'][0]['name'], 'Game A')
        self.assertEqual(app.smp_who(), 'Kraken Mount')
        with self.assertRaises(ValueError) as e:
            app.smp('/api/v1/games/move', {'title_id': 'PPSA00001'})
        self.assertIn('only ShadowMountPlus', str(e.exception))
        with self.assertRaises(ValueError) as e:
            app.smp('/api/v1/games/uninstall', {'title_id': 'PPSA00009'})
        self.assertEqual(str(e.exception), 'Kraken Mount: a game is running')

    def test_without_kraken_mount_shadowmountplus_is_reached_through_pkg_receiver(self):
        seen = []
        self.use(None, server(lambda path, body: seen.append(path) or (200, {'status': 0, 'shadowmount_version': '1.6'})))
        self.assertEqual(app.smp('/api/v1/version')['shadowmount_version'], '1.6')
        self.assertEqual((app.smp_who(), seen), ('ShadowMountPlus', ['/api/smp?route=/api/v1/version']))
        self.assertGreater(app._smp_via['missed'], 0)  # Kraken Mount is not asked again for a minute

    def test_nothing_answering_names_both(self):
        self.use()
        with self.assertRaises(ValueError) as e:
            app.smp('/api/v1/version')
        self.assertIn('Kraken Mount', str(e.exception))
        self.assertIn('pkg-receiver', str(e.exception))


if __name__ == '__main__':
    unittest.main()
