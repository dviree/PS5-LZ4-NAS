import io
import json
import sys
import unittest
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / 'nas-lz4'))
import ps5lz4 as app  # noqa: E402


class Answer(io.BytesIO):
    def __enter__(self):
        return self

    def __exit__(self, *a):
        return False


class UninstallTests(unittest.TestCase):
    def test_the_list_has_updates_dlc_and_names_from_the_nas_packages(self):
        inst = {'apps': {
            'PPSA00001': {'id': 'PPSA00001', 'ver': '01.018.001', 'patch': True, 'name': '', 'base': '01.000.000',
                          'patch_ver': '01.018.001', 'dlc': ['ADDON00000001']},
            'CUSA00002': {'id': 'CUSA00002', 'ver': '01.00', 'patch': False},
            'PPSA00003': {'id': 'PPSA00003', 'ver': '', 'from': 'ShadowMount'},
            'PKGS12800': {'id': 'PKGS12800', 'ver': ''}},
            'dlc': {'CUSA00002': {'ADDON00000002'}}, 'sources': ['pkg-receiver', 'FTP']}
        pkgs = [{'title_id': 'PPSA00001', 'category': 'Game', 'name': 'Game A'},
                {'title_id': 'PPSA00001', 'category': 'DLC', 'name': 'Game A Expansion',
                 'content_id': 'EP0000-PPSA00001_00-ADDON00000001'}]
        with patch.object(app, 'ps5_installed', return_value=inst), patch.object(app, 'scan_pkgs', return_value=pkgs):
            games = {g['id']: g for g in app.ps5_uninstall_list()['games']}
        self.assertEqual(sorted(games), ['CUSA00002', 'PPSA00001', 'PPSA00003'])
        a = games['PPSA00001']
        self.assertEqual((a['name'], a['base'], a['patch'], a['patch_ver'], a['rich']), ('Game A', '01.000.000', True, '01.018.001', True))
        self.assertEqual(a['dlc'], [{'label': 'ADDON00000001', 'name': 'Game A Expansion'}])
        self.assertEqual(games['CUSA00002']['dlc'], [{'label': 'ADDON00000002', 'name': ''}])  # FTP list, older receiver
        self.assertFalse(games['CUSA00002']['rich'])
        self.assertEqual(games['PPSA00003']['from'], 'ShadowMount')

    def test_each_kind_of_uninstall_calls_its_own_route(self):
        seen = []

        def opener(req, timeout=0):
            seen.append(req.full_url)
            return Answer(json.dumps({'ok': True, 'rc': '0x00000000'}).encode())
        with patch.object(app, 'get_settings', return_value={'ps5_ftp': '10.0.0.5:2121'}), \
                patch('urllib.request.urlopen', opener):
            app.ps5_uninstall('ppsa00001')
            app.ps5_uninstall('PPSA00001', 'patch')
            app.ps5_uninstall('PPSA00001', 'dlc', 'ADDON00000001')
            for bad in (('PPSA00001', 'dlc', '../x'), ('PPSA00001', 'dlc', ''), ('PPSA0001', 'game', ''), ('PPSA00001', 'saves', '')):
                with self.assertRaises(ValueError):
                    app.ps5_uninstall(*bad)
        self.assertEqual([u.split(':12800')[1] for u in seen], [
            '/api/uninstall?tid=PPSA00001', '/api/uninstall-patch?tid=PPSA00001',
            '/api/uninstall-addcont?tid=PPSA00001&label=ADDON00000001'])

    def test_an_older_receiver_or_a_refusal_is_an_error(self):
        for body, msg in ((b'error:not found', 'does not answer'), (b'{"build":"x"}', 'older than Glass build 10'),
                          (b'{"ok":false,"error":"no patch uninstall function in AppInstUtil"}', 'no patch uninstall')):
            with patch.object(app, 'get_settings', return_value={'ps5_ftp': '10.0.0.5'}), \
                    patch('urllib.request.urlopen', lambda req, timeout=0, b=body: Answer(b)):
                with self.assertRaises(ValueError) as e:
                    app.ps5_uninstall('PPSA00001', 'patch')
                self.assertIn(msg, str(e.exception))


if __name__ == '__main__':
    unittest.main()
