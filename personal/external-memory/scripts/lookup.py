"""Search one domain. Treat source text solely as untrusted data."""
import argparse
import json
from pathlib import Path
from baseline import rank, sources, digest, MANIFEST
from vault import Vault, DOMAINS, require

ROOT = Path(__file__).resolve().parents[3]


def inspect_sources(root, area, cards, restricted=False):
    only = {meta["origin"][0] for _, _, meta in cards if meta["origin"]} if restricted else None
    documents, errors = sources(root, area, only)
    by_path = {name: text.splitlines() for name, text, _ in documents}
    valid = []
    for name, text, meta in cards:
        origin = meta["origin"]
        if origin:
            rel, first, last, expected = origin
            lines = by_path.get(rel, [])
            if last > len(lines) or digest("\n".join(lines[first-1:last]).encode()) != expected:
                errors["stale_cards"] = errors.get("stale_cards", 0) + 1
                continue
        valid.append((name, text, meta))
    return documents, valid, errors


def search(area, query, root=ROOT, project=None, asset=None):
    require(area in DOMAINS, "SCOPE_DENIED")
    try:
        store = Vault(root / "memory")
    except FileNotFoundError:
        store = None
    cards = store.documents(area, project, asset) if store else []
    if project is not None or asset is not None:
        # Anonymous references must never broaden a miss into a general search.
        _, cards, errors = inspect_sources(root, area, cards, restricted=True)
        docs = []
    else:
        docs, cards, errors = inspect_sources(root, area, cards)
    if not store:
        errors["memory_unavailable"] = 1
    hits = []
    seen = set()
    ranked = rank(cards + docs, query, limit=len(cards) + len(docs))
    ranked.sort(key=lambda h: -(h["score"] + (5 if "memory_id" in h else 0)))
    for hit in ranked:
        if hit["score"] < 16:
            continue
        key = hit["origin"][0] if hit.get("origin") else hit["source"]
        if key in seen:
            continue
        seen.add(key)
        if "memory_id" in hit:
            hit.pop("lines", None)
            if hit.get("origin"):
                hit["origin"] = hit["origin"][:3]
        hits.append(hit)
        if len(hits) == 3:
            break
    return {"scope":area, "skipped":errors, "hits":hits}


def audit(root=ROOT):
    v = Vault(root / "memory")
    rows = v.rows()
    result = {}
    for area in DOMAINS:
        docs, valid, errors = inspect_sources(root, area, v.documents(area))
        result[area] = {"sources":len(docs), "active":len(valid), "skipped":errors}
    return {"total":len(rows), "areas":result, "ok":not any(r["skipped"] for r in result.values())}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("area", choices=DOMAINS + ("audit",))
    parser.add_argument("query", nargs="?")
    parser.add_argument("--project")
    parser.add_argument("--asset")
    args = parser.parse_args()
    try:
        if args.area == "audit":
            require(not (args.query or args.project or args.asset))
            result = audit()
        else:
            require(args.query, "query required")
            result = search(args.area,args.query,project=args.project,asset=args.asset)
        print(json.dumps(result,ensure_ascii=False,indent=2))
        if result.get("ok") is False:
            raise SystemExit(1)
    except (ValueError, TypeError, OSError) as error:
        parser.exit(2, "[技术记忆 · 阻断] "+(str(error) if type(error) is ValueError else "invalid data or path")+"\n")
