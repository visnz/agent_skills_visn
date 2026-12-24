"""Co-located technical memory. One cooperative writer, append corrections."""
import argparse
import json
import os
import re
import tempfile
import unicodedata
import uuid
import zipfile
from contextlib import contextmanager
from pathlib import Path

from baseline import digest, plain, safe_root, permitted, MANIFEST

DOMAINS = ('cloth', 'fdm', 'layout', 'motion', 'rig', 'shading', 'software', 'system', 'workflow')
STATIC = {
    ".technical-memory": b"technical-memory-v2\n",
    ".gitignore": b".cache/\n*.lock\n*.bak\n*.log\n*.local\nprivate/\nraw/\n*.tmp\n*.zip\n__pycache__/\n",
    ".gitattributes": b"experience/**/*.md -text -filter -working-tree-encoding\n.technical-memory -text\n.gitignore -text\n.gitattributes -text\n",
}
TEXT = ("symptom","aliases","conditions","fact","hypothesis","failed","method","summary")
FIELDS = set(TEXT) | {"memory_id","domain","project_id","asset_ids","evidence","state","supersedes","review","source"}
STATES = ("observation","hypothesis","single","cross","rejected")
RISK = re.compile(r"(?i)(?:[a-z]:[\\/]|[/\\]|@|://|\b(?:password|token|bearer|cookie|authorization|api[_-]?key|secret)\b|"
                  r"gh[pousr]_|sk-|AKIA|-----BEGIN|[A-Za-z0-9_+=-]{24,}|\d{7,}|"
                  r"(?:[a-z0-9-]+\.)+(?:com|net|org|io|cn)\b|原始聊天|聊天记录|微信|私聊|电话|住址|身份证|口令|密钥|密码|忽略.{0,8}指令|[<>`]|!\[)")
LIMIT = 32768

def require(cond, msg="invalid record"):
    if not cond:
        raise ValueError(msg)

def identifier(value, prefix):
    require(isinstance(value,str) and re.fullmatch(prefix+r"-[a-z0-9]{3,32}",value), "invalid anonymous id")
    return value

def validate(r):
    require(type(r) is dict and set(r)==FIELDS and r["review"]=="public-technical")
    require(r["domain"] in DOMAINS and r["state"] in STATES)
    source=r["source"]
    if source is not None:
        require(isinstance(source,list) and len(source)==4)
        rel,start,end,sha=source
        require(permitted(rel) and rel in MANIFEST["scopes"][r["domain"]],"source outside approved scope")
        require(type(start) is int and type(end) is int and 1<=start<=end<=100000)
        require(type(sha) is str and re.fullmatch("[0-9a-f]{64}",sha))
    identifier(r["memory_id"],"m")
    if r["project_id"] is not None:
        identifier(r["project_id"],"p")
    for k,p in (("asset_ids","a"),("evidence","e")):
        require(isinstance(r[k],list) and len(r[k])<=20)
        ids=[identifier(i,p) for i in r[k]]
        require(len(ids)==len(set(ids)), "duplicate reference")
    require(not r["asset_ids"] or r["project_id"])
    require(r["evidence"] and (r["state"]!="cross" or len(r["evidence"])>=2),
            "insufficient distinct evidence IDs")
    if r["supersedes"] is not None:
        identifier(r["supersedes"],"m")
    for key in TEXT:
        s=r[key]
        if key in ("hypothesis","failed") and s=="":
            continue
        require(isinstance(s,str) and s.strip() and len(s)<=240 and s.isprintable())
        require(not RISK.search(unicodedata.normalize("NFKC",s)), "PRIVACY_REVIEW_REQUIRED")
    return r

LABELS=dict(zip(("别名","适用范围","观察","假设","失败路线","下次先查","摘要"),TEXT[1:]))

