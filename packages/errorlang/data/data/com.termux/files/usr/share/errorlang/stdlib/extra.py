"""The v3.0 library expansion — 14 modules, ~120 functions.

Everything here is ordinary Python behind a NativeFn, which is the point of an
interpreted language: the library can grow fast without touching the compiler.
Each module is `NAME` + `build()`; `stdlib/__init__.py` registers them and gives
them Roman-Urdu aliases.
"""

import base64
import binascii
import csv as _csv
import hashlib
import io
import json as _json
import math as _math
import os
import random as _random
import re as _re
import sqlite3
import statistics as _stats
import time as _time
import unicodedata
import uuid
import zipfile
from decimal import Decimal, ROUND_HALF_UP, getcontext

from errors import NativeError
from values import NativeFn, is_num, to_text, type_name, truthy

getcontext().prec = 28


# ----------------------------------------------------------------- helpers
def _text(value, what):
    if isinstance(value, str):
        return value
    if value is None:
        raise NativeError("E302", "%s needs a string, not nothing." % what)
    return to_text(value)


def _num(value, what):
    if not is_num(value):
        raise NativeError("E302", "%s needs a number, not a %s." % (what, type_name(value)))
    return value


def _list(value, what):
    if not isinstance(value, list):
        raise NativeError("E302", "%s needs a list, not a %s." % (what, type_name(value)))
    return value


def _map(value, what):
    if not isinstance(value, dict):
        raise NativeError("E302", "%s needs a map, not a %s." % (what, type_name(value)))
    return value


def _module(name, members):
    return name, {k: NativeFn(k, v, name) for k, v in members.items()}


# -------------------------------------------------------------------- text
def build_text():
    def pad_start(s, width, fill=" "):
        return _text(s, "pad_start()").rjust(int(_num(width, "pad_start()")),
                                             _text(fill, "pad_start()")[:1] or " ")

    def pad_end(s, width, fill=" "):
        return _text(s, "pad_end()").ljust(int(_num(width, "pad_end()")),
                                           _text(fill, "pad_end()")[:1] or " ")

    def title_case(s):
        return _text(s, "title_case()").title()

    def capitalize(s):
        return _text(s, "capitalize()").capitalize()

    def count(s, needle):
        return _text(s, "count()").count(_text(needle, "count()"))

    def find_all(s, needle):
        text, part = _text(s, "find_all()"), _text(needle, "find_all()")
        if not part:
            return []
        found, start = [], 0
        while True:
            index = text.find(part, start)
            if index < 0:
                return found
            found.append(index)
            start = index + len(part)

    def lines(s):
        return _text(s, "lines()").splitlines()

    def words(s):
        return _text(s, "words()").split()

    def chars(s):
        return list(_text(s, "chars()"))

    def is_alpha(s):
        return _text(s, "is_alpha()").isalpha()

    def is_digit(s):
        return _text(s, "is_digit()").isdigit()

    def is_space(s):
        return _text(s, "is_space()").isspace()

    def reverse(s):
        return _text(s, "reverse()")[::-1]

    def base64_encode(s):
        return base64.b64encode(_text(s, "base64_encode()").encode()).decode()

    def base64_decode(s):
        try:
            return base64.b64decode(_text(s, "base64_decode()").encode()).decode("utf-8", "replace")
        except (binascii.Error, ValueError) as exc:
            raise NativeError("E404", "Not valid base64: %s" % exc)

    def hex_encode(s):
        return _text(s, "hex_encode()").encode().hex()

    def hex_decode(s):
        try:
            return bytes.fromhex(_text(s, "hex_decode()")).decode("utf-8", "replace")
        except ValueError as exc:
            raise NativeError("E404", "Not valid hex: %s" % exc)

    def escape(s):
        return _json.dumps(_text(s, "escape()"))[1:-1]

    def unescape(s):
        try:
            return _json.loads('"%s"' % _text(s, "unescape()"))
        except ValueError:
            return _text(s, "unescape()")

    def format_text(template, values=None):
        """{0} {1} or {name} — a small printf/sprintf."""
        text = _text(template, "format()")
        if isinstance(values, list):
            for index, value in enumerate(values):
                text = text.replace("{%d}" % index, to_text(value))
        elif isinstance(values, dict):
            for key, value in values.items():
                text = text.replace("{%s}" % key, to_text(value))
        return text

    return _module("text", {
        "pad_start": pad_start, "pad_end": pad_end, "title_case": title_case,
        "capitalize": capitalize, "count": count, "find_all": find_all,
        "lines": lines, "words": words, "chars": chars,
        "is_alpha": is_alpha, "is_digit": is_digit, "is_space": is_space,
        "reverse": reverse, "base64_encode": base64_encode,
        "base64_decode": base64_decode, "hex_encode": hex_encode,
        "hex_decode": hex_decode, "escape": escape, "unescape": unescape,
        "format": format_text,
    })


