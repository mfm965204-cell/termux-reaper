"""core — the builtins that live in the global scope (no module prefix)."""

import copy as _copy

from errors import NativeError
from values import NativeFn, is_num, to_text, truthy, type_name


def _num(v, what="num()"):
    if isinstance(v, bool):
        return 1 if v else 0
    if is_num(v):
        return v
    if isinstance(v, str):
        text = v.strip().replace(",", "")
        try:
            return int(text)
        except ValueError:
            try:
                return float(text)
            except ValueError:
                raise NativeError("E202",
                                  "%s cannot read '%s' as a number." % (what, v),
                                  'pass digits only, like num("42")')
    raise NativeError("E202", "%s needs a number or a string, got a %s."
                      % (what, type_name(v)))


def _num_or(v, fallback):
    """num() that returns `fallback` instead of raising — handy for typed input."""
    try:
        return _num(v)
    except NativeError:
        return fallback


def _text(v):
    return to_text(v)


def _seq(v, what):
    if isinstance(v, (list, str)):
        return v
    raise NativeError("E202", "%s works on a list or a string, not a %s."
                      % (what, type_name(v)))


def _indian_group(digits):
    if len(digits) <= 3:
        return digits
    head, tail = digits[:-3], digits[-3:]
    parts = []
    while len(head) > 2:
        parts.insert(0, head[-2:])
        head = head[:-2]
    if head:
        parts.insert(0, head)
    return ",".join(parts + [tail])


# ------------------------------------------------------------------ numbers
def _len(v):
    if isinstance(v, (str, list, dict)):
        return len(v)
    raise NativeError("E202", "len() works on a string, list or map, not a %s."
                      % type_name(v))


def _abs(v):
    return abs(_num(v, "abs()"))


def _min(*args):
    if not args:
        raise NativeError("E204", "min() needs at least one value.")
    vals = args[0] if len(args) == 1 and isinstance(args[0], list) else list(args)
    if not vals:
        raise NativeError("E202", "min() of an empty list has no answer.")
    return min(_num(v, "min()") for v in vals)


def _max(*args):
    if not args:
        raise NativeError("E204", "max() needs at least one value.")
    vals = args[0] if len(args) == 1 and isinstance(args[0], list) else list(args)
    if not vals:
        raise NativeError("E202", "max() of an empty list has no answer.")
    return max(_num(v, "max()") for v in vals)


def _sum(values):
    if not isinstance(values, list):
        raise NativeError("E202", "sum() needs a list of numbers.")
    total = 0
    for v in values:
        total += _num(v, "sum()")
    return total


def _floor(v):
    import math
    return int(math.floor(_num(v, "floor()")))


def _ceil(v):
    import math
    return int(math.ceil(_num(v, "ceil()")))


def _round(v, digits=0):
    value = _num(v, "round()")
    d = int(_num(digits, "round()"))
    result = round(value, d)
    if d <= 0:
        return int(result)
    return result


def _num_fmt(v, decimals=2):
    value = float(_num(v, "num_fmt()"))
    d = int(_num(decimals, "num_fmt()"))
    return "{:,.{d}f}".format(value, d=d)


def _money(v, symbol="₹"):
    value = float(_num(v, "money()"))
    sign = "-" if value < 0 else ""
    whole, frac = divmod(abs(value) + 1e-9, 1)
    digits = str(int(whole))
    paise = int(round(frac * 100))
    if paise == 100:
        digits = str(int(whole) + 1)
        paise = 0
    return "%s%s%s.%02d" % (sign, to_text(symbol), _indian_group(digits), paise)


# ------------------------------------------------------------------ strings
def _upper(s):
    return to_text(s).upper()


def _lower(s):
    return to_text(s).lower()


def _trim(s, chars=" "):
    return to_text(s).strip(to_text(chars) or None)


def _split(s, sep=None):
    text = to_text(s)
    if sep is None:
        return text.split()
    return text.split(to_text(sep))


def _join(values, sep=" "):
    if not isinstance(values, list):
        raise NativeError("E202", "join() needs a list, not a %s." % type_name(values))
    return to_text(sep).join(to_text(v) for v in values)


def _replace(s, old, new):
    return to_text(s).replace(to_text(old), to_text(new))


def _contains(haystack, needle):
    if isinstance(haystack, list):
        return any(x == needle for x in haystack)
    if isinstance(haystack, dict):
        return needle in haystack
    return to_text(needle) in to_text(haystack)


def _index_of(haystack, needle):
    return to_text(haystack).find(to_text(needle))


def _substr(s, start, length=None):
    text = to_text(s)
    a = int(_num(start, "substr()"))
    if length is None:
        return text[a:]
    n = int(_num(length, "substr()"))
    return text[a:a + n]


def _starts_with(s, prefix):
    return to_text(s).startswith(to_text(prefix))


def _ends_with(s, suffix):
    return to_text(s).endswith(to_text(suffix))


def _repeat(s, times):
    n = int(_num(times, "repeat()"))
    if n < 0:
        n = 0
    return to_text(s) * n


def _pad_left(s, width, fill=" "):
    return to_text(s).rjust(int(_num(width, "pad_left()")), to_text(fill)[:1] or " ")


def _pad_right(s, width, fill=" "):
    return to_text(s).ljust(int(_num(width, "pad_right()")), to_text(fill)[:1] or " ")


def _chr(v):
    try:
        return chr(int(_num(v, "chr()")))
    except ValueError:
        raise NativeError("E202", "chr() needs a number between 0 and 1114111.")


