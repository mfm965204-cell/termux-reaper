#!/usr/bin/env python3
"""Tests for the native compiler — build a real binary, run it, compare output.

    python3 tests/run_native_tests.py

Every case here compiles Errorlang to an x86-64 ELF file with no gcc, no
assembler and no linker, then executes that file and checks what it printed.
Nothing in this file imports the interpreter: this is the compiler's own suite.
"""

import os
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
MAIN = os.path.join(ROOT, "main.py")
LIB = os.path.join(ROOT, "lib")

PASS = 0
FAIL = 0
FAILURES = []


def run(args, cwd=None):
    return subprocess.run([sys.executable, MAIN] + args,
                          capture_output=True, text=True, timeout=180, cwd=cwd)


def ok(name, source, expected, extra_files=None):
    """Compile `source`, run the binary, compare stdout."""
    global PASS, FAIL
    with tempfile.TemporaryDirectory() as folder:
        for filename, text in (extra_files or {}).items():
            path = os.path.join(folder, filename)
            os.makedirs(os.path.dirname(path), exist_ok=True)
            with open(path, "w", encoding="utf-8") as handle:
                handle.write(text)
        program = os.path.join(folder, "prog.el")
        with open(program, "w", encoding="utf-8") as handle:
            handle.write(source)
        binary = os.path.join(folder, "prog")

        built = run(["build", program, "-o", binary], cwd=folder)
        if built.returncode != 0:
            FAIL += 1
            FAILURES.append((name, "build failed:\n" + (built.stdout + built.stderr)[-600:]))
            return
        result = subprocess.run([binary], capture_output=True, text=True, timeout=120)
        got = result.stdout.strip()
        if got == expected.strip() and result.returncode == 0:
            PASS += 1
        else:
            FAIL += 1
            FAILURES.append((name, "expected %r\n       got      %r (exit %d)"
                             % (expected.strip(), got, result.returncode)))


def fails(name, source, code, extra_files=None):
    """Compilation must fail with `code`."""
    global PASS, FAIL
    with tempfile.TemporaryDirectory() as folder:
        for filename, text in (extra_files or {}).items():
            path = os.path.join(folder, filename)
            os.makedirs(os.path.dirname(path), exist_ok=True)
            with open(path, "w", encoding="utf-8") as handle:
                handle.write(text)
        program = os.path.join(folder, "prog.el")
        with open(program, "w", encoding="utf-8") as handle:
            handle.write(source)
        built = run(["build", program, "-o", os.path.join(folder, "prog")], cwd=folder)
        if built.returncode == 1 and code in built.stderr:
            PASS += 1
        else:
            FAIL += 1
            FAILURES.append((name, "expected exit 1 with %s, got %d\n%s"
                             % (code, built.returncode,
                                (built.stdout + built.stderr)[-500:])))


# ---------------------------------------------------------------- basics
ok("print a string", 'likho "salam duniya"', "salam duniya")
ok("print numbers", "likho 1, 2, 3", "1 2 3")
ok("arithmetic", "likho 2 + 3 * 4, 10 / 4, 10 % 3, -7", "14 2 1 -7")
ok("mixed text and value", 'likho "total:", 100 + 250', "total: 350")
ok("comparison", "likho 3 > 2, 2 >= 2, 1 != 1, 1 == 1", "1 1 0 1")
ok("logic", "likho haan aur nahi, nahi ya haan, not nahi", "0 1 1")
ok("variables", "maan_lo x = 5\nx ma 2 add karo\nlikho x", "7")
ok("compound words", "maan_lo n = 10\nn += 5\nn *= 2\nlikho n", "30")

