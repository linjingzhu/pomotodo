"""Opt in to local strategy reviews and record only measured, structured observations."""
from __future__ import annotations

import argparse
import datetime as dt
import json
import os
import re
import stat
import sys
import tomllib
import uuid
from contextlib import contextmanager, ExitStack
from pathlib import Path

ROOT = Path(__file__).absolute().parents[2]
SCOPES = {"routing", "planning", "implementation", "verification", "delivery", "review"}
OUTCOMES = ("benefit", "neutral", "missed", "unnecessary", "regression")
METRICS = ("minutes", "rework")


def _win_child(folder, name):
    if not name or Path(name).name != name or name in (".", "..") or ":" in name:
        raise ValueError("invalid component")
    return folder / name


@contextmanager
def _pin(path, *, folder):
    # Keep the component open without FILE_SHARE_DELETE until its children
    # are closed. OPEN_REPARSE_POINT prevents following a replaced leaf.
    import ctypes
    from ctypes import wintypes as w
    kernel = ctypes.WinDLL("kernel32", use_last_error=True)
    open_handle = kernel.CreateFileW
    open_handle.argtypes = [w.LPCWSTR, w.DWORD, w.DWORD, w.LPVOID, w.DWORD, w.DWORD, w.HANDLE]
    open_handle.restype = w.HANDLE
    handle = open_handle(str(path), 0x80 if folder else 0x80000000, 3, None, 3,
                         0x00200000 | (0x02000000 if folder else 0), None)
    if handle == w.HANDLE(-1).value:
        raise ctypes.WinError(ctypes.get_last_error())
    try:
        info = (w.DWORD * 13)()  # BY_HANDLE_FILE_INFORMATION
        if not kernel.GetFileInformationByHandle(w.HANDLE(handle), ctypes.byref(info)):
            raise ctypes.WinError(ctypes.get_last_error())
        if info[0] & stat.FILE_ATTRIBUTE_REPARSE_POINT or bool(info[0] & stat.FILE_ATTRIBUTE_DIRECTORY) != folder:
            raise OSError("unsafe path component")
        if not folder and info[10] != 1:
            raise ValueError("expected a regular file without links")
        yield path
    finally:
        kernel.CloseHandle(w.HANDLE(handle))


def file_info(folder, name):
    if os.name == "nt":
        path = _win_child(folder, name)
        info = path.lstat()
        if info.st_file_attributes & stat.FILE_ATTRIBUTE_REPARSE_POINT:
            raise OSError("unexpected reparse point")
        return info
    return os.stat(name, dir_fd=folder, follow_symlinks=False)


@contextmanager
def directory(parent, name, *, create=False):
    """Pin each path component before using it, even during checkout changes."""
    if os.name == "nt":
        with ExitStack() as stack:
            if parent is None:
                target = Path(name).absolute()
                path = Path(target.anchor)
                for part in target.parts[1:]:
                    path = _win_child(path, part)
                    if create and path == target:
                        path.mkdir(mode=0o700, exist_ok=True)
                    stack.enter_context(_pin(path, folder=True))
            else:
                path = _win_child(parent, name)
                if create:
                    path.mkdir(mode=0o700, exist_ok=True)
                stack.enter_context(_pin(path, folder=True))
            yield path
        return
    if create:
        try:
            os.mkdir(name, mode=0o700, dir_fd=parent)
        except FileExistsError:
            pass
    fd = os.open(name, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW, dir_fd=parent)
    try:
        yield fd
    finally:
        os.close(fd)


def read_file(folder, name, limit=1024, *, prefix=False):
    if not stat.S_ISREG(file_info(folder, name).st_mode):
        raise ValueError("expected a regular file")
    with ExitStack() as stack:
        if os.name == "nt":
            path = stack.enter_context(_pin(_win_child(folder, name), folder=False))
            stream = stack.enter_context(path.open("rb"))
        else:
            flags = os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK
            stream = stack.enter_context(os.fdopen(os.open(name, flags, dir_fd=folder), "rb"))
        info = os.fstat(stream.fileno())
        if not stat.S_ISREG(info.st_mode) or info.st_nlink != 1:
            raise ValueError("expected a regular file without links")
        if prefix:
            # HTML hints may use a bounded prefix ending inside a UTF-8 sequence.
            import codecs
            return codecs.getincrementaldecoder("utf-8")().decode(stream.read(limit))
        data = stream.read(limit + 1)
        if len(data) > limit:
            raise ValueError("oversized input")
        return data.decode("utf-8")


