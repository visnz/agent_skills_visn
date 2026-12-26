"""Anonymous integration tests through the command parser. Never read live state."""
from copy import deepcopy
import io
import json
import os
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]/'scripts'))
import experience as cli
import experience_policy as policy


class PolicyTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.base = Path(temp.name).resolve()
        self.home = self.base/'private'
        env = patch.dict(os.environ, VISN_BLENDER_STATE=str(self.home), VISN_BLENDER_RAG='')
        env.start()
        self.addCleanup(env.stop)
        mock = patch.object(cli,'original',return_value={'hits':[],'skipped':{}})
        self.lookup = mock.start()
        self.addCleanup(mock.stop)
        self.draft = dict(format='visual-project-policy/07',mode='draft_only',
                          projects=[dict(id=p,grade='standard',scope='personal',surprise=False)
                                    for p in ('X10','X20')],
                          boundaries=policy.BOUNDARIES.copy(),
                          exceptions=[dict(policy.IMAGE_ONLY,asset='tile',project='X10',sha256='a'*64)])
        self.file = self.base/'scope.json'
        self.a = ('--local-project','X10')
        self.b = ('--local-project','X20')
        self.task = ('--thread','t99','--task','rig-xx')
        self.find = ('find','rig','掌心朝向翻转')
        self.import_doc(self.draft,0)

    def call(self,*args,body=None):
        stream = io.TextIOWrapper(io.BytesIO(json.dumps(body).encode()))
        with stream, patch.object(sys,'stdin',stream),patch.object(sys,'argv',['experience',*args]):
            return cli.main()

    def import_doc(self,doc,rev,*options):
        self.file.write_text(json.dumps(doc),encoding='utf-8')
        return self.call('policy','import','--file',str(self.file),'--rev',str(rev),*options)

    def record(self,*extra):
        self.call('begin','rig','掌心朝向翻转',*self.task,*self.a,*extra)
        self.call('record','deliver',*self.task,*self.a,*extra,'--rev','0',
                  body=dict(version='v1',observed='掌心朝向翻转'))
        self.call('record','partial',*self.task,*self.a,*extra,'--rev','1',
                  body=dict(version='v1',scope='掌面',feedback='掌心朝向翻转已修正'))

    def private(self,*context):
        return self.call(*self.find,*context)['personal']

    def test_no_context_no_leak(self):
        self.record()
        self.assertEqual(self.private(),[])
        self.assertTrue(self.private(*self.b))
        self.assertTrue(self.private(*self.a))
        for opt in ((), self.b):
            for cmd in [('show',),('switch','--rev','2'),('record','cancel','--rev','2'),
                        ('begin','rig','掌心朝向翻转')]:
                with self.assertRaises(ValueError):
                    self.call(*cmd,*self.task,*opt,body=dict(feedback='取消'))
        self.assertFalse(self.call('pending','--thread','t99',*self.b))
        self.assertTrue(self.call('switch',*self.task,*self.a,'--rev','2')['ask'])
        self.assertFalse(self.call('switch',*self.task,*self.a,'--rev','3')['ask'])

    def test_closed_before_lookup(self):
        self.lookup.side_effect=AssertionError
        with patch.object(cli,'rows',side_effect=AssertionError),patch.object(cli,'catalog',side_effect=AssertionError):
            for extra in [('--item','tile'),('--source','company'),
                          ('--source','cloud'),('--flag',)]:
                with self.assertRaises(ValueError):
                    self.call(*self.find,*self.a,*extra)
            with self.assertRaises(ValueError):
                self.call(*self.find,'--local-project','../invalid')
            with self.assertRaises(ValueError):
                self.call('read','W2',*self.a,'--item','tile')
        self.lookup.assert_not_called()

    def test_ordinary_project_with_no_setup_or_provenance(self):
        with patch.dict(os.environ,VISN_BLENDER_STATE=str(self.base/'empty')):
            home = self.base/'empty'
            self.assertEqual(self.private(*self.a,'--source','unknown'),[])
            self.assertFalse(home.exists())
            self.record()
            self.assertTrue(self.private(*self.a))
            self.assertFalse(self.private(*self.b))
            self.assertTrue(self.call('show',*self.task,*self.a))
            self.assertEqual(self.call('policy','status',*self.a)['policy_rev'],0)
            self.assertFalse((home/'project-policy.json').exists())
            self.call('policy','lock',*self.a,'--rev','0')
            self.assertEqual(self.call('policy','check',*self.a,'--dest','git')['decision'],'blocked')
            self.call('policy','delivered',*self.a,'--rev','1','--confirmed')
            self.assertEqual(self.call('policy','check',*self.a,'--dest','git')['decision'],'candidate')
            self.assertFalse(policy.load(policy.policy_file())['draft']['projects'])

    def test_new_project_does_not_expand_existing_settings(self):
        path = policy.policy_file()
        before = path.read_bytes()
        x=('--local-project','X77')
        self.assertFalse(self.call('policy','status',*x)['project']['surprise'])
        self.call('begin','rig','站直',*x,*self.task)
        self.assertEqual(path.read_bytes(),before)
        for opt in (self.a, x):
            with self.assertRaises(ValueError):
                self.call(*self.find,*opt,'--item','tile','--source','unknown')

    def test_draft_never_unlocks_or_loses_exceptions(self):
        self.call('policy','lock',*self.a,'--rev','1')
        with self.assertRaises(ValueError):
            self.import_doc(self.draft,2,'--confirmed')
        with self.assertRaises(ValueError):
            self.call('policy','delivered',*self.a,'--rev','2')
        with self.assertRaises(ValueError):
            self.call('policy','delivered',*self.a,'--rev','1','--confirmed')
        self.call('policy','delivered',*self.a,'--rev','2','--confirmed')
        for k,v in [('exceptions',[]),('projects',self.draft['projects'][:1]),
                    ('boundaries',dict(policy.BOUNDARIES,retroactive_release=True))]:
            with self.assertRaises(ValueError):
                self.import_doc(dict(self.draft,**{k:v}),3,'--confirmed')
        self.assertEqual(self.call('policy','status')['policy_rev'],3)

    def test_policy_changes_hide_earlier_evidence(self):
        self.record('--item','sample')
        edited = deepcopy(self.draft)
        edited['projects'][0]['grade']='off'
        self.import_doc(edited,1)
        self.assertFalse(self.private(*self.b))
        with self.assertRaises(ValueError):
            self.private(*self.a)
        with self.assertRaises(ValueError):
            self.import_doc(self.draft,2)
        updated=deepcopy(self.draft)
        updated['exceptions'].append(dict(policy.IMAGE_ONLY,asset='sample',project='X10',sha256='b'*64))
        self.import_doc(updated,2,'--confirmed')
        self.assertFalse(self.private(*self.a))
        self.assertFalse(self.private(*self.b))
        with self.assertRaises(ValueError):
            self.call('show',*self.task,*self.a,'--item','sample')

    def test_protected_task_never_backfills(self):
        self.call('policy','lock',*self.a,'--rev','1')
        self.record()
        self.assertTrue(self.private(*self.a))
        self.assertFalse(self.private(*self.b))
        self.assertEqual(self.call('policy','check',*self.a,'--dest','git')['decision'],'blocked')
        self.assertEqual(self.call('switch',*self.a,*self.task,'--rev','2'),dict(ask=True,rev=3))
        self.call('policy','delivered',*self.a,'--rev','2','--confirmed')
        self.assertEqual(self.call('policy','check',*self.a,'--dest','git')['decision'],'candidate')
        self.assertEqual(self.call('policy','check',*self.a,'--dest','git',*self.task)['decision'],'blocked')
        self.assertFalse(self.private(*self.b))
        self.assertTrue(self.private(*self.a))

    def test_no_legacy_fallback_or_state_in_git(self):
        self.record()
        name=next(self.home.glob('b.*.json'))
        row=json.loads(name.read_text(encoding='utf-8'))
        for field in ('project','item','sealed'):
            row.pop(field)
        name.write_text(json.dumps(row),encoding='utf-8')
        self.assertFalse(self.private(*self.a))
        self.assertFalse(self.private(*self.b))
        self.assertFalse(self.call('pending','--thread','t99',*self.a))
        (self.base/'.git').mkdir()
        with self.assertRaises(ValueError):
            self.call('policy','status')

    def test_bad_policy_and_wrong_context_fail_closed(self):
        for raw in ['{}','{','{"rev":1,"rev":0}']:
            (self.home/'project-policy.json').write_text(raw,encoding='utf-8')
            with self.assertRaises(ValueError):
                self.private(*self.a)
        self.lookup.assert_not_called()


if __name__ == '__main__':
    unittest.main()