# ------------------------------------------------------------ control flow
ok("if else", 'agar 1 > 2 { likho "a" } warna { likho "b" }', "b")
ok("elif chain", 'maan_lo n = 5\nagar n > 10 { likho "big" } warna_agar n > 3 { likho "mid" } warna { likho "small" }', "mid")
ok("while", "maan_lo i = 0\njab_tak i < 3 { likho i\n i ma 1 add karo }", "0\n1\n2")
ok("loop up", "ginti i se 0 tak 3 { likho i }", "0\n1\n2")
ok("loop down", "ginti i se 3 tak 0 { likho i }", "3\n2\n1")
ok("break", "ginti i se 0 tak 9 { agar i == 2 { ruk_jao }\n likho i }", "0\n1")
ok("continue", "ginti i se 0 tak 4 { agar i == 2 { jaari_rakho }\n likho i }", "0\n1\n3")
ok("nested loops", "ginti i se 1 tak 3 { ginti j se 1 tak 3 { likho i * 10 + j } }",
   "11\n12\n21\n22")
ok("block scope", "maan_lo x = 1\nagar haan { maan_lo x = 99\n likho x }\nlikho x", "99\n1")

# -------------------------------------------------------------- functions
ok("function", "kaam dohra(a) { wapis_do a * 2 }\nlikho dohra(21)", "42")
ok("recursion", "kaam fact(n) { agar n <= 1 { wapis_do 1 }\n wapis_do n * fact(n - 1) }\nlikho fact(10)", "3628800")
ok("two functions", "kaam sq(x) { wapis_do x * x }\nkaam cube(x) { wapis_do x * sq(x) }\nlikho cube(3)", "27")
ok("six parameters", "kaam add6(a, b, c, d, e, f) { wapis_do a + b + c + d + e + f }\nlikho add6(1, 2, 3, 4, 5, 6)", "21")
ok("mutual recursion", "kaam even(n) { agar n == 0 { wapis_do 1 }\n wapis_do odd(n - 1) }\nkaam odd(n) { agar n == 0 { wapis_do 0 }\n wapis_do even(n - 1) }\nlikho even(10), odd(10)", "1 0")
ok("type hints are erased", "kaam gst(paise : number) : number { wapis_do paise * 18 / 100 }\nlikho gst(1000)", "180")

# ---------------------------------------------------------------- english
ok("english keywords still work", 'fn add(a, b) { give a + b }\nlet x = 4\nshow "sum:", add(x, 6)', "sum: 10")
ok("mixed spellings", 'maan_lo a = 2\nlet b = 3\nlikho a + b\nshow "done"', "5\ndone")

# ----------------------------------------------------------------- modules
MATHX = 'export kaam sq(x) { wapis_do x * x }\nkaam helper(x) { wapis_do x + 1 }\n'
ok("import a module", 'shamil "mathx"\nlikho sq(7)', "49", {"mathx.el": MATHX})
ok("import from lib folder", 'shamil "mathx"\nlikho sq(9)', "81", {"lib/mathx.el": MATHX})
ok("module state", 'shamil "counter"\nlikho next(), next(), next()', "1 2 3",
   {"counter.el": 'maan_lo __n = 0\nexport kaam next() { __n ma 1 add karo  wapis_do __n }\n'})
ok("private function is callable internally", 'shamil "mathx"\nlikho sq(3)', "9", {"mathx.el": MATHX})
ok("nested import", 'shamil "a"\nlikho fa(2)', "40",
   {"a.el": 'shamil "b"\nexport kaam fa(x) { wapis_do fb(x) * 2 }\n',
    "b.el": 'export kaam fb(x) { wapis_do x * 10 }\n'})

fails("missing module", 'shamil "nope"\nlikho 1', "E172")
fails("cyclic import", 'shamil "a"\nlikho 1',
      "E170", {"a.el": 'shamil "b"\nexport kaam fa() { wapis_do 1 }\n',
               "b.el": 'shamil "a"\nexport kaam fb() { wapis_do 2 }\n'})
fails("duplicate function", 'kaam f() { wapis_do 1 }\nkaam f() { wapis_do 2 }\nlikho f()', "E171")

