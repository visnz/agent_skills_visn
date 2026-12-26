"""Anonymous rehearsal. No real scene, home state or memory writes."""
from concurrent.futures import ThreadPoolExecutor
import json
import os
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts'))
import experience as service
import experience_log as log
import experience_policy as policy


class Context(unittest.TestCase):
    def setUp(self):
        scratch = tempfile.TemporaryDirectory()
        self.addCleanup(scratch.cleanup)
        self.area = Path(scratch.name)/'private'
        env = patch.dict(os.environ,{'VISN_BLENDER_STATE':str(self.area)})
        env.start()
        self.addCleanup(env.stop)
        reader = patch.object(service,'original',return_value={'hits':[],'skipped':{}})
        self.reader = reader.start()
        self.addCleanup(reader.stop)
        self.ids = ('t01','rig-hand')
        self.access = policy.Access({'draft':dict(format='visual-project-policy/07',mode='draft_only',
            projects=[dict(id='X10',grade='standard',scope='project',surprise=False)],
            exceptions=[],boundaries=policy.BOUNDARIES), 'images':{}, 'approved':{}}, 'X10')

    def begin(self):
        return log.begin(*self.ids,'rig','手指僵硬，掌心朝向翻转',access=self.access)

    def record(self,kind,**kw):
        row = log.read(log.file_for(*self.ids))
        return log.update(*self.ids,kind,row['rev'],kw,access=self.access)

    def deliver(self):
        self.begin()
        self.record('deliver',version='a',observed='手势与重心对照')

    def query(self):
        return service.search('rig','掌心朝向翻转',access=self.access)['personal']

    def test_lookup_has_no_private_write(self):
        result=service.search('shading','脚边一圈圈涟漪')
        self.assertEqual(result['cases'][0]['id'],'W2')
        self.assertEqual(result['cases'][0]['verdict'],'rejected')
        self.reader.assert_called_once()
        self.assertFalse(self.area.exists())

    def test_scope_is_closed(self):
        self.deliver()
        self.record('accept',version='a',scope='手指',feedback='确认手部')
        with patch.object(service,'catalog',side_effect=AssertionError),patch.object(service,'rows',side_effect=AssertionError):
            out=service.search('rig','掌心朝向翻转',project='p-example',access=self.access)
            self.assertEqual(out['mode'],'restricted')
            self.assertNotIn('cases',out)
            self.reader.assert_called_with('rig','掌心朝向翻转','p-example',None)

    def test_pending_never_approval(self):
        self.begin()
        self.assertFalse(self.record('switch')['ask'])
        self.deliver()
        self.assertTrue(self.record('switch')['ask'])
        self.assertFalse(self.record('switch')['ask'])
        self.assertEqual(self.query(),[])
        self.assertEqual(self.begin()['state'],'review')

    def test_only_one_prompt_in_race(self):
        self.deliver()
        def switch(_):
            return log.update(*self.ids,'switch',1,access=self.access)['ask']
        with ThreadPoolExecutor(max_workers=4) as pool:
            self.assertEqual(sum(pool.map(switch,range(8))),1)

    def test_commit_order_and_version(self):
        self.deliver()
        with self.assertRaises(ValueError):
            log.update(*self.ids,'pause',0,dict(feedback='暂停'),access=self.access)
        with self.assertRaises(ValueError):
            self.record('accept',version='other',scope='手',feedback='认可')
        self.assertEqual(self.begin()['rev'],1)

    def test_reject_retry_approval(self):
        self.deliver()
        self.record('reject',version='a',scope='掌面',feedback='像抓取，手腕紧')
        self.record('attempt',version='b',action='拇指侧校正掌向',observed='拇指朝向恢复')
        self.record('deliver',version='b',observed='对照局部')
        self.record('accept',version='b',scope='掌向',feedback='方向确认')
        x=self.query()[0]
        self.assertEqual([i['kind'] for i in x['lessons']],['reject','accept'])
        self.assertEqual(x['lessons'][1]['trial']['action'],'拇指侧校正掌向')
        self.assertFalse(self.record('switch')['ask'])

    def test_partial_and_user_handoff(self):
        self.deliver()
        self.record('partial',version='a',scope='双手',feedback='只接受双手')
        self.record('takeover',feedback='重心自行处理')
        self.assertFalse(self.record('switch')['ask'])
        x=self.query()[0]
        self.assertEqual(x['state'],'handed_off')
        self.assertEqual(x['lessons'][0]['scope'],'双手')
        with self.assertRaises(ValueError):
            self.record('compare',before='a',after='b',observed='变化',evidence='对照',scope='重心')
        self.record('request_compare',feedback='允许比对姿势',scope='重心')
        self.record('compare',before='a',after='b',observed='支撑点右移',evidence='同机位',scope='重心')
        self.assertEqual(self.query()[0]['state'],'compared')

    def test_current_only(self):
        self.deliver()
        self.record('request_compare',scope='手指',feedback='核对改后手指')
        args=dict(after='c',scope='手指',observed='指尖分开',evidence='新图')
        with self.assertRaises(ValueError):
            self.record('compare',before='b',**args)
        with self.assertRaises(ValueError):
            self.record('current_only',reason='猜测',**args)
        self.record('current_only',**args)
        self.assertEqual(self.query()[0]['state'],'observed_only')

    def test_pause_cancel_end(self):
        self.deliver()
        for kind in ('pause','cancel','finish'):
            self.record(kind,feedback='已明确处理状态')
            self.assertFalse(self.record('switch')['ask'])
            self.assertFalse(self.query())
            self.record('resume',feedback='明确继续')

    def test_private_boundaries(self):
        self.deliver()
        with self.assertRaises(ValueError):
            self.record('pause',feedback='X'+':\\test\\demo.blend')
        with self.assertRaises(ValueError):
            log.file_for('../other','rig-hand')
        self.assertEqual(list(log.rows(thread='other',access=self.access)),[])
        self.assertEqual(list(log.rows(area='layout',access=self.access)),[])
        with patch.dict(os.environ,{'VISN_BLENDER_STATE':str(service.ROOT/'memory')}):
            with self.assertRaises(ValueError):
                self.begin()

    def test_stale_proof_and_tampered_pack(self):
        with patch.object(service,'ROOT',self.area):
            r=service.search('shading','涟漪距离遮罩')
            self.assertTrue(r['skipped'])
            self.assertFalse(r['cases'])
        p=self.area/'data'
        p.mkdir(parents=True)
        (p/'cases.jsonl').write_text('{}',encoding='utf-8')
        msgs=[]
        self.assertNotIn('A5',service.catalog('software',self.area,msgs))
        self.assertTrue(msgs)

    def test_late_baseline(self):
        self.deliver()
        self.record('request_compare',scope='重心',feedback='只核对重心')
        self.record('current_only',scope='重心',after='b',evidence='侧图',observed='肩线较平')
        self.record('request_compare',scope='重心',before='a',after='b',feedback='追加原版')
        data = dict(before='a',after='b',observed='后移',evidence='同机位')
        with self.assertRaises(ValueError):
            self.record('compare',scope='手部',**data)
        self.record('compare',scope='重心',**data)
        self.assertEqual(self.query()[0]['lessons'][-1]['request']['feedback'],'追加原版')

    def test_long_revisions_keep_first_reason_and_delivery(self):
        log.begin(*self.ids,'rig','翻掌',access=self.access)
        for i in range(8):
            self.record('deliver',version=str(i),observed='掌面校正'+str(i))
            self.record('accept' if i==7 else 'reject',version=str(i),scope='掌心',
                        feedback='太僵' if i!=7 else '已确认')
        out = service.search('rig','翻掌',access=self.access)['personal'][0]
        self.assertEqual(out['omitted'],3)
        self.assertEqual(out['lessons'][0]['version'],'0')
        self.assertEqual(out['lessons'][-1]['delivery']['observed'],'掌面校正7')

    def test_engine_and_technical_grade(self):
        self.begin()
        self.record('attempt',version='t',action='分开控制掌指',observed='脚本检查通过',
                    evidence='调用报告',limit='仅检查结构')
        self.assertIn('不代表认可',self.query()[0]['lessons'][0]['grade'])
        r=service.search('shading','双响应 半兰伯特 光泽',engine='cycles')
        self.assertTrue(next(c for c in r['cases'] if c['id']=='S1')['engineMismatch'])

    def test_opposite_asset_intents(self):
        cases = service.search('shading','材质法线强度调过了，入库时默认值到底按哪边','法线叠加 组接口 实例值')['cases']
        self.assertEqual(cases[0]['id'],'M01')
        self.assertIn('W1',cases[0]['related'])
        water = service.search('shading','水波法线资产是用实例参数做的吗','双层 Noise 水波法线')['cases']
        self.assertEqual(water[0]['id'],'W1')

    def test_no_evidence_from_filler_or_ambiguous_pairs(self):
        for domain,q,terms in [('layout','全景相机拼接接缝','双目间距'),
                               ('rig','有没有做过章鱼吸盘','触手 蠕动')]:
            self.assertEqual(service.search(domain,q,terms)['cases'],[])

    def test_hand_edited_mesh_and_unaccepted_motion(self):
        case = service.search('rig','袖甲那块合并顶点了，原来的位移还能用吗','合点 接缝拉开')['cases'][0]
        self.assertEqual(case['id'],'G07')
        beat = service.search('motion','鼓槌压着鼓皮，首击没有回弹','鼓皮 回弹')['cases'][0]
        self.assertEqual(beat['id'],'T01')
        self.assertNotEqual(beat['verdict'],'accepted_scope')

    def test_all_embedded_sources(self):
        cards=service.catalog(None,None,[])
        self.assertGreaterEqual(len(cards),65)
        for name,c in cards.items():
            self.assertTrue(service.verify(c),name)


if __name__=='__main__':
    unittest.main()
