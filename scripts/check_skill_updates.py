#!/usr/bin/env python3
"""Compare selected local skill files with a conversation's previous check.

Only local Git metadata and working-tree bytes are read. The small checkpoint
lives in the system temp directory; it records observations, not loaded skills.
"""
import argparse
import hashlib
import json
import os
from pathlib import Path, PurePosixPath
import subprocess
import tempfile

ROOT = Path(__file__).resolve().parents[1]
COMMON = ("AGENTS.md", "INDEX.md", "docs/work-preferences.md")
CACHE_VERSION = 1


def relative(value):
    path = PurePosixPath(value.replace("\\", "/"))
    if (not path.parts or path.is_absolute() or ".." in path.parts
            or ":" in value or any(p.lower() == ".git" for p in path.parts)):
        raise ValueError("Use a specific repository-relative file or directory: " + value)
    return path.as_posix()


def covers(scope, path):
    return path == scope or path.startswith(scope + "/")


def git(*args):
    env = dict(os.environ, GIT_OPTIONAL_LOCKS="0", GIT_NO_LAZY_FETCH="1",
               GIT_TERMINAL_PROMPT="0")
    return subprocess.run(
        ["git", "--literal-pathspecs", *args], cwd=ROOT, env=env,
        check=True, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
    ).stdout


def fingerprint(name):
    path = ROOT / name
    # Do not follow a link out of the skills repository.
    path.resolve().relative_to(ROOT)
    try:
        with path.open("rb") as source:
            digest = hashlib.sha256()
            for block in iter(lambda: source.read(131072), b""):
                digest.update(block)
            return digest.hexdigest()
    except FileNotFoundError:
        return None


def temp_candidates():
    # gettempdir() probes the working directory with a real file as a last resort.
    for name in ("TMPDIR", "TEMP", "TMP"):
        if os.environ.get(name):
            yield Path(os.environ[name])
    if os.name == "nt":
        yield Path.home() / "AppData" / "Local" / "Temp"
        if os.environ.get("SystemRoot"):
            yield Path(os.environ["SystemRoot"]) / "Temp"
    else:
        yield Path("/tmp")
        yield Path("/var/tmp")


def cache_path(session):
    key = hashlib.sha256((str(ROOT) + "\0" + session).encode("utf-8")).hexdigest()
    seen = set()
    for candidate in temp_candidates():
        if not candidate.is_absolute():
            continue
        try:
            base = candidate.resolve(strict=True)
            if base in seen or not base.is_dir():
                continue
            seen.add(base)
            if base == ROOT or ROOT in base.parents:
                continue
            directory = base / "agent-skills-visn-check-v1"
            if directory.resolve() != directory or directory == ROOT:
                continue
            directory.mkdir(exist_ok=True)
            path = directory / (key + ".json")
            if path.resolve() != path:
                continue
            # Explicit dir prevents tempfile from probing the current directory.
            with tempfile.TemporaryFile(dir=directory):
                return path
        except (OSError, RuntimeError):
            continue
    raise OSError("No usable temporary directory outside the skills repository. "
                  "Set TMPDIR, TEMP or TMP to a writable absolute temporary directory.")


def load_checkpoint(path):
    try:
        state = json.loads(path.read_text(encoding="utf-8"))
        if (state["version"] != CACHE_VERSION or not isinstance(state["files"], dict)
                or not isinstance(state["pending"], dict)
                or not isinstance(state["scopes"], list)
                or not all(isinstance(s, str) for s in state["scopes"])
                or not all(v in ("added", "modified", "removed") for v in state["pending"].values())):
            raise ValueError("incompatible checkpoint")
        return state, False
    except FileNotFoundError:
        return {"version": CACHE_VERSION, "files": {}, "pending": {}, "scopes": []}, False
    except (ValueError, KeyError, TypeError):
        # A lost or invalid baseline must trigger initial loading, not "unchanged".
        return {"version": CACHE_VERSION, "files": {}, "pending": {}, "scopes": []}, True


