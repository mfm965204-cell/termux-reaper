"""The file sandbox.

A script may only touch one folder — its sandbox root — and nothing above it.
Every path from `file.*`, `os.chdir` and `http.download` goes through `resolve()`
first, so `../../etc/passwd`, an absolute path outside the root, or a symlink
pointing out of it all come back as E405 instead of opening the file.

`os.home()` returns the sandbox root, so a script that writes to "~" stays inside
its own folder instead of your real home directory.
"""

import os

from errors import NativeError


class Sandbox:
    def __init__(self, root=None, enabled=True):
        base = root if root else os.getcwd()
        self.root = os.path.realpath(os.path.expanduser(base))
        self.enabled = enabled

    def __repr__(self):
        return "<sandbox %s%s>" % (self.root, "" if self.enabled else " (off)")

    def home(self):
        if self.enabled:
            return self.root
        return os.path.expanduser("~")

    def resolve(self, path, what="file"):
        if not isinstance(path, str):
            raise NativeError("E302", "%s needs a path string." % what)
        if not path:
            raise NativeError("E401", "%s needs a path, but got an empty string." % what)

        if not self.enabled:
            return os.path.expanduser(path)

        text = path
        if text == "~" or text.startswith("~/"):
            text = text[1:].lstrip("/")
            candidate = os.path.realpath(os.path.join(self.root, text))
        elif os.path.isabs(text):
            candidate = os.path.realpath(text)
        else:
            candidate = os.path.realpath(os.path.join(self.root, text))

        root = self.root
        if candidate == root or candidate.startswith(root + os.sep):
            return candidate

        raise NativeError(
            "E405",
            "The sandbox blocked '%s' — it is outside %s." % (path, root),
            "a script may only touch files inside its own folder; "
            "start errorlang with --sandbox DIR to give it a different one, "
            "or --no-sandbox to switch the sandbox off")


CURRENT = Sandbox(enabled=False)


def configure(root=None, enabled=True):
    global CURRENT
    CURRENT = Sandbox(root, enabled)
    return CURRENT


def current():
    return CURRENT


def resolve(path, what="file"):
    return CURRENT.resolve(path, what)


def home():
    return CURRENT.home()