def publish(folder, name, data):
    staging = f".{uuid.uuid4().hex}.tmp"
    if os.name == "nt":
        source = _win_child(folder, staging)
        target = _win_child(folder, name)
        with source.open("x", encoding="utf-8", newline="") as stream:
            stream.write(data)
        try:
            source.replace(target)
        finally:
            source.unlink(missing_ok=True)
        return
    fd = os.open(staging, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600, dir_fd=folder)
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as stream:
            stream.write(data)
        os.replace(staging, name, src_dir_fd=folder, dst_dir_fd=folder)
    except BaseException:
        os.unlink(staging, dir_fd=folder)
        raise


def scopes(ai):
    try:
        text = read_file(ai, "skills.toml", 1024**2)
    except FileNotFoundError as exc:
        raise ValueError("missing skill registry") from exc
    return SCOPES.union(tomllib.loads(text)["skills"])


def valid(event, allowed, now):
    if type(event) is not dict or event.keys() != {"timestamp", "scope", "outcome", *METRICS}:
        return False
    if not all(isinstance(event[k], str) for k in ("timestamp", "scope", "outcome")):
        return False
    if event["scope"] not in allowed or event["outcome"] not in OUTCOMES:
        return False
    for key in METRICS:
        value = event[key]
        if value is not None and (type(value) is not int or not 0 <= value <= 1_000_000):
            return False
    stamp = dt.datetime.fromisoformat(event["timestamp"])
    return stamp.tzinfo == dt.UTC and stamp.isoformat() == event["timestamp"] and stamp <= now


def optional(folder, name):
    try:
        return read_file(folder, name)
    except FileNotFoundError:
        return None


def apply(ai, folder, args, declared):
    owner = optional(folder, "enabled")
    if args.command == "disable":
        if owner is not None:
            if os.name == "nt":
                _win_child(folder, "enabled").unlink()
            else:
                os.unlink("enabled", dir_fd=folder)
        return {"enabled": False}
    if args.command == "enable":
        if not re.fullmatch(r"[\w-]+/[\w.-]+", args.repo) or args.repo.split("/")[1] in (".", ".."):
            raise ValueError("expected OWNER/REPO")
        previous = optional(folder, "repository")
        if owner not in (None, args.repo) or previous not in (None, args.repo):
            raise ValueError("feedback belongs to another repository")
        if previous is None and set(os.listdir(folder)) - {".gitignore"}:
            raise ValueError("feedback directory already in use")
        if optional(folder, ".gitignore") not in (None, "*\n"):
            raise ValueError("unexpected ignore rules")
        publish(folder, ".gitignore", "*\n")
        publish(folder, "repository", args.repo)
        publish(folder, "enabled", args.repo)
        return {"enabled": True}
    if not owner:
        return {"enabled": False}
    if declared and declared["repository"] != owner:
        raise ValueError("feedback identity conflicts with project declaration")
    if owner != optional(folder, "repository") or optional(folder, ".gitignore") != "*\n":
        raise ValueError("check feedback identity and ignore rules")
    now = dt.datetime.now(dt.UTC)
    event = dict(timestamp=now.isoformat(), scope=args.scope, outcome=args.outcome,
                 minutes=args.minutes, rework=args.rework)
    if not valid(event, scopes(ai), now):
        raise ValueError("unknown scope or metric outside 0..1000000")
    key = uuid.uuid4().hex
    publish(folder, key + ".json", json.dumps(event) + "\n")
    return {"saved": key}


def run(args):
    create = args.command == "enable"
    with directory(None, ROOT) as project, directory(project, ".ai") as ai:
        declared = None
        if args.command != "disable":
            try:
                text = read_file(ai, "chancellor.toml", 16384)
            except FileNotFoundError:
                pass  # Older subscriptions have only a lock.
            else:
                sys.dont_write_bytecode = True
                sys.path.insert(0, str(ROOT / ".ai/tools"))
                from check_policy_set import parse_declaration
                declared = parse_declaration(text)
                if not declared["enabled"]:
                    return {"enabled": False}
                if create and declared["repository"] != args.repo:
                    raise ValueError("feedback identity conflicts with project declaration")
        if create:
            read_file(ai, "set.lock", 1024**2)
        try:
            with (directory(ai, "reports", create=create) as reports,
                  directory(reports, "feedback", create=create) as folder):
                return apply(ai, folder, args, declared)
        except FileNotFoundError:
            if create:
                raise
            return {"enabled": False}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser("enable").add_argument("repo")
    commands.add_parser("disable")
    record = commands.add_parser("record")
    record.add_argument("--scope", required=True, help="strategy area or registry key")
    record.add_argument("--outcome", required=True, choices=OUTCOMES)
    for metric in METRICS:
        record.add_argument("--" + metric, type=int)
    args = parser.parse_args()
    try:
        print(json.dumps(run(args)))
    except (OSError, ValueError, KeyError) as exc:
        parser.error(str(exc))


if __name__ == "__main__":
    main()
