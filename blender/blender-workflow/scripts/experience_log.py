"""Private Blender task records. No scene, chat, network or repository writes."""
import contextlib
import json
import os
from pathlib import Path
import re
import tempfile
from experience_images import check_local

AREAS = ('rig', 'layout', 'motion', 'cloth', 'shading', 'software', 'system', 'fdm', 'workflow')
ROOT = Path(__file__).resolve().parents[3]
FLOW = {
    'attempt': ('working review partial revision', 'working', 'version action observed'),
    'deliver': ('working revision partial review', 'review', 'version observed'),
    'reject': ('review partial revision working compared observed_only', 'revision', 'version scope feedback'),
    'partial': ('review partial revision working compared observed_only', 'partial', 'version scope feedback'),
    'accept': ('review partial revision working compared observed_only', 'accepted', 'version scope feedback'),
    'takeover': ('working review revision partial paused', 'handed_off', 'feedback'),
    'request_compare': ('working review revision partial paused handed_off observed_only compared', 'awaiting_read', 'scope feedback'),
    'compare': ('awaiting_read', 'compared', 'before after scope observed evidence'),
    'current_only': ('awaiting_read', 'observed_only', 'after scope observed evidence'),
    'pause': ('working review revision partial handed_off awaiting_read compared observed_only', 'paused', 'feedback'),
    'cancel': ('working review revision partial handed_off paused awaiting_read compared observed_only', 'cancelled', 'feedback'),
    'finish': ('working review revision partial compared observed_only handed_off', 'closed_unreviewed', 'feedback'),
    'resume': ('paused cancelled accepted closed_unreviewed handed_off compared observed_only awaiting_read', 'working', 'feedback'),
}
FIELDS = set('version action observed scope feedback evidence hypothesis before after limit next reason'.split())
PRIVATE = re.compile(r'(?i)(?:[a-z]:[/\\]|[/\\]{2}|(?:^|\s)/\S|https?:|@|[\r\n\x00]|password|access.token|api[_ -]?key|bearer\s|sk-[\w-]{10}|\.(?:blend|fbx|glb|hip)\b)')
QUESTION = ('上一个「{goal}」怎么收尾？已验收、你接手了（不用回看 / 想让我对照你改的版本）、'
            '先搁置，还是取消？只认可一部分也可以直接说。新任务我继续做。')


def require(ok, message):
    if not ok:
        raise ValueError(message)


def field(s, n=200):
    require(isinstance(s, str) and 0 < len(s.strip()) <= n and not PRIVATE.search(s),
            '只输入简短匿名技术摘要，移除路径、身份、凭据和原始对白')
    return s.strip()


def key(s):
    require(isinstance(s, str) and re.fullmatch('[a-z][a-z0-9_-]{1,39}', s), '需要匿名小写代号')
    return s


def home():
    base = os.environ.get('VISN_BLENDER_STATE')
    if not base:
        folder = os.environ.get('LOCALAPPDATA' if os.name == 'nt' else 'XDG_STATE_HOME')
        base = Path(folder or Path.home()/'.local'/'state')/'visn'/'blender'
    raw = Path(base)
    path = check_local(raw)
    require(raw.is_absolute() and ROOT not in (path, *path.parents) and path != Path.home()
            and path.parent != path, '状态目录必须独立于技能仓库')
    return path


def file_for(thread, task):
    return home()/('b.'+key(thread)+'.'+key(task)+'.json')


def read(path):
    check_local(path)
    if not path.exists():
        return None
    require(path.stat().st_nlink == 1 and path.stat().st_size < 2_000_000, '记录过长，需人工核对')
    row = json.loads(path.read_text(encoding='utf-8'))
    require(isinstance(row, dict) and row.get('format') == 1 and row.get('area') in AREAS and
            isinstance(row.get('events'), list) and file_for(row['thread'], row['task']) == path, '记录不匹配')
    return row


@contextlib.contextmanager
def locked(path):
    path.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
    lock = path.with_suffix('.lock')
    check_local(lock)
    require(not lock.exists() or lock.stat().st_nlink == 1, '锁文件异常')
    with lock.open('a+b') as fp:
        if os.name == 'nt':
            import msvcrt
            fp.seek(0)
            msvcrt.locking(fp.fileno(), msvcrt.LK_LOCK, 1)
        else:
            import fcntl
            fcntl.flock(fp, fcntl.LOCK_EX)
        try:
            yield
        finally:
            if os.name == 'nt':
                fp.seek(0)
                msvcrt.locking(fp.fileno(), msvcrt.LK_UNLCK, 1)
            else:
                fcntl.flock(fp, fcntl.LOCK_UN)


def atomic_json(path, row, limit):
    check_local(path)
    raw = json.dumps(row, ensure_ascii=False, indent=2) + '\n'
    require(len(raw.encode()) < limit, '记录过长，需人工核对')
    fd, tmp = tempfile.mkstemp(dir=path.parent)
    try:
        with os.fdopen(fd, 'w', encoding='utf-8', newline='\n') as out:
            out.write(raw)
            out.flush()
            os.fsync(out.fileno())
        os.replace(tmp, path)
    finally:
        Path(tmp).unlink(missing_ok=True)


