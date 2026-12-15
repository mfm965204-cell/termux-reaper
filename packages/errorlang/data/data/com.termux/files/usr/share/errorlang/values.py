"""Runtime value helpers: functions, modules, truthiness and printing.

Shared by the interpreter and the stdlib so both agree on how a value looks.
"""

from errors import ErrorReport, NativeError


def is_num(v):
    return isinstance(v, (int, float)) and not isinstance(v, bool)


def truthy(v):
    """Errorlang truth: no, nothing, 0, "", [] and {} are all false."""
    if v is None or v is False:
        return False
    if v is True:
        return True
    if is_num(v):
        return v != 0
    if isinstance(v, (str, list, dict)):
        return len(v) > 0
    return True


def to_text(v):
    """How a value prints with show / str()."""
    if v is None:
        return "nothing"
    if v is True:
        return "yes"
    if v is False:
        return "no"
    if isinstance(v, int):
        return str(v)
    if isinstance(v, float):
        if v != v:                                # NaN
            return "nan"
        if v in (float("inf"), float("-inf")):
            return "inf" if v > 0 else "-inf"
        if v.is_integer() and abs(v) < 1e16:
            return str(int(v))
        return ("%.12g" % v)
    if isinstance(v, str):
        return v
    if isinstance(v, list):
        return "[" + ", ".join(inspect(v2) for v2 in v) + "]"
    if isinstance(v, dict):
        return "{" + ", ".join('"%s": %s' % (k, inspect(v2)) for k, v2 in v.items()) + "}"
    if isinstance(v, Function):
        return "<fn %s>" % v.name
    if isinstance(v, NativeFn):
        return "<builtin %s>" % v.name
    if isinstance(v, Module):
        return "<module %s>" % v.name
    return str(v)


def inspect(v):
    """Like to_text but strings come back quoted (used inside lists/maps)."""
    if isinstance(v, str):
        return '"' + v.replace("\\", "\\\\").replace('"', '\\"').replace("\n", "\\n") + '"'
    return to_text(v)


def type_name(v):
    if v is None:
        return "nothing"
    if isinstance(v, bool):
        return "yesno"
    if is_num(v):
        return "number"
    if isinstance(v, str):
        return "string"
    if isinstance(v, list):
        return "list"
    if isinstance(v, dict):
        return "map"
    if isinstance(v, Function):
        return "function"
    if isinstance(v, NativeFn):
        return "builtin"
    if isinstance(v, Module):
        return "module"
    return "value"


def values_equal(a, b):
    if isinstance(a, bool) != isinstance(b, bool):
        return False
    if is_num(a) and is_num(b):
        return a == b
    if type(a) is not type(b):
        return False
    return a == b


class NativeFn:
    """A builtin written in Python, callable from Errorlang."""

    __slots__ = ("name", "fn", "module")

    def __init__(self, name, fn, module="core"):
        self.name = name
        self.fn = fn
        self.module = module

    def call(self, args, line, col, filename="<input>"):
        try:
            return self.fn(*args)
        except NativeError as e:
            raise ErrorReport(e.code, line, col, e.message, e.hint, filename)
        except ErrorReport:
            raise
        except TypeError as e:
            msg = str(e)
            # hide our Python function names from the user
            py_name = getattr(self.fn, "__name__", "")
            if py_name:
                msg = msg.replace(py_name + "()", self.name + "()")
            if "positional argument" in msg or "required positional" in msg:
                raise ErrorReport("E204", line, col,
                                  "%s() was called with the wrong number of values: %s"
                                  % (self.name, msg),
                                  None, filename)
            raise ErrorReport("E202", line, col,
                              "%s() got a value it cannot use: %s" % (self.name, msg),
                              None, filename)
        except ZeroDivisionError:
            raise ErrorReport("E203", line, col, "Division by zero.", None, filename)
        except Exception as e:                     # pragma: no cover - safety net
            raise ErrorReport("E303", line, col,
                              "%s() failed: %s" % (self.name, e), None, filename)

    def __repr__(self):
        return "<builtin %s>" % self.name


class Module:
    """A namespace of builtins, e.g. time.now(), file.read(), http.get()."""

    __slots__ = ("name", "members")

    def __init__(self, name, members):
        self.name = name
        self.members = members

    def get(self, key, line, col, filename="<input>"):
        if key in self.members:
            return self.members[key]
        from errors import closest
        hint = None
        near = closest(key, list(self.members))
        if near:
            hint = "did you mean %s.%s?" % (self.name, near)
        raise ErrorReport("E207", line, col,
                          "The %s module has no member '%s'." % (self.name, key),
                          hint, filename)

    def __repr__(self):
        return "<module %s>" % self.name


class Function:
    """A function written in Errorlang: params, body and the scope it closed over."""

    __slots__ = ("name", "params", "body", "closure")

    def __init__(self, name, params, body, closure):
        self.name = name
        self.params = params
        self.body = body
        self.closure = closure

    def __repr__(self):
        return "<fn %s>" % self.name


def need_num(v, what, line, col, filename):
    if not is_num(v):
        raise ErrorReport("E202", line, col,
                          "%s needs a number, but got a %s." % (what, type_name(v)),
                          None, filename)
    return v


def need_str(v, what, line, col, filename):
    if not isinstance(v, str):
        raise ErrorReport("E202", line, col,
                          "%s needs a string, but got a %s." % (what, type_name(v)),
                          None, filename)
    return v


def need_list(v, what, line, col, filename):
    if not isinstance(v, list):
        raise ErrorReport("E202", line, col,
                          "%s needs a list, but got a %s." % (what, type_name(v)),
                          None, filename)
    return v


def need_map(v, what, line, col, filename):
    if not isinstance(v, dict):
        raise ErrorReport("E202", line, col,
                          "%s needs a map, but got a %s." % (what, type_name(v)),
                          None, filename)
    return v