# ----------------------------------------------------------------- fehrist
def build_fehrist():
    def flatten(value):
        out = []
        for item in _list(value, "flatten()"):
            if isinstance(item, list):
                out.extend(flatten(item))
            else:
                out.append(item)
        return out

    def unique(value):
        out = []
        for item in _list(value, "unique()"):
            if item not in out:
                out.append(item)
        return out

    def zip_lists(a, b):
        left, right = _list(a, "zip()"), _list(b, "zip()")
        return [[left[i], right[i]] for i in range(min(len(left), len(right)))]

    def chunk(value, size):
        items = _list(value, "chunk()")
        n = int(_num(size, "chunk()"))
        if n <= 0:
            raise NativeError("E302", "chunk() needs a size above zero.")
        return [items[i:i + n] for i in range(0, len(items), n)]

    def group_by(value, fn):
        out = {}
        for item in _list(value, "group_by()"):
            key = to_text(fn(item))
            out.setdefault(key, []).append(item)
        return out

    def shuffle(value):
        items = list(_list(value, "shuffle()"))
        _random.shuffle(items)
        return items

    def sample(value):
        items = _list(value, "sample()")
        if not items:
            raise NativeError("E302", "sample() of an empty list.")
        return _random.choice(items)

    def find(value, fn):
        for item in _list(value, "find()"):
            if truthy(fn(item)):
                return item
        return None

    def find_index(value, fn):
        for index, item in enumerate(_list(value, "find_index()")):
            if truthy(fn(item)):
                return index
        return -1

    def any_of(value, fn):
        return any(truthy(fn(item)) for item in _list(value, "any()"))

    def all_of(value, fn):
        return all(truthy(fn(item)) for item in _list(value, "all()"))

    def reduce_list(value, fn, start=0):
        total = start
        for item in _list(value, "reduce()"):
            total = fn(total, item)
        return total

    def take(value, n):
        return _list(value, "take()")[:int(_num(n, "take()"))]

    def drop(value, n):
        return _list(value, "drop()")[int(_num(n, "drop()")):]

    def rotate(value, n):
        items = _list(value, "rotate()")
        if not items:
            return []
        k = int(_num(n, "rotate()")) % len(items)
        return items[k:] + items[:k]

    def insert_at(value, index, item):
        items = list(_list(value, "insert_at()"))
        items.insert(int(_num(index, "insert_at()")), item)
        return items

    def remove_at(value, index):
        items = list(_list(value, "remove_at()"))
        position = int(_num(index, "remove_at()"))
        if not 0 <= position < len(items):
            raise NativeError("E306", "remove_at() index is outside the list.")
        return items.pop(position)

    def remove_value(value, item):
        items = list(_list(value, "remove_value()"))
        return [x for x in items if x != item]

    def index_of(value, item):
        items = _list(value, "index_of()")
        return items.index(item) if item in items else -1

    def count_value(value, item):
        return _list(value, "count_value()").count(item)

    def sort_by(value, fn):
        return sorted(_list(value, "sort_by()"), key=lambda item: fn(item))

    return _module("fehrist", {
        "flatten": flatten, "unique": unique, "zip": zip_lists, "chunk": chunk,
        "group_by": group_by, "shuffle": shuffle, "sample": sample,
        "find": find, "find_index": find_index, "any": any_of, "all": all_of,
        "reduce": reduce_list, "take": take, "drop": drop, "rotate": rotate,
        "insert_at": insert_at, "remove_at": remove_at,
        "remove_value": remove_value, "index_of": index_of,
        "count_value": count_value, "sort_by": sort_by,
    })