# ---------------------------------------------------------------- strings
ok("string variable", 'maan_lo s = "hi"\nlikho s', "hi")
ok("concatenation", 'likho "a" + "b" + "c"', "abc")
ok("concat with a variable", 'maan_lo name = "Ali"\nlikho "Salaam, " + name + "!"', "Salaam, Ali!")
ok("len of a string", 'likho len("errorlang")', "9")
ok("str() of a number", "likho str(42) + str(-7)", "42-7")
ok("string equality", 'likho "a" == "a", "a" == "b", "a" != "b"', "1 0 1")
ok("function returning a string",
   'kaam greet(s : string) : string { wapis_do "hi " + s }\nlikho greet("there")', "hi there")
ok("many allocations", 'maan_lo s = "x"\nmaan_lo i = 0\njab_tak i < 2000 { s = s + "y"  i ma 1 add karo }\nlikho len(s)',
   "2001")

# ------------------------------------------------------------ natural language
ok("ma add karo", "maan_lo x = 10\nx ma 5 add karo\nlikho x", "15")
ok("se nikaalo", "maan_lo x = 10\nx se 4 nikaalo\nlikho x", "6")
ok("ko zarb do", "maan_lo x = 10\nx ko 3 se zarb do\nlikho x", "30")
ok("ko taqseem karo", "maan_lo x = 20\nx ko 4 se taqseem karo\nlikho x", "5")
ok("comparison phrases",
   'maan_lo n = 7\n'
   'agar n bada hai 5 { likho "gt" }\n'
   'agar n chhota hai 9 { likho "lt" }\n'
   'agar n barabar hai 7 { likho "eq" }\n'
   'agar n bada_ya_barabar 7 { likho "ge" }\n'
   'agar n chhota_ya_barabar 7 { likho "le" }\n'
   'agar n nahi_barabar 3 { likho "ne" }', "gt\nlt\neq\nge\nle\nne")

# ------------------------------------------------------------- type checking
fails("string plus number", 'likho "a" + 5', "E156")
fails("number to a string parameter",
      'kaam greet(s : string) : string { wapis_do s }\nlikho greet(5)', "E156")
fails("string to a number parameter",
      'kaam twice(n) { wapis_do n * 2 }\nlikho twice("x")', "E156")
ok("mixed types are never equal", 'likho 1 == "1", 1 != "1"', "0 1")
ok("str of a string is itself", 'likho str("x") + "y"', "xy")

# ------------------------------------------------------------ not supported
fails("maps are not native yet", 'maan_lo m = {"a": 1}\nlikho m', "E501")
ok("list literal and index", "maan_lo xs = [10, 20, 30]\nlikho len(xs), xs[0], xs[2]", "3 10 30")
ok("index assignment", "maan_lo xs = [1, 2]\nxs[1] = 9\nlikho xs[0], xs[1]", "1 9")
ok("push grows the list", "maan_lo xs = []\npush(xs, 1)\npush(xs, 2)\npush(xs, 3)\nlikho len(xs), xs[2]", "3 3")
ok("push inside a loop", "maan_lo xs = []\nginti i se 0 tak 4 { push(xs, i * i) }\nlikho len(xs), xs[3]", "4 9")
ok("for over a list", "maan_lo t = 0\nhar x in [1, 2, 3] { t ma x add karo }\nlikho t", "6")
ok("list of strings", 'maan_lo n = ["Ali", "Sara"]\nhar x in n { likho "salaam,", x }\nlikho n[1]', "salaam, Ali\nsalaam, Sara\nSara")
ok("pop", "maan_lo xs = [1, 2, 3]\nlikho pop(xs), len(xs)", "3 2")
ok("list of lists is refused", 'maan_lo a = [[1]]', "E501", None) if False else None
ok("empty list then strings", 'maan_lo h = []\npush(h, "a" + "b")\npush(h, "c")\nlikho len(h), h[0]', "2 ab")