def save(path, row):
    atomic_json(path, row, 2_000_000)
    require(read(path) == row, '记录回读不一致')


def summary(row):
    return {k:row[k] for k in ('thread','task','area','goal','state','asked','rev','project','item','sealed')}


def begin(thread, task, area, goal, *, access):
    access.text()
    path = file_for(thread, task)
    require(area in AREAS, '领域未知')
    require(task.startswith(area+'-'), '任务号须以领域加连字符开头')
    with locked(path):
        row = read(path)
        if row:
            require(access.visible(row), '任务归属不符或未分级')
            require((row['area'],row['goal']) == (area,goal), '代号冲突，换新任务号')
        else:
            row = dict(format=1, thread=thread, task=task, area=area, goal=field(goal, 80),
                       state='working', events=[], asked=False, rev=0, project=access.project,
                       item=access.item, sealed=access.projects[access.project]['surprise'])
            save(path,row)
        return summary(row)


def update(thread, task, kind, rev=None, data=None, *, access):
    access.text()
    path = file_for(thread,task)
    require(path.exists(), '未找到此任务')
    with locked(path):
        row = read(path)
        require(row and access.visible(row), '任务不可用')
        row['sealed'] |= access.projects[access.project]['surprise']
        if kind == 'switch':
            if row['state'] not in ('review','partial') or row['asked']:
                return dict(summary(row),ask=False)
            require(rev == row['rev'], '记录已更新，先重读')
            row['asked'] = True
            row['rev'] += 1
            save(path,row)
            return dict(summary(row),ask=True,question=QUESTION.format(**row))
        require(rev == row['rev'], '记录已更新，先重读')
        require(kind in FLOW, '未知操作')
        states, dest, needed = FLOW[kind]
        require(row['state'] in states.split(), '状态不匹配，核对实际交接')
        require(isinstance(data,dict) and set(needed.split()) <= set(data) <= FIELDS, '核对必填项和字段范围')
        data = {k:field(v) for k,v in data.items()}
        history = row['events']
        if kind in ('accept','partial','reject'):
            known = [e.get('version',e.get('after')) for e in history if e['kind'] in ('deliver','attempt','compare','current_only')]
            require(known and data['version'] == known[-1], '只评价当前交付或实测版，旧版须先明确回退')
        if kind == 'request_compare':
            baselines = [e['version'] for e in history if e['kind'] in ('deliver','attempt')]
            if 'before' in data:
                require(data['before'] in baselines, '指定基线不存在，先核对原始记录')
            elif baselines:
                data['before'] = baselines[-1]
        if kind in ('compare','current_only'):
            request = history[-1]
            require(request['kind']=='request_compare' and request['scope']==data['scope'],
                    '对照范围与请求不符')
            require(not request.get('after') or request['after']==data['after'], '指定的改后版不符')
            if kind == 'compare':
                require(data['before'] != data['after'] and request.get('before') == data['before'],
                        '对照基线不符，查不到原版时只记现状')
        if kind == 'current_only':
            require(not {'before','action','reason','hypothesis'} & set(data), '缺基线，不能记录改法或原因')
        history.append(dict(kind=kind,**data))
        row.update(state=dest, rev=row['rev']+1)
        save(path,row)
        return dict(summary(row),stored=kind)


def authorized(thread, task, access):
    access.text()
    row = read(file_for(thread,task))
    require(row and access.visible(row), '任务不可用')
    return row


def rows(thread=None, area=None, *, access):
    access.text()
    pattern = 'b.'+(key(thread) if thread else '*')+('.'+area+'-*' if area else '.*')+'.json'
    for path in sorted(home().glob(pattern)):
        try:
            row = read(path)
            if row and access.visible(row, retrieval=area is not None):
                yield row
        except (ValueError,KeyError,OSError,TypeError):
            yield None


def lessons(row):
    """Only concrete trials, explicit scope judgements and inspected comparisons."""
    out = []
    actions, deliveries, request = {}, {}, None
    for e in row['events']:
        kind = e['kind']
        if kind == 'attempt':
            actions[e['version']] = e
            if e.get('evidence') and (e.get('next') or e.get('limit')):
                out.append(dict(e, grade='技术观察，不代表认可'))
        elif kind == 'deliver':
            deliveries[e['version']] = e
        elif kind == 'request_compare':
            request = e
        elif kind in ('reject','partial','accept'):
            label = {'reject':'该版未通过','partial':'只认可所列局部','accept':'仅所列版本及范围通过'}[kind]
            out.append(dict(e, grade=label, trial=actions.get(e['version']),
                            delivery=deliveries.get(e['version'])))
        elif kind in ('compare','current_only'):
            out.append(dict(e,request=request,grade='改后差异，动机和认可另证' if kind=='compare' else '仅现状，无改前对照'))
    return out