# ------------------------------------------------------------------ naqsha
def build_naqsha():
    def merge(*maps):
        out = {}
        for item in maps:
            out.update(_map(item, "merge()"))
        return out

    def pick(m, names):
        source = _map(m, "pick()")
        return {k: source[k] for k in _list(names, "pick()") if k in source}

    def omit(m, names):
        source = _map(m, "omit()")
        drop = set(_list(names, "omit()"))
        return {k: v for k, v in source.items() if k not in drop}

    def invert(m):
        return {to_text(v): k for k, v in _map(m, "invert()").items()}

    def items(m):
        return [[k, v] for k, v in _map(m, "items()").items()]

    def from_list(pairs):
        out = {}
        for pair in _list(pairs, "from_list()"):
            if isinstance(pair, list) and len(pair) == 2:
                out[to_text(pair[0])] = pair[1]
        return out

    def to_list(m):
        return items(m)

    def has_all(m, names):
        source = _map(m, "has_all()")
        return all(k in source for k in _list(names, "has_all()"))

    def has_any(m, names):
        source = _map(m, "has_any()")
        return any(k in source for k in _list(names, "has_any()"))

    def get_path(m, path, default=None):
        current = m
        for part in _text(path, "get_path()").split("."):
            if isinstance(current, dict) and part in current:
                current = current[part]
            else:
                return default
        return current

    def set_path(m, path, value):
        parts = _text(path, "set_path()").split(".")
        current = _map(m, "set_path()")
        for part in parts[:-1]:
            if not isinstance(current.get(part), dict):
                current[part] = {}
            current = current[part]
        current[parts[-1]] = value
        return m

    def delete_path(m, path):
        parts = _text(path, "delete_path()").split(".")
        current = _map(m, "delete_path()")
        for part in parts[:-1]:
            current = current.get(part)
            if not isinstance(current, dict):
                return m
        current.pop(parts[-1], None)
        return m

    return _module("naqsha", {
        "merge": merge, "pick": pick, "omit": omit, "invert": invert,
        "items": items, "from_list": from_list, "to_list": to_list,
        "has_all": has_all, "has_any": has_any, "get_path": get_path,
        "set_path": set_path, "delete_path": delete_path,
    })


# ------------------------------------------------------------------ regex
def build_regex():
    def compile_pattern(pattern, flags=0):
        try:
            return _re.compile(_text(pattern, "regex"), flags)
        except _re.error as exc:
            raise NativeError("E404", "Bad pattern: %s" % exc)

    def match(pattern, text):
        found = compile_pattern(pattern).search(_text(text, "match()"))
        return found.group(0) if found else None

    def test(pattern, text):
        return compile_pattern(pattern).search(_text(text, "test()")) is not None

    def find_all(pattern, text):
        return compile_pattern(pattern).findall(_text(text, "find_all()"))

    def replace(pattern, text, new):
        return compile_pattern(pattern).sub(_text(new, "replace()"),
                                           _text(text, "replace()"))

    def split(pattern, text):
        return compile_pattern(pattern).split(_text(text, "split()"))

    def groups(pattern, text):
        found = compile_pattern(pattern).search(_text(text, "groups()"))
        return list(found.groups()) if found else []

    return _module("regex", {
        "match": match, "test": test, "find_all": find_all,
        "replace": replace, "split": split, "groups": groups,
    })


