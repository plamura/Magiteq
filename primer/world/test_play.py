"""Playable garden integration tests against the persistent transaction API."""
import os
import tempfile
import unittest

from world import World, WorldError


class PlayTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.path = os.path.join(self.tmp.name, 'play.db')
        self.w = World(self.path)
        self.w.create('test')
        self.child = self.w.start_session('test', 'child')
        self.lumi = self.w.start_session('test', 'lumi')
        self.wizard = self.w.start_session('test', 'wizard')
        self.count = 0

    def tearDown(self):
        self.w.close()
        self.tmp.cleanup()

    def revision(self):
        return self.w.inspect('test', self.child, 'garden')['revision']

    def cmd(self, actor, action, **args):
        self.count += 1
        return self.w.command('test', actor, str(self.count), self.revision(), action, **args)

    def place(self, actor=None, **overrides):
        args = dict(room='garden', name='Our first piece', piece='block', color='blue', x=0, y=0)
        args.update(overrides)
        return self.cmd(actor or self.child, 'place_piece', **args)['id']

    def obj(self, oid):
        return next(o for o in self.w.inspect('test', self.child, 'garden')['objects'] if o['id'] == oid)

    def test_movement_preserves_ownership_and_requires_edit_permission(self):
        oid = self.place()
        with self.assertRaisesRegex(WorldError, 'edit_denied'):
            self.cmd(self.lumi, 'position', id=oid, x=2, y=1)
        self.cmd(self.child, 'allow_edit', id=oid, guest=self.lumi)
        self.cmd(self.lumi, 'position', id=oid, x=7, y=4)
        self.assertEqual((self.obj(oid)['x'], self.obj(oid)['y']), (7, 4))
        self.assertEqual(self.obj(oid)['owner'], 'child')
        lumi_piece = self.place(actor=self.lumi, piece='stone')
        with self.assertRaisesRegex(WorldError, 'edit_denied'):
            self.cmd(self.child, 'position', id=lumi_piece, x=1, y=1)

    def test_protected_and_private_pieces_cannot_be_moved_by_editor(self):
        oid = self.place()
        self.cmd(self.child, 'allow_edit', id=oid, guest=self.lumi)
        self.cmd(self.child, 'protect', id=oid, value=True)
        with self.assertRaisesRegex(WorldError, 'edit_denied'):
            self.cmd(self.lumi, 'position', id=oid, x=2, y=1)
        self.cmd(self.child, 'position', id=oid, x=1, y=1)
        self.cmd(self.child, 'protect', id=oid, value=False)
        self.cmd(self.child, 'private', id=oid, value=True)
        with self.assertRaisesRegex(WorldError, 'object_unavailable'):
            self.cmd(self.lumi, 'position', id=oid, x=2, y=1)
        self.assertEqual(self.w.inspect('test', self.lumi, 'garden')['objects'], [])
        self.assertEqual(self.obj(oid)['x'], 1)

    def test_coordinates_rejected_without_mutation(self):
        oid = self.place()
        before = self.revision()
        for axis, bad in [('x', -1), ('x', 8), ('y', -1), ('y', 5), ('x', True), ('y', 1.0), ('x', '2'), ('y', None)]:
            coords = dict(x=0, y=0)
            coords[axis] = bad
            with self.subTest(axis=axis, bad=bad):
                with self.assertRaisesRegex(WorldError, 'invalid_position'):
                    self.cmd(self.child, 'position', id=oid, **coords)
                with self.assertRaisesRegex(WorldError, 'invalid_position'):
                    self.place(**coords)
        self.assertEqual(self.revision(), before)
        self.assertEqual((self.obj(oid)['x'], self.obj(oid)['y']), (0, 0))

    def test_pieces_growth_and_commitments_persist_on_reopen(self):
        oid = self.place(piece='plant', color='green', x=3, y=4)
        self.cmd(self.child, 'water', id=oid)
        self.cmd(self.child, 'protect', id=oid, value=True)
        self.w.close()
        self.w = World(self.path)
        obj = self.obj(oid)
        self.assertEqual((obj['piece'], obj['color'], obj['growth'], obj['x'], obj['y']), ('plant', 'green', 1, 3, 4))
        self.assertTrue(obj['protected'])

    def test_watering_permissions_types_and_capped_growth(self):
        oid = self.place(piece='plant')
        with self.assertRaisesRegex(WorldError, 'edit_denied'):
            self.cmd(self.lumi, 'water', id=oid)
        self.cmd(self.child, 'allow_edit', id=oid, guest=self.lumi)
        for _ in range(5):
            self.cmd(self.lumi, 'water', id=oid)
        self.assertEqual(self.obj(oid)['growth'], 3)
        block = self.place()
        with self.assertRaisesRegex(WorldError, 'plant_required'):
            self.cmd(self.child, 'water', id=block)

    def test_idempotent_placement_position_and_watering(self):
        args = dict(room='garden', name='A fern', piece='plant', color='green', x=2, y=3)
        first = self.w.command('test', self.child, 'place-retry', 0, 'place_piece', **args)
        self.assertEqual(first, self.w.command('test', self.child, 'place-retry', 0, 'place_piece', **args))
        oid = first['id']
        moved = self.w.command('test', self.child, 'move-retry', 1, 'position', id=oid, x=5, y=1)
        self.assertEqual(moved, self.w.command('test', self.child, 'move-retry', 1, 'position', id=oid, x=5, y=1))
        watered = self.w.command('test', self.child, 'water-retry', 2, 'water', id=oid)
        self.assertEqual(watered, self.w.command('test', self.child, 'water-retry', 2, 'water', id=oid))
        self.assertEqual(self.obj(oid)['growth'], 1)
        self.assertEqual(len(self.w.inspect('test', self.child, 'garden')['objects']), 1)
        self.assertEqual(self.revision(), 3)

    def test_capacity_overlap_and_move_back_cannot_bypass_limit(self):
        parked = self.place()
        self.cmd(self.child, 'move', id=parked, room='child_house')
        for _ in range(80):
            self.place()
        with self.assertRaisesRegex(WorldError, 'piece_limit'):
            self.place()
        with self.assertRaisesRegex(WorldError, 'piece_limit'):
            self.cmd(self.child, 'move', id=parked, room='garden')
        objects = self.w.inspect('test', self.child, 'garden')['objects']
        self.assertEqual(len(objects), 80)
        self.cmd(self.child, 'remove', id=objects[0]['id'])
        self.cmd(self.child, 'move', id=parked, room='garden')
        self.assertEqual(len(self.w.inspect('test', self.child, 'garden')['objects']), 80)

    def test_legacy_records_remain_unchanged_and_cannot_be_positioned(self):
        oid = self.cmd(self.child, 'place', room='garden', name='A keepsake')['id']
        before = self.obj(oid)
        self.assertNotIn('piece', before)
        with self.assertRaisesRegex(WorldError, 'piece_required'):
            self.cmd(self.child, 'position', id=oid, x=1, y=1)
        self.assertEqual(self.obj(oid), before)

    def test_creation_enums_rooms_and_wizard_restriction(self):
        for key, value, error in [('piece', 'tree', 'invalid_piece'), ('piece', [], 'invalid_piece'), ('color', 'red', 'invalid_color')]:
            with self.assertRaisesRegex(WorldError, error):
                self.place(**{key: value})
        with self.assertRaisesRegex(WorldError, 'garden_required'):
            self.place(room='child_house')
        self.cmd(self.child, 'invite', room='garden', guest=self.wizard)
        with self.assertRaisesRegex(WorldError, 'owner_required'):
            self.place(actor=self.wizard)
        oid = self.place()
        self.cmd(self.child, 'move', id=oid, room='child_house')
        with self.assertRaisesRegex(WorldError, 'garden_required'):
            self.cmd(self.child, 'position', id=oid, x=2, y=2)


if __name__ == '__main__':
    unittest.main()
