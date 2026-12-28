"""Check installed load graphs, upstream removals and ZIP reconstruction."""
import argparse
import hashlib
import io
import json
import os
from pathlib import Path, PureWindowsPath
import re
import stat
import subprocess
import sys
import tempfile
import zipfile

from validate_addon import check_distribution_structure

REPOSITORY = "AlterEgo"
ADDON = "AlterEgo"
OMIT = {"Debug", "scripts", "AGENTS.md"}


def git(repo, executable, *args):
    result = subprocess.run([executable, "-C", str(repo), *args], capture_output=True, shell=False)
    if result.returncode:
        raise ValueError(f"Git {args[0]} failed ({result.returncode}): {result.stderr.decode(errors='replace')}")
    return result.stdout


def tree(repo, executable, revision):
    revision = git(repo, executable, "rev-parse", "--verify", "--end-of-options", f"{revision}^{{tree}}").decode().strip()
    records = git(repo, executable, "ls-tree", "-rz", revision).decode("utf-8").split("\0")
    paths = {}
    for record in filter(None, records):
        metadata, path = record.split("\t", 1)
        paths[path] = metadata
    return paths


def deletion_report(base, destination, incoming, candidate=None):
    removed = base.keys() - incoming.keys()
    replacements = {}
    for path in sorted(incoming.keys() - base.keys()):
        replacements.setdefault(incoming[path], []).append(path)
    result = {"source_removals": [
        {"path": path, "identical_new_paths": replacements.get(base[path], []),
         "fork_changed": path in destination and destination[path] != base[path]}
        for path in sorted(removed)
    ]}
    if candidate is not None:
        result.update(
            retained_source_removals=sorted(removed & candidate.keys()),
            candidate_only_removals=sorted((destination.keys() & incoming.keys()) - candidate.keys()),
            removed_fork_only_paths=sorted((destination.keys() - base.keys() - incoming.keys()) - candidate.keys()),
        )
    return result


def digest(data):
    return hashlib.sha256(data).hexdigest()


def omitted(name):
    return name.startswith(".") or name in OMIT


def files(root, distribution=False):
    """Read only regular files, with exactly the spelling in the snapshot."""
    if not root.is_dir():
        raise ValueError(f"Missing snapshot: {root}")

    def skipped(name):
        return name == ".git" or distribution and omitted(name)

    for folder, directories, names in os.walk(root):
        parent = Path(folder)
        if parent == root:
            directories[:] = [name for name in directories if not skipped(name)]
            names = [name for name in names if not skipped(name)]
        for name in directories + names:
            item = parent / name
            if item.is_symlink() or getattr(item, "is_junction", lambda: False)():
                raise ValueError(f"Link in snapshot: {item}")
        for name in names:
            path = parent / name
            yield path.relative_to(root).as_posix(), path


def packaged_bytes(path, data):
    if path.suffix.lower() not in (".lua", ".toc", ".xml"):
        return data
    # Match the installed snapshot's BigWigs debug-block removal.
    text = data.decode("utf-8-sig")
    prepared = re.sub(r"(?ms)^\s*#?\s*@debug@.*?^\s*#?\s*@end-debug@[^\r\n]*(?:\r?\n)?", "", text)
    if path.name == "AlterEgo.toc":
        prepared = prepared.replace("@project-version@", "local-validation")
    return prepared.encode("utf-8") if prepared != text else data


def safe_archive_files(package):
    spelling, kinds, explicit = {}, {}, set()
    for item in package.infolist():
        name = item.filename.rstrip("/")
        parts = name.split("/")
        if (any(part in ("", ".", "..") or part.rstrip(" .") != part
                or any(char in '<>:"|?*\\\\' or ord(char) < 32 for char in part)
                or PureWindowsPath(part).is_reserved() for part in parts)
                or stat.S_ISLNK(item.external_attr >> 16) or item.external_attr & 0x400):
            raise ValueError(f"Unsafe ZIP path: {item.filename}")
        if name.casefold() in explicit:
            raise ValueError(f"Duplicate ZIP path: {name}")
        explicit.add(name.casefold())
        for index in range(len(parts)):
            prefix = "/".join(parts[:index + 1])
            key = prefix.casefold()
            directory = index < len(parts) - 1 or item.is_dir()
            if spelling.setdefault(key, prefix) != prefix or kinds.setdefault(key, directory) != directory:
                raise ValueError(f"ZIP path collision: {prefix}")
        if not item.is_dir():
            yield name


def validate_distribution(root, watched=(), archive=None):
    with tempfile.TemporaryDirectory(prefix="addon-distribution-") as directory:
        stage = Path(directory)

        def put(name, data):
            destination = stage / name
            destination.parent.mkdir(parents=True, exist_ok=True)
            with destination.open("xb") as output:
                output.write(packaged_bytes(destination, data))

        if archive is None:
            for name, path in files(root, distribution=True):
                put(name, path.read_bytes())
        else:
            with zipfile.ZipFile(io.BytesIO(archive)) as package:
                for name in safe_archive_files(package):
                    if not omitted(name.partition("/")[0]):
                        put(name, package.read(name))
        return check_distribution_structure(stage, set(watched))


