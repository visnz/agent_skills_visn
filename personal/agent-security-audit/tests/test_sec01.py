import json, subprocess, sys, uuid, unittest, hashlib
from pathlib import Path

class Checks(unittest.TestCase):
    def setUp(self):
        base=Path.cwd()/('sec01-test-'+uuid.uuid4().hex)
        base.mkdir()
        self.addCleanup(base.rmdir)
        self.root=base/'sample'
        self.root.mkdir()
        self.addCleanup(self.root.rmdir)
        for name in ('SKILL.md','package-lock.json','alias','extra.py'):
            self.addCleanup((self.root/name).unlink,missing_ok=True)
        self.entry=self.root/'SKILL.md'
        self.entry.write_bytes(b'example')
        self.lock=self.root/'package-lock.json'
        self.lock.write_bytes(b'{}')
        self.m=base/'manifest.json'
        self.addCleanup(self.m.unlink,missing_ok=True)
        self.obj=dict(schema_version=1,source=dict(repository='https://example.org/test/repo',commit='a'*40),
            skills=[dict(name='sample',entrypoint='skills/sample/SKILL.md',files={
            'skills/sample/'+p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in (self.entry,self.lock)})])
        self.save()
    def save(self):
        self.m.write_text(json.dumps(self.obj),encoding='utf8')
    def check(self,n):
        r=subprocess.run([sys.executable,'-I','-B',str(Path(__file__).resolve().parents[1]/'scripts'/'sec01.py'),
            '--root',str(self.root),'--manifest',str(self.m),'--name','sample'],capture_output=True)
        self.assertEqual(r.returncode,n,r.stderr)
        data=json.loads(r.stdout)
        self.assertFalse(data['execution_authorized'])
        self.assertEqual(r.stderr.count(b'[SEC-01]'),2)
        self.assertTrue(data['notice']['relay_to_user'])
        self.assertEqual(data['notice']['event'],data['integrity'])
        self.assertEqual(data['notice']['rule'],'SEC-01')
        return data
    def test_same(self):
        self.assertEqual(self.check(0)['security'],'pending_review')
    def test_lock(self):
        self.lock.write_bytes(b'new')
        self.assertEqual(self.check(1)['modified'],['package-lock.json'])
    def test_missing(self):
        self.lock.unlink()
        self.assertEqual(self.check(1)['missing'],['package-lock.json'])
    def test_extra(self):
        (self.root/'extra.py').write_text('raise Exception()',encoding='utf8')
        self.assertEqual(self.check(1)['added'],['extra.py'])
    def test_entry(self):
        self.entry.unlink()
        self.assertEqual(self.check(2)['error'],'missing SKILL.md')
    def test_pin(self):
        self.obj['source']['commit']='main'
        self.save()
        self.check(2)
    def test_path(self):
        self.obj['skills'][0]['files']['skills/sample/../out']='a'*64
        self.save()
        self.check(2)
    def test_hardlink(self):
        (self.root/'alias').hardlink_to(self.entry)
        self.check(2)
    def test_duplicate(self):
        self.m.write_text('{"schema_version":1,"schema_version":1}',encoding='utf8')
        self.check(2)
# Additional integration tests
    def test_identity(self):
        a=self.check(0)
        self.entry.write_bytes(b'changed')
        b=self.check(1)
        self.assertEqual(a['candidate_id'],b['candidate_id'])
        self.assertNotEqual(a['tree_sha256'],b['tree_sha256'])
        self.obj['source']['commit']='b'*40
        self.save()
        self.assertNotEqual(a['candidate_id'],self.check(1)['candidate_id'])
    def test_pyc(self):
        (self.root/'extra.py').write_bytes(b'')
        self.assertEqual(self.check(1)['review_first'],['extra.py','package-lock.json'])
        self.addCleanup((self.root/'local.pyc').unlink,missing_ok=True)
        (self.root/'local.pyc').write_bytes(b'opaque')
        self.assertIn('local.pyc',self.check(1)['review_first'])
    def test_untrusted_manifest(self):
        self.m=self.root/'extra.py'
        self.save()
        self.check(2)
    def test_ambiguous(self):
        self.obj['skills']*=2
        self.save()
        self.check(2)
    def test_unsafe_url(self):
        self.obj['source']['repository']='https://example.invalid/name?token=placeholder'
        self.save()
        self.check(2)
    def test_schema(self):
        self.obj['schema_version']=True
        self.save()
        self.check(2)
    def test_templates(self):
        root=Path(__file__).resolve().parents[1]
        for rel in ('references/handoff.json','registry/record.template.json'):
            data=json.loads((root/rel).read_text(encoding='utf8'))
            self.assertIsNone(data.get('security',data)['record_id'])
            self.assertEqual(data.get('security',data)['decision'],'只读待核')

    def test_user_notice_coverage(self):
        s=(Path(__file__).resolve().parents[1]/'SKILL.md').read_text(encoding='utf8')
        for word in ('安全审计回执','只读待核','限定隔离试用','限定放行','阻断','撤销','复用','恢复','执行失败','已验证成功'):
            self.assertIn(word,s.split('## 用户的安全偏好')[0])
if __name__=='__main__':
    unittest.main()
