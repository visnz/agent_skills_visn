"""Read the existing domain lookup + Blender evidence, and keep private task feedback."""
import argparse
from collections import Counter
from hashlib import sha256
import json
import math
import os
from pathlib import Path
import re
import subprocess
import sys
import unicodedata
import experience_policy as policy
from experience_images import make_receipt
from experience_log import (AREAS, FLOW, ROOT, authorized, begin, field, lessons,
                            require, rows, summary, update)

INDEX = Path(__file__).resolve().parents[1]/'references'/'experience-cases.jsonl'
LOOKUP = ROOT/'personal'/'external-memory'/'scripts'/'lookup.py'
PACK = {'cases':'d9809aeb52a261ebb21976e01e9b299d4714a21f557f3892ca60eda7cf401066',
        'references':'eaea9ff38639a3eb64099bae27e29c2ad9bf270168bf4e9448cf47125c054e52'}


def original(area, query, project=None, asset=None):
    """Run the repository's domain reader with the same scope. No package code."""
    args = [sys.executable, '-E','-s','-B','-X','utf8',str(LOOKUP),area,query]
    for flag,value in (('--project',project),('--asset',asset)):
        if value is not None:
            args.extend((flag,field(value,60)))
    try:
        if not LOOKUP.is_file() or LOOKUP.resolve() != LOOKUP:
            raise OSError
        cp = subprocess.run(args,cwd=ROOT,capture_output=True,timeout=20,check=True)
        data = json.loads(cp.stdout.decode('utf-8'))
        require(data['scope']==area and isinstance(data['hits'],list),'原检索范围异常')
        return data
    except (OSError,ValueError,KeyError,TypeError,subprocess.SubprocessError):
        return {'hits':[],'skipped':{'lookup_unavailable':1}}


def packfile(folder, name):
    file = Path(folder)/'data'/(name+'.jsonl')
    require(file.is_file() and not file.is_symlink() and file.stat().st_size <= 1_000_000,
            '02 数据缺失或异常')
    data = file.read_bytes().replace(b'\r\n',b'\n')
    require(sha256(data).hexdigest()==PACK[name], '02 数据与核对版本不同')
    return {c['id']:c for c in map(json.loads,data.decode('utf-8').splitlines())}


def catalog(area, folder, skipped):
    cards = {}
    for line in INDEX.read_text(encoding='utf-8').splitlines():
        card = json.loads(line)
        if area and card['domain']!=area:
            continue
        cards[card['id']] = card
    if folder:
        try:
            for name,card in packfile(folder,'cases').items():
                if any(s['current'].startswith(('blender/','houdini/')) for s in card['sources']):
                    continue  # never override a stale local case
                if area and card['domain'] != area:
                    continue
                card['external'] = [s['original'] for s in card['sources']]
                cards[name] = card
        except (ValueError,OSError):
            skipped.append('02 案例包不可用或校验失败')
    return cards


def verify(card):
    evidence = []
    for relative, expected, spans in card.get('proof',[]):
        path = ROOT/relative
        try:
            if (not relative.startswith(('blender/','houdini/')) or path.resolve()!=path
                    or ROOT not in path.parents or path.suffix != '.md'):
                return None
            source = path.read_bytes().replace(b'\r\n',b'\n')
            if sha256(source).hexdigest() != expected:
                return None
            evidence.append({'source':relative,'lines':spans})
        except OSError:
            return None
    return evidence or card.get('external')


def norm(s):
    return unicodedata.normalize('NFKC',s).casefold().strip()


def tokens(s):
    s = re.sub(r'有没有|没有|原来那|当时|之前|以前|那次|怎么|原来|是不是|不是|到底|我想|有现成|在吗|上次|参数|哪个|为什么',' ',s)
    parts = re.findall(r'[\u3400-\u9fff]+|[a-z][a-z0-9_+]*',norm(s))
    result = set()
    for w in parts:
        if w.isascii():
            if len(w)>1 and w not in ('blender','eevee','cycles','the','gui'):
                result.add(w)
        else:
            result.update(w[i:i+n] for n in (2,3) for i in range(len(w)-n+1))
    return {t for t in result if not t.startswith('的')}


