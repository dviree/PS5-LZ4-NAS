import json
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / 'nas-lz4'))
import ps5lz4 as app  # noqa: E402


def backup(root: Path, stamp: str, tid: str) -> None:
    (root / stamp).mkdir(parents=True)
    (root / stamp / 'manifest.json').write_text(json.dumps(
        {'created': stamp, 'titles': {tid: {'title_id': tid, 'bytes': 10}}}))


class SaveFolderTests(unittest.TestCase):
    def test_backups_go_to_the_save_folder_and_older_ones_stay_listed(self):
        with tempfile.TemporaryDirectory() as t:
            new, old = Path(t) / 'ps5-saves', Path(t) / 'state' / 'saves'
            backup(new, '2026-12-04_120000', 'PPSA00001')
            backup(old, '2026-11-01_120000', 'PPSA00002')
            (new / 'not-a-backup').mkdir()
            with patch.object(app, 'SAVES', new), patch.object(app, 'OLD_SAVES', old):
                self.assertEqual([b['backup'] for b in app.saves_list()], ['2026-12-04_120000', '2026-11-01_120000'])
                self.assertEqual(app.saves_backup_dir('2026-11-01_120000'), old / '2026-11-01_120000')
                self.assertEqual(app.saves_backup_dir('2026-12-04_120000'), new / '2026-12-04_120000')
                with self.assertRaises(ValueError):
                    app.saves_backup_dir('../state')

    def test_without_a_save_folder_state_saves_is_used_once(self):
        with tempfile.TemporaryDirectory() as t:
            old = Path(t) / 'saves'
            backup(old, '2026-11-01_120000', 'PPSA00002')
            with patch.object(app, 'SAVES', old), patch.object(app, 'OLD_SAVES', old):
                self.assertEqual(app.save_roots(), [old])
                self.assertEqual(len(app.saves_list()), 1)


if __name__ == '__main__':
    unittest.main()