# -------------------------------------------------------------------- csv
def build_csv():
    def parse(text):
        return [row for row in _csv.reader(io.StringIO(_text(text, "csv.parse()")))]

    def stringify(rows):
        buffer = io.StringIO()
        writer = _csv.writer(buffer, lineterminator="\n")
        for row in _list(rows, "csv.stringify()"):
            writer.writerow([to_text(cell) for cell in row])
        return buffer.getvalue()

    def read(path):
        from stdlib.file_mod import _path
        target = _path(path, "csv.read()")
        try:
            with open(target, newline="", encoding="utf-8") as handle:
                return [row for row in _csv.reader(handle)]
        except OSError as exc:
            raise NativeError("E401", "Cannot read %s: %s" % (target, exc))

    def write(path, rows):
        from stdlib.file_mod import _path
        target = _path(path, "csv.write()")
        try:
            with open(target, "w", newline="", encoding="utf-8") as handle:
                writer = _csv.writer(handle, lineterminator="\n")
                for row in _list(rows, "csv.write()"):
                    writer.writerow([to_text(cell) for cell in row])
        except OSError as exc:
            raise NativeError("E401", "Cannot write %s: %s" % (target, exc))
        return target

    def select(rows, column):
        index = int(_num(column, "csv.select()"))
        return [row[index] for row in _list(rows, "csv.select()")
                if isinstance(row, list) and len(row) > index]

    return _module("csv", {"parse": parse, "stringify": stringify,
                           "read": read, "write": write, "select": select})


# ------------------------------------------------------------------- hash
def build_hash():
    def digest(name, text):
        return hashlib.new(name, _text(text, "hash").encode()).hexdigest()

    def sha256(text):
        return digest("sha256", text)

    def sha1(text):
        return digest("sha1", text)

    def md5(text):
        return digest("md5", text)

    def hmac_sha256(key, text):
        import hmac as _hmac
        return _hmac.new(_text(key, "hmac()").encode(),
                         _text(text, "hmac()").encode(),
                         hashlib.sha256).hexdigest()

    def uuid4():
        return str(uuid.uuid4())

    def random_bytes(n):
        return bytes(_random.getrandbits(8) for _ in range(int(_num(n, "random_bytes()")))).hex()

    return _module("hash", {"sha256": sha256, "sha1": sha1, "md5": md5,
                            "hmac": hmac_sha256, "uuid4": uuid4,
                            "random_bytes": random_bytes})


# ---------------------------------------------------------------- unicode
def build_unicode():
    def char_count(text):
        return len(_text(text, "char_count()"))

    def codepoint(ch):
        text = _text(ch, "codepoint()")
        return ord(text[0]) if text else 0

    def char(code):
        try:
            return chr(int(_num(code, "char()")))
        except ValueError:
            raise NativeError("E302", "char() needs a valid code point.")

    def is_letter(ch):
        return _text(ch, "is_letter()")[:1].isalpha()

    def is_digit(ch):
        return _text(ch, "is_digit()")[:1].isdigit()

    def is_urdu(ch):
        text = _text(ch, "is_urdu()")
        return any("\u0600" <= c <= "\u06ff" or "\ufb50" <= c <= "\ufeff" for c in text)

    def normalize(text):
        return unicodedata.normalize("NFC", _text(text, "normalize()"))

    def reverse_text(text):
        return _text(text, "reverse_text()")[::-1]

    def width(text):
        total = 0
        for ch in _text(text, "width()"):
            total += 2 if unicodedata.east_asian_width(ch) in ("W", "F") else 1
        return total

    URDU = "۰۱۲۳۴۵۶۷۸۹"

    def urdu_digits(value):
        return "".join(URDU[int(c)] if c.isdigit() else c
                       for c in to_text(value))

    return _module("unicode", {
        "char_count": char_count, "codepoint": codepoint, "char": char,
        "is_letter": is_letter, "is_digit": is_digit, "is_urdu": is_urdu,
        "normalize": normalize, "reverse": reverse_text, "width": width,
        "urdu_digits": urdu_digits,
    })


# ------------------------------------------------------------------ stats
def build_stats():
    def mean(values):
        return _stats.mean(_list(values, "mean()"))

    def median(values):
        return _stats.median(_list(values, "median()"))

    def mode(values):
        try:
            return _stats.mode(_list(values, "mode()"))
        except _stats.StatisticsError as exc:
            raise NativeError("E302", "mode(): %s" % exc)

    def variance(values):
        return _stats.variance(_list(values, "variance()"))

    def stddev(values):
        return _stats.stdev(_list(values, "stddev()"))

    return _module("stats", {"mean": mean, "median": median, "mode": mode,
                             "variance": variance, "stddev": stddev})


