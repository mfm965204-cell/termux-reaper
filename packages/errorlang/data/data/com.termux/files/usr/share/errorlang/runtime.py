"""Runtime helpers used by the Python-codegen engine.

The generated Python calls these instead of using bare operators, so both
engines agree on every detail: `+` still joins a string and a number, `/` still
gives a whole number when it divides exactly, an empty list is still false.

They raise RuntimeFault, which the driver turns into the usual error box using
the line number from the Python traceback.
"""

from errors import ErrorReport, NativeError
from values import (
    Module, NativeFn, is_num, to_text, truthy, type_name, values_equal,
)


class RuntimeFault(Exception):
    """An Errorlang runtime error travelling through generated Python."""

    def __init__(self, code, message, hint=None, value=None):
        super().__init__(message)
        self.code = code
        self.message = message
        self.hint = hint
        self.value = value if value is not None else {
            "message": message, "code": code, "line": 0}


def fault(code, message, hint=None):
    raise RuntimeFault(code, message, hint)


def _n(v):
    return to_text(v)


# ------------------------------------------------------------------ operators
def add(a, b):
    if isinstance(a, str) or isinstance(b, str):
        return _n(a) + _n(b)
    if isinstance(a, list) and isinstance(b, list):
        return a + b
    if isinstance(a, dict) and isinstance(b, dict):
        merged = dict(a)
        merged.update(b)
        return merged
    if is_num(a) and is_num(b):
        return a + b
    fault("E302", "Cannot use '+' between a %s and a %s."
          % (type_name(a), type_name(b)),
          'convert first, e.g. num("...") or str(...)')


def sub(a, b):
    if not (is_num(a) and is_num(b)):
        fault("E302", "Cannot use '-' between a %s and a %s."
              % (type_name(a), type_name(b)), None)
    return a - b


def mul(a, b):
    if not (is_num(a) and is_num(b)):
        fault("E302", "Cannot use '*' between a %s and a %s."
              % (type_name(a), type_name(b)), None)
    return a * b


def div(a, b):
    if not (is_num(a) and is_num(b)):
        fault("E302", "Cannot use '/' between a %s and a %s."
              % (type_name(a), type_name(b)), None)
    if b == 0:
        fault("E303", "Division by zero.", "check the value on the right of '/'")
    if isinstance(a, int) and isinstance(b, int) and a % b == 0:
        return a // b
    return a / b


def mod(a, b):
    if not (is_num(a) and is_num(b)):
        fault("E302", "Cannot use '%' between a %s and a %s."
              % (type_name(a), type_name(b)), None)
    if b == 0:
        fault("E303", "Division by zero.", "check the value on the right of '%'")
    return a % b


def neg(a):
    if not is_num(a):
        fault("E302", "Cannot negate a %s." % type_name(a))
    return -a


def eq(a, b):
    return values_equal(a, b)


def ne(a, b):
    return not values_equal(a, b)


def _ordered(op, a, b):
    if is_num(a) and is_num(b):
        return True
    if isinstance(a, str) and isinstance(b, str):
        return True
    fault("E302", "Cannot compare a %s with a %s using '%s'."
          % (type_name(a), type_name(b), op))
    return False


def lt(a, b):
    _ordered("<", a, b)
    return a < b


def gt(a, b):
    _ordered(">", a, b)
    return a > b


def le(a, b):
    _ordered("<=", a, b)
    return a <= b


def ge(a, b):
    _ordered(">=", a, b)
    return a >= b


# ------------------------------------------------------------------ containers
def get_global(env, name):
    try:
        return env[name]
    except KeyError:
        from errors import closest
        near = closest(name, list(env.keys()))
        fault("E301", "'%s' was never declared." % name,
              ("did you mean '%s'?" % near) if near
              else "declare it first with: let %s = ..." % name)


def set_global(env, name, value):
    if name not in env:
        from errors import closest
        near = closest(name, list(env.keys()))
        fault("E301",
              "Cannot assign to '%s' because it was never declared." % name,
              ("did you mean '%s'?" % near) if near
              else "declare it first with: let %s = ..." % name)
    env[name] = value
    return value


def map_key(key):
    if isinstance(key, bool):
        return "yes" if key else "no"
    if isinstance(key, (int, float)):
        return str(int(key)) if float(key).is_integer() else str(key)
    return key


def mk_map(*args):
    out = {}
    for index in range(0, len(args), 2):
        out[map_key(args[index])] = args[index + 1]
    return out


def get_index(obj, key):
    if isinstance(obj, list):
        return obj[_index(obj, key)]
    if isinstance(obj, dict):
        name = map_key(key)
        if name in obj:
            return obj[name]
        from errors import closest
        near = closest(str(name), [str(k) for k in obj.keys()])
        fault("E307", "This map has no key '%s'." % to_text(key),
              ("did you mean '%s'?" % near) if near
              else ("keys here: " + ", ".join(str(k) for k in obj.keys())
                    if obj else "the map is empty"))
    if isinstance(obj, str):
        return obj[_index(list(obj), key)]
    fault("E302", "Cannot index into a %s." % type_name(obj),
          "only lists, maps and strings have items")


