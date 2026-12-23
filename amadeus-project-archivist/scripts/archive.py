"""Local project inventory and portable, content-verified snapshots."""
import sys
sys.dont_write_bytecode = True

import argparse
import hashlib
import json
import os
import re
import stat
import zipfile
from collections import defaultdict
from pathlib import Path

INDEX = "MANIFEST.json"
SKIP = {".git", ".ssh", ".aws", ".venv", "node_modules", "__pycache__",
        "credentials.json", "auth.json", "id_rsa", "id_ed25519"}


def allowed(name):
    n = name.casefold()
    return (n not in SKIP and not n.startswith(".env")
            and not n.endswith((".pem", ".key", ".p12", ".pfx")))


def inspect(path):
    info = path.lstat()
    if stat.S_ISLNK(info.st_mode) or getattr(info, "st_file_attributes", 0) & 0x441400:
        raise ValueError("Link or offline entry")
    return info


def project(root):
    root = Path(root).absolute()
    if not stat.S_ISDIR(inspect(root).st_mode):
        raise ValueError("Expected a project directory")
    return root.resolve(strict=True)


def digest(stream):
    h = hashlib.sha256()
    for chunk in iter(lambda: stream.read(1024 * 1024), b""):
        h.update(chunk)
    return h.hexdigest()


def fingerprint(path):
    before = inspect(path)
    if not stat.S_ISREG(before.st_mode):
        raise ValueError("Expected a regular file")
    with path.open("rb") as f:
        value = digest(f)
    after = inspect(path)
    if (not os.path.samestat(before, after) or before.st_size != after.st_size
            or before.st_mtime_ns != after.st_mtime_ns):
        raise ValueError("File changed during read")
    return value


def scan(root, duplicates=False, exclude=()):
    root = project(root)
    files, skipped, groups = [], [], defaultdict(list)
    pending = [root]
    excluded = {x.casefold() for x in exclude}
    while pending:
        folder = pending.pop()
        try:
            children = list(folder.iterdir())
        except OSError:
            skipped.append(folder.relative_to(root).as_posix())
            continue
        for path in children:
            rel = path.relative_to(root).as_posix()
            try:
                if not allowed(path.name) or rel.casefold() in excluded:
                    raise ValueError("Excluded")
                info = inspect(path)
                if stat.S_ISDIR(info.st_mode):
                    pending.append(path)
                elif stat.S_ISREG(info.st_mode):
                    files.append({"path": rel, "bytes": info.st_size})
                    groups[info.st_size].append((rel, info.st_dev, info.st_ino))
                else:
                    skipped.append(rel)
            except (OSError, ValueError):
                skipped.append(rel)
    matches = []
    if duplicates:
        for size, entries in sorted(groups.items()):
            if not size or len(entries) < 2:
                continue
            hashes = defaultdict(list)
            for rel, device, inode in sorted(entries):
                try:
                    hashes[fingerprint(root / rel)].append((rel, device, inode))
                except (OSError, ValueError):
                    skipped.append(rel)
            for sha, items in hashes.items():
                if len(items) > 1:
                    matches.append({"sha256": sha, "bytes_each": size,
                                    "paths": [i[0] for i in items],
                                    "file_ids": len({i[1:] for i in items})})
    return {"count": len(files), "logical_bytes": sum(i["bytes"] for i in files),
            "files": sorted(files, key=lambda i: (-i["bytes"], i["path"])),
            "skipped": sorted(skipped), "duplicates": matches if duplicates else None}


def validate(name, seen):
    parts = name.split("/")
    for part in parts:
        if (not part or part.endswith((" ", ".")) or not allowed(part)
                or re.search(r'[\\:*?"<>|\x00-\x1f]', part)
                or re.fullmatch(r"con|aux|prn|nul|com[1-9]|lpt[1-9]",
                                part.split(".")[0], re.I)):
            raise ValueError("Invalid or excluded member")
    key = name.casefold()
    if key in seen or any("/".join(parts[:i]).casefold() in seen for i in range(1, len(parts))):
        raise ValueError("Duplicate or reserved name")
    seen.add(key)


