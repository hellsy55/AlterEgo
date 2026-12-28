"""Run AlterEgo's CI checks against the index or preview the working tree."""

import argparse
import hashlib
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile

from distribution_integrity import validate_distribution


def export_tree(git, tree, destination):
    # Read blobs directly so checkout filters and archive attributes cannot
    # transform, substitute or omit any tracked input.
    for record in git("ls-tree", "-rz", tree).split(b"\0"):
        if not record:
            continue
        entry, name = record.split(b"\t", 1)
        mode, kind, oid = entry.split()
        parts = os.fsdecode(name).split("/")
        if kind != b"blob" or mode not in (b"100644", b"100755"):
            raise ValueError(f"unsupported staged entry: {name!r} ({mode.decode()})")
        if any(part.casefold() in ("", ".", "..", ".git") or "\\" in part or ":" in part
               or (os.name == "nt" and (part.rstrip(" .") != part or Path(part).is_reserved()))
               for part in parts):
            raise ValueError(f"unsafe staged path: {name!r}")
        path = destination.joinpath(*parts)
        path.parent.mkdir(parents=True, exist_ok=True)
        with path.open("xb") as output:
            output.write(git("cat-file", "blob", oid.decode()))
        if mode == b"100755":
            path.chmod(0o755)


def run_validators(root, args, environment, archive=None):
    if sys.version_info[:2] != (3, 12):
        raise ValueError("AlterEgo validation requires Python 3.12")
    compiler = args.luac or environment.get("ALTEREGO_LUAC51")
    names = (compiler,) if compiler else ("luac5.1", "luac51", "luac")
    luac = next((path for name in names if (path := shutil.which(name))), None)
    if not luac:
        raise ValueError(f"Lua 5.1 compiler unavailable: {compiler or 'luac5.1'}")
    luac = str(Path(luac).resolve(strict=True))
    environment = dict(environment, ALTEREGO_LUAC51=luac, PYTHONUTF8="1",
                       PYTHONDONTWRITEBYTECODE="1")
    python = (sys.executable, "-B", "-X", "utf8")
    subprocess.run((*python, "scripts/validate_addon.py", "--luac", luac),
                   cwd=root, env=environment, check=True, timeout=300)
    result = subprocess.run(
        (*python, "-m", "unittest", "discover", "-s", "scripts/tests", "-p", "test_*.py", "-v"),
        cwd=root, env=environment, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
        timeout=600, encoding="utf-8", errors="replace",
    )
    print(result.stdout, end="", flush=True)
    result.check_returncode()
    if not re.search(r"^Ran [1-9]\d* tests? in ", result.stdout, re.MULTILINE) or (
        not result.stdout.splitlines() or result.stdout.splitlines()[-1] != "OK"
    ):
        raise ValueError("test suite did not complete with a nonzero count and no skips")

    validate_distribution(root, archive=archive)
    print('Prepared distribution references passed.', flush=True)


def validate(root, args):
    executable = shutil.which("git")
    if not executable:
        raise ValueError("Git unavailable")
    executable = Path(executable).resolve(strict=True)
    environment = os.environ.copy()
    for key in ("GIT_DIR", "GIT_WORK_TREE", "GIT_INDEX_FILE", "GIT_COMMON_DIR",
                "GIT_OBJECT_DIRECTORY", "GIT_ALTERNATE_OBJECT_DIRECTORIES",
                "GIT_NAMESPACE"):
        if key in environment:
            raise ValueError(f"unset {key} before validating the active checkout")
    # Keep command-scoped Git configuration out of the isolated test fixtures.
    for key in tuple(environment):
        if key in ("GIT_CONFIG_COUNT", "GIT_CONFIG_PARAMETERS", "PYTHONPATH") or key.startswith(
            ("GIT_CONFIG_KEY_", "GIT_CONFIG_VALUE_")
        ):
            del environment[key]
    environment["GIT_NO_REPLACE_OBJECTS"] = "1"

    def git(*command, env=environment):
        result = subprocess.run([executable, "--no-optional-locks", "-C", root, *command],
                                env=env, capture_output=True, timeout=60)
        if result.returncode:
            raise ValueError(f"git {' '.join(command)} ({result.returncode}): "
                             f"{result.stderr.decode(errors='replace').strip()}")
        return result.stdout

    if Path(os.fsdecode(git("rev-parse", "--show-toplevel").rstrip(b"\r\n"))).resolve() != root:
        raise ValueError("run from the AlterEgo repository root")
    if args.worktree:
        run_validators(root, args, environment)
        print("Working tree validation passed.")
        return

    def git_path(name):
        return root / os.fsdecode(git("rev-parse", "--git-path", name).rstrip(b"\r\n"))

    def checkpoint():
        head = git("rev-parse", "HEAD").strip()
        ref = git("rev-parse", "--symbolic-full-name", "HEAD").strip()
        merge_path = git_path("MERGE_HEAD")
        merge_heads = merge_path.read_bytes() if merge_path.exists() else b""
        return head, ref, merge_heads, git_path("index").read_bytes()

    before = checkpoint()
    head, ref, merge_heads, index = before
    with tempfile.TemporaryDirectory(prefix="alterego-validation-") as directory:
        temporary = Path(directory)
        index_copy = temporary / "index"
        index_copy.write_bytes(index)
        tree = git("write-tree", env=dict(environment, GIT_INDEX_FILE=str(index_copy))).strip()
        fingerprint = hashlib.sha256(ref + b"\0" + merge_heads + b"\0" + index).hexdigest()
        receipt = f"{head.decode()}:{tree.decode()}:{fingerprint}"
        if args.verify:
            if args.verify != receipt:
                raise ValueError("staged checkpoint changed; validate and obtain approval again")
        else:
            target = temporary / "checkout"
            target.mkdir()
            export_tree(git, tree.decode(), target)
            run_validators(target, args, environment, git('archive', '--format=zip', tree.decode()))
        if checkpoint() != before:
            raise ValueError("HEAD, merge parents or index changed during validation")
    status = "verified" if args.verify else "passed"
    print(f"Staged checkpoint {status}: {receipt}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--worktree", action="store_true", help="validate without issuing a staged checkpoint")
    mode.add_argument("--verify", metavar="RECEIPT", help="recheck the approved staged checkpoint")
    parser.add_argument("--luac", metavar="PATH", help="trusted Lua 5.1 compiler")
    args = parser.parse_args()
    try:
        validate(Path(__file__).resolve().parents[1], args)
    except (OSError, ValueError, subprocess.SubprocessError) as error:
        print(f"Validation failed: {error}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