# Require co-occurrence for ambiguous colloquial cues. These add terms, not answers.
CUES = (
    ('光泽 双响应', '卡通|风格化|三渲二|npr', 'mix|光泽|亮斑|高光'),
    ('合成迁移 效果栈', '后期|合成', '堆叠|迁移|降版|5.2|低一版'),
    ('迁移动画 分层action', '动画|关键帧', '上级|接管|搬到|迁移', '曲线|噪声|动作|noise'),
    ('水波法线', '湖|海面|水面', '细碎|起伏|细小|弄皱|细纹', '资产|主库|节点|噪声|噪波'),
    ('碰撞涟漪 同心圆', '雷达|靶子|圆环|年轮|圈|波纹', '水|湖|脚|沙滩|浪|圆环|整齐'),
    ('造浪板 回流', '礁石|岩石|造浪|退水|潮水|浪头', '流向|反向|漩涡|绕|回卷|冲上|上滩'),
    ('发光点 渲染变慢', '小亮点|弱发光|发光粒子|发光网格', '等|慢|耗时|卡|性能'),
    ('砖块 灰缝 污渍', '砖|接缝|灰缝|砂浆', '脏|风化|老墙|污|规整'),
    ('纯推拉 视轴', '相机|机组|机器|机位|镜头|摄影机|摄像机', '往后|后退|拉远|往远|推近|后撤|退后', '上沿|上移|偏|飘|顶|歪|漂|跑'),
    ('主体固定 穿帮', '主体|演员|人物', '不动|原位|定住|固定', '避开|露出|没搭|穿帮'),
    ('C点 仅影响父级', 'c点|环绕中心|旋转中心', '机位|相机|镜头|摄像机'),
    ('角色一拍二', '人物|角色|人像', '一格一格|一动一停|停一帧|隔帧|一顿|抽帧', '镜头|相机|推镜|运镜|每帧'),
    ('马尾 侧摆', '发尾|发圈|发束|辫子|马尾|扎起来的头发', '甩|摇|摆|歪|斜|偏|倒'),
    ('呼吸 NLA', '吸气|吐气|喘息|呼气|肩膀起伏', '循环|pose|动作|姿势|覆盖|抬起'),
    ('串权重 左鞋', '鞋|对侧|另.?只脚', '左|右|另一边', '踢|抬|跟|拖|抽|联动|串'),
    ('分组 子级归零', '父级|父物体|打组|成组|子物体', '零|相对|偏移|差值'),
    ('链接资产 本地化', '资产库|浏览器|集合实例', '拖|追加|append', '灰|改不|不能改|编辑|材质'),
    ('模型转换 转换警告', '场景|模型|工程|格式|导入', '转换|转过来|转完|转换器', '缺|丢|漏|警告'),
)


def expand(query):
    s = re.sub(r'\s+', '', norm(query))
    return ' '.join(g[0] for g in CUES if all(re.search(r,s) for r in g[1:]))


