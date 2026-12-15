"""file — reading, writing and walking the filesystem."""

import json as _json
import os as _os
import shutil as _shutil

from errors import NativeError
from values import NativeFn, to_text, type_name

NAME = "file"


def _path(v, what):
    if not isinstance(v, str):
        raise NativeError("E202", "%s needs a path string, not a %s."
                          % (what, type_name(v)))
    if not v:
        raise NativeError("E301", "%s needs a path, but got an empty string." % what)
    return _os.path.expanduser(v)


def build():
    def read(path, encoding="utf-8"):
        p = _path(path, "file.read()")
        try:
            with open(p, "r", encoding=to_text(encoding)) as fh:
                return fh.read()
        except FileNotFoundError:
            raise NativeError("E301", "There is no file at '%s'." % p,
                              "check the path, or create it with file.write()")
        except IsADirectoryError:
            raise NativeError("E301", "'%s' is a folder, not a file." % p)
        except OSError as e:
            raise NativeError("E301", "Cannot read '%s': %s" % (p, e))

    def lines(path):
        return read(path).splitlines()

    def write(path, text, encoding="utf-8"):
        p = _path(path, "file.write()")
        parent = _os.path.dirname(p)
        try:
            if parent:
                _os.makedirs(parent, exist_ok=True)
            with open(p, "w", encoding=to_text(encoding)) as fh:
                fh.write(to_text(text))
        except OSError as e:
            raise NativeError("E301", "Cannot write '%s': %s" % (p, e))
        return p

    def append(path, text, encoding="utf-8"):
        p = _path(path, "file.append()")
        try:
            with open(p, "a", encoding=to_text(encoding)) as fh:
                fh.write(to_text(text))
        except OSError as e:
            raise NativeError("E301", "Cannot append to '%s': %s" % (p, e))
        return p

    def exists(path):
        return _os.path.exists(_path(path, "file.exists()"))

    def is_file(path):
        return _os.path.isfile(_path(path, "file.is_file()"))

    def is_dir(path):
        return _os.path.isdir(_path(path, "file.is_dir()"))

    def remove(path):
        p = _path(path, "file.remove()")
        try:
            if _os.path.isdir(p):
                _shutil.rmtree(p)
            else:
                _os.remove(p)
        except FileNotFoundError:
            raise NativeError("E301", "There is nothing at '%s' to remove." % p)
        except OSError as e:
            raise NativeError("E301", "Cannot remove '%s': %s" % (p, e))
        return True

    def mkdir(path):
        p = _path(path, "file.mkdir()")
        try:
            _os.makedirs(p, exist_ok=True)
        except OSError as e:
            raise NativeError("E301", "Cannot create '%s': %s" % (p, e))
        return p

    def listdir(path="."):
        p = _path(path, "file.listdir()")
        try:
            return sorted(_os.listdir(p))
        except FileNotFoundError:
            raise NativeError("E301", "There is no folder at '%s'." % p)
        except OSError as e:
            raise NativeError("E301", "Cannot list '%s': %s" % (p, e))

    def size(path):
        p = _path(path, "file.size()")
        try:
            return _os.path.getsize(p)
        except OSError as e:
            raise NativeError("E301", "Cannot size '%s': %s" % (p, e))

    def copy(src, dst):
        a, b = _path(src, "file.copy()"), _path(dst, "file.copy()")
        try:
            _shutil.copy2(a, b)
        except OSError as e:
            raise NativeError("E301", "Cannot copy '%s': %s" % (a, e))
        return b

    def move(src, dst):
        a, b = _path(src, "file.move()"), _path(dst, "file.move()")
        try:
            _shutil.move(a, b)
        except OSError as e:
            raise NativeError("E301", "Cannot move '%s': %s" % (a, e))
        return b

    def join(*parts):
        if not parts:
            raise NativeError("E204", "file.join() needs at least one path part.")
        return _os.path.join(*[to_text(p) for p in parts])

    def basename(path):
        return _os.path.basename(_path(path, "file.basename()"))

    def dirname(path):
        return _os.path.dirname(_path(path, "file.dirname()"))

    def ext(path):
        return _os.path.splitext(_path(path, "file.ext()"))[1]

    def read_json(path):
        text = read(path)
        try:
            return _json.loads(text)
        except ValueError as e:
            raise NativeError("E304", "The file '%s' is not valid JSON: %s"
                              % (path, e))

    def write_json(path, value, pretty=True):
        try:
            text = _json.dumps(value, indent=2 if pretty else None,
                               ensure_ascii=False)
        except (TypeError, ValueError) as e:
            raise NativeError("E304", "This value cannot be saved as JSON: %s" % e)
        return write(path, text + "\n")

    members = {
        "read": read, "lines": lines, "write": write, "append": append,
        "exists": exists, "is_file": is_file, "is_dir": is_dir,
        "remove": remove, "mkdir": mkdir, "listdir": listdir, "size": size,
        "copy": copy, "move": move, "join": join, "basename": basename,
        "dirname": dirname, "ext": ext, "read_json": read_json,
        "write_json": write_json,
    }
    return {k: NativeFn(k, v, NAME) for k, v in members.items()}