def source(root, name):
    path = root
    for part in name.split("/"):
        path /= part
        inspect(path)
    return path


def check(target, restored=None):
    root = project(restored) if restored else None
    with zipfile.ZipFile(target) as z:
        rows = json.loads(z.read(INDEX))
        if not isinstance(rows, list) or not rows:
            raise ValueError("Missing manifest entries")
        seen = {INDEX.casefold()}
        for row in rows:
            name = row["path"]
            validate(name, seen)
            if z.getinfo(name).file_size != row["size"]:
                raise ValueError("Size mismatch")
            with z.open(name) as f:
                if digest(f) != row["sha256"]:
                    raise ValueError("Content mismatch")
            if root and fingerprint(source(root, name)) != row["sha256"]:
                raise ValueError("Local copy differs")
        for member in seen:
            if any(str(parent).replace(chr(92), "/") in seen for parent in Path(member).parents):
                raise ValueError("Conflicting file and directory names")
        if sorted(z.namelist()) != sorted([INDEX] + [i["path"] for i in rows]):
            raise ValueError("Unexpected archive members")
    return rows


def pack(root, target, paths):
    root = project(root)
    if Path(target).is_symlink():
        raise ValueError("Refusing a linked destination")
    target = Path(target).resolve()
    if root == target or root in target.parents or not paths:
        raise ValueError("Choose files and a new destination outside the project")
    rows, seen = [], {INDEX.casefold()}
    for name in paths:
        validate(name, seen)
        path = source(root, name)
        rows.append({"path": name, "size": path.stat().st_size, "sha256": fingerprint(path)})
    with zipfile.ZipFile(target, "x", compression=zipfile.ZIP_DEFLATED) as z:
        for row in rows:
            z.write(source(root, row["path"]), row["path"])
        z.writestr(INDEX, json.dumps(rows, ensure_ascii=False, indent=2))
    if check(target, root) != rows:
        raise ValueError("Snapshot changed")
    return rows


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--version", action="version", version="Mnemosyne 1.0.0")
    actions = parser.add_subparsers(dest="action", required=True)
    inventory = actions.add_parser("scan")
    inventory.add_argument("root")
    inventory.add_argument("--html", metavar="NEW_REPORT")
    inventory.add_argument("--duplicates", action="store_true")
    inventory.add_argument("--exclude", action="append", default=[], metavar="RELATIVE_PATH")
    create = actions.add_parser("pack")
    create.add_argument("root")
    create.add_argument("target")
    create.add_argument("paths", nargs="+")
    verify = actions.add_parser("verify")
    verify.add_argument("target")
    verify.add_argument("--against", metavar="DIRECTORY")
    args = parser.parse_args()
    if args.action == "scan":
        for name in args.exclude:
            if not name or "\\" in name or set(name.split("/")) & {"", ".", ".."} or ":" in name:
                parser.error("Use exact root-relative exclusions with forward slashes")
        data = scan(args.root, args.duplicates, args.exclude)
        if args.html:
            from report import render
            target = Path(args.html).absolute()
            if target.is_symlink() or project(args.root) in target.resolve().parents:
                parser.error("Choose a new report outside the project")
            page = render(data)
            with target.open("x", encoding="utf-8") as stream:
                stream.write(page)
            print("Report created for", data["count"], "files")
        else:
            print(json.dumps(data, indent=2))
        return
    rows = (pack(args.root, args.target, args.paths) if args.action == "pack"
            else check(args.target, args.against))
    print("Verified", len(rows), "files,", sum(i["size"] for i in rows), "bytes")


if __name__ == "__main__":
    try:
        main()
    except (ValueError, OSError, KeyError, TypeError, AttributeError, zipfile.BadZipFile) as exc:
        raise SystemExit(f"Failed: {exc}")