def rank(cards, q, terms, engine):
    query = norm(q)
    extra = norm(terms+' '+expand(q))
    front, other = tokens(query), tokens(extra)
    bags, freq = [],Counter()
    for card in cards:
        aliases = [norm(a) for a in card.get('aliases',[]) if len(a)>=2]
        core = tokens(' '.join([card['title']]+aliases))
        context = tokens(' '.join(card.get(k,'') for k in
                         ('feedback','change','observation','decision','scope','boundary','test')))
        intent = tokens(card.get('status','')+' '+card.get('decision',''))
        if re.search('回退|恢复|退回|撤回|回滚',card.get('change','')):
            intent |= {'回退','撤回','回滚','恢复','退回'}
        if re.search('回退|往回退|退回|回滚|撤|恢复|认可|验收|接手',query+' '+extra):
            core |= intent
        bags.append((card,aliases,core,context))
        freq.update(core|context)
    scored = []
    for c,aliases,core,context in bags:
        def weight(t):
            return (1.0+math.log((len(bags)+1)/(freq[t]+1))) * (1.4 if len(t)>2 else 1)
        matches = (front|other) & (core|context)
        exact = [a for a in aliases if a in query or a in extra]
        score = sum(weight(t)*(1 if t in core else .60)* (1 if t in front else .77) for t in sorted(matches))
        score += sum(3.0+min(len(a),6) for a in set(exact))
        if '回退' in core and re.search('回退|回滚|退回|撤回|往回退',query+' '+extra):
            if not (matches - {'回退','回滚','退回','恢复','撤回'}):
                continue
            score += 8
        if c['title'] in q:
            score += 12
        if c["title"] not in q and not exact and len(matches) == 1 and len(next(iter(matches))) == 2:
            continue
        # Two loose character pairs are weak evidence in a large catalog.
        floor = 5.0 if aliases and len(matches)<=2 and all(len(t)==2 for t in matches) else 2.9
        if not exact and (score < floor or (not matches & core and score < 5.5)):
            continue
        mismatch = bool(engine and c.get('engine','neutral') not in (engine,'neutral','any'))
        scored.append((score*(.7 if mismatch else 1),c,mismatch,sorted(set(exact) or matches,key=lambda t:(-len(t),t))[:4]))
    return sorted(scored,key=lambda e:(-e[0],e[1]['id']))


def display(c, proof, full=False):
    keys = ['id','title','domain','status','engine','feedback','change','decision','verdict','related','boundary','test']
    if full or not c.get('feedback'):
        keys.append('observation')
    obj = {k:c[k] for k in keys if k in c}
    obj['evidence'] = proof
    obj['options'] = c['routes'] if full else [t['when'] for t in c['routes']]
    obj.setdefault('decision','未单列用户评价，查原文。技术结果不能证明验收。')
    return obj


def detail(name, folder=None):
    skipped = []
    card = catalog(None,folder,skipped).get(name)
    require(card,'案例不在当前索引或 02 未连接')
    proof = verify(card)
    require(proof,'原证据有变化或缺失，请回查')
    obj = display(card,proof,True)
    if folder:
        try:
            refs = packfile(folder,'references')
            obj['attachments'] = {k:{f:refs[k][f] for f in ('title','url','version','engine','locator','summary','check')}
                                  for opt in obj['options'] for k in opt['ids']}
        except (KeyError,OSError,ValueError):
            skipped.append('附件包不可用或校验失败')
    return dict(obj,skipped=skipped)


def lesson_text(event):
    parts = [event] + [event[k] for k in ('trial','delivery','request') if event.get(k)]
    return ' '.join(e.get(k,'') for e in parts for k in
                    ('scope','feedback','observed','action','reason','limit','next'))


def select_lessons(events, q, terms):
    if len(events) <= 5:
        return events
    query = tokens(q+' '+terms)
    chosen = {len(events)-1}
    for kind in ('reject','partial','accept'):
        indices = [i for i,e in enumerate(events) if e['kind']==kind]
        if indices:
            chosen.add(indices[0] if kind=='reject' else indices[-1])
    order = sorted(range(len(events)),
                   key=lambda i:(len(query & tokens(lesson_text(events[i]))), i), reverse=True)
    for i in order:
        if len(chosen)>=5:
            break
        chosen.add(i)
    return [events[i] for i in sorted(chosen)]


