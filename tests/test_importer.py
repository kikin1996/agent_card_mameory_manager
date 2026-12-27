import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from importer import plan_import, copy_verified, digest


class ImportTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        self.card = self.root / 'card'
        self.card.mkdir()
        self.destination = self.root / 'videos'

    def request(self, kind='camera'):
        return dict(name='Byt Vinohrady', date='2026-11-11', cards=[dict(path=str(self.card), kind=kind)])

    def test_drone_split_and_unknown_files(self):
        (self.card / 'DJI_01.DNG').write_bytes(b'photo')
        (self.card / 'DJI_01.MP4').write_bytes(b'video')
        (self.card / 'DJI_01.SRT').write_bytes(b'subtitle')
        (self.card / 'DJI_01.LRF').write_bytes(b'drone companion')
        (self.card / 'notes.txt').write_text('unknown')
        plan = plan_import(self.request('drone'), self.destination)
        self.assertTrue(plan['missing_drive'])
        self.assertEqual(len(plan['ignored']), 1)
        self.assertEqual(sum(f['kind'] == 'photo' for f in plan['files']), 1)
        self.assertEqual(sum(f['kind'] == 'video' for f in plan['files']), 3)
        self.assertTrue(all('z dronu' in f['target'] for f in plan['files']))
        self.assertTrue(all('11/Byt Vinohrady/' in f['target'] for f in plan['files']))

    def test_copy_duplicates_collision_and_source_retention(self):
        source = self.card / 'clip.MOV'
        source.write_bytes(b'original video')
        item = plan_import(self.request(), self.destination)['files'][0]
        target, result = copy_verified(item)
        self.assertEqual(result, 'copied')
        self.assertEqual(digest(source), digest(target))
        self.assertEqual(copy_verified(item)[1], 'already_present')
        source.write_bytes(b'different video')
        item = plan_import(self.request(), self.destination)['files'][0]
        second, result = copy_verified(item)
        self.assertNotEqual(second, target)
        self.assertEqual(Path(target).read_bytes(), b'original video')
        self.assertEqual(source.read_bytes(), b'different video')
        self.assertEqual(copy_verified(item), (second, 'already_present'))
        self.assertFalse(list(Path(target).parent.glob('*.partial')))

    def test_changed_source_rejected(self):
        source = self.card / 'clip.mp4'
        source.write_bytes(b'first')
        item = plan_import(self.request(), self.destination)['files'][0]
        source.write_bytes(b'changed length')
        with self.assertRaises(ValueError):
            copy_verified(item)

    def test_invalid_inputs(self):
        (self.card / 'clip.mp4').write_bytes(b'clip')
        for changes in [dict(name='../outside'), dict(name=''), dict(date='2027-01-01'), dict(date='invalid'), dict(cards=[dict(path='', kind='camera')])]:
            data = self.request(); data.update(changes)
            with self.assertRaises(ValueError):
                plan_import(data, self.destination)
        data = self.request(); data['cards'] *= 2
        with self.assertRaises(ValueError):
            plan_import(data, self.destination)

    def test_photo_drive_branch(self):
        home = self.root / 'home'
        drive = home / 'Library/CloudStorage/GoogleDrive-test/My Drive/Realitní fotky'
        drive.mkdir(parents=True)
        (self.card / 'photo.CR3').write_bytes(b'raw photo')
        data = self.request(); data.update(drive=str(drive), drive_confirmed=True)
        with patch('pathlib.Path.home', return_value=home):
            plan = plan_import(data, self.destination)
        self.assertFalse(plan['missing_drive'])
        self.assertEqual(Path(plan['files'][0]['folder']), drive.resolve() / '11/Byt Vinohrady/fotky')
        with patch('importer.tempfile.mkstemp') as staging:
            with self.assertRaises(ValueError):
                copy_verified(plan['files'][0])
            staging.assert_not_called()
        self.assertFalse((drive / '11').exists())
        self.assertEqual((self.card / 'photo.CR3').read_bytes(), b'raw photo')
        self.assertFalse(self.destination.exists())

    def test_symlinks_not_followed(self):
        (self.card / 'clip.mp4').write_bytes(b'clip')
        (self.card / 'linked.mp4').symlink_to(self.card / 'clip.mp4')
        plan = plan_import(self.request(), self.destination)
        self.assertEqual(len(plan['files']), 1)

    def test_overlapping_source_destination(self):
        (self.card / 'clip.mp4').write_bytes(b'clip')
        with self.assertRaises(ValueError):
            plan_import(self.request(), self.card / 'output')

    def test_copy_failure_cleans_temp_keeps_source(self):
        source = self.card / 'clip.mp4'
        source.write_bytes(b'clip')
        item = plan_import(self.request(), self.destination)['files'][0]
        with patch('importer.os.fsync', side_effect=OSError('disk disconnected')):
            with self.assertRaises(OSError):
                copy_verified(item)
        self.assertTrue(source.exists())
        self.assertFalse(list(self.destination.rglob('*.partial')))
        self.assertFalse(list(self.destination.rglob('clip.mp4')))

if __name__ == '__main__':
    unittest.main()
