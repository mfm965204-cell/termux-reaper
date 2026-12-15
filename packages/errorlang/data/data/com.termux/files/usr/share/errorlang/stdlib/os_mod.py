"""os — the shell around your program: arguments, environment, folders, commands."""

import os as _os
import platform as _platform
import subprocess

from errors import NativeError
from values import NativeFn, to_text, type_name

NAME = "os"


def _path(v, what):
    if not isinstance(v, str):
        raise NativeError("E202", "%s needs a path string, not a %s."
                          % (what, type_name(v)))
    return _os.path.expanduser(v)


def build():
    def args():
        """The values typed after the script name."""
        return list(_ARGS[0])

    def env(name, default=None):
        key = to_text(name)
        return _os.environ.get(key, default)

    def set_env(name, value):
        _os.environ[to_text(name)] = to_text(value)
        return None

    def cwd():
        return _os.getcwd()

    def chdir(path):
        p = _path(path, "os.chdir()")
        try:
            _os.chdir(p)
        except OSError as e:
            raise NativeError("E303", "Cannot enter '%s': %s" % (p, e))
        return _os.getcwd()

    def home():
        return _os.path.expanduser("~")

    def platform_name():
        return _platform.system().lower()

    def prefix():
        """Termux sets $PREFIX; on a normal machine this is empty."""
        return _os.environ.get("PREFIX", "")

    def is_termux():
        return bool(_os.environ.get("PREFIX")) and "com.termux" in _os.environ.get("PREFIX", "")

    def exit(code=0):
        raise SystemExit(int(code))

    def run(command, timeout=60):
        """Run a shell command. Returns {status, out, err} — it does not raise."""
        cmd = to_text(command)
        try:
            done = subprocess.run(cmd, shell=True, capture_output=True,
                                  text=True, timeout=float(timeout))
        except subprocess.TimeoutExpired:
            return {"status": -1, "out": "", "err": "timed out after %s seconds" % timeout}
        except OSError as e:
            return {"status": -1, "out": "", "err": str(e)}
        return {"status": done.returncode, "out": done.stdout, "err": done.stderr}

    def which(name):
        target = to_text(name)
        for folder in _os.environ.get("PATH", "").split(_os.pathsep):
            candidate = _os.path.join(folder, target)
            if _os.path.isfile(candidate) and _os.access(candidate, _os.X_OK):
                return candidate
        return None

    members = {
        "args": args, "env": env, "set_env": set_env, "cwd": cwd,
        "chdir": chdir, "home": home, "platform": platform_name,
        "prefix": prefix, "is_termux": is_termux, "exit": exit,
        "run": run, "which": which,
    }
    return {k: NativeFn(k, v, NAME) for k, v in members.items()}


# The interpreter writes the script's own arguments here before running.
_ARGS = [[]]


def set_args(values):
    _ARGS[0] = list(values)
