"""Import one prepared appearance using the application's own SQLite workflow."""

import argparse
from contextlib import closing
import hashlib
import json
from pathlib import Path
import sqlite3
import sys


def sha256(data):
    return hashlib.sha256(data).hexdigest()


def open_database(path, mode):
    conn = sqlite3.connect(path.as_uri() + f"?mode={mode}", uri=True, timeout=10)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys=ON")
    return conn


def source_paths(args, manifest):
    if args.source:
        return args.source
    sources = manifest.get("sources", {})
    if not isinstance(sources, dict) or not all(isinstance(v, str) for v in sources.values()):
        raise ValueError("JSON sources 应为角色到文件名的映射，也可用 --source 明确指定参考图")
    directory = args.sources_dir or args.metadata.parent
    paths = []
    for filename in sources.values():
        if not filename:
            continue
        name = Path(filename)
        if name.name != filename or name.is_absolute():
            raise ValueError("JSON sources 只接受文件名，请用 --source 指定其他路径")
        paths.append(directory / name)
    return paths


def verify_item(conn, assets, library, asset_id, fields, main, sources, private):
    item = library.get_appearance(conn, asset_id)
    expected_fields = {
        "title": fields["title"].strip(),
        "notes": fields["notes"].strip(),
        "category": fields["category"],
        "media_type": fields["media_type"],
        "tags": library.parse_tags(fields["tags"]),
        "is_private": int(private),
        "sha256": sha256(main),
        "bytes": len(main),
    }
    if not item or any(item[key] != value for key, value in expected_fields.items()):
        raise ValueError("资产详情与准备的内容不一致")
    if json.loads(item["metadata_json"]) != fields["metadata"]:
        raise ValueError("JSON 扩展元数据不一致")
    main_path = assets / item["rel_path"]
    if main_path.read_bytes() != main:
        raise ValueError("主图内容不一致")
    library.image_type(library.thumbnail_path(main_path).read_bytes())
    if len(item["sources"]) != len(sources):
        raise ValueError("参考图数量不一致")
    for index, (row, original) in enumerate(zip(item["sources"], sources)):
        if row["position"] != index or (assets / row["rel_path"]).read_bytes() != original:
            raise ValueError(f"第 {index + 1} 张参考图的顺序或内容不一致")
    return item