def search(area, q, terms='', engine=None, folder=None, project=None, asset=None, *, access=None):
    if access:
        access.text()
    require(area in AREAS,'领域未知')
    q = field(q,160)
    if terms:
        terms = field(terms)
    base = original(area,q,project,asset)
    if project is not None or asset is not None:
        return {'mode':'restricted','memory':base}
    skips, hits, mine = [],[],[]
    try:
        cards = catalog(area,folder,skips)
        for _,c,mm,why in rank(cards.values(),q,terms,engine):
            proof = verify(c)
            if not proof:
                skips.append(c['id']+' 原文缺失或变化，未采用')
                continue
            hits.append(dict(display(c,proof),matches=why,engineMismatch=mm))
            if len(hits)==3:
                break
    except (OSError,ValueError,TypeError,KeyError):
        skips.append('历史索引异常')
    try:
        bank = []
        for row in (rows(area=area,access=access) if access else ()):
            if row is None:
                skips.append('一条私有记录无法校验')
                continue
            if row['area']!=area:
                continue
            events = lessons(row)
            if events:
                bank.append(dict(id=row['thread']+'/'+row['task'], title=row['goal'],row=row,lessons=events,
                                 observation=' '.join(map(lesson_text,events))))
        for _,v,_,why in rank(bank,q,terms,engine)[:2]:
            mine.append(dict(summary(v['row']),matches=why,lessons=select_lessons(v['lessons'],q,terms),
                             omitted=max(0,len(v['lessons'])-5)))
    except (OSError,ValueError,TypeError,KeyError):
        skips.append('本机复盘不可用')
    return dict(mode='local+02' if folder and not any('02' in s for s in skips) else 'local',
                memory=base,personal=mine,cases=hits,skipped=skips,expanded=expand(q),
                private_scope='authorized' if access else 'public-only')