def set_index(obj, key, value):
    if isinstance(obj, list):
        obj[_index(obj, key)] = value
        return value
    if isinstance(obj, dict):
        obj[map_key(key)] = value
        return value
    fault("E308", "Cannot assign into a %s." % type_name(obj),
          "only lists and maps hold items you can set")


def _index(items, key):
    if not is_num(key):
        fault("E306", "A list index must be a number, not a %s." % type_name(key))
    index = int(key)
    if index < 0:
        index += len(items)
    if index < 0 or index >= len(items):
        fault("E306",
              "Index %s is outside this list (it has %d item%s)."
              % (to_text(key), len(items), "" if len(items) == 1 else "s"),
              "valid indexes are 0 to %d" % (len(items) - 1) if items
              else "the list is empty")
    return index


def get_prop(obj, name):
    if isinstance(obj, Module):
        try:
            return obj.members[name]
        except KeyError:
            from errors import closest
            near = closest(name, list(obj.members))
            fault("E307", "The %s module has no member '%s'." % (obj.name, name),
                  ("did you mean %s.%s?" % (obj.name, near)) if near else None)
    if isinstance(obj, dict):
        if name in obj:
            return obj[name]
        from errors import closest
        near = closest(name, list(obj.keys()))
        fault("E307", "This map has no field '%s'." % name,
              ("did you mean '%s'?" % near) if near
              else ("fields here: " + ", ".join(str(k) for k in obj.keys())
                    if obj else "the map is empty"))
    if isinstance(obj, str):
        fault("E302", "A string has no fields, so '.%s' does not work." % name,
              "use a builtin instead, e.g. upper(s), len(s), substr(s, 0, 3)")
    fault("E302", "A %s has no field '%s'." % (type_name(obj), name))


def set_prop(obj, name, value):
    if isinstance(obj, dict):
        obj[name] = value
        return value
    fault("E308", "Cannot set '.%s' on a %s." % (name, type_name(obj)),
          "only maps have settable fields, e.g. m.%s = 1" % name)


# ------------------------------------------------------------------- calling
DEPTH = [0]
MAX_DEPTH = 400


def call(fn, args):
    if isinstance(fn, NativeFn):
        try:
            return fn.call(args, 0, 0)
        except ErrorReport as report:
            raise RuntimeFault(report.code, report.message, report.hint)
    if isinstance(fn, Module):
        fault("E305", "'%s' is a module, not a function." % fn.name,
              "call one of its members, like %s.member()" % fn.name)
    if not callable(fn):
        fault("E305", "Cannot call a %s — it is not a function." % type_name(fn))

    DEPTH[0] += 1
    if DEPTH[0] > MAX_DEPTH:
        DEPTH[0] -= 1
        fault("E310", "Too many nested calls.",
              "a recursive function needs a stop condition")
    try:
        return fn(*args)
    except TypeError as exc:
        message = str(exc)
        if "positional argument" in message or "required positional" in message:
            fault("E304", "%s() was called with the wrong number of values: %s"
                  % (getattr(fn, "__name__", "function").replace("f_", "", 1),
                     message))
        raise
    finally:
        DEPTH[0] -= 1


# -------------------------------------------------------------------- helpers
def loop_range(start, end):
    if not (is_num(start) and is_num(end)):
        fault("E302", "'loop ... from ... to ...' needs numbers on both sides.")
    a = int(start)
    b = int(end)
    return range(a, b) if a <= b else range(a, b, -1)


def iter_of(value):
    if isinstance(value, list):
        return value
    if isinstance(value, dict):
        return list(value.keys())
    if isinstance(value, str):
        return value
    fault("E302", "'for ... in ...' needs a list, map or string, not a %s."
          % type_name(value))


def print_values(*values):
    from values import to_text as text
    print(" ".join(text(v) for v in values))


def make_fault(value):
    if isinstance(value, dict):
        message = to_text(value.get("message", value))
        code = to_text(value.get("code", "E309"))
        return RuntimeFault(code, message, None, value)
    message = to_text(value)
    return RuntimeFault("E309", message, None,
                        {"message": message, "code": "E309", "line": 0})


def err_map(exc):
    """What a `catch` block receives."""
    if isinstance(exc, RuntimeFault):
        value = dict(exc.value) if isinstance(exc.value, dict) else {}
        value.setdefault("message", exc.message)
        value.setdefault("code", exc.code)
        return value
    if isinstance(exc, ErrorReport):
        return {"message": exc.message, "code": exc.code, "line": exc.line}
    return {"message": str(exc), "code": "E999", "line": 0}


FAULTS = (RuntimeFault, ErrorReport)

HELPERS = {
    "add": add, "sub": sub, "mul": mul, "div": div, "mod": mod, "neg": neg,
    "eq": eq, "ne": ne, "lt": lt, "gt": gt, "le": le, "ge": ge,
    "mk_map": mk_map, "get_index": get_index, "set_index": set_index,
    "get_prop": get_prop, "set_prop": set_prop, "call": call,
    "loop_range": loop_range, "iter_of": iter_of, "print_values": print_values,
    "make_fault": make_fault, "err_map": err_map, "truthy": truthy,
    "get_global": get_global, "set_global": set_global,
    "FAULTS": FAULTS,
}
