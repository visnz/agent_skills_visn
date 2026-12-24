"""Offline integrity comparison for one stationary local skill directory. Python 3.10+."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import stat
import sys

def require(ok, reason):
    if not ok:
        raise ValueError(reason)

def plain(p):
    s = p.lstat()
    require(not stat.S_ISLNK(s.st_mode) and not getattr(s,'st_file_attributes',0) & 1024,
            'link or reparse point')
    return s

def local(p):
    require('..' not in Path(p).parts,'parent traversal')
    require(not str(p).startswith(('\\\\','//')), 'network path')
    p = Path(os.path.abspath(p))
    require(not str(p).startswith(('\\\\','//')), 'network path')
    for entry in [*reversed(p.parents),p]:
        plain(entry)
    return p

def digest(data):
    return hashlib.sha256(data).hexdigest()

def fingerprint(files):
    return digest(json.dumps(files,sort_keys=True,separators=(',',':')).encode())

def scan(root):
    root=local(root)
    require(stat.S_ISDIR(plain(root).st_mode),'directory required')
    files={}
    total=count=0
    stack=[root]
    while stack:
        for p in stack.pop().iterdir():
            count+=1
            require(count<=5000,'too many entries')
            s=plain(p)
            if stat.S_ISDIR(s.st_mode):
                stack.append(p)
                continue
            require(stat.S_ISREG(s.st_mode) and s.st_nlink==1,'special or hardlinked file')
            total+=s.st_size
            require(s.st_size<=32*1024**2 and total<=128*1024**2,'size limit')
            with p.open('rb') as f:
                data=f.read(s.st_size+1)
            end=plain(p)
            require(len(data)==s.st_size and os.path.samestat(s,end) and end.st_mtime_ns==s.st_mtime_ns,'changed while reading')
            files[p.relative_to(root).as_posix()]=digest(data)
    require('SKILL.md' in files,'missing SKILL.md')
    return files

def unique(pairs):
    d={}
    for k,v in pairs:
        require(k not in d,'duplicate key')
        d[k]=v
    return d

def compare(root,manifest,name):
    require(re.fullmatch('[A-Za-z0-9_-]+',name),'invalid skill id')
    m=local(manifest)
    require(not m.is_relative_to(local(root)),'manifest inside target')
    require(stat.S_ISREG(plain(m).st_mode) and m.stat().st_size<=8*1024**2,'invalid manifest')
    raw=m.read_bytes()
    obj=json.loads(raw.decode('utf-8-sig'),object_pairs_hook=unique)
    require(type(obj['schema_version']) is int and obj['schema_version']==1,'schema')
    src=obj['source']
    require(re.fullmatch('[a-f0-9]{40}|[a-f0-9]{64}',src['commit']),'unpinned source')
    require(re.fullmatch(r'https://[a-zA-Z0-9.-]+/[\w./-]+',src['repository']),'public source URL required')
    item,=[x for x in obj['skills'] if x['name']==name]
    prefix='skills/'+name+'/'
    require(item['entrypoint']==prefix+'SKILL.md','wrong entrypoint')
    expected={}
    require(type(item['files']) is dict and len(item['files'])<=5000,'invalid mapping')
    for path,h in item['files'].items():
        rel=path[len(prefix):]
        require(path.startswith(prefix) and not set(rel.split('/')) & {'','.','..'}
                and '\\' not in rel and ':' not in rel and re.fullmatch('[a-f0-9]{64}',h),'invalid mapping')
        expected[rel]=h
    require('SKILL.md' in expected,'entry not pinned')
    identity=[src['repository'],item['entrypoint'],src['commit']]
    candidate_id='sec01-'+fingerprint(identity)
    actual=scan(root)
    require(actual==scan(root),'unstable tree')
    require(m.read_bytes()==raw,'unstable manifest')
    added=sorted(actual.keys()-expected.keys())
    removed=sorted(expected.keys()-actual.keys())
    changed=sorted(k for k in actual.keys() & expected.keys() if actual[k]!=expected[k])
    focus=[k for k in sorted(actual) if re.search(
        r'(?i)(^scripts/|^assets/|lock|requirements|package\.json|pyproject|\.toml$|\.(py|pyc|pyd|js|ts|ps1|cmd|bat|sh|dll|exe|zip|wasm)$)',k)]
    return dict(schema='sec01.2',candidate_id=candidate_id,entrypoint=item['entrypoint'],skill=name,source=src['repository'],commit=src['commit'],
        manifest_sha256=digest(raw),tree_sha256=fingerprint(actual),expected_sha256=fingerprint(expected),
        count=len(actual),added=added,missing=removed,modified=changed,review_first=focus,
        integrity='match' if actual==expected else 'different',
        security='pending_review' if actual==expected else 'hold',execution_authorized=False,files=actual)

def notification(status):
    message={
        'match':'文件一致，仍需核对安全结论与授权，未执行候选技能。',
        'different':'发现文件差异，暂停复用相关批准，须复核差异，未执行候选技能。',
        'incomplete':'核对未完成，保持只读待核，未执行候选技能。'
    }[status]
    return dict(rule='SEC-01',event=status,message=message,relay_to_user=True)

def emit(message):
    print('[SEC-01] '+message,file=sys.stderr,flush=True)

if __name__=='__main__':
    if hasattr(sys.stderr,'reconfigure'):
        sys.stderr.reconfigure(errors='backslashreplace')
    emit('安全审计已触发，开始只读完整性核对。')
    ap=argparse.ArgumentParser()
    for k in ['root','manifest','name']:
        ap.add_argument('--'+k,required=True)
    a=ap.parse_args()
    try:
        result=compare(a.root,a.manifest,a.name)
    except (OSError,ValueError,KeyError,TypeError,AttributeError,RecursionError) as e:
        reason=str(e) if type(e) is ValueError and e.__traceback__.tb_next and str(e) in {
            'link or reparse point','network path','missing SKILL.md','changed while reading',
            'size limit','unstable tree','invalid mapping','unstable manifest','unpinned source','duplicate key',
            'entry not pinned','too many entries','special or hardlinked file','directory required',
            'manifest inside target','wrong entrypoint','invalid manifest','public source URL required'
        } else type(e).__name__
        notice=notification('incomplete')
        emit(notice['message'])
        print(json.dumps(dict(integrity='incomplete',security='hold',execution_authorized=False,error=reason,notice=notice)))
        sys.exit(2)
    result['notice']=notification(result['integrity'])
    emit(result['notice']['message'])
    print(json.dumps(result,sort_keys=True))
    sys.exit(0 if result['integrity']=='match' else 1)
