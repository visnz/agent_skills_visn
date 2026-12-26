"""Exercise the public Blender command with isolated local state and synthetic PNGs."""
from base64 import b64encode
from hashlib import sha256
import json
import os
from pathlib import Path
import struct
import subprocess
import sys
import tempfile
import unittest
import zlib

CLI = Path(__file__).resolve().parents[1] / 'scripts' / 'experience.py'


def png(rgb):
    def chunk(tag, body):
        return struct.pack('>I', len(body)) + tag + body + struct.pack('>I', zlib.crc32(tag + body))
    return (b'\x89PNG\r\n\x1a\n' + chunk(b'IHDR', struct.pack('>IIBBBBB', 1, 1, 8, 2, 0, 0, 0))
            + chunk(b'IDAT', zlib.compress(b'\0' + rgb)) + chunk(b'IEND', b''))


class VisualCli(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name).resolve()
        self.private = self.root / 'state'
        self.raw = png(b'abc')
        self.crop = png(b'xyz')
        self.draft = self.root / 'draft.json'
        rows = [('X81', 'standard', 'project'), ('X82', 'review', 'project'),
                ('X83', 'standard', 'personal')]
        doc = dict(format='visual-project-policy/07', mode='draft_only',
                   projects=[dict(id=k, grade=g, scope=s, surprise=False) for k,g,s in rows],
                   exceptions=[dict(asset='tile', project='X81', only='approved_png',
                                    sha256=sha256(self.crop).hexdigest(), text=False, ocr=False,
                                    caption=False, original=False, git=False, fallback='withhold')],
                   boundaries=dict(company='exclude', unclassified='withhold', cloud='separate_permission',
                                   github='never_auto_write', surprise_release='explicit_delivery_only',
                                   cross_project_during_surprise=False, recheck_at_use=True,
                                   retroactive_release=False))
        self.draft.write_text(json.dumps(doc), encoding='utf-8')
        out = self.cli('policy', 'import', '--rev', '0', '--file', self.draft)
        self.assertEqual(out['policy_rev'], 1)

    def cli(self, *args, blocked=False):
        env = dict(os.environ, VISN_BLENDER_STATE=str(self.private))
        env.pop('VISN_BLENDER_RAG', None)
        run = subprocess.run([sys.executable, '-B', '-X', 'utf8', CLI, *args], cwd=self.root, env=env,
                             capture_output=True, stdin=subprocess.DEVNULL, timeout=12)
        self.assertNotIn(b'Traceback', run.stderr)
        if blocked:
            self.assertEqual(run.returncode, 1, run.stderr)
            self.assertEqual(run.stdout, b'')
            self.assertNotIn(os.fsencode(self.root), run.stderr)
            return
        self.assertEqual(run.returncode, 0, run.stderr)
        self.assertFalse(run.stderr)
        return run.stdout if args[0] in ('image','report') else json.loads(run.stdout)

    def attach(self, key, data, blocked=False):
        source = self.root / 'sample.png'
        source.write_bytes(data)
        digest = () if key[-1] == 'tile' else ('--sha256', sha256(data).hexdigest())
        return self.cli('attach', *key, '--file', source, *digest, blocked=blocked)

    def test_original_and_local_scope(self):
        key = ('--local-project', 'X81', '--item', 'frame')
        self.attach(key, self.raw)
        self.assertEqual(self.cli('image', *key), self.raw)
        self.cli('image', '--local-project', 'X83', '--owner', 'X81', '--item', 'frame', blocked=True)
        self.assertEqual(self.cli('image', *key, '--source','unknown'), self.raw)
        for denied in (('--source', 'cloud'), ('--source', 'company'), ('--flag',)):
            self.cli('image', *key, *denied, blocked=True)
        self.attach(key, self.crop, blocked=True)
        self.assertEqual(self.cli('image', *key), self.raw)

    def test_unlisted_project_first_receipt_and_explicit_crop(self):
        self.private = self.root / 'fresh'
        key = ('--local-project','X11','--item','frame')
        original = self.root/'ordinary.png'
        original.write_bytes(self.raw)
        out = self.cli('attach',*key,'--file',original)
        self.assertTrue(out['added'] and out['report'])
        self.assertFalse(self.cli('attach',*key,'--file',original)['added'])
        state=json.loads((self.private/'project-policy.json').read_text(encoding='utf-8'))
        self.assertEqual(state['draft']['projects'],[])
        self.assertEqual(self.cli('image',*key),self.raw)
        preview=self.cli('report',*key)
        self.assertIn(b64encode(self.raw),preview)
        self.assertNotIn(os.fsencode(self.root),preview)
        self.cli('report',*key,'--item','missing',blocked=True)
        self.cli('report',*key,'--source','cloud',blocked=True)
        crop=self.root/'only.png'
        crop.write_bytes(self.crop)
        first=self.cli('policy','crop',*key,'--rev',str(out['policy_rev']),'--file',crop)
        self.assertTrue(first['report'])
        repeat=self.cli('policy','crop',*key,'--rev',str(first['policy_rev']),'--file',crop)
        self.assertFalse(repeat['report'])
        self.assertEqual(first['policy_rev'],repeat['policy_rev'])
        self.assertEqual(self.cli('image',*key),self.crop)
        preview=self.cli('report',*key)
        self.assertIn(b64encode(self.crop),preview)
        self.assertNotIn(b64encode(self.raw),preview)
        self.assertNotIn(b'<figcaption>',preview)
        self.cli('find','rig','sample',*key,blocked=True)
        self.cli('attach',*key,'--file',original,blocked=True)
        self.cli('policy','crop',*key,'--rev','2','--file',original,blocked=True)
        self.assertEqual(self.cli('policy','check',*key,'--dest','git')['decision'],'blocked')

    def test_report_is_limited_to_the_requested_items(self):
        project=('--local-project','X81')
        self.attach((*project,'--item','tile'), self.crop)
        self.attach((*project,'--item','frame'), self.raw)
        preview=self.cli('report',*project,'--item','tile','--item','frame')
        self.assertEqual(preview.count(b'<img '),2)
        self.assertEqual(preview.count(b'<figcaption>'),1)
        self.assertNotIn(b'tile',preview)
        self.cli('report','--local-project','X83','--item','frame',blocked=True)
        preview=self.cli('report',*project,'--item','frame')
        self.assertNotIn(b64encode(self.crop),preview)
        self.assertIn(b64encode(self.raw),preview)

    def test_exception_returns_pixels_only_and_never_falls_back(self):
        key = ('--local-project', 'X81', '--item', 'tile')
        self.attach(key, self.raw, blocked=True)
        self.attach(key, self.crop)
        self.assertEqual(self.cli('image', *key), self.crop)
        self.cli('find', 'layout', 'window', *key, blocked=True)
        self.cli('begin', 'layout', 'window', '--task', 'layout-c', '--thread', 'ta', *key, blocked=True)
        self.assertFalse(list(self.private.glob('b.*.json')))
        folder = self.private / 'visual' / 'X81'
        (folder / 'tile.png').write_bytes(self.raw)
        target = folder / 'tile.crop.png'
        target.write_bytes(self.raw)
        self.cli('image', *key, blocked=True)
        target.unlink()
        self.cli('image', *key, blocked=True)

    def test_review_requires_current_explicit_approval(self):
        key = ('--local-project', 'X82', '--item', 'proof')
        rev = self.attach(key, self.raw)['policy_rev']
        self.cli('image', *key, blocked=True)
        approve = ('policy', 'approve', *key, '--rev', str(rev))
        self.cli(*approve, blocked=True)
        self.cli(*approve, '--confirmed')
        self.assertEqual(self.cli('image', *key), self.raw)
        (self.private / 'visual' / 'X82' / 'proof.png').write_bytes(self.crop)
        self.cli('image', *key, blocked=True)

    def test_review_crop_approval_does_not_authorize_text(self):
        key = ('--local-project', 'X81', '--item', 'tile')
        draft = json.loads(self.draft.read_text(encoding='utf-8'))
        draft['projects'][0]['grade'] = 'review'
        self.draft.write_text(json.dumps(draft), encoding='utf-8')
        self.cli('policy', 'import', '--rev', '1', '--file', self.draft)
        rev = self.attach(key, self.crop)['policy_rev']
        self.cli('image', *key, blocked=True)
        self.cli('policy', 'approve', *key, '--rev', str(rev), '--confirmed')
        self.assertEqual(self.cli('image', *key), self.crop)
        self.cli('find', 'layout', 'window', *key, blocked=True)
        self.cli('begin', 'layout', 'window', '--task', 'layout-c', '--thread', 'ta', *key, blocked=True)

    def test_surprise_interrupts_existing_cross_project_access(self):
        item = ('--local-project', 'X83', '--item', 'scene')
        cross = ('image', '--local-project', 'X81', '--owner', 'X83', '--item', 'scene')
        rev = self.attach(item, self.raw)['policy_rev']
        self.assertEqual(self.cli(*cross), self.raw)
        self.cli('policy', 'lock', '--local-project', 'X83', '--rev', str(rev))
        self.cli(*cross, blocked=True)
        self.assertEqual(self.cli('image', *item), self.raw)
        protected = (*item[:-1], 'later')
        rev = self.attach(protected, self.crop)['policy_rev']
        release = ('policy', 'delivered', '--local-project', 'X83', '--rev', str(rev))
        self.cli(*release, blocked=True)
        self.cli(*release, '--confirmed')
        self.assertEqual(self.cli(*cross), self.raw)
        self.cli(*cross[:-1], 'later', blocked=True)
        self.assertEqual(self.cli('image', *protected), self.crop)


if __name__ == '__main__':
    unittest.main()
