import os
import tempfile
import unittest
from world import World, WorldError


class WorldTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.path = os.path.join(self.tmp.name, 'test.db')
        self.now = 1000
        self.w = World(self.path, clock=lambda: self.now)
        self.w.create('family-a')
        self.c = self.w.start_session('family-a', 'child')
        self.l = self.w.start_session('family-a', 'lumi')
        self.z = self.w.start_session('family-a', 'wizard')
        self.count = 0

    def tearDown(self):
        self.w.close()
        self.tmp.cleanup()

    def cmd(self, token, action, **args):
        with self.w.transaction('family-a') as s:
            rev = s['revision']
        self.count += 1
        return self.w.command('family-a', token, str(self.count), rev, action, **args)

    def test_houses_are_separate_and_visits_expire(self):
        with self.assertRaisesRegex(WorldError, 'invitation_required'):
            self.w.inspect('family-a', self.l, 'child_house')
        self.cmd(self.c, 'invite', room='child_house', guest=self.l)
        self.w.inspect('family-a', self.l, 'child_house')
        with self.assertRaises(WorldError):
            self.w.inspect('family-a', self.c, 'lumi_house')
        self.w.end_session('family-a', self.c)
        with self.assertRaises(WorldError):
            self.w.inspect('family-a', self.l, 'child_house')

    def test_private_objects_stay_private_during_visit(self):
        obj = self.cmd(self.c, 'place', room='child_house', name='A private drawing')['id']
        self.cmd(self.c, 'private', id=obj, value=True)
        self.cmd(self.c, 'invite', room='child_house', guest=self.l)
        self.assertEqual(self.w.inspect('family-a', self.l, 'child_house')['objects'], [])
        with self.assertRaisesRegex(WorldError, 'object_unavailable'):
            self.cmd(self.l, 'rename', id=obj, name='Changed')

    def test_invitation_is_not_edit_permission(self):
        obj = self.cmd(self.c, 'place', room='child_house', name='My bridge')['id']
        self.cmd(self.c, 'invite', room='child_house', guest=self.l)
        with self.assertRaisesRegex(WorldError, 'edit_denied'):
            self.cmd(self.l, 'rename', id=obj, name='New bridge')
        self.cmd(self.c, 'allow_edit', id=obj, guest=self.l)
        self.cmd(self.l, 'rename', id=obj, name='Our bridge')
        self.cmd(self.c, 'revoke', room='child_house', guest=self.l)
        self.cmd(self.c, 'invite', room='child_house', guest=self.l)
        with self.assertRaisesRegex(WorldError, 'edit_denied'):
            self.cmd(self.l, 'rename', id=obj, name='Again')

    def test_protection_survives_restart(self):
        obj = self.cmd(self.c, 'place', room='garden', name='Unfinished roof')['id']
        self.cmd(self.c, 'allow_edit', id=obj, guest=self.l)
        self.cmd(self.c, 'protect', id=obj, value=True)
        self.w.close()
        self.w = World(self.path, clock=lambda: self.now)
        with self.assertRaisesRegex(WorldError, 'edit_denied'):
            self.cmd(self.l, 'rename', id=obj, name='Finished roof')
        self.assertEqual(self.w.inspect('family-a', self.c, 'garden')['objects'][0]['name'], 'Unfinished roof')

    def test_wizard_requires_summons_and_gets_only_shared_memory(self):
        with self.assertRaises(WorldError):
            self.w.inspect('family-a', self.z, 'garden')
        secret = self.cmd(self.c, 'remember', text='Private synthetic note')['id']
        bridge = self.cmd(self.c, 'remember', text='Our bridge needs a support')['id']
        self.cmd(self.c, 'invite', room='garden', guest=self.z)
        self.assertEqual(self.w.recall('family-a', self.z), [])
        self.cmd(self.c, 'share_memory', id=bridge, guest=self.z)
        self.assertEqual([m['id'] for m in self.w.recall('family-a', self.z)], [bridge])
        self.cmd(self.c, 'revoke', room='garden', guest=self.z)
        self.assertEqual(self.w.recall('family-a', self.z), [])
        self.assertIn(secret, [m['id'] for m in self.w.recall('family-a', self.c)])

    def test_forgetting_erases_shared_recall_and_does_not_erase_objects(self):
        self.cmd(self.c, 'place', room='child_house', name='Keepsake')
        mid = self.cmd(self.c, 'remember', text='A sensitive fictional memory')['id']
        self.cmd(self.c, 'share_memory', id=mid, guest=self.l)
        self.cmd(self.c, 'forget', id=mid)
        self.assertEqual(self.w.recall('family-a', self.l), [])
        self.assertEqual(len(self.w.inspect('family-a', self.c, 'child_house')['objects']), 1)
        with self.w.transaction('family-a') as s:
            self.assertNotIn('A sensitive fictional memory', str(s))

    def test_idempotency_and_conflicts(self):
        first = self.w.command('family-a', self.c, 'same', 0, 'place', room='garden', name='Tree')
        replay = self.w.command('family-a', self.c, 'same', 0, 'place', room='garden', name='Tree')
        self.assertEqual(first, replay)
        with self.assertRaisesRegex(WorldError, 'request_id_reused'):
            self.w.command('family-a', self.c, 'same', 0, 'place', room='garden', name='Pond')
        with self.assertRaisesRegex(WorldError, 'revision_conflict'):
            self.w.command('family-a', self.c, 'other', 0, 'place', room='garden', name='Pond')
        self.assertEqual(len(self.w.inspect('family-a', self.c, 'garden')['objects']), 1)

    def test_cross_world_tokens_are_rejected(self):
        self.w.create('family-b')
        with self.assertRaisesRegex(WorldError, 'session_expired'):
            self.w.inspect('family-b', self.c, 'garden')

    def test_expired_host_ends_invitation_even_with_live_guest(self):
        self.now += 60
        guest = self.w.start_session('family-a', 'lumi')
        self.cmd(self.c, 'invite', room='child_house', guest=guest)
        self.now = 4601
        with self.assertRaisesRegex(WorldError, 'invitation_required'):
            self.w.inspect('family-a', guest, 'child_house')

    def test_failed_commands_do_not_leave_events_or_partial_changes(self):
        before = self.w.inspect('family-a', self.c, 'garden')['revision']
        with self.assertRaises(WorldError):
            self.cmd(self.c, 'place', room='garden', name='')
        self.assertEqual(self.w.inspect('family-a', self.c, 'garden')['revision'], before)
        with self.w.transaction('family-a') as s:
            self.assertEqual(s['events'], [])

    def test_revocation_from_second_owner_session_withdraws_sharing(self):
        c2 = self.w.start_session('family-a', 'child')
        mid = self.cmd(self.c, 'remember', text='Only for this visit')['id']
        obj = self.cmd(self.c, 'place', room='child_house', name='A drawing')['id']
        self.cmd(self.c, 'invite', room='child_house', guest=self.l)
        self.cmd(self.c, 'share_memory', id=mid, guest=self.l)
        self.cmd(self.c, 'allow_edit', id=obj, guest=self.l)
        self.cmd(c2, 'revoke', room='child_house', guest=self.l)
        self.assertEqual(self.w.recall('family-a', self.l), [])
        self.cmd(c2, 'invite', room='child_house', guest=self.l)
        with self.assertRaisesRegex(WorldError, 'edit_denied'):
            self.cmd(self.l, 'rename', id=obj, name='Still editing')

    def test_guest_cannot_take_an_object_into_their_own_house(self):
        obj = self.cmd(self.c, 'place', room='garden', name='My bridge')['id']
        self.cmd(self.c, 'allow_edit', id=obj, guest=self.l)
        with self.assertRaisesRegex(WorldError, 'owner_required'):
            self.cmd(self.l, 'move', id=obj, room='lumi_house')
        self.assertEqual(self.w.inspect('family-a', self.c, 'garden')['objects'][0]['id'], obj)


if __name__ == '__main__':
    unittest.main()
