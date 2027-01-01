"""Let the packaged exe act as `python` for the subprocesses Odysseus starts.

In a PyInstaller build sys.executable is Odysseus.exe, so calls such as
[sys.executable, "server.py"] or [sys.executable, "-c", code] come back here.
"""
import os
import runpy
import sys


def _restore_streams():
    # A windowed exe can start with no std streams even when pipes are attached.
    for name, fd, mode in (("stdin", 0, "r"), ("stdout", 1, "w"), ("stderr", 2, "w")):
        if getattr(sys, name) is None:
            try:
                setattr(sys, name, open(fd, mode, encoding="utf-8", closefd=False))
            except OSError:
                setattr(sys, name, open(os.devnull, mode))


def run_if_child(argv):
    """Run a python-style command line. Return False for a normal app launch."""
    args = list(argv[1:])
    while args:
        if args[0] in ("-I", "-S", "-u", "-E", "-B"):
            args.pop(0)
        elif args[0] == "-X" and len(args) > 1:
            del args[:2]
        else:
            break
    if not args:
        return False
    first, rest = args[0], args[1:]
    if first in ("-c", "-m"):
        if not rest:
            return False
    elif first != "-" and not first.endswith(".py"):
        return False

    _restore_streams()
    if first == "-c":
        sys.argv = ["-c", *rest[1:]]
        exec(compile(rest[0], "<string>", "exec"), {"__name__": "__main__"})
    elif first == "-m":
        if rest[0] == "pip":
            sys.exit("Installing packages is not supported in the packaged app.")
        sys.argv = rest
        runpy.run_module(rest[0], run_name="__main__", alter_sys=True)
    elif first == "-":
        sys.argv = args
        exec(compile(sys.stdin.read(), "<stdin>", "exec"), {"__name__": "__main__"})
    else:
        sys.argv = args
        sys.path.insert(0, os.path.dirname(os.path.abspath(first)))
        runpy.run_path(first, run_name="__main__")
    return True
