"""Local policy for the Blender CLI. State never belongs in a Git checkout."""
import contextlib
from dataclasses import dataclass
import json
from pathlib import Path
import re

import experience_log as log
from experience_log import require
from experience_images import check_local, prepare, read_image

BOUNDARIES = dict(company='exclude', unclassified='withhold', cloud='separate_permission',
                  github='never_auto_write', surprise_release='explicit_delivery_only',
                  cross_project_during_surprise=False, recheck_at_use=True,
                  retroactive_release=False)
IMAGE_ONLY = dict(only='approved_png', text=False, ocr=False, caption=False,
                  original=False, git=False, fallback='withhold')


def parse(data):
    def unique(pairs):
        result = dict(pairs)
        require(len(result) == len(pairs), '分级草案字段重复')
        return result
    require(len(data) <= 262144, '分级文件过大')
    return json.loads(data.decode('utf-8-sig'), object_pairs_hook=unique)


def code(value):
    require(isinstance(value, str) and re.fullmatch('[a-z0-9][a-z0-9_-]{0,39}', value),
            '素材须为匿名小写代号')
    return value


def digest(value):
    require(isinstance(value, str) and re.fullmatch('[0-9a-f]{64}', value), '必须核对文件指纹')
    return value


def exact(o, expected):
    return isinstance(o, dict) and o == expected and all(type(o[k]) is type(v) for k,v in expected.items())


def validate(doc):
    require(isinstance(doc, dict) and set(doc) == {'format','mode','projects','exceptions','boundaries'}
            and doc['format'] == 'visual-project-policy/07' and doc['mode'] == 'draft_only'
            and exact(doc['boundaries'], BOUNDARIES), '分级版本或固定边界不符')
    projects, exceptions = {}, {}
    require(isinstance(doc['projects'], list) and 1 <= len(doc['projects']) <= 60
            and isinstance(doc['exceptions'], list), '分级清单异常')
    for r in doc['projects']:
        require(isinstance(r, dict) and set(r) == {'id','grade','scope','surprise'}
                and isinstance(r['id'], str) and re.fullmatch('[PX][0-9]{2,4}', r['id'])
                and r['id'] not in projects and r['grade'] in ('standard','review','off')
                and r['scope'] in ('project','personal') and type(r['surprise']) is bool,
                '项目代号、级别或范围不符')
        projects[r['id']] = r
    for x in doc['exceptions']:
        asset = code(x['asset'])
        require(x['project'] in projects and asset not in exceptions and
                exact(x, dict(IMAGE_ONLY, project=x['project'], asset=asset, sha256=digest(x['sha256']))),
                '单图例外缺失、冲突或超出许可')
        exceptions[asset] = x
    if any(k.startswith('P') for k in projects):
        require(exceptions, '内置分级缺少已批准的单图约束，请使用原版导出')
    return projects, exceptions


def policy_file():
    return check_local(log.home()/'project-policy.json')


def load(path):
    if not path.exists():
        return None
    require(path.stat().st_size <= 262144 and path.stat().st_nlink == 1, '分级文件异常')
    state = parse(path.read_bytes())
    require(isinstance(state, dict) and set(state) == {'rev','draft','images','approved'}
            and type(state['rev']) is int and state['rev'] > 0
            and isinstance(state['images'], dict) and isinstance(state['approved'], dict), '分级状态异常')
    projects, exceptions = validate(state['draft'])
    for k, val in state['images'].items():
        require(code(k) and isinstance(val,dict) and set(val) == {'owner','sha256','sealed'}
                and type(val['sealed']) is bool and
                val['owner'] in projects and digest(val['sha256']), '图像登记异常')
    for k, owner in state['approved'].items():
        require(owner in projects and k in state['images'] and
                state['images'][k]['owner'] == owner, '单项许可异常')
    return state


def store(path, state):
    state['rev'] += 1
    log.atomic_json(path, state, 262144)
    require(load(path) == state, '分级回读不一致')
    return {'policy_rev':state['rev']}