def verify_zip(archive, before, after, purpose, base=None, manual=()):
    """Verify the existing protocol plus exact bytes and deletion reconstruction."""
    prefix = f"{ADDON}/" if purpose != "commit" else ""
    removed = before.keys() - after.keys()
    changed = {path for path in after if before.get(path) != after[path]}
    expected = set(after) if purpose == "full" else changed
    with zipfile.ZipFile(archive) as package:
        names = list(safe_archive_files(package))
        if set(names) != {prefix + path for path in expected}:
            raise ValueError("ZIP inventory differs from the expected payload")
        if package.testzip() is not None:
            raise ValueError("ZIP CRC validation failed")
        payload = {name.removeprefix(prefix): digest(package.read(name)) for name in names}
        if purpose == "commit":
            metadata = json.loads(package.comment)
            protection = metadata["file_protection"]
            if (metadata.get("schema_version") != 2 or metadata.get("repository") != REPOSITORY
                    or protection.get("version") != 1 or protection.get("hash_mode") != "sha256-raw-v1"
                    or protection.get("base_commit") != base or protection.get("target_branch") != "new-features"):
                raise ValueError("Incorrect commit ZIP protection identity")
            if sorted(metadata["deleted_files"]) != sorted(removed):
                raise ValueError("Incorrect deleted_files")
            rows = protection["files"]
            actual = {row["path"]: (row["operation"], row["base_sha256"], row["final_sha256"]) for row in rows}
            operations = {path: ("delete" if path in removed else "replace" if path in before else "add",
                                 before.get(path), after.get(path)) for path in changed | removed}
            if len(actual) != len(rows) or actual != operations:
                raise ValueError("Commit ZIP protection differs from snapshot delta")
        else:
            if package.comment:
                metadata = json.loads(package.comment)
                if (metadata.get("schema_version") != 1 or metadata.get("repository") != REPOSITORY
                        or metadata.get("deleted_files") != [] or manual
                        or sorted(metadata["installer_deleted_files"]) != sorted(prefix + path for path in removed)):
                    raise ValueError("Installer ZIP deletion metadata differs from distributed removals")
            elif sorted(manual) != sorted(removed):
                raise ValueError("Manual removal list differs from distributed removals")
        reconstructed = {} if purpose == "full" else {path: value for path, value in before.items() if path not in removed}
        reconstructed.update(payload)
        if reconstructed != after:
            raise ValueError("ZIP does not reconstruct the exact candidate bytes")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    modes = parser.add_subparsers(dest="mode", required=True)
    audit = modes.add_parser("audit")
    audit.add_argument("--git", type=Path, required=True)
    for argument in ("base", "destination", "incoming"):
        audit.add_argument("--" + argument, required=True)
    audit.add_argument("--candidate")
    gate = modes.add_parser("gate")
    source = gate.add_mutually_exclusive_group(required=True)
    source.add_argument("--root", type=Path)
    source.add_argument("--revision")
    gate.add_argument("--git", type=Path)
    gate.add_argument("--phase", choices=("baseline", "candidate"), required=True)
    gate.add_argument("--removal-report", type=Path)
    archive = modes.add_parser("zip")
    for argument in ("before", "after", "archive"):
        archive.add_argument("--" + argument, type=Path, required=True)
    archive.add_argument("--purpose", choices=("commit", "installer", "full"), required=True)
    archive.add_argument("--base")
    archive.add_argument("--manual-removal", action="append", default=[])
    args = parser.parse_args()
    try:
        if args.mode == "audit":
            if not args.git.is_absolute() or not args.git.is_file():
                raise ValueError("An absolute native Git executable is required")
            repo = Path(__file__).resolve().parents[1]
            revisions = [args.base, args.destination, args.incoming]
            if args.candidate:
                revisions.append(args.candidate)
            print(json.dumps(deletion_report(*(tree(repo, str(args.git), rev) for rev in revisions)), indent=2))
        elif args.mode == "gate":
            watched = []
            if args.removal_report:
                report = json.loads(args.removal_report.read_text(encoding="utf-8-sig"))
                watched = [item["path"] for item in report["source_removals"]]
            snapshot = None
            if args.revision:
                if not args.git or not args.git.is_absolute() or not args.git.is_file():
                    raise ValueError("An absolute native Git executable is required for --revision")
                repo = Path(__file__).resolve().parents[1]
                revision = git(repo, str(args.git), "rev-parse", "--verify", "--end-of-options",
                               f"{args.revision}^{{tree}}").decode().strip()
                snapshot = git(repo, str(args.git), "archive", "--format=zip", revision)
            for source, reference in validate_distribution(args.root, watched, snapshot):
                print(f"Active reference to source removal: {source} -> {reference}")
            print(f"{args.phase}: {ADDON} distribution references passed")
        else:
            if args.purpose == "commit" and (not args.base or len(args.base) != 40
                                              or any(char not in "0123456789abcdef" for char in args.base)):
                raise ValueError("Commit ZIP verification requires the frozen full base SHA")
            before = {name: digest(path.read_bytes()) for name, path in files(args.before)}
            after = {name: digest(path.read_bytes()) for name, path in files(args.after)}
            if args.purpose != "commit":
                check_distribution_structure(args.after, set())
            verify_zip(args.archive, before, after, args.purpose, args.base, args.manual_removal)
            print("ZIP reconstructs the exact candidate snapshot")
    except (ValueError, OSError, TypeError, KeyError, AttributeError, zipfile.BadZipFile) as error:
        print(f"{args.mode}: {error}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