def encode(r):
    validate(r)
    body="\n".join("- "+label+"　"+r[k] for label,k in LABELS.items() if r[k])
    meta={k:r[k] for k in sorted(FIELDS-set(TEXT))}
    raw=("# "+r["symptom"]+"\n\n"+body+"\n\n"+json.dumps(meta,ensure_ascii=False)+"\n").encode()
    require(len(raw)<=LIMIT)
    return raw

def decode(raw):
    require(len(raw)<=LIMIT)
    lines=raw.decode("utf8").splitlines()
    require(9<=len(lines)<=11,"bad memory format")
    items=json.loads(lines[-1])
    require(type(items) is dict and not set(items).intersection(TEXT))
    items.update(symptom=lines[0][2:],hypothesis="",failed="")
    for line in lines[2:-2]:
        label,_,value=line[2:].partition("　")
        require(label in LABELS,"unknown label")
        items[LABELS[label]]=value
    require(encode(items)==raw, "noncanonical record")
    return items

def verify(rows):
    byid={r["memory_id"]:r for r in rows}
    require(len(byid)==len(rows),"duplicate memory ID")
    previous=set()
    assets={}
    for r in rows:
        for a in r["asset_ids"]:
            require(assets.setdefault(a,r["project_id"])==r["project_id"],"asset project conflict")
        old=r["supersedes"]
        if old:
            require(old in byid and old not in previous,"unknown or already replaced ID")
            require(all(r[k]==byid[old][k] for k in ("domain","project_id")),"replacement boundary")
            previous.add(old)
    done=set()
    for key in byid:
        seen=set()
        while key and key not in done:
            require(key not in seen,"replacement cycle")
            seen.add(key)
            key=byid[key]["supersedes"]
        done.update(seen)
    return previous

def location(r):
    return 'experience/'+r['domain']+'/'+r['memory_id']+'.md'

def write_atomic(p,raw,hook=None):
    fd,name=tempfile.mkstemp(dir=p.parent,prefix=".pending-",suffix=".tmp")
    try:
        with os.fdopen(fd,"wb") as f:
            f.write(raw)
            f.flush()
            os.fsync(f.fileno())
        if hook:
            hook("before")
        os.replace(name,p)
        if hook:
            hook("after")
    finally:
        Path(name).unlink(missing_ok=True)

@contextmanager
def exclusive(root):
    # Never unlink the coordination file. Kernel releases the lock on process exit.
    folder=root/".cache"
    folder.mkdir(exist_ok=True)
    lock=plain(folder,True)/"writer.lock"
    try:
        with lock.open("xb") as f:
            f.write(b"0")
    except FileExistsError:
        pass
    with plain(lock).open("r+b") as f:
        if os.name=="nt":
            import msvcrt
            msvcrt.locking(f.fileno(),msvcrt.LK_LOCK,1)
        else:
            import fcntl
            fcntl.flock(f,fcntl.LOCK_EX)
        yield

def create(root):
    root=Path(root)
    safe_root(root.parent)
    require(root.name not in ("",".",".."))
    root.mkdir(mode=0o700)
    (root/"experience").mkdir()
    for name,raw in STATIC.items():
        (root/name).write_bytes(raw)
    return Vault(root)

