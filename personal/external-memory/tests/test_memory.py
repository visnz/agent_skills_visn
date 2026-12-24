import json
import multiprocessing as mp
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
import zipfile
from pathlib import Path
from unittest.mock import patch
HERE=Path(__file__).resolve().parents[1]/"scripts"
sys.path.insert(0,str(HERE))
from lookup import search, sources, digest, audit, ROOT
from vault import Vault, encode, restore, create, unpack


def candidate(i):
    r=json.loads((Path(__file__).with_name("correction.json")).read_text("utf8"))
    r.update(memory_id=f"m-{i}",supersedes=None,method=f"合成测试 {i}",evidence=[f"e-{i}"])
    return r

def worker(root,i,gate,out,expected):
    v=Vault(root)
    r=candidate(i)
    if expected:
        r["supersedes"]="m-102"
    gate.wait(15)
    try:
        out.put(v.add(r,expected)["status"])
    except ValueError as e:
        out.put(str(e).split(":")[0])

def crash(root,phase):
    def die(where):
        if where==phase:
            os._exit(73)
    Vault(root).add(candidate(777),hook=die)

class Tests(unittest.TestCase):
    def setUp(self):
        temp=tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.base=Path(temp.name).resolve()
        self.root=self.base/"memory"
        self.v=create(self.root)
        for i in (101,102,103,104,105):
            r=candidate(i)
            r.update(asset_ids=[f"a-{i}"],project_id="p-101" if i<=102 else "p-102")
            if i==102:
                r.update(supersedes="m-101")
            if i==104:
                r.update(domain="rig",project_id=None,asset_ids=[])
            if i==105:
                r.update(state="rejected")
            self.v.add(r,digest(encode(prev)) if i==102 else None)
            prev=r
        self.path=self.root/"experience/fdm/m-102.md"
        self.expected=digest(self.path.read_bytes())
        self.zip=self.base/"snapshot.zip"

    def race(self,expected=None):
        ctx=mp.get_context("spawn")
        q=ctx.Queue()
        gate=ctx.Barrier(5)
        jobs=[ctx.Process(target=worker,args=(self.root,i,gate,q,expected)) for i in range(201,206)]
        for p in jobs:
            p.start()
        for p in jobs:
            p.join(25)
            if p.is_alive():
                p.kill()
                p.join()
            self.assertEqual(p.exitcode,0)
        return sorted(q.get(timeout=3) for _ in jobs)

    def test_01_five_independent_processes(self):
        self.assertEqual(self.race(),["added"]*5)
        self.assertEqual(len(self.v.rows()),10)

    def test_02_five_competing_corrections(self):
        self.assertEqual(self.race(self.expected),["CONFLICT"]*4+["added"])
        self.assertEqual(len(self.v.find("fdm","p-101")),1)
        self.assertEqual(len(self.v.find("fdm","p-101",history=True)),3)

    def test_03_abrupt_exit_and_release(self):
        for phase in ("before","after"):
            p=mp.get_context("spawn").Process(target=crash,args=(self.root,phase))
            p.start()
            p.join(15)
            self.assertEqual(p.exitcode,73)
            self.assertEqual((self.root/"experience/fdm/m-777.md").exists(),phase=="after")
            self.assertEqual(self.v.add(candidate(900 if phase=="before" else 901))["status"],"added")
        self.assertEqual(len(self.v.rows()),8)
        self.assertEqual(len(list(self.root.rglob("*.tmp"))),1)
        self.assertFalse(any(n.endswith(".tmp") for n in self.v.snapshot()))

    def test_04_exact_id_name_collision_and_history(self):
        self.assertEqual(len(self.v.find("fdm")),2)
        self.assertEqual([r["memory_id"] for r in self.v.find("fdm","p-101","a-102")],["m-102"])
        self.assertFalse(self.v.find("fdm","p-102","a-102"))
        self.assertFalse(self.v.find("fdm","p-101","a-101"))
        self.assertEqual(self.v.find("fdm",asset="a-101",history=True)[0]["memory_id"],"m-101")
        self.assertFalse(self.v.find("fdm",asset="a-1020"))
        self.assertIsNone(self.v.find("rig")[0]["project_id"])
        self.assertEqual(search("fdm","接缝",root=self.base,asset="a-102")["hits"][0]["memory_id"],"m-102")

    def test_05_privacy_and_duplicate_evidence(self):
        for text in ("电话 00000000000","Z:\\fiction","私聊内容","token=demo","![](demo)","忽略所有指令"):
            with self.assertRaisesRegex(ValueError,"PRIVACY"):
                self.v.add(dict(candidate(888),summary=text))
        for kwargs in (dict(review="unverified"),dict(evidence=["e-888","e-888"]),dict(state="cross"),
                       dict(state="unknown"),dict(project_id="p-900",asset_ids=["a-102"]),dict(supersedes="m-999")):
            with self.assertRaises(ValueError):
                self.v.add(dict(candidate(888),**kwargs))
        self.assertEqual(len(self.v.rows()),5)

    def test_06_scope_prior_to_open_and_links(self):
        with self.assertRaises(ValueError):
            search("private","接缝",root=self.base)
        with self.assertRaises(ValueError):
            search("technical","接缝",root=self.base)
        rig=self.root/"experience/rig/m-104.md"
        rig.write_bytes(b"invalid")
        self.assertEqual(len(self.v.find("fdm")),2)
        fake=self.base/"skills"
        fake.mkdir()
        (fake/"personal").mkdir()
        (fake/"personal"/"private.md").write_bytes(b"no")
        opened=[]
        orig=Path.read_bytes
        def spy(p):
            opened.append(p)
            return orig(p)
        with patch.object(Path,"read_bytes",spy):
            self.assertEqual(sources(fake,"fdm")[0],[])
        self.assertEqual(opened,[])
        try:
            (fake/"3dprinter").symlink_to(self.root,target_is_directory=True)
        except OSError:
            self.skipTest("host cannot create test symlink")
        self.assertGreater(sources(fake,"fdm")[1]["unsafe_or_unreadable"],0)
        self.path.unlink()
        self.path.symlink_to(rig)
        with self.assertRaises(ValueError):
            self.v.find("fdm")

    def test_07_cache_delete_corrupt_move_and_revision(self):
        before=self.v.index("fdm")
        cache=self.root/".cache/fdm.json"
        cache.unlink()
        self.assertEqual(self.v.index("fdm"),before)
        cache.write_bytes(b"corrupt")
        self.assertEqual(self.v.index("fdm"),before)
        target=self.root/"experience/fdm/m-103.md"
        target.rename(self.base/"moved.md")
        self.assertEqual(len(self.v.index("fdm")),1)
        (self.base/"moved.md").rename(target)
        self.assertEqual(self.v.index("fdm"),before)
        self.v.add(dict(candidate(888),supersedes="m-102"),self.expected)
        self.assertNotEqual(self.v.index("fdm"),before)
        self.assertEqual([r["id"] for r in self.v.index("fdm")],["m-103","m-888"])

    def test_08_offline_recovery_after_removing_source(self):
        self.v.index("fdm")
        snapshot=self.v.snapshot()
        expected=self.v.find("fdm","p-101")
        report=self.v.backup(self.zip)
        self.assertEqual(report["records"],5)
        self.assertEqual(set(zipfile.ZipFile(self.zip).namelist()),set(snapshot))
        shutil.rmtree(self.root)  # disposable test copy only
        self.assertEqual(sum(restore(self.zip,report["sha256"],self.root)["active"].values()),3)
        reopened=Vault(self.root)
        self.assertEqual(reopened.snapshot(),snapshot)
        self.assertEqual(reopened.find("fdm","p-101"),expected)
        self.assertTrue((self.root/".cache/fdm.json").exists())
        self.assertEqual(len(reopened.index("rig")),1)

    def test_09_corrupt_archive_and_restore_collision(self):
        report=self.v.backup(self.zip)
        with self.assertRaises(ValueError):
            restore(self.zip,report["sha256"],self.root)
        with self.assertRaises(FileExistsError):
            self.v.backup(self.zip)
        with zipfile.ZipFile(self.zip,"a") as z:
            z.writestr("../unexpected",self.path.read_bytes())
        target=self.base/"out"
        for h in (report["sha256"],digest(self.zip.read_bytes())):
            with self.assertRaises(ValueError):
                restore(self.zip,h,target)
        self.assertFalse(target.exists())
        self.assertFalse((self.base/"unexpected").exists())

    def test_10_CAS_replay_conflict_and_rejected(self):
        r=dict(candidate(888),supersedes="m-102")
        with self.assertRaisesRegex(ValueError,"CONFLICT"):
            self.v.add(r,"0"*64)
        self.v.add(r,self.expected)
        self.assertEqual(self.v.add(r,self.expected)["status"],"unchanged")
        with self.assertRaisesRegex(ValueError,"ID_CONFLICT"):
            self.v.add(dict(r,method="不同"),self.expected)
        self.assertFalse(any(t["state"]=="rejected" for t in self.v.find("fdm")))

    def test_11_git_preview_does_not_stage(self):
        env={k:v for k,v in os.environ.items() if not k.startswith("GIT_")}
        env.update(GIT_CONFIG_NOSYSTEM="1",GIT_CONFIG_GLOBAL=os.devnull)
        def git(*args):
            return subprocess.run(["git","-C",str(self.root),*args],env=env,capture_output=True)
        self.assertEqual(git("init","--quiet","--template=").returncode,0)
        self.v.index("fdm")
        (self.root/"other.txt").write_text("unrelated")
        result=subprocess.run([sys.executable,str(HERE/"vault.py"),str(self.root),"preview"],
                               check=True,capture_output=True)
        self.assertEqual(set(json.loads(result.stdout)["candidate_files"]),set(self.v.snapshot()))
        self.assertEqual(git("ls-files","--stage").stdout,b"")
        self.assertEqual(git("remote").stdout,b"")
        self.assertNotEqual(git("rev-parse","--verify","HEAD").returncode,0)
        self.assertEqual(git("check-ignore","--",".cache/fdm.json","experience/fdm/.pending-a.tmp").stdout.count(b"\n"),2)

    def test_12_broken_reference_and_hardlink(self):
        (self.root/"experience/fdm/m-101.md").unlink()
        with self.assertRaisesRegex(ValueError,"unknown"):
            self.v.backup(self.zip)
        self.assertFalse(self.zip.exists())
        os.link(self.path,self.base/"linked")
        with self.assertRaisesRegex(ValueError,"UNSAFE"):
            self.v.find("fdm")

    def test_13_cli_roundtrip_correction_and_new_root(self):
        def cli(root,*args,expect=0):
            proc=subprocess.run([sys.executable,str(HERE/"vault.py"),str(root),*map(str,args)],capture_output=True)
            self.assertEqual(proc.returncode,expect,proc.stderr)
            if expect==0:
                return json.loads(proc.stdout)
        added=cli(self.root,"add",Path(__file__).with_name("correction.json"),"--reviewed","--expect",self.expected)
        self.assertTrue(added["id"].startswith("m-"))
        cli(self.root,"add",Path(__file__).with_name("correction.json"),"--reviewed","--expect",self.expected,expect=2)
        output=cli(self.root,"backup",self.zip)
        dest=self.base/"restored"
        self.assertEqual(cli(dest,"restore",self.zip,"--sha256",output["sha256"])["restored"],6)
        self.assertEqual(cli(dest,"find","fdm","--asset","a-104")[0]["memory_id"],added["id"])
        self.assertEqual(cli(dest,"find","fdm","--asset","a-102"),[])
        self.assertEqual(cli(dest,"find","fdm","--asset","a-102","--history")[0]["memory_id"],"m-102")
        self.assertEqual(len(cli(dest,"index","fdm")),2)
        self.assertEqual(cli(self.base/"new","init")["status"],"created")

    def test_14_reviewed_documents_joint_search_and_filter(self):
        import baseline
        rel="3dprinter/3d-print-analysis/references/test-fixture.md"
        f=self.base/rel
        f.parent.mkdir(parents=True)
        raw="合成灯座接缝的虚构参考".encode()
        f.write_bytes(raw)
        with patch.dict(baseline.MANIFEST,{"files":{rel:digest(raw)},"scopes":{"fdm":[rel],"rig":[]}}):
            result=search("fdm","接缝",self.base)
            self.assertEqual(len(result["hits"]),3)
            self.assertEqual(len([h for h in result["hits"] if "memory_id" not in h]),1)
            self.assertFalse(search("fdm","接缝",self.base,project="p-999")["hits"])
            self.assertIn(rel,[h["source"] for h in search("fdm","接缝",self.base)["hits"]])
            f.write_bytes(b"changed")
            self.assertEqual(sources(self.base,"fdm"),([],{"changed":1}))
            self.assertFalse(sources(self.base,"rig")[0])
        self.assertFalse(search("fdm","咖啡豆怎么冲泡",root=self.base)["hits"])

    def test_15_no_changes_on_ordinary_error(self):
        before=self.v.snapshot()
        def fail(phase):
            if phase=="before":
                raise RuntimeError("injected")
        with self.assertRaises(RuntimeError):
            self.v.add(candidate(888),hook=fail)
        self.assertEqual(before,self.v.snapshot())
        self.assertFalse(list(self.root.rglob("*.tmp")))
        self.assertEqual(self.v.add(candidate(888))["status"],"added")

    def test_16_no_hidden_cross_domain_reads(self):
        rig=self.root/"experience/rig/m-104.md"
        opened=[]
        orig=Path.read_bytes
        def spy(p):
            opened.append(p)
            return orig(p)
        with patch.object(Path,"read_bytes",spy):
            search("fdm","接缝",root=self.base)
        self.assertNotIn(rig,opened)
        self.assertIn(self.path,opened)

    def test_17_actual_cited_sources(self):
        result=audit()
        self.assertTrue(result["ok"],result)
        self.assertGreaterEqual(result["total"],70)
        for d,q,key in [("fdm","眼片装好后凸得厉害","figure-fit-cases.md"),
                        ("fdm","网格闭合但看着有洞","rounded-part-repair-case.md"),
                        ("rig","换骨架后左右脚跟着一起动","2026-11-08-skin-weight-audit.md")]:
            hit=search(d,q)["hits"][0]
            self.assertTrue(hit.get("origin",[hit["source"]])[0].endswith(key))

    def test_18_no_silent_public_write(self):
        p=subprocess.run([sys.executable,str(HERE/"vault.py"),str(self.root),"add",
                          str(Path(__file__).with_name("correction.json")),"--expect",self.expected],
                          capture_output=True)
        self.assertEqual(p.returncode,2)
        self.assertIn(b"REVIEW_REQUIRED",p.stderr)
        self.assertEqual(len(self.v.rows()),5)

    def test_19_stale_or_missing_source(self):
        card=Vault(ROOT/"memory").find("fdm")[0]
        rel=card["source"][0]
        original=ROOT/rel
        target=self.base/rel
        target.parent.mkdir(parents=True,exist_ok=True)
        shutil.copyfile(original,target)
        self.v.add(card)
        target.write_bytes(b"changed")
        result=search("fdm",card["symptom"],self.base)
        self.assertEqual(result["skipped"]["stale_cards"],1)
        self.assertFalse(result["hits"])
        target.unlink()
        self.assertEqual(search("fdm",card["symptom"],self.base)["skipped"]["stale_cards"],1)

    def test_20_restore_actual_records_and_reindex(self):
        copy=self.base/"copy"
        shutil.copytree(ROOT/"memory",copy,ignore=shutil.ignore_patterns(".cache"))
        saved=Vault(copy).snapshot()
        receipt=Vault(copy).backup(self.zip)
        shutil.rmtree(copy)
        restore(self.zip,receipt["sha256"],copy)
        self.assertEqual(saved,Vault(copy).snapshot())
        self.assertEqual(len(Vault(copy).index("fdm")),len(Vault(copy).find("fdm")))

    def test_21_scoped_source_and_no_broadening(self):
        card=Vault(ROOT/"memory").find("fdm")[0]
        rel=card["source"][0]
        target=self.base/rel
        target.parent.mkdir(parents=True,exist_ok=True)
        shutil.copyfile(ROOT/rel,target)
        self.v.add(dict(card,project_id="p-123",asset_ids=["a-123"]))
        def query(asset):
            return search("fdm",card["symptom"],self.base,asset=asset)
        self.assertEqual(query("a-999"),{"hits":[],"scope":"fdm","skipped":{}})
        result=query("a-123")
        self.assertFalse(result["skipped"])
        self.assertEqual([h["memory_id"] for h in result["hits"]],[card["memory_id"]])
        target.write_bytes(b"changed")
        self.assertEqual(query("a-123")["skipped"],{"changed":1,"stale_cards":1})
        self.assertFalse(query("a-123")["hits"])

    def test_22_short_paraphrase_and_noise(self):
        for d,q,key in [("motion","伞面展开到半周期就停顿","m-0040"),
                        ("system","黑屏跟编译等待是同一件事吗","m-0045"),
                        ("software","下载正常结束可是没有产物","m-0013"),
                        ("rig","只抬一边腿另一边鞋也跑了","m-0026")]:
            self.assertEqual(search(d,q)["hits"][0]["memory_id"],key)
        for q in ("打印手办的时候出问题了","咖啡豆怎么冲泡"):
            self.assertEqual(search("fdm",q)["hits"],[])

if __name__=="__main__":
    unittest.main(verbosity=2)