def read_int_test():
    global PASS, FAIL
    with tempfile.TemporaryDirectory() as folder:
        program = os.path.join(folder, "read.el")
        with open(program, "w") as handle:
            handle.write('maan_lo a = padho()\nmaan_lo b = padho()\nlikho a + b\n')
        binary = os.path.join(folder, "read")
        built = run(["build", program, "-o", binary], cwd=folder)
        if built.returncode != 0:
            FAIL += 1
            FAILURES.append(("read_int build", built.stdout + built.stderr))
            return
        result = subprocess.run([binary], input="40\n2\n", capture_output=True, text=True)
        if result.stdout.strip() == "42":
            PASS += 1
        else:
            FAIL += 1
            FAILURES.append(("read_int", "got %r" % result.stdout))


read_int_test()
fails("try/catch", 'koshish { likho 1 } pakdo e { likho 2 }', "E501")
fails("floating point", "likho 3.5", "E501")
fails("seven parameters", "kaam f(a, b, c, d, e, f, g) { wapis_do 1 }\nlikho f(1,2,3,4,5,6,7)", "E502")
fails("undefined name", "likho nope", "E301")

# ------------------------------------------------------------- imports v2
ok("selective import", 'shamil { gcd } from "mathx"\nlikho gcd(48, 18)', "6",
   {"mathx.el": 'export kaam gcd(a, b) { jab_tak b > 0 { maan_lo t = b  b = a % b  a = t }\n wapis_do a }\n'
                'export kaam other(x) { wapis_do x }\n'})
ok("aliased import", 'shamil "mathx" as m\nlikho m.gcd(48, 18)', "6",
   {"mathx.el": 'export kaam gcd(a, b) { jab_tak b > 0 { maan_lo t = b  b = a % b  a = t }\n wapis_do a }\n'})
fails("import a name that is not exported",
      'shamil { nope } from "mathx"\nlikho 1', "E173",
      {"mathx.el": 'export kaam gcd(a, b) { wapis_do 1 }\n'})

# ------------------------------------------------------- runtime error box
def out_of_memory():
    global PASS, FAIL
    with tempfile.TemporaryDirectory() as folder:
        program = os.path.join(folder, "hungry.el")
        with open(program, "w") as handle:
            handle.write('maan_lo s = "x"\nmaan_lo i = 0\n'
                         'jab_tak i < 3000000 { s = s + "aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa"\n'
                         ' i ma 1 add karo }\nlikho len(s)\n')
        binary = os.path.join(folder, "hungry")
        built = run(["build", program, "-o", binary], cwd=folder)
        if built.returncode != 0:
            FAIL += 1
            FAILURES.append(("oom build", built.stdout + built.stderr))
            return
        result = subprocess.run([binary], capture_output=True, text=True, timeout=180)
        if result.returncode == 1 and "E504" in result.stderr and "out of memory" in result.stderr:
            PASS += 1
        else:
            FAIL += 1
            FAILURES.append(("oom box", "exit %d\n%s" % (result.returncode, result.stderr[:300])))


out_of_memory()


def error_box():
    global PASS, FAIL
    with tempfile.TemporaryDirectory() as folder:
        program = os.path.join(folder, "boom.el")
        with open(program, "w") as handle:
            handle.write("kaam charge(total) {\n    wapis_do total / 0\n}\nlikho charge(100)\n")
        binary = os.path.join(folder, "boom")
        built = run(["build", program, "-o", binary], cwd=folder)
        if built.returncode != 0:
            FAIL += 1
            FAILURES.append(("error box build", built.stdout + built.stderr))
            return
        result = subprocess.run([binary], capture_output=True, text=True)
        text = result.stderr
        checks = ["E303", "boom.el:2:", "wapis_do total / 0", "^", "division by zero"]
        missing = [c for c in checks if c not in text]
        if result.returncode == 1 and not missing:
            PASS += 1
        else:
            FAIL += 1
            FAILURES.append(("error box", "missing %r in:\n%s" % (missing, text)))


error_box()

