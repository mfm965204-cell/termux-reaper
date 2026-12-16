#!/usr/bin/env python3
"""Errorlang test suite.

    python3 tests/run_tests.py

Every case runs the real CLI in a subprocess, so this tests exactly what a user
runs: the lexer, parser, compiler, VM, standard library, sandbox and CLI.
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


# the interpreter is the bootstrap debug path now; be explicit about the engine
ENGINE = ["--fast"] if "--fast" in sys.argv else ["--vm"]


def run(args, stdin="", cwd=None):
    return subprocess.run([sys.executable, MAIN] + ENGINE + args, input=stdin,
                          capture_output=True, text=True, timeout=180, cwd=cwd)


def ok(name, code, expected):
    global PASS, FAIL
    result = run(["--no-sandbox", "-e", code])
    got = result.stdout.strip()
    if result.returncode == 0 and got == expected.strip():
        PASS += 1
    else:
        FAIL += 1
        FAILURES.append((name, "expected %r\n       got      %r\n       exit %d\n%s"
                         % (expected.strip(), got, result.returncode,
                            (result.stderr or "").strip()[:500])))


def fails(name, code, error_code):
    global PASS, FAIL
    result = run(["--no-sandbox", "-e", code])
    if result.returncode == 1 and error_code in result.stderr:
        PASS += 1
    else:
        FAIL += 1
        FAILURES.append((name, "expected exit 1 with %s, got exit %d\n%s"
                         % (error_code, result.returncode,
                            (result.stderr or result.stdout).strip()[:500])))


def sandbox_ok(name, folder, code, expected):
    global PASS, FAIL
    result = run(["--sandbox", folder, "-e", code])
    got = result.stdout.strip()
    if result.returncode == 0 and got == expected.strip():
        PASS += 1
    else:
        FAIL += 1
        FAILURES.append((name, "expected %r\n       got      %r\n       exit %d\n%s"
                         % (expected.strip(), got, result.returncode,
                            (result.stderr or "").strip()[:500])))


def sandbox_blocked(name, folder, code):
    global PASS, FAIL
    result = run(["--sandbox", folder, "-e", code])
    if result.returncode == 1 and "E405" in result.stderr:
        PASS += 1
    else:
        FAIL += 1
        FAILURES.append((name, "expected the sandbox to block it, got exit %d\n%s"
                         % (result.returncode, (result.stdout + result.stderr)[:400])))


# ------------------------------------------------------------------- values
ok("integer", "print 42", "42")
ok("float", "print 3.5", "3.5")
ok("string", 'print "hi"', "hi")
ok("literals", "print yes, no, nothing", "yes no nothing")
ok("python literals", "print True, False, None", "yes no nothing")
ok("precedence", "print 2 + 3 * 4", "14")
ok("grouping", "print (2 + 3) * 4", "20")
ok("unary minus", "print -5 + 2", "-3")
ok("division exact", "print 10 / 2", "5")
ok("division float", "print 10 / 4", "2.5")
ok("modulo", "print 7 % 3", "1")
ok("concat", 'print "a" + 1', "a1")
ok("compare", "print 3 > 2, 2 >= 2, 1 != 1", "yes yes no")
ok("equality types", 'print 1 == "1"', "no")
ok("and short circuit", "print no and missing", "no")
ok("or value", 'print nothing or "fallback"', "fallback")
ok("not", "print not nothing, not 0", "yes yes")
ok("string index", 'print "abc"[1]', "b")
ok("escapes", r'print "a\tb\nc"', "a\tb\nc")

# --------------------------------------------------------------- statements
ok("let", "let x = 1\nx = x + 5\nprint x", "6")
ok("var alias", "var x = 2\nx += 3\nx *= 2\nprint x", "10")
ok("if else", 'if 1 > 2 { print "a" } else { print "b" }', "b")
ok("elif", 'let n = 2\nif n == 1 { print "one" } elif n == 2 { print "two" } else { print "many" }', "two")
ok("while", "let i = 0\nwhile i < 3 { i = i + 1 }\nprint i", "3")
ok("loop exclusive", "let s = 0\nloop i from 0 to 4 { s = s + i }\nprint s", "6")
ok("loop backwards", 'let s = ""\nloop i from 3 to 0 { s = s + str(i) }\nprint s', "321")
ok("break", "loop i from 0 to 10 { if i == 2 { break }\n print i }", "0\n1")
ok("continue", "loop i from 0 to 4 { if i == 2 { continue }\n print i }", "0\n1\n3")
ok("stop alias", "loop i from 0 to 10 { if i == 1 { stop }\n print i }", "0")
ok("skip alias", "loop i from 0 to 3 { if i == 1 { skip }\n print i }", "0\n2")
ok("for in list", "let t = 0\nfor v in [1,2,3] { t = t + v }\nprint t", "6")
ok("for in map", 'for k in {"a": 1} { print k }', "a")
ok("for in string", 'for c in "abc" { print c }', "a\nb\nc")
ok("print multiple", 'print 1, "two", yes', "1 two yes")
ok("comment styles", "// one\n# two\nprint 1", "1")

# ---------------------------------------------------------------- functions
ok("def and return", "def add(a, b) { return a + b }\nprint add(2, 3)", "5")
ok("fn and give", "fn add(a, b) { give a + b }\nprint add(2, 3)", "5")
ok("recursion", "def f(n) { if n <= 1 { return 1 }\n return n * f(n - 1) }\nprint f(6)", "720")
ok("closure", "def make() { let n = 0\n def bump() { n = n + 1\n return n }\n return bump }\nlet c = make()\nprint c(), c(), c()", "1 2 3")
ok("shared upvalue", "def pair() { let n = 0\n def up() { n = n + 1 }\n def get() { return n }\n return [up, get] }\nlet p = pair()\np[0]()\np[0]()\nprint p[1]()", "2")
ok("no return", "def f() { }\nprint f()", "nothing")
ok("early return", "def f(x) { if x { return \"yes\" }\n return \"no\" }\nprint f(1), f(0)", "yes no")
ok("params shadow globals", "let x = 1\ndef f(x) { return x + 1 }\nprint f(10), x", "11 1")
ok("block scope", "let x = 1\nif yes { let x = 99\n print x }\nprint x", "99\n1")
ok("function in map", 'let ops = {"add": def(a, b) { return a + b }}\nprint ops.add(2, 3)', "5")
ok("module var from function", "let c = 0\ndef bump() { c = c + 1 }\nbump()\nbump()\nprint c", "2")
ok("map state from function", 'let s = {"n": 0}\ndef add() { s.n = s.n + 1 }\nadd()\nprint s.n', "1")
ok("shadow in loop body", "let x = 1\nfor i in [1] { let x = 2\n print x }\nprint x", "2\n1")
ok("nested closure depth", "def a() { let x = 1\n def b() { def c() { return x + 1 }\n return c }\n return b()() }\nprint a()", "2")

# -------------------------------------------------------------- collections
ok("list", "print [1, 2, 3]", "[1, 2, 3]")
ok("index", "let a = [10, 20, 30]\nprint a[0], a[-1]", "10 30")
ok("index assign", "let a = [1,2]\na[1] = 9\nprint a", "[1, 9]")
ok("push pop", "let a = []\npush(a, 1, 2)\nprint a\nprint pop(a)", "[1, 2]\n2")
ok("sort reverse", "print sort([3,1,2]), reverse([1,2])", "[1, 2, 3] [2, 1]")
ok("map literal", 'print {"a": 1}', '{"a": 1}')
ok("map dot", 'let m = {"n": "asha"}\nprint m.n, m["n"]', "asha asha")
ok("map assign", "let m = {}\nm.x = 5\nm[\"y\"] = 6\nprint m.x, m.y", "5 6")
ok("keys values has", 'let m = {"a": 1, "b": 2}\nprint len(keys(m)), sum(values(m)), has(m, "a")', "2 3 yes")
ok("nested update", 'let d = {"a": {"b": 1}}\nd.a.b = 7\nprint d.a.b', "7")
ok("loop mutates maps", 'let xs = [{"n": 1}]\nfor x in xs { x.n = 2 }\nprint xs[0].n', "2")
ok("list of maps", 'let items = [{"q": 2, "p": 5}]\nlet t = 0\nfor i in items { t = t + i.q * i.p }\nprint t', "10")

# ----------------------------------------------------------------- strings
ok("upper lower", 'print upper("ab"), lower("AB")', "AB ab")
ok("split join", 'print split("a,b", ","), join(["x","y"], "-")', '["a", "b"] x-y')
ok("substr", 'print substr("errorlang", 0, 5), substr("errorlang", 5)', "error lang")
ok("replace contains", 'print replace("a-b", "-", "+"), contains("abc", "b")', "a+b yes")
ok("pad", 'print pad_left("7", 3) + "|" + pad_right("7", 3) + "|"', "  7|7  |")
ok("repeat trim", 'print repeat("ab", 2), "[" + trim("  x  ") + "]"', "abab [x]")
ok("len string", 'print len("hello")', "5")

# ----------------------------------------------------------------- numbers
ok("money", "print money(1234567.5)", "₹12,34,567.50")
ok("money small", "print money(99.9)", "₹99.90")
ok("num_fmt", "print num_fmt(1234.5, 2)", "1,234.50")
ok("rounding", "print round(2.567, 2), floor(2.9), ceil(2.1)", "2.57 2 3")
ok("abs min max", "print abs(-3), min(4, 2), max([1, 9, 3])", "3 2 9")
ok("sum range", "print sum(range(4)), range(3)", "6 [0, 1, 2]")
ok("num parse", 'print num("42") + 1, num(" 3.5 ") * 2', "43 7")
ok("num_or", 'print num_or("abc", 0), num_or("12", 0)', "0 12")
ok("type", 'print type(1), type("s"), type([]), type({}), type(yes), type(nothing)',
   "number string list map yesno nothing")
ok("deep copy", "let a = [[1]]\nlet b = copy(a)\nb[0][0] = 9\nprint a[0][0], b[0][0]", "1 9")

# --------------------------------------------------------------- libraries
ok("json", 'let m = {"a": 1, "b": [1,2]}\nprint json.parse(json.stringify(m)).b[1]', "2")
ok("json pretty", 'print len(split(json.stringify({"a": 1}, yes), "\\n")) > 1', "yes")
ok("math", "print math.sqrt(144), math.floor(2.7), math.pow(2, 10)", "12 2 1024")
ok("math constants", "print math.pi() > 3.14, math.e() > 2.7", "yes yes")
ok("math random", "let r = math.random_int(1, 6)\nprint r >= 1 and r <= 6", "yes")
ok("time today", "print len(time.today())", "10")
ok("time year", "print time.year() >= 2024", "yes")
ok("time elapsed", "let t = time.clock()\ntime.sleep(0.05)\nprint time.elapsed(t) >= 0.04", "yes")
ok("os basics", "print len(os.home()) > 0, len(os.platform()) > 0", "yes yes")

# --------------------------------------------------------------- try/catch
ok("catch runtime", 'try { print 1 / 0 } catch e { print "caught", e.code }', "caught E303")
ok("catch message", 'try { print undefined_name } catch e { print contains(e.message, "never declared") }', "yes")
ok("catch raise string", 'try { raise "boom" } catch e { print e.message }', "boom")
ok("catch raise map", 'try { raise {"message": "custom", "code": "X1"} } catch e { print e.code, e.message }', "X1 custom")
ok("nested try", 'try { try { raise "inner" } catch e { raise "outer" } } catch e2 { print e2.message }', "outer")
ok("try in function", 'def f() { try { return 1 / 0 } catch e { return "safe" } }\nprint f()', "safe")
ok("try does not leak", 'try { raise "x" } catch e { }\ntry { print "ok" } catch e { }', "ok")
ok("error after catch", 'try { raise "x" } catch e { }\nprint 2 + 2', "4")
ok("break out of try", 'loop i from 0 to 5 { try { if i == 1 { break } } catch e { } }\nprint "done"', "done")

# ------------------------------------------------------- v3.0 new syntax
ok("interpolation", 'let naam = "Ali"\nlet umr = 21\nprint "Salaam, {naam}! Aap {umr} saal ke."', "Salaam, Ali! Aap 21 saal ke.")
ok("interpolation escapes", 'print "brace: {{x}}"', "brace: {x}")
ok("power", "print 2 ** 10, 3 ** 3", "1024 27")
ok("range", "print 1..5, len(1..10)", "[1, 2, 3, 4, 5] 10")
ok("range in for", "let t = 0\nhar i mein 1..4 { t = t + i }\nprint t", "10")
ok("dohrao", 'dohrao 3 dafa { print "x" }', "x\nx\nx")
ok("slices", "let xs = [10,20,30,40]\nprint xs[1:3], xs[2:], xs[0:2]", "[20, 30] [30, 40] [10, 20]")
ok("destructuring", "maan_lo [a, b] = [7, 8]\nprint a, b", "7 8")
ok("chained compare", 'agar 1 < 5 < 10 { print "yes" }', "yes")
ok("chained compare false", 'agar 1 < 15 < 10 { print "yes" } else { print "no" }', "no")

# --------------------------------------------------------- Roman keywords
ok("roman declare and print", 'rakho x = 5\ndikhao x', "5")
ok("roman function", 'amal dohra(n) { wapas_do n * 2 }\nlikho dohra(21)', "42")
ok("roman while", "rakho i = 0\njabtak i < 2 { likho i  i += 1 }", "0\n1")
ok("roman loop control", "ginti i se 0 tak 5 { agar i == 2 { todo }\n likho i }", "0\n1")
ok("roman not", "likho ulta jhoot, sach", "yes yes")
ok("roman builtins", "likho lambai([1,2,3]), jama([1,2]), lafz_mein(9)", "3 3 9")
ok("roman list ops", "rakho xs = []\ndaalo(xs, 1)\ndaalo(xs, 2)\nlikho nikaalo(xs), tarteeb([3,1])", "2 [1, 3]")
ok("roman modules", "likho waqt.aaj() == waqt.today()", "yes")

# --------------------------------------------------------- v3.0 libraries
ok("text module", 'likho text.title_case("salam duniya"), text.count("aab", "a")', "Salam Duniya 2")
ok("fehrist module", "likho fehrist.unique([1,1,2]), fehrist.chunk([1,2,3], 2)", "[1, 2] [[1, 2], [3]]")
ok("naqsha module", 'likho naqsha.get_path({"a": {"b": 7}}, "a.b")', "7")
ok("regex module", 'likho regex.match("[0-9]+", "ab12cd"), regex.test("^a", "abc")', "12 yes")
ok("hash module", 'likho len(hash.sha256("abc"))', "64")
ok("unicode module", 'likho unicode.char_count("سلام"), unicode.urdu_digits(42)', "4 ۴۲")
ok("stats module", "likho stats.mean([1,2,3]), stats.median([3,1,2])", "2 2")
ok("decimal module", 'likho decimal.to_str(decimal.round(decimal.mul("1345.50", "1.18"), 2))', "1587.69")
ok("csv module", 'likho csv.stringify([["a","b"],["1","2"]])', "a,b\n1,2")
ok("sqlite module", 'sqlite.open(":memory:")\nsqlite.execute("CREATE TABLE t (n INTEGER)")\nsqlite.execute("INSERT INTO t VALUES (?)", [5])\nlikho sqlite.query("SELECT n FROM t")', '[{"n": 5}]')

# ------------------------------------------------------------------ errors
fails("undefined", "print z", "E301")
fails("undefined in fn", "def f() { return y }\nprint f()", "E301")
fails("type mismatch", 'print "a" - 1', "E302")
fails("compare mismatch", 'print 1 < "x"', "E302")
fails("divide by zero", "print 1 / 0", "E303")
fails("modulo by zero", "print 1 % 0", "E303")
fails("arg count", "def f(a) { return a }\nprint f(1, 2)", "E304")
fails("not a function", "let x = 1\nprint x(2)", "E305")
fails("index range", "print [1][5]", "E306")
fails("missing key", 'print {"a": 1}.b', "E307")
fails("assign undefined", "y = 1", "E301")
fails("unterminated string", 'let s = "abc', "E002")
fails("unknown char", "print 1 $ 2", "E001")
fails("parse error", "print 1 +", "E1")
fails("return outside fn", "return 1", "E103")
fails("missing brace", "if 1 > 0 { print 1", "E107")
fails("break outside loop", "break", "E203")
fails("continue outside loop", "continue", "E203")
fails("file missing", 'print file.read("/no/such/file.txt")', "E401")
fails("bad json", 'print json.parse("{oops")', "E404")
fails("uncaught raise", 'raise "nope"', "E309")
fails("deep recursion", "def f(n) { return f(n + 1) }\nprint f(0)", "E310")
fails("shell off", 'print os.run("echo hi").status', "E406")

# ----------------------------------------------------------------- sandbox
with tempfile.TemporaryDirectory() as box:
    box = os.path.realpath(box)
    sandbox_ok("sandbox write+read",
               box,
               'file.write("note.txt", "hi")\nprint file.read("note.txt")',
               "hi")
    sandbox_ok("sandbox home is root",
               box,
               'print os.home() == "%s"' % box,
               "yes")
    sandbox_ok("sandbox mkdir list",
               box,
               'file.mkdir("sub")\nfile.write("sub/a.txt", "x")\nprint file.listdir("sub")',
               '["a.txt"]')
    sandbox_blocked("sandbox blocks ..", box, 'print file.read("../../../etc/passwd")')
    sandbox_blocked("sandbox blocks absolute", box, 'print file.read("/etc/passwd")')
    sandbox_blocked("sandbox blocks write out", box, 'file.write("../escape.txt", "x")')

# ------------------------------------------------------------------- files
with tempfile.TemporaryDirectory() as tmp:
    path = os.path.join(tmp, "t.txt").replace("\\", "/")
    tmp = tmp.replace("\\", "/")
    ok("file write read", 'file.write("%s", "one\\ntwo")\nprint file.read("%s")' % (path, path), "one\ntwo")
    ok("file lines", 'file.write("%s", "a\\nb")\nprint file.lines("%s")' % (path, path), '["a", "b"]')
    ok("file exists size", 'file.write("%s", "abc")\nprint file.exists("%s"), file.size("%s")' % (path, path, path), "yes 3")
    ok("file append", 'file.write("%s", "a")\nfile.append("%s", "b")\nprint file.read("%s")' % (path, path, path), "ab")
    ok("file json", 'file.write_json("%s", {"a": 5})\nprint file.read_json("%s").a' % (path, path), "5")
    ok("file listdir", 'file.write("%s", "x")\nprint contains(file.listdir("%s"), "t.txt")' % (path, tmp), "yes")
    ok("file remove", 'file.write("%s", "x")\nfile.remove("%s")\nprint file.exists("%s")' % (path, path, path), "no")
    ok("file parts", 'print file.basename("/a/b.txt"), file.ext("b.txt")', "b.txt .txt")

# --------------------------------------------------------------------- CLI
def cli():
    global PASS, FAIL

    def record(name, condition, detail):
        global PASS, FAIL
        if condition:
            PASS += 1
        else:
            FAIL += 1
            FAILURES.append((name, detail))

    version = run(["--version"])
    record("--version", version.returncode == 0 and "Errorlang v" in version.stdout,
           version.stdout + version.stderr)

    with tempfile.TemporaryDirectory() as tmp:
        good = os.path.join(tmp, "good.el")
        bad = os.path.join(tmp, "bad.el")
        open(good, "w").write("print 1 + 1\n")
        open(bad, "w").write("let x = \n")

        result = run(["--check", good])
        record("--check good", result.returncode == 0 and "ok:" in result.stdout,
               result.stdout + result.stderr)

        result = run(["--check", bad])
        record("--check bad", result.returncode == 1 and "E1" in result.stderr,
               result.stdout + result.stderr)

        result = run(["--bytecode", good])
        record("--bytecode", result.returncode == 0 and "HALT" in result.stdout,
               result.stdout[:300] + result.stderr[:300])

        result = run(["--ast", good])
        record("--ast", result.returncode == 0 and "Show" in result.stdout,
               result.stdout[:300] + result.stderr[:300])

        args_file = os.path.join(tmp, "args.el")
        open(args_file, "w").write("print os.args()\n")
        result = run(["--no-sandbox", args_file, "one", "two"])
        record("script args", result.stdout.strip() == '["one", "two"]',
               result.stdout + result.stderr)

        stdin_file = os.path.join(tmp, "stdin.el")
        open(stdin_file, "w").write('let name = input("name? ")\nprint "hi " + name\n')
        result = run(["--no-sandbox", stdin_file], stdin="asha\n")
        record("stdin", "hi asha" in result.stdout, result.stdout + result.stderr)

        shell_file = os.path.join(tmp, "shell.el")
        open(shell_file, "w").write('let r = os.run("echo hi")\nprint r.status, trim(r.out)\n')
        result = run(["--no-sandbox", "--allow-shell", shell_file])
        record("--allow-shell", result.stdout.strip() == "0 hi", result.stdout + result.stderr)

        sandbox_file = os.path.join(tmp, "box.el")
        open(sandbox_file, "w").write('file.write("x.txt", "y")\nprint file.exists("x.txt")\n')
        result = run([sandbox_file])
        record("sandbox defaults to script folder",
               result.stdout.strip() == "yes" and os.path.exists(os.path.join(tmp, "x.txt")),
               result.stdout + result.stderr)

    repl = subprocess.run([sys.executable, MAIN] + ENGINE,
                          input="print 2+2\nlet q = 7\nprint q*2\n",
                          capture_output=True, text=True, timeout=60)
    record("repl", "4" in repl.stdout and "14" in repl.stdout, repl.stdout + repl.stderr)


cli()

print("")
for name, detail in FAILURES:
    print("FAIL  %s\n      %s\n" % (name, detail))
print("%d passed, %d failed" % (PASS, FAIL))
sys.exit(1 if FAIL else 0)
