#!/usr/bin/env python3
"""Errorlang test suite.

    python3 tests/run_tests.py

Every case runs the real CLI in a subprocess, so what is tested is exactly what
a user runs. Nothing here imports the interpreter directly.
"""

import os
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
MAIN = os.path.join(ROOT, "main.py")

PASS = 0
FAIL = 0
FAILURES = []


def run(args, stdin=""):
    return subprocess.run([sys.executable, MAIN] + args,
                          input=stdin, capture_output=True, text=True,
                          timeout=120)


def ok(name, code, expected):
    """Program must exit 0 and print exactly `expected`."""
    global PASS, FAIL
    result = run(["-e", code])
    got = result.stdout.strip()
    if result.returncode == 0 and got == expected.strip():
        PASS += 1
    else:
        FAIL += 1
        FAILURES.append((name, "expected %r\n       got      %r\n       exit %d\n%s"
                         % (expected.strip(), got, result.returncode,
                            result.stderr.strip())))


def fails(name, code, error_code):
    """Program must exit 1 and report `error_code`."""
    global PASS, FAIL
    result = run(["-e", code])
    if result.returncode == 1 and error_code in result.stderr:
        PASS += 1
    else:
        FAIL += 1
        FAILURES.append((name, "expected exit 1 with %s, got exit %d\n%s"
                         % (error_code, result.returncode,
                            (result.stderr or result.stdout).strip()[:400])))


# ------------------------------------------------------------------ values
ok("number", "show 42", "42")
ok("float", "show 3.5", "3.5")
ok("string", 'show "hi"', "hi")
ok("yes/no/nothing", "show yes, no, nothing", "yes no nothing")
ok("precedence", "show 2 + 3 * 4", "14")
ok("grouping", "show (2 + 3) * 4", "20")
ok("unary minus", "show -5 + 2", "-3")
ok("division exact", "show 10 / 2", "5")
ok("division float", "show 10 / 4", "2.5")
ok("modulo", "show 7 % 3", "1")
ok("concat with number", 'show "a" + 1', "a1")
ok("compare", "show 3 > 2, 2 >= 2, 1 != 1", "yes yes no")
ok("equality across types", 'show 1 == "1"', "no")
ok("and short circuit", 'show no and missing', "no")
ok("or returns value", 'show nothing or "fallback"', "fallback")
ok("not", "show not nothing, not 0", "yes yes")

# -------------------------------------------------------------- statements
ok("let and reassign", "let x = 1\nx = x + 5\nshow x", "6")
ok("compound assign", "let x = 2\nx += 3\nx *= 2\nshow x", "10")
ok("if else", "if 1 > 2 { show \"a\" } else { show \"b\" }", "b")
ok("else if", 'let n = 2\nif n == 1 { show "one" } else if n == 2 { show "two" } else { show "many" }', "two")
ok("while", "let i = 0\nwhile i < 3 { i = i + 1 }\nshow i", "3")
ok("loop exclusive", "let s = 0\nloop i from 0 to 4 { s = s + i }\nshow s", "6")
ok("loop backwards", "let s = \"\"\nloop i from 3 to 0 { s = s + str(i) }\nshow s", "321")
ok("stop", "loop i from 0 to 10 { if i == 2 { stop }\n show i }", "0\n1")
ok("skip", "loop i from 0 to 4 { if i == 2 { skip }\n show i }", "0\n1\n3")
ok("for in list", "let t = 0\nfor v in [1,2,3] { t = t + v }\nshow t", "6")
ok("for in map keys", 'let m = {"a": 1}\nfor k in m { show k }', "a")
ok("show multiple", 'show 1, "two", yes', "1 two yes")

# --------------------------------------------------------------- functions
ok("fn and give", "fn add(a, b) { give a + b }\nshow add(2, 3)", "5")
ok("recursion", "fn f(n) { if n <= 1 { give 1 }\n give n * f(n - 1) }\nshow f(5)", "120")
ok("closure", "fn make() { let n = 0\n fn bump() { n = n + 1\n give n }\n give bump }\nlet c = make()\nshow c(), c(), c()", "1 2 3")
ok("no give returns nothing", "fn f() { }\nshow f()", "nothing")