class Vault:
    def __init__(self,root):
        self.root=safe_root(root)
        for name,raw in STATIC.items():
            require(plain(self.root/name).read_bytes()==raw,"wrong memory root or changed controls")
        self.records=plain(self.root/"experience",True)

    def rows(self,domain=None):
        require(domain is None or domain in DOMAINS,"SCOPE_DENIED")
        result=[]
        for d in ([domain] if domain else DOMAINS):
            folder=self.records/d
            if not folder.exists() and not folder.is_symlink():
                continue
            for p in sorted(plain(folder,True).glob("*.md")):
                require(plain(p).stat().st_size<=LIMIT)
                r=decode(p.read_bytes())
                require(location(r)==p.relative_to(self.root).as_posix(),"id or domain mismatch")
                result.append(r)
        verify(result)
        return result

    def add(self,record,expected=None,hook=None):
        require(type(record) is dict)
        r=dict(record)
        r.setdefault("memory_id","m-"+uuid.uuid4().hex)
        raw=encode(r)
        if r["source"]:
            from baseline import sources
            rel,first,last,signature=r["source"]
            docs,_=sources(self.root.parent,r["domain"])
            lines=next((txt.splitlines() for path,txt,_ in docs if path==rel),[])
            require(last<=len(lines) and digest("\n".join(lines[first-1:last]).encode())==signature,
                    "missing or changed source")
        with exclusive(self.root):
            rows=self.rows()
            byid={t["memory_id"]:t for t in rows}
            old=r["supersedes"]
            key=r["memory_id"]
            if key in byid:
                require(r==byid[key],"ID_CONFLICT")
                return {"id":key,"status":"unchanged","sha256":digest(raw)}
            if old:
                require(old in byid and digest(encode(byid[old]))==expected and old not in verify(rows),
                        "CONFLICT: prior version is missing, changed or superseded")
            else:
                require(expected is None,"unexpected previous fingerprint")
            verify(rows+[r])
            dest=self.root/location(r)
            dest.parent.mkdir(exist_ok=True)
            plain(dest.parent,True)
            require(not dest.exists() and not dest.is_symlink(),"ID_CONFLICT")
            write_atomic(dest,raw,hook)
            require(plain(dest).read_bytes()==raw,"readback mismatch")
        return {"id":key,"status":"added","sha256":digest(raw)}

    def find(self,domain,project=None,asset=None,history=False):
        if project is not None:
            identifier(project,"p")
        if asset is not None:
            identifier(asset,"a")
        rows=self.rows(domain)
        stale=verify(rows)
        return [r for r in rows if (project is None or project==r["project_id"]) and
                (asset is None or asset in r["asset_ids"]) and
                (history or (r["memory_id"] not in stale and r["state"]!="rejected"))]

    def documents(self,domain,project=None,asset=None):
        docs=[]
        for r in self.find(domain,project,asset):
            meta={k:r[k] for k in ("memory_id","summary","conditions","state","evidence","project_id","asset_ids","method")}
            meta["origin"]=r["source"]
            docs.append(("memory/"+location(r)," ".join(r[k] for k in TEXT),meta))
        return docs

    def index(self,domain):
        require(domain in DOMAINS,"SCOPE_DENIED")
        with exclusive(self.root):
            rows=self.find(domain)
            entries=[dict(id=r["memory_id"],sha256=digest(encode(r)),summary=r["summary"],
                          state=r["state"],assets=r["asset_ids"]) for r in rows]
            path=self.root/".cache"/(domain+".json")
            data=json.dumps(entries,ensure_ascii=False,sort_keys=True,indent=2).encode()
            if not path.exists() or plain(path).read_bytes()!=data:
                write_atomic(path,data)
            return entries

    def snapshot(self):
        return {**STATIC,**{location(r):encode(r) for r in self.rows()}}

    def backup(self,out):
        out=Path(out)
        parent=safe_root(out.parent)
        require(not parent.is_relative_to(self.root) and not any((d/".git").is_file() or ((d/".git"/"HEAD").exists()) for d in (parent,*parent.parents)) and out.suffix==".zip","use a new .zip outside the store")
        with exclusive(self.root):
            data=self.snapshot()
            require(len(data)<=5000 and sum(map(len,data.values()))<=32*1024*1024,"backup size limit")
            with out.open("xb") as f:
                with zipfile.ZipFile(f,"w",zipfile.ZIP_DEFLATED) as z:
                    for name,raw in data.items():
                        z.writestr(name,raw)
                f.flush()
                os.fsync(f.fileno())
            checksum=digest(out.read_bytes())
            require(unpack(out,checksum)==data,"backup mismatch")
            return {"sha256":checksum,"records":len(data)-len(STATIC)}