def change(action, rev, project=None, draft=None, confirmed=False, item=None):
    path = policy_file()
    if draft is not None:
        new, limits = validate(draft)
    with log.locked(path):
        state = load(path)
        require((state['rev'] if state else 0) == rev, '分级已变化，重新读取后再决定')
        if action == 'import':
            require(draft is not None, '未提供分级')
            if state:
                old, existing = validate(state['draft'])
                require(old.keys() <= new.keys() and all(not p['surprise'] or new[k]['surprise']
                        for k,p in old.items()), '不得通过旧草案移除项目或解除保护')
                require(all(limits.get(k) == x for k,x in existing.items()),
                        '不得通过导入删除或替换单图例外')
                for k in limits.keys() - existing.keys():
                    # Drop the old reference, never remove or fall back to the original.
                    state['images'].pop(k, None)
                grades = ['off','review','standard']
                broader = any(grades.index(new[k]['grade']) > grades.index(p['grade'])
                              or (p['scope']=='project' and new[k]['scope']=='personal')
                              for k,p in old.items())
                require(not broader or confirmed, '扩大权限需本人明确确认')
                state.update(draft=draft, approved={})
            else:
                state = dict(rev=0, draft=draft, images={}, approved={})
        else:
            require(state is not None, '请先应用本机分级')
            projects, exceptions = validate(state['draft'])
            require(project in projects, '项目待分级')
            row = projects[project]
            if action == 'approve':
                require(confirmed and row['grade']=='review' and code(item) and
                        state['images'].get(item,{}).get('owner') == project, '须先核对本机单图')
                crop = item in exceptions
                sha = exceptions[item]['sha256'] if crop else state['images'][item]['sha256']
                read_image(log.home(),project,item,sha,crop=crop)
                state['approved'][item] = project
            else:
                require(action=='lock' or (action=='delivered' and row['surprise'] and confirmed),
                        '需要本人明确确认已经送达')
                row['surprise'] = action=='lock'
        return store(path, state)


@dataclass(frozen=True)
class Access:
    state: dict
    project: str
    item: str = None

    def __post_init__(self):
        projects, limits = validate(self.state['draft'])
        object.__setattr__(self,'projects',projects)
        object.__setattr__(self,'limits',limits)
        require(self.project in projects, '项目尚未分级')
        if self.item is not None:
            code(self.item)

    def decide(self, owner=None, item=None, dest='local', sealed=False):
        owner = self.project if owner is None else owner
        if owner not in self.projects or dest not in ('local','git'):
            return 'blocked'
        src, target = self.projects[owner], self.projects[self.project]
        if 'off' in (src['grade'],target['grade']):
            return 'blocked'
        cross = owner != self.project
        if item is not None:
            image = self.state['images'].get(code(item))
            if image:
                if image['owner'] != owner:
                    return 'blocked'
                sealed = sealed or image['sealed']
        if cross and (sealed or src['surprise'] or target['surprise'] or
                      src['scope']!='personal' or target['grade']!='standard'):
            return 'blocked'
        if dest=='git' and (cross or sealed or src['surprise'] or src['grade']!='standard'):
            return 'blocked'
        if item is not None:
            code(item)
            bound = self.limits.get(item)
            if bound:
                if bound['project'] != owner or dest!='local':
                    return 'blocked'
                if src['grade']=='review' and (cross or self.state['approved'].get(item)!=owner):
                    return 'review'
                return 'crop'
        if src['grade']=='review':
            if cross or not item or self.state['approved'].get(item)!=owner:
                return 'review'
            image = self.state['images'][item]
            read_image(log.home(),owner,item,image['sha256'],crop=False)
        return 'candidate' if dest=='git' else 'local'

    def text(self):
        require(self.decide(self.project,self.item)=='local', '不允许文字检索或沉淀，请核对分级与例外')

    def visible(self, row, *, retrieval=False):
        if 'project' not in row or 'item' not in row or type(row.get('sealed')) is not bool:
            return False
        owner, item = row['project'], row['item']
        if not isinstance(owner,str) or (not retrieval and (owner,item)!=(self.project,self.item)):
            return False
        if self.item is not None and item != self.item:
            return False
        return self.decide(owner,item,sealed=row['sealed']) == 'local'

    def picture(self, owner=None, source=None, sha=None):
        owner = self.project if owner is None else owner
        item = code(self.item)
        result = self.decide(owner,item)
        crop = item in self.limits
        if source is not None:
            require(owner==self.project and result in ('crop','local','review'), '禁止登记该素材')
            # A review item is staged privately only after explicit selection, never served here.
            expected = self.limits[item]['sha256'] if crop else digest(sha)
            old = self.state['images'].get(item, {})
            require(old.get('sha256',expected)==expected,'已绑定另一版本，请使用新代号')
            meta = dict(owner=owner,sha256=expected,
                        sealed=old.get('sealed',False) or self.projects[owner]['surprise'])
            prepare(Path(source),log.home(),owner,item,expected,crop=crop)
            if old == meta:
                return {'policy_rev':self.state['rev']}
            self.state['images'][item] = meta
            return store(policy_file(),self.state)
        require(result in ('crop','local'), '不允许提供图片')
        require(item in self.state['images'], '本机尚未登记该图片')
        entry = self.limits.get(item) if crop else self.state['images'].get(item)
        require(entry, '没有已核对的本机图像')
        return read_image(log.home(),owner,item,entry['sha256'],crop=crop)


@contextlib.contextmanager
def session(project, item=None):
    path = policy_file()
    require(path.is_file(), '尚未导入本机分级，暂停私库读写')
    with log.locked(path):
        state = load(path)
        require(state, '分级不可用')
        yield Access(state,project,item)