# ------------------------------------------------------------ collections
ok("list literal", "show [1, 2, 3]", "[1, 2, 3]")
ok("index", "let a = [10, 20, 30]\nshow a[0], a[-1]", "10 30")
ok("index assign", "let a = [1,2]\na[1] = 9\nshow a", "[1, 9]")
ok("push/pop", "let a = []\npush(a, 1, 2)\nshow a, pop(a)", "[1, 2] 2")
ok("sort/reverse", "show sort([3,1,2]), reverse([1,2])", "[1, 2, 3] [2, 1]")
ok("map literal", 'show {"a": 1}', '{"a": 1}')
ok("map dot", 'let m = {"n": "asha"}\nshow m.n, m["n"]', "asha asha")
ok("map assign dot", 'let m = {}\nm.x = 5\nshow m.x', "5")
ok("keys/values/has", 'let m = {"a": 1, "b": 2}\nshow len(keys(m)), sum(values(m)), has(m, "a")', "2 3 yes")
ok("nested update", 'let d = {"a": {"b": 1}}\nd.a.b = 7\nshow d.a.b', "7")
ok("for mutates maps", 'let xs = [{"n": 1}]\nfor x in xs { x.n = 2 }\nshow xs[0].n', "2")

# ---------------------------------------------------------------- strings
ok("upper/lower", 'show upper("ab"), lower("AB")', "AB ab")
ok("split/join", 'show split("a,b", ","), join(["x","y"], "-")', '["a", "b"] x-y')
ok("substr", 'show substr("errorlang", 0, 5), substr("errorlang", 5)', "error lang")
ok("replace/contains", 'show replace("a-b", "-", "+"), contains("abc", "b")', "a+b yes")
ok("pad", 'show pad_left("7", 3) + "|" + pad_right("7", 3) + "|"', "  7|7  |")
ok("repeat", 'show repeat("ab", 3)', "ababab")
ok("trim", 'show "[" + trim("  x  ") + "]"', "[x]")
ok("len of string", 'show len("hello")', "5")
ok("string index", 'show "abc"[1]', "b")

# ---------------------------------------------------------------- numbers
ok("money indian", "show money(1234567.5)", "₹12,34,567.50")
ok("money small", "show money(99.9)", "₹99.90")
ok("num_fmt", "show num_fmt(1234.5, 2)", "1,234.50")
ok("round/floor/ceil", "show round(2.567, 2), floor(2.9), ceil(2.1)", "2.57 2 3")
ok("abs/min/max", "show abs(-3), min(4, 2), max([1, 9, 3])", "3 2 9")
ok("sum/range", "show sum(range(4)), range(3)", "6 [0, 1, 2]")
ok("num parses text", 'show num("42") + 1, num(" 3.5 ") * 2', "43 7")
ok("num_or", 'show num_or("abc", 0), num_or("12", 0)', "0 12")
ok("type", 'show type(1), type("s"), type([]), type({}), type(yes), type(nothing)',
   "number string list map yesno nothing")
ok("copy is deep", 'let a = [[1]]\nlet b = copy(a)\nb[0][0] = 9\nshow a[0][0], b[0][0]', "1 9")

# -------------------------------------------------------------- libraries
ok("json round trip", 'let m = {"a": 1, "b": [1,2]}\nlet t = json.stringify(m)\nshow json.parse(t).b[1]', "2")
ok("json pretty", 'show len(split(json.stringify({"a": 1}, yes), "\\n")) > 1', "yes")
ok("math", "show math.sqrt(144), math.floor(2.7), math.pow(2, 10)", "12 2 1024")
ok("math constants", "show math.pi() > 3.14, math.e() > 2.7", "yes yes")
ok("math random range", "let r = math.random_int(1, 6)\nshow r >= 1 and r <= 6", "yes")
ok("time today", "show len(time.today())", "10")
ok("time parts", "show time.year() >= 2024", "yes")
ok("time elapsed", "let t = time.clock()\ntime.sleep(0.05)\nshow time.elapsed(t) >= 0.04", "yes")
ok("os basics", "show len(os.home()) > 0, len(os.platform()) > 0", "yes yes")
ok("os run", 'let r = os.run("echo hi")\nshow r.status, trim(r.out)', "0 hi")
ok("os run failure", 'let r = os.run("exit 3")\nshow r.status', "3")