def save_checkpoint(path, state):
    temp = None
    try:
        with tempfile.NamedTemporaryFile(
            mode="w", encoding="utf-8", dir=path.parent, delete=False
        ) as out:
            temp = Path(out.name)
            json.dump(state, out, ensure_ascii=False, separators=(",", ":"))
        os.replace(temp, path)
    finally:
        if temp is not None and temp.exists():
            temp.unlink()


def check(args):
    scopes = sorted(set(COMMON) | {relative(s) for s in args.scope})
    checkpoint = cache_path(args.session)
    state, reset = load_checkpoint(checkpoint)
    old = state["files"]
    pending = state["pending"]
    previous_scopes = state["scopes"]

    def selected(path):
        return any(covers(scope, path) for scope in scopes)

    def previously_checked(path):
        return any(covers(scope, path) for scope in previous_scopes)

    # Acknowledge only the previous report, before observing current bytes.
    # If the same file changed again, it will immediately become pending again.
    for path in args.handled:
        pending.pop(relative(path), None)

    head = git("rev-parse", "--verify", "HEAD").decode("ascii").strip()
    if git("ls-files", "--unmerged", "-z", "--", *scopes):
        raise ValueError("Selected scope has unresolved Git conflicts; cannot verify skills.")

    names = set(git("ls-files", "--cached", "--others", "--exclude-standard",
                    "-z", "--", *scopes).decode("utf-8").split("\0"))
    names.discard("")
    current = {}
    for name in sorted(names):
        digest = fingerprint(name)
        if digest is not None:
            current[name] = digest

    initial = [s for s in scopes if not previously_checked(s)]
    missing = [s for s in scopes if not any(covers(s, p) for p in current)]
    previous = {p: h for p, h in old.items() if selected(p)}
    for name in previous.keys() - current.keys():
        pending[name] = "removed"
        del old[name]
    for name, digest in current.items():
        if name in previous and previous[name] != digest:
            pending[name] = "modified"
        elif name not in previous and previously_checked(name):
            pending[name] = "added"
        old[name] = digest

    # On first coverage, route through entrypoints/explicit files only.
    # Other reference files are available on demand, not an initial read list.
    read_first = sorted(
        name for name in current if name not in previous and
        (name in initial or (name.endswith("/SKILL.md") and
                            any(covers(s, name) for s in initial)))
    )
    report = {"head": head}
    if initial:
        report["initial"] = initial
    if read_first:
        report["read_first"] = read_first
    for kind in ("added", "modified", "removed"):
        paths = sorted(p for p, k in pending.items() if k == kind and selected(p))
        if paths:
            report[kind] = paths
    if missing:
        report["missing_scopes"] = missing
    if reset:
        report["cache"] = "reset"
    report["status"] = ("incomplete" if missing else
                        "initial" if initial else
                        "changed" if any(k in report for k in ("added", "modified", "removed"))
                        else "unchanged")
    state["scopes"] = sorted(set(previous_scopes) | set(scopes) - set(missing))
    save_checkpoint(checkpoint, state)
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--session", required=True,
                        help="Unique ID for this conversation/context; reuse within it only")
    parser.add_argument("--scope", action="append", default=[],
                        help="Repository-relative skill directory or file; repeat as needed")
    parser.add_argument("--handled", action="append", default=[],
                        help="Path from previous report actually refreshed or invalidated; repeat")
    args = parser.parse_args()
    try:
        if not args.session.strip():
            raise ValueError("A non-empty conversation ID is required.")
        result = check(args)
    except (OSError, ValueError, subprocess.CalledProcessError) as exc:
        print(json.dumps({"status": "error", "error": str(exc)}, ensure_ascii=True,
                         separators=(",", ":")))
        return 2
    # ASCII JSON is portable even on Windows hosts with a legacy console encoding.
    print(json.dumps(result, ensure_ascii=True, separators=(",", ":")))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