# -------------------------------------------------------------------- log
def build_log():
    state = {"level": "info"}
    LEVELS = {"debug": 0, "info": 1, "warn": 2, "error": 3}

    def emit(level, message):
        if LEVELS[level] >= LEVELS[state["level"]]:
            print("[%s] %s" % (level.upper(), to_text(message)))
        return None

    def set_level(level):
        name = _text(level, "set_level()").lower()
        if name not in LEVELS:
            raise NativeError("E302", "level must be debug, info, warn or error")
        state["level"] = name
        return name

    def to_file(path, message):
        from stdlib.file_mod import _path
        target = _path(path, "log.to_file()")
        with open(target, "a", encoding="utf-8") as handle:
            handle.write(to_text(message) + "\n")
        return target

    return _module("log", {
        "debug": lambda m: emit("debug", m),
        "info": lambda m: emit("info", m),
        "warn": lambda m: emit("warn", m),
        "error": lambda m: emit("error", m),
        "set_level": set_level, "to_file": to_file,
    })


# -------------------------------------------------------------------- cli
def build_cli():
    def args():
        from stdlib import os_mod
        return list(os_mod._ARGS[0])

    def flags():
        out = {}
        for item in args():
            if item.startswith("--"):
                key, _, value = item[2:].partition("=")
                out[key] = value if value else True
        return out

    def prompt(question, default=""):
        answer = input(to_text(question))
        return answer if answer.strip() else default

    def confirm(question):
        answer = input(to_text(question) + " (haan/nahi) ").strip().lower()
        return answer in ("haan", "h", "yes", "y", "1")

    def choose(question, options):
        items = _list(options, "choose()")
        for index, option in enumerate(items, 1):
            print("  %d) %s" % (index, to_text(option)))
        answer = input(to_text(question) + " ")
        try:
            return items[int(answer) - 1]
        except (ValueError, IndexError):
            return None

    def table(rows):
        data = _list(rows, "table()")
        if not data:
            return ""
        widths = [max(len(to_text(row[i])) for row in data if i < len(row))
                  for i in range(max(len(row) for row in data))]
        lines = []
        for row in data:
            cells = [to_text(row[i]).ljust(widths[i]) if i < len(row)
                     else " " * widths[i] for i in range(len(widths))]
            lines.append("  ".join(cells).rstrip())
        return "\n".join(lines)

    def color(text, name="green"):
        codes = {"red": 31, "green": 32, "yellow": 33, "blue": 34,
                 "magenta": 35, "cyan": 36, "grey": 90}
        return "\033[%dm%s\033[0m" % (codes.get(name, 32), to_text(text))

    return _module("cli", {"args": args, "flags": flags, "prompt": prompt,
                           "confirm": confirm, "choose": choose,
                           "table": table, "color": color})


# ---------------------------------------------------------------- decimal
def build_decimal():
    def create(value):
        try:
            return Decimal(to_text(value))
        except Exception:
            raise NativeError("E404", "Not a valid decimal: %s" % to_text(value))

    def wrap(value, what):
        return value if isinstance(value, Decimal) else create(value)

    def add(a, b):
        return wrap(a, "add") + wrap(b, "add")

    def sub(a, b):
        return wrap(a, "sub") - wrap(b, "sub")

    def mul(a, b):
        return wrap(a, "mul") * wrap(b, "mul")

    def div(a, b):
        other = wrap(b, "div")
        if other == 0:
            raise NativeError("E303", "Division by zero.")
        return wrap(a, "div") / other

    def compare(a, b):
        left, right = wrap(a, "compare"), wrap(b, "compare")
        return 0 if left == right else (1 if left > right else -1)

    def round_to(value, places=2):
        quant = Decimal(1).scaleb(-int(_num(places, "round_to()")))
        return wrap(value, "round_to").quantize(quant, rounding=ROUND_HALF_UP)

    def to_str(value):
        text = format(wrap(value, "to_str"), "f")
        return text

    def format_money(value):
        return "%.2f" % wrap(value, "format")

    return _module("decimal", {
        "create": create, "add": add, "sub": sub, "mul": mul, "div": div,
        "compare": compare, "round": round_to, "to_str": to_str,
        "format": format_money,
    })


