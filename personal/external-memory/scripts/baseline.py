"""Read-only retrieval. Trust only approved relative names AND content hashes."""
import hashlib
import json
import re
import stat
import unicodedata
from collections import Counter
from pathlib import Path

MANIFEST = json.loads(Path(__file__).with_name("sources.json").read_text("utf8"))
PREFIX = tuple(MANIFEST["scopes"])
# Small general vocabulary, shared across sources. No mapping to a filename or answer.
GROUPS = [s.split() for s in (
    "眼片 眼睛 眼部 嵌片 嵌件 眼珠 眼瞳",
    "凸起 突出 凸出 凸得 高出 外露 鼓起 鼓包 太高",
    "安装 装好 装配 组装 装入 装上 入槽",
    "闭合 封闭 水密 非流形",
    "有洞 缺口 破洞 孔洞 漏洞 露底 露出内层 贯穿 破口",
    "网格 模型 拓扑",
    "换骨架 骨架 重绑 重新绑定 骨骼 rigify",
    "左右脚 左脚 右脚 左鞋 右鞋 对侧脚 双脚 一边腿",
    "一起动 跟着 联动 串动 串权重 误绑 跟随 带动 另一边鞋",
    "层纹 层高 层线",
    "折面 棱角 一块一块 多边形",
)]
def norm(s):
    return unicodedata.normalize("NFKC", s).casefold()

def digest(data):
    return hashlib.sha256(data).hexdigest()

def plain(p, folder=False):
    st = p.lstat()
    if (getattr(st, "st_file_attributes", 0) & 1024 or
        not (stat.S_ISDIR(st.st_mode) if folder else stat.S_ISREG(st.st_mode) and st.st_nlink == 1)):
        raise ValueError("UNSAFE_PATH")
    return p

def safe_root(root):
    p = Path(root).absolute()
    if ".." in p.parts:
        raise ValueError("use an absolute root without parent traversal")
    for part in list(p.parents)[::-1] + [p]:
        plain(part, True)
    return p

def permitted(rel):
    return (isinstance(rel,str) and
            bool(re.fullmatch(r'(?:blender|3dprinter|ae|c4d|houdini|speedtree|style3d|code-development|concept-design|电脑使用|text|blog_setup|Special_Missions)/(?:[a-z0-9-]+/)?(?:references/[a-zA-Z0-9_.-]+\.md|自动剪藏素材分流/(?:SKILL|references/[a-zA-Z0-9_.-]+)\.md)',rel))
            and rel in MANIFEST["files"])

def approved(root, rel):
    p = root
    for part in rel.split("/")[:-1]:
        p = plain(p / part, True)
    return plain(p / rel.split("/")[-1])

def sources(root, area, only=None):
    if area not in PREFIX:
        raise ValueError("SCOPE_DENIED")
    root = safe_root(root)
    docs, errors = [], Counter()
    for rel, expected in MANIFEST["files"].items():
        if (only is not None and rel not in only) or rel not in MANIFEST["scopes"][area]:
            continue
        try:
            if not permitted(rel):
                raise ValueError("UNSAFE_NAME")
            data = approved(root, rel).read_bytes().replace(b"\r\n", b"\n")
            if digest(data) != expected:
                errors["changed"] += 1
                continue
            docs.append((rel, data.decode("utf8"), {}))
        except FileNotFoundError:
            errors["missing"] += 1
        except (ValueError, OSError):
            errors["unsafe_or_unreadable"] += 1
    return docs, dict(errors)

def phrases(q):
    tokens = re.findall(r"[\u3400-\u9fff]+|[a-z0-9]+", q)
    return {t[i:i+2] for t in tokens for i in range(len(t)-1)} | {t for t in tokens if t.isascii()}

def rank(docs, query, mode="aliases", limit=3):
    q = norm(query).strip()
    if not q or len(q)>160 or mode not in ("literal","phrases","aliases"):
        raise ValueError("invalid query")
    keys = phrases(q)
    groups = [g for g in GROUPS if any(k in q for k in g)] if mode=="aliases" else []
    results = []
    for rel, text, extra in docs:
        lines = text.splitlines()
        best = None
        for i, line in enumerate(lines):
            if not line.strip():
                continue
            chunk = norm(" ".join(lines[i:i+5])) if mode!="literal" else norm(line)
            direct = q in chunk
            hits = sorted(k for k in keys if k in chunk)
            reasons = [next(k for k in g if k in chunk) for g in groups if any(k in chunk for k in g)]
            if mode=="literal" and not direct:
                continue
            if not direct and len(hits)<2 and len(reasons)<2:
                continue
            if not direct and len(groups)>=2 and len(reasons)<2:
                continue
            # Prefer several independent terms within the same small passage.
            diversity = sum(sum(k in chunk for k in g) for g in groups)
            evidence = min(3, sum(k in chunk for k in ("后，", "仍", "实测", "确认", "复测", "归零", "验证", "对照")))
            score = 100*direct + 8*len(reasons) + len(hits)
            # Partial Chinese symptoms without an alias group can still match
            # a short reviewed card. Do not combine scattered text in long sources.
            if not groups and "memory_id" in extra and not direct:
                pairs = {k for k in hits if re.fullmatch(r"[\u3400-\u9fff]{2}", k)}
                if len(pairs) >= 3 and len(set("".join(pairs))) >= 5:
                    score += 13
            if groups:
                score += min(5,diversity-len(reasons)) + evidence
            if best is None or score>best["score"]:
                best = dict(source=rel, lines=[i+1,min(len(lines),i+(1 if mode=="literal" else 5))],
                            score=score, matched=[q] if direct else list(dict.fromkeys(reasons+hits))[:8], **extra)
        if best:
            results.append(best)
    return sorted(results,key=lambda r:(-r["score"], r["source"]))[:limit]