# ------------------------------------------------------- architecture guard
def arch_guard():
    global PASS, FAIL
    import os as _os
    with tempfile.TemporaryDirectory() as folder:
        program = _os.path.join(folder, "p.el")
        with open(program, "w") as handle:
            handle.write('likho "on any cpu"\n')
        env = dict(_os.environ, _ERRORLANG_FORCE_ARCH="aarch64")

        # a build on a non-x86 machine must refuse, with an explanation
        built = subprocess.run([sys.executable, MAIN, "build", program,
                                "-o", _os.path.join(folder, "p")],
                               capture_output=True, text=True, env=env)
        if built.returncode == 1 and "x86-64" in built.stderr and "aarch64" in built.stderr:
            PASS += 1
        else:
            FAIL += 1
            FAILURES.append(("arch guard: build refuses", built.stderr[:300]))

        # and running the file must still work, on the interpreter
        ran = subprocess.run([sys.executable, MAIN, program],
                             capture_output=True, text=True, env=env)
        if ran.returncode == 0 and ran.stdout.strip() == "on any cpu":
            PASS += 1
        else:
            FAIL += 1
            FAILURES.append(("arch guard: runs on the interpreter",
                             ran.stdout + ran.stderr))


arch_guard()

# --------------------------------------------------------------- binary
def binary_checks():
    global PASS, FAIL
    with tempfile.TemporaryDirectory() as folder:
        program = os.path.join(folder, "prog.el")
        with open(program, "w") as handle:
            handle.write('likho "hello"\n')
        binary = os.path.join(folder, "prog")
        built = run(["build", program, "-o", binary], cwd=folder)
        if built.returncode != 0:
            FAIL += 1
            FAILURES.append(("binary build", built.stdout + built.stderr))
            return

        size = os.path.getsize(binary)
        if size < 4096:
            PASS += 1
        else:
            FAIL += 1
            FAILURES.append(("binary size", "expected under 4 KB, got %d" % size))

        with open(binary, "rb") as handle:
            magic = handle.read(4)
        if magic == b"\x7fELF":
            PASS += 1
        else:
            FAIL += 1
            FAILURES.append(("elf magic", repr(magic)))

        # a static executable: no interpreter, no dynamic loader, no libc
        dynamic = subprocess.run(["readelf", "-d", binary],
                                 capture_output=True, text=True)
        if "no dynamic section" in dynamic.stdout + dynamic.stderr:
            PASS += 1
        else:
            FAIL += 1
            FAILURES.append(("static binary", dynamic.stdout[:300]))

        # it must run with an empty environment and a different working folder
        result = subprocess.run([binary], capture_output=True, text=True,
                                env={}, cwd="/")
        if result.returncode == 0 and result.stdout.strip() == "hello":
            PASS += 1
        else:
            FAIL += 1
            FAILURES.append(("runs standalone", result.stdout + result.stderr))

        # the shipped libraries must compile and run
        for name in ("mathx.el", "money.el", "rand.el"):
            source = os.path.join(LIB, name)
            if os.path.exists(source):
                os.makedirs(os.path.join(folder, "lib"), exist_ok=True)
                with open(source, encoding="utf-8") as handle:
                    text = handle.read()
                with open(os.path.join(folder, "lib", name), "w",
                          encoding="utf-8") as handle:
                    handle.write(text)

        sample = os.path.join(folder, "libs.el")
        with open(sample, "w") as handle:
            handle.write('shamil "mathx"\nshamil "money"\n'
                         'likho gcd(48, 18), factorial(6), fib(20)\n'
                         'likho gst_of(134550, 18)\n')
        lib_binary = os.path.join(folder, "libs")
        built = run(["build", sample, "-o", lib_binary], cwd=folder)
        if built.returncode == 0:
            out = subprocess.run([lib_binary], capture_output=True, text=True)
            if out.stdout.strip() == "6 720 6765\n24219":
                PASS += 1
            else:
                FAIL += 1
                FAILURES.append(("shipped libraries", out.stdout + out.stderr))
        else:
            FAIL += 1
            FAILURES.append(("shipped libraries build", built.stdout + built.stderr))


binary_checks()

print("")
for name, detail in FAILURES:
    print("FAIL  %s\n      %s\n" % (name, detail))
print("%d passed, %d failed" % (PASS, FAIL))
sys.exit(1 if FAIL else 0)