def verify_sync_log(conn, asset_id, item, revision_before=0):
    """Verify a new import or its complete retained creation history."""
    tables = ("library_assets", "library_asset_tags", "appearance_details",
              "appearance_source_images")
    records = {table: [] for table in tables}
    rows = conn.execute(
        "SELECT tab,prior,next FROM sync_log WHERE seq>? AND "
        "(json_extract(next,'$.asset_id')=? OR json_extract(prior,'$.asset_id')=?) "
        "ORDER BY seq", (revision_before, asset_id, asset_id),
    )
    for row in rows:
        if row["tab"] in records:
            current = json.loads(row["next"]) if row["next"] else None
            records[row["tab"]].append((row["prior"], current))

    assets = records["library_assets"]
    tags = records["library_asset_tags"]
    details = records["appearance_details"]
    sources = records["appearance_source_images"]

    # A retained update/delete history cannot be attributed to one creation.
    # In that case report an inconclusive import-log check without writing.
    def inserts(entries):
        return all(prior is None and isinstance(current, dict)
                   for prior, current in entries)

    def matches(current, expected, keys):
        return all(current.get(key) == expected[key] for key in keys)

    valid = (
        len(assets) == 1 and inserts(assets)
        and matches(assets[0][1], item, ("title", "notes", "sha256", "bytes", "rel_path"))
        and len(tags) == len(item["tags"]) and inserts(tags)
        and {current.get("tag") for _, current in tags} == set(item["tags"])
        and len(sources) == len(item["sources"]) and inserts(sources)
        and all(matches(current, expected, ("source_id", "position", "rel_path"))
                for (_, current), expected in zip(sources, item["sources"]))
        and bool(details) and details[0][0] is None
        and all(isinstance(current, dict) for _, current in details)
        and matches(details[-1][1], item, ("category", "media_type", "is_private", "metadata_json"))
    )
    if not valid:
        raise RuntimeError(f"资产内容已存在，但无法从当前日志核验完整入库记录：{asset_id}")
    return {table: len(entries) for table, entries in records.items() if entries}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for key in ("project-dir", "db", "assets-dir", "main", "metadata"):
        parser.add_argument(f"--{key}", type=Path, required=True)
    parser.add_argument("--sources-dir", type=Path)
    parser.add_argument("--source", type=Path, action="append", help="原参考图，可重复且按顺序传入")
    parser.add_argument("--private", action="store_true")
    parser.add_argument("--apply", action="store_true", help="实际入库，默认只读核对")
    args = parser.parse_args()

    project = args.project_dir.resolve(strict=True)
    db_path = args.db.resolve(strict=True)
    assets = args.assets_dir.resolve(strict=True)
    if not (project / "soundsea" / "library.py").is_file() or not db_path.is_file() or not assets.is_dir():
        raise ValueError("项目、数据库或素材目录无效")
    sys.path.insert(0, str(project))
    from soundsea import DATA_VERSION, library

    text = args.metadata.read_text(encoding="utf-8-sig")
    manifest = library.parse_metadata(text)
    fields = library.appearance_fields(text)
    main_image = args.main.read_bytes()
    sources = [path.read_bytes() for path in source_paths(args, manifest)]
    if len(sources) > library.MAX_SOURCE_IMAGES:
        raise ValueError(f"最多 {library.MAX_SOURCE_IMAGES} 张参考图")
    for data in (main_image, *sources):
        library.image_type(data)

    with closing(open_database(db_path, "rw" if args.apply else "ro")) as conn:
        version = conn.execute("SELECT value FROM meta WHERE key='data_version'").fetchone()
        if not version or int(version[0]) != 10000 + DATA_VERSION:
            raise ValueError("正式私有库版本与项目源码不一致，请先核对实际运行目录")
        state = conn.execute("SELECT node,owner,pending,replay FROM sync_state").fetchone()
        if not state:
            raise ValueError("正式私有库缺少双端写入权状态")
        writable = state["node"] == state["owner"] and not state["pending"] and not state["replay"]
        print(json.dumps({"title": fields["title"], "reference_count": len(sources),
                          "replica_writable": writable}, ensure_ascii=False), flush=True)

        existing = conn.execute(
            "SELECT asset_id FROM library_assets WHERE collection='appearance' AND (title=? OR sha256=?)",
            (fields["title"].strip(), sha256(main_image)),
        ).fetchall()
        if existing:
            if len(existing) != 1:
                raise ValueError("存在多个同名或同图资产，请核对后再处理")
            asset_id = existing[0][0]
            try:
                item = verify_item(conn, assets, library, asset_id, fields, main_image, sources, args.private)
            except (OSError, ValueError) as exc:
                raise ValueError(f"同名或同图已有资产 {asset_id}，内容不完全相同：{exc}") from exc
            try:
                journal = verify_sync_log(conn, asset_id, item)
            except (RuntimeError, sqlite3.Error, ValueError) as exc:
                print(json.dumps({"status": "already_imported", "asset_id": asset_id,
                                  "content_verified": True, "sync_log_verified": False,
                                  "verified": False, "sync_log_scope": "retained_history"},
                                 ensure_ascii=False), flush=True)
                raise RuntimeError("已有资产内容一致，日志未验证；请核对既有记录，勿重复创建") from exc
            print(json.dumps({"status": "already_imported", "asset_id": asset_id,
                              "content_verified": True, "sync_log_verified": True,
                              "verified": True, "sync_log_scope": "retained_history",
                              "sync_log_records": journal}, ensure_ascii=False))
            return
        if not args.apply:
            print(json.dumps({"status": "checked", "duplicate": False}))
            return
        if not writable:
            raise ValueError("本机无业务写入权，或者双端正在交接")

        tables = ("library_assets", "library_asset_tags", "appearance_details", "appearance_source_images")
        triggers = {row[0] for row in conn.execute("SELECT name FROM sqlite_master WHERE type='trigger'")}
        expected = {f"sync_{kind}_{table}_INSERT" for table in tables for kind in ("guard", "record")}
        expected.update(f"sync_{kind}_appearance_details_UPDATE" for kind in ("guard", "record"))
        if not expected.issubset(triggers):
            raise ValueError("正式库的同步触发器缺失，请先核实实例")
        revision_before = conn.execute("SELECT COALESCE(MAX(seq),0) FROM sync_log").fetchone()[0]
        asset_id = library.save_appearance(
            conn, assets, **fields, is_private=args.private, data=main_image, source_images=sources,
        )
        print(json.dumps({"status": "committed", "asset_id": asset_id}), flush=True)

    # A new ordinary read connection observes the committed data, including WAL.
    with closing(open_database(db_path, "ro")) as conn:
        item = verify_item(conn, assets, library, asset_id, fields, main_image, sources, args.private)
        try:
            journal = verify_sync_log(conn, asset_id, item, revision_before)
        except (RuntimeError, sqlite3.Error, ValueError):
            print(json.dumps({"status": "committed", "asset_id": asset_id,
                              "content_verified": True, "sync_log_verified": False,
                              "verified": False, "sync_log_scope": "current_import"},
                             ensure_ascii=False), flush=True)
            raise
        print(json.dumps({"status": "verified", "asset_id": asset_id,
                          "content_verified": True, "sync_log_verified": True,
                          "verified": True, "sync_log_scope": "current_import",
                          "title": item["title"], "source_count": len(item["sources"]),
                          "tags": item["tags"], "sha256": item["sha256"],
                          "sync_log_records": journal}, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    try:
        main()
    except (ValueError, OSError, sqlite3.Error, RuntimeError) as exc:
        print(f"入库检查失败：{exc}", file=sys.stderr)
        sys.exit(1)