def _ord(s):
    text = to_text(s)
    if not text:
        raise NativeError("E202", "ord() needs a string of at least one character.")
    return ord(text[0])


# ------------------------------------------------------------- lists & maps
def _push(values, *items):
    if not isinstance(values, list):
        raise NativeError("E202", "push() needs a list as its first value.")
    values.extend(items)
    return values


def _pop(values, index=-1):
    if not isinstance(values, list):
        raise NativeError("E202", "pop() needs a list.")
    if not values:
        raise NativeError("E206", "pop() on an empty list.")
    try:
        return values.pop(int(_num(index, "pop()")))
    except IndexError:
        raise NativeError("E206", "pop() index is outside the list.")


def _sort(values):
    if not isinstance(values, list):
        raise NativeError("E202", "sort() needs a list.")
    if all(is_num(v) for v in values):
        return sorted(values)
    if all(isinstance(v, str) for v in values):
        return sorted(values)
    raise NativeError("E202", "sort() needs a list of all numbers or all strings.")


def _reverse(values):
    if isinstance(values, str):
        return values[::-1]
    if not isinstance(values, list):
        raise NativeError("E202", "reverse() needs a list or a string.")
    return list(reversed(values))


def _slice(values, start, end=None):
    seq = _seq(values, "slice()")
    a = int(_num(start, "slice()"))
    b = None if end is None else int(_num(end, "slice()"))
    return seq[a:b]


def _keys(m):
    if not isinstance(m, dict):
        raise NativeError("E202", "keys() needs a map.")
    return list(m.keys())


def _values(m):
    if not isinstance(m, dict):
        raise NativeError("E202", "values() needs a map.")
    return list(m.values())


def _has(m, key):
    if isinstance(m, dict):
        return key in m
    if isinstance(m, list):
        return any(x == key for x in m)
    if isinstance(m, str):
        return to_text(key) in m
    raise NativeError("E202", "has() needs a map, list or string.")


def _get(m, key, default=None):
    if not isinstance(m, dict):
        raise NativeError("E202", "get() needs a map as its first value.")
    return m.get(key, default)


def _range(*args):
    if len(args) == 1:
        start, stop = 0, int(_num(args[0], "range()"))
    elif len(args) == 2:
        start, stop = int(_num(args[0], "range()")), int(_num(args[1], "range()"))
    elif len(args) == 3:
        return list(range(int(_num(args[0], "range()")),
                          int(_num(args[1], "range()")),
                          int(_num(args[2], "range()")) or 1))
    else:
        raise NativeError("E204", "range() takes 1, 2 or 3 numbers.")
    return list(range(start, stop))


# --------------------------------------------------------------------- misc
def _padho():
    """Read one integer from the keyboard — the same name the native runtime uses."""
    try:
        line = input("")
    except EOFError:
        return 0
    try:
        return _num(line)
    except NativeError:
        return 0


def _input(prompt=""):
    try:
        return input(to_text(prompt))
    except EOFError:
        raise NativeError("E303", "There is no more input to read.",
                          "run the program in a terminal, or feed it a file")


def _error(message):
    raise NativeError("E209", to_text(message), None)


def _deep_copy(v):
    return _copy.deepcopy(v)


def _exit(code=0):
    raise SystemExit(int(_num(code, "exit()")))


BUILTINS = {
    "len": _len,
    "str": to_text,
    "num": _num,
    "num_or": _num_or,
    "bool": truthy,
    "type": type_name,
    "copy": _deep_copy,
    "abs": _abs,
    "min": _min,
    "max": _max,
    "sum": _sum,
    "floor": _floor,
    "ceil": _ceil,
    "round": _round,
    "num_fmt": _num_fmt,
    "money": _money,
    "upper": _upper,
    "lower": _lower,
    "trim": _trim,
    "split": _split,
    "join": _join,
    "replace": _replace,
    "contains": _contains,
    "index_of": _index_of,
    "substr": _substr,
    "starts_with": _starts_with,
    "ends_with": _ends_with,
    "repeat": _repeat,
    "pad_left": _pad_left,
    "pad_right": _pad_right,
    "chr": _chr,
    "ord": _ord,
    "push": _push,
    "pop": _pop,
    "sort": _sort,
    "reverse": _reverse,
    "slice": _slice,
    "keys": _keys,
    "values": _values,
    "has": _has,
    "get": _get,
    "range": _range,
    "input": _input,
    "padho": _padho,
    "read_int": _padho,
    "error": _error,
    "exit": _exit,
}


ROMAN = {
    "lambai": "len", "daalo": "push", "nikaalo": "pop",
    "kunjiyan": "keys", "qeemtein": "values", "maujood_hai": "has",
    "tarteeb": "sort", "ulta_kar": "reverse", "jama": "sum",
    "chhota": "min", "bada": "max", "mutlaq": "abs",
    "gol_karo": "round", "farsh": "floor", "chhat": "ceil",
    "jazar": "sqrt", "taaqat": "pow", "ittefaqi": "random",
    "adad_mein": "num", "lafz_mein": "str",
    "bade_harf": "upper", "chhote_harf": "lower",
    "kaato": "trim", "todo_lafz": "split", "jodo": "join",
    "badlo": "replace", "hissa": "substr",
    "rupaye": "money", "padho_line": "input",
}


def install(vm):
    for name, fn in BUILTINS.items():
        vm.define(name, NativeFn(name, fn, "core"))
    for roman, english in ROMAN.items():
        if english in BUILTINS:
            vm.define(roman, NativeFn(roman, BUILTINS[english], "core"))