def run(a, access):
    if a.cmd == 'policy':
        require(not a.file and a.rev is None and not a.confirmed, '检查不执行变更')
        sealed = False
        if a.thread or a.task:
            require(not a.owner, '不能切换已绑定记录的来源')
            require(a.thread and a.task, '请同时指定会话与任务')
            sealed = authorized(a.thread,a.task,access)['sealed']
        decision = access.decide(a.owner,a.item,a.dest,sealed)
        return dict(decision=decision,policy_rev=access.state['rev'],git_write=False)
    if a.cmd in ('image','report'):
        require(not sys.stdout.isatty(), '图片只通过本机二进制管道交付')
        if a.cmd=='report':
            # Render the explicit batch only. Never scan the vault or return a partial report.
            require(a.item and len(a.item)<=64 and len(set(a.item))==len(a.item), '需指定本批各图片')
            pictures=((key, key in access.limits,
                       policy.Access(access.state,access.project,key).picture()) for key in a.item)
            data=make_receipt(pictures)
        else:
            data=access.picture(a.owner)
        sys.stdout.buffer.write(data)
        sys.stdout.buffer.flush()
        return None
    if a.cmd == 'attach':
        require(a.item,'需要素材代号')
        return access.picture(source=a.file,sha=a.sha256)
    if access:
        access.text()
    if a.cmd in ('find','begin'):
        result = search(a.area,a.query,a.terms,a.engine,a.pack,getattr(a,'project',None),
                        getattr(a,'asset',None),access=access)
        if a.cmd == 'begin':
            result['tracking'] = begin(a.thread,a.task,a.area,a.query,access=access)
        return result
    if a.cmd == 'read':
        return detail(a.case,a.pack)
    if a.cmd == 'pending':
        return [summary(r) for r in rows(thread=a.thread,access=access) if r and r['state'] in
                ('review','partial','awaiting_read','revision','working')]
    if a.cmd == 'show':
        return authorized(a.thread,a.task,access)
    if a.cmd == 'switch':
        result = update(a.thread,a.task,'switch',a.rev,access=access)
        if result['sealed'] or access.projects[access.project]['surprise']:
            # A handoff may run at a task boundary. Never echo the previous subject.
            return dict(ask=result['ask'],rev=result['rev'])
        return result
    raw = sys.stdin.buffer.read(16385)
    require(len(raw)<=16384,'摘要过长')
    return update(a.thread,a.task,a.kind,a.rev,policy.parse(raw),access=access)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    cmd = p.add_subparsers(dest='cmd',required=True)
    for name in ('find','begin','read','show','pending','switch','record','policy','image','attach','report'):
        s = cmd.add_parser(name)
        s.add_argument('--local-project',help='Agent 沿用的本机匿名代号，未设置例外时按常规使用')
        s.add_argument('--item',action='append' if name=='report' else 'store',
                       help='本机素材代号，呈报多张时可重复传入')
        s.add_argument('--source',choices=['personal','unknown','company','cloud'],default='personal')
        s.add_argument('--flag',action='store_true',help='已知有未处理的限制，暂停处理')
        if name in ('find','begin'):
            s.add_argument('area',choices=AREAS)
            s.add_argument('query')
            s.add_argument('--terms',default='')
            s.add_argument('--engine',choices=['cycles','eevee'])
        if name in ('find','begin','read'):
            s.add_argument('--pack',default=os.environ.get('VISN_BLENDER_RAG'))
        if name == 'read':
            s.add_argument('case')
        if name == 'find':
            s.add_argument('--project')
            s.add_argument('--asset')
        if name in ('begin','show','record','switch','pending','policy'):
            s.add_argument('--thread',required=name!='policy')
            if name != 'pending':
                s.add_argument('--task',required=name!='policy')
        if name in ('record','switch','policy'):
            s.add_argument('--rev',type=int,required=name!='policy')
        if name == 'record':
            s.add_argument('kind',choices=sorted(FLOW))
        if name in ('policy','image'):
            s.add_argument('--owner',help='跨项目时的来源项目')
        if name=='policy':
            s.add_argument('action',choices=['status','import','check','lock','delivered','approve','crop'])
            s.add_argument('--dest',choices=['local','cloud','git'],default='local')
            s.add_argument('--confirmed',action='store_true')
            s.add_argument('--file',help='旧版 JSON 或本人指定的独立裁片')
        if name=='attach':
            s.add_argument('--file',required=True)
            s.add_argument('--sha256',help='可选的原图指纹，裁片始终核对原来指定的指纹')
    a = p.parse_args()
    require(a.source not in ('company','cloud') and not a.flag,'已知限制或远程请求，暂停本机私库操作')
    if a.cmd=='policy' and a.action!='check':
        require(a.dest=='local' and not a.owner and not a.thread and not a.task,'分级变更只限本机项目')
        require(not a.item or a.action in ('approve','crop'),'项目级操作不能指定素材')
        require(not a.file or a.action in ('import','crop'),'此操作无需文件')
        if a.action=='status':
            state=policy.load(policy.policy_file())
            result={'policy_rev':state['rev'] if state else 0}
            if a.local_project:
                rules=policy.validate(state['draft'])[0] if state else {}
                result['project']=rules.get(a.local_project) or policy.ordinary(a.local_project)
            return result
        require(a.rev is not None,'必须先核对最新分级版本')
        draft=None
        if a.action=='import':
            require(not a.local_project,'导入是整份分级操作')
            require(a.file,'请指定分级草案文件')
            path=policy.check_local(Path(a.file))
            require(path.suffix.lower()=='.json' and path.stat().st_size<=65536,'草案格式异常')
            draft=policy.parse(path.read_bytes())
        return policy.change(a.action,a.rev,a.local_project,draft,a.confirmed,a.item,a.file)
    if not a.local_project:
        require(a.cmd in ('find','read') and not a.item,'私库操作需沿用本机匿名项目代号')
        return run(a,None)
    item=None if a.cmd=='report' else a.item
    with policy.session(a.local_project,item,writing=a.cmd in ('begin','record','switch','attach')) as access:
        return run(a,access)


if __name__ == '__main__':
    try:
        result=main()
        if result is not None:
            print(json.dumps(result,ensure_ascii=False,indent=2))
    except (ValueError,OSError,TypeError,KeyError,RecursionError) as e:
        message = str(e) if type(e) is ValueError else '读取或格式异常，请检查输入、目录与现有记录'
        sys.exit('Blender 经验记录未完成，请先回读确认。'+message)