# ----------------------------------------------------------------- sqlite
def build_sqlite():
    state = {"conn": None}

    def connect(path=":memory:"):
        from stdlib.file_mod import _path
        target = _path(path, "sqlite.open()")
        try:
            state["conn"] = sqlite3.connect(target)
            state["conn"].row_factory = sqlite3.Row
        except sqlite3.Error as exc:
            raise NativeError("E403", "Cannot open database: %s" % exc)
        return target

    def need():
        if state["conn"] is None:
            raise NativeError("E403", "sqlite.open() first.")
        return state["conn"]

    def run(sql, params=None):
        connection = need()
        try:
            cursor = connection.execute(_text(sql, "sqlite"), _list(params, "sqlite")
                                        if params else [])
            connection.commit()
            return cursor
        except sqlite3.Error as exc:
            raise NativeError("E403", "SQL error: %s" % exc)

    def execute(sql, params=None):
        run(sql, params)
        return True

    def query(sql, params=None):
        cursor = run(sql, params)
        return [dict(row) for row in cursor.fetchall()]

    def tables():
        rows = query("SELECT name FROM sqlite_master WHERE type='table' ORDER BY name")
        return [row["name"] for row in rows]

    def table_exists(name):
        return _text(name, "table_exists()") in tables()

    def close():
        if state["conn"] is not None:
            state["conn"].close()
            state["conn"] = None
        return True

    return _module("sqlite", {
        "open": connect, "close": close, "execute": execute, "query": query,
        "tables": tables, "table_exists": table_exists,
    })


# ---------------------------------------------------------------- archive
def build_archive():
    def zip_create(path, files):
        from stdlib.file_mod import _path
        target = _path(path, "zip_create()")
        try:
            with zipfile.ZipFile(target, "w", zipfile.ZIP_DEFLATED) as bundle:
                for item in _list(files, "zip_create()"):
                    bundle.write(_path(item, "zip_create()"),
                                 os.path.basename(_path(item, "zip_create()")))
        except OSError as exc:
            raise NativeError("E401", "Cannot write archive: %s" % exc)
        return target

    def zip_extract(path, folder="."):
        from stdlib.file_mod import _path
        target, into = _path(path, "zip_extract()"), _path(folder, "zip_extract()")
        try:
            with zipfile.ZipFile(target) as bundle:
                bundle.extractall(into)
                return bundle.namelist()
        except (OSError, zipfile.BadZipFile) as exc:
            raise NativeError("E401", "Cannot read archive: %s" % exc)

    def zip_list(path):
        from stdlib.file_mod import _path
        target = _path(path, "zip_list()")
        try:
            with zipfile.ZipFile(target) as bundle:
                return bundle.namelist()
        except (OSError, zipfile.BadZipFile) as exc:
            raise NativeError("E401", "Cannot read archive: %s" % exc)

    return _module("archive", {"zip_create": zip_create,
                               "zip_extract": zip_extract,
                               "zip_list": zip_list})


# ------------------------------------------------------------------ bench
def build_bench():
    def now():
        return _time.perf_counter()

    def time_it(fn):
        start = _time.perf_counter()
        fn()
        return round(_time.perf_counter() - start, 6)

    def time_many(fn, times):
        n = int(_num(times, "time_many()"))
        start = _time.perf_counter()
        for _ in range(max(1, n)):
            fn()
        return round((_time.perf_counter() - start) / max(1, n), 6)

    return _module("bench", {"now": now, "time": time_it,
                             "time_many": time_many})


BUILDERS = [
    build_text, build_fehrist, build_naqsha, build_regex, build_csv,
    build_hash, build_unicode, build_stats, build_log, build_cli,
    build_decimal, build_sqlite, build_archive, build_bench,
]