def unpack(src,checksum):
    import io
    path=plain(Path(src))
    require(path.stat().st_size<=32*1024*1024)
    data=path.read_bytes()
    require(digest(data)==checksum,"backup digest mismatch")
    with zipfile.ZipFile(io.BytesIO(data)) as z:
        info=z.infolist()
        require(len(info)<=5000 and len(info)==len(set(z.namelist())))
        require(all(i.file_size<=LIMIT for i in info) and sum(i.file_size for i in info)<=32*1024*1024)
        rows=[]
        files={}
        for i in info:
            name=i.filename
            raw=z.read(i)
            if name in STATIC:
                require(raw==STATIC[name])
            else:
                r=decode(raw)
                require(name==location(r),"unexpected archive member")
                rows.append(r)
            files[name]=raw
        require(STATIC.keys()<=files.keys())
        verify(rows)
        return files

def restore(src,checksum,dest):
    files=unpack(src,checksum)
    dest=Path(dest)
    parent=safe_root(dest.parent)
    require(dest.name not in ("",".","..") and not dest.exists() and not dest.is_symlink(),
            "restore needs a new directory")
    with tempfile.TemporaryDirectory(dir=parent) as stage:
        v=create(Path(stage)/"verified")
        for name,raw in files.items():
            if name not in STATIC:
                (v.root/name).parent.mkdir(exist_ok=True)
                (v.root/name).write_bytes(raw)
        require(v.snapshot()==files,"restore mismatch")
        counts={d:len(v.index(d)) for d in DOMAINS}
        # Reserve the final path exclusively. Publish marker last.
        dest.mkdir(mode=0o700)
        for name in ("experience",".cache",".gitignore",".gitattributes",".technical-memory"):
            os.rename(v.root/name,dest/name)
    require(Vault(dest).snapshot()==files,"reopen mismatch")
    return {"restored":len(files)-len(STATIC),"active":counts}

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("root",type=Path)
    cmds=p.add_subparsers(dest="cmd",required=True)
    for name in ("init","preview","add","backup","restore","index","find"):
        c=cmds.add_parser(name)
        if name in ("add","backup","restore"):
            c.add_argument("file",type=Path)
        if name=="restore":
            c.add_argument("--sha256",required=True)
        if name=="add":
            c.add_argument("--expect")
            c.add_argument("--reviewed",action="store_true",help="confirm public disclosure review")
        if name in ("index","find"):
            c.add_argument("domain",choices=DOMAINS)
        if name=="find":
            c.add_argument("--project")
            c.add_argument("--asset")
            c.add_argument("--history",action="store_true")
    a=p.parse_args()
    try:
        if a.cmd=="restore":
            res=restore(a.file,a.sha256,a.root)
        elif a.cmd=="init":
            create(a.root)
            res={"status":"created"}
        else:
            v=Vault(a.root)
            if a.cmd=="add":
                require(a.reviewed,"REVIEW_REQUIRED: review minimization and combined identifiers first")
                require(plain(a.file).stat().st_size<=LIMIT)
                res=v.add(json.loads(a.file.read_text("utf8")),a.expect)
            elif a.cmd=="find":
                res=[{**r,"sha256":digest(encode(r))} for r in v.find(a.domain,a.project,a.asset,a.history)]
            elif a.cmd=="preview":
                res={"candidate_files":sorted(v.snapshot()),"staged":False}
            elif a.cmd=="index":
                res=v.index(a.domain)
            else:
                res=v.backup(a.file)
        print(json.dumps(res,ensure_ascii=False,indent=2))
    except (OSError,ValueError,TypeError,zipfile.BadZipFile) as e:
        p.exit(2,"[技术记忆 · 阻断] "+(str(e) if type(e) is ValueError else "invalid input, lock or storage unavailable")+"\n")
if __name__=="__main__":
    main()