# ------------------------------------------------------------------ files
with tempfile.TemporaryDirectory() as tmp:
    path = os.path.join(tmp, "t.txt").replace("\\", "/")
    ok("file write/read",
       'file.write("%s", "one\\ntwo")\nshow file.read("%s")' % (path, path), "one\ntwo")
    ok("file lines",
       'file.write("%s", "a\\nb")\nshow file.lines("%s")' % (path, path), '["a", "b"]')
    ok("file exists/size",
       'file.write("%s", "abc")\nshow file.exists("%s"), file.size("%s")' % (path, path, path),
       "yes 3")
    ok("file append",
       'file.write("%s", "a")\nfile.append("%s", "b")\nshow file.read("%s")' % (path, path, path), "ab")
    ok("file json",
       'file.write_json("%s", {"a": 5})\nshow file.read_json("%s").a' % (path, path), "5")
    ok("file listdir",
       'file.write("%s", "x")\nshow contains(file.listdir("%s"), "t.txt")' % (path, tmp.replace("\\", "/")), "yes")
    ok("file remove",
       'file.write("%s", "x")\nfile.remove("%s")\nshow file.exists("%s")' % (path, path, path), "no")
    ok("file join/ext",
       'show file.basename("/a/b.txt"), file.ext("b.txt")', "b.txt .txt")

# ------------------------------------------------------------ CLI options
def cli_check():
    global PASS, FAIL
    version = run(["--version"])
    if version.returncode == 0 and "Errorlang v" in version.stdout:
        PASS += 1
    else:
        FAIL += 1
        FAILURES.append(("--version", version.stdout + version.stderr))

    with tempfile.TemporaryDirectory() as tmp:
        good = os.path.join(tmp, "good.el")
        bad = os.path.join(tmp, "bad.el")
        with open(good, "w") as fh:
            fh.write("show 1 + 1\n")
        with open(bad, "w") as fh:
            fh.write("let x = \n")
        result = run(["--check", good])
        if result.returncode == 0 and "ok:" in result.stdout:
            PASS += 1
        else:
            FAIL += 1
            FAILURES.append(("--check good", result.stdout + result.stderr))
        result = run(["--check", bad])
        if result.returncode == 1 and "E1" in result.stderr:
            PASS += 1
        else:
            FAIL += 1
            FAILURES.append(("--check bad", result.stdout + result.stderr))

        args_file = os.path.join(tmp, "args.el")
        with open(args_file, "w") as fh:
            fh.write("show os.args()\n")
        result = run([args_file, "one", "two"])
        if result.returncode == 0 and result.stdout.strip() == '["one", "two"]':
            PASS += 1
        else:
            FAIL += 1
            FAILURES.append(("script args", result.stdout + result.stderr))

        stdin_file = os.path.join(tmp, "stdin.el")
        with open(stdin_file, "w") as fh:
            fh.write('let name = input("name? ")\nshow "hi " + name\n')
        result = run([stdin_file], stdin="asha\n")
        if "hi asha" in result.stdout:
            PASS += 1
        else:
            FAIL += 1
            FAILURES.append(("stdin", result.stdout + result.stderr))

        repl = subprocess.run([sys.executable, MAIN], input="show 2+2\n",
                              capture_output=True, text=True, timeout=60)
        if "4" in repl.stdout:
            PASS += 1
        else:
            FAIL += 1
            FAILURES.append(("repl", repl.stdout + repl.stderr))


cli_check()

# ----------------------------------------------------------------- errors
fails("undefined variable", "show z", "E201")
fails("undefined in fn", "fn f() { give y }\nshow f()", "E201")
fails("type mismatch", 'show "a" - 1', "E202")
fails("compare mismatch", 'show 1 < "x"', "E202")
fails("division by zero", "show 1 / 0", "E203")
fails("modulo by zero", "show 1 % 0", "E203")
fails("wrong arg count", 'fn f(a) { give a }\nshow f(1, 2)', "E204")
fails("not a function", "let x = 1\nshow x(2)", "E205")
fails("index out of range", "show [1][5]", "E206")
fails("missing key", 'show {"a": 1}.b', "E207")
fails("assign to undefined", "y = 1", "E201")
fails("unterminated string", 'let s = "abc', "E002")
fails("unknown character", "show 1 $ 2", "E001")
fails("parse unexpected", "show 1 +", "E1")
fails("give outside fn", "give 1", "E103")
fails("missing brace", "if 1 > 0 { show 1", "E107")
fails("file missing", 'show file.read("/no/such/file.txt")', "E301")
fails("bad json", 'show json.parse("{oops")', "E304")
fails("user error", 'error("stop here")', "E209")
fails("too deep recursion", "fn f(n) { give f(n + 1) }\nshow f(0)", "E999")

# ---------------------------------------------------------------- reports
print("")
for name, detail in FAILURES:
    print("FAIL  %s\n      %s\n" % (name, detail))
print("%d passed, %d failed" % (PASS, FAIL))
sys.exit(1 if FAIL else 0)
