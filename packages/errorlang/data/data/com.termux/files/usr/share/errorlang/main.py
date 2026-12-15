#!/usr/bin/env python3
"""Stage 1 — loader and CLI.

    errorlang file.el                 run a program (sandboxed to its folder)
    errorlang                         REPL
    errorlang -e "print 1+1"          run one line
    errorlang --check f.el            compile only
    errorlang --bytecode f.el         show the compiled instructions
    errorlang --ast f.el              show the parsed tree
    errorlang --sandbox DIR f.el      give the script a different folder
    errorlang --no-sandbox f.el       switch the sandbox off
    errorlang --allow-shell f.el      let the script call os.run()
    errorlang --version / --help
"""

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import sandbox                                        # noqa: E402
from bytecode import disassemble                      # noqa: E402
from compiler import compile_program                  # noqa: E402
from errors import ErrorReport                        # noqa: E402
from lexer import Lexer                               # noqa: E402
from parser import Parser                             # noqa: E402
from stdlib import os_mod                             # noqa: E402
from vm import VM                                     # noqa: E402

VERSION = "Errorlang v1.0.0"

HELP = """\
Errorlang — bytecode, a real standard library, and one readable error box.

usage:
  errorlang <file.el> [args...]     run a program
  errorlang                          start the REPL
  errorlang -e "<code>"              run one line
  errorlang --check <file.el>        compile only, report syntax errors
  errorlang --bytecode <file.el>     print the compiled instructions
  errorlang --ast <file.el>          print the parsed tree
  errorlang --sandbox DIR <file.el>  run with DIR as the sandbox root
  errorlang --no-sandbox <file.el>   switch the file sandbox off
  errorlang --allow-shell <file.el>  allow os.run() inside the program
  errorlang --fast <file.el>         use the Python-codegen engine (fastest)
  errorlang --vm <file.el>           use the bytecode VM (default)
  errorlang --python <file.el>       show the Python the fast engine makes
  errorlang --version | --help

Both keyword sets work:
  def add(a, b) { return a + b }        fn add(a, b) { give a + b }
  print "hi"                            show "hi"
  let x = 1                             var x = 1
  if x { } elif y { } else { }          if x { } else { }
  break / continue                      stop / skip
  True / False / None                   yes / no / nothing

examples:
  errorlang examples/hello.el
  errorlang examples/calculator.el
  errorlang examples/banking.el
  errorlang examples/billing.el
  errorlang examples/http.el
  errorlang examples/try_catch.el
"""


def build(source, filename):
    """source -> tokens -> AST -> bytecode. Raises ErrorReport."""
    tokens = Lexer(source, filename).tokenize()
    tree = Parser(tokens, filename).parse_program()
    return tree, compile_program(tree, filename)


def parse_only(source, filename):
    tokens = Lexer(source, filename).tokenize()
    return Parser(tokens, filename).parse_program()


def run_source(source, filename, args=None, out=None, engine="vm"):
    tree = Lexer(source, filename).tokenize()
    tree = Parser(tree, filename).parse_program()
    os_mod.set_args(args or [])
    if engine == "fast":
        import fast
        return fast.run(tree, filename, args=args, out=out)
    proto = compile_program(tree, filename)
    machine = VM(filename=filename, out=out, args=args)
    machine.execute(proto)
    return machine


def read_source(path):
    try:
        with open(path, "r", encoding="utf-8") as handle:
            return handle.read().replace("\r\n", "\n").replace("\r", "\n")
    except FileNotFoundError:
        sys.stderr.write("errorlang: there is no file at '%s'\n" % path)
    except OSError as exc:
        sys.stderr.write("errorlang: cannot read '%s': %s\n" % (path, exc))
    return None


def run_file(path, args=None, engine="vm"):
    source = read_source(path)
    if source is None:
        return 2
    lines = source.splitlines()
    try:
        run_source(source, os.path.basename(path), args, engine=engine)
    except ErrorReport as report:
        sys.stderr.write(report.render(lines) + "\n")
        return 1
    except KeyboardInterrupt:
        sys.stderr.write("\nstopped.\n")
        return 130
    except RecursionError:
        sys.stderr.write("errorlang: this program recursed too deeply.\n")
        return 1
    except SystemExit as exc:
        return int(exc.code or 0)
    except BrokenPipeError:
        return 0
    return 0


def check_file(path):
    source = read_source(path)
    if source is None:
        return 2
    try:
        build(source, os.path.basename(path))
    except ErrorReport as report:
        sys.stderr.write(report.render(source.splitlines()) + "\n")
        return 1
    print("ok: %s" % path)
    return 0


def dump(path, what):
    source = read_source(path)
    if source is None:
        return 2
    try:
        tree, proto = build(source, os.path.basename(path))
    except ErrorReport as report:
        sys.stderr.write(report.render(source.splitlines()) + "\n")
        return 1
    if what == "ast":
        for stmt in tree:
            print("  %r" % (stmt,))
    else:
        for line in disassemble(proto):
            print(line)
        for const in proto.constants:
            if hasattr(const, "code"):
                print("")
                for line in disassemble(const):
                    print(line)
    return 0


def repl():
    print(VERSION)
    print("type a line and press enter; ctrl-d to leave.")
    machine = VM(filename="<repl>", out=print)
    buffer = []
    while True:
        prompt = "el> " if not buffer else "... "
        try:
            line = input(prompt)
        except EOFError:
            print()
            return 0
        except KeyboardInterrupt:
            print()
            buffer = []
            continue

        buffer.append(line)
        text = "\n".join(buffer)
        if _brace_depth(text) > 0:
            continue

        buffer = []
        if not text.strip():
            continue
        try:
            tree, proto = build(text, "<repl>")
            machine.execute(proto)
        except ErrorReport as report:
            print(report.render(text.splitlines()))
        except SystemExit:
            return 0
        except RecursionError:
            print("errorlang: too much recursion.")


def _brace_depth(text):
    depth = 0
    in_string = None
    escaped = False
    for ch in text:
        if in_string:
            if escaped:
                escaped = False
            elif ch == "\\":
                escaped = True
            elif ch == in_string:
                in_string = None
            continue
        if ch in "\"'":
            in_string = ch
        elif ch == "{":
            depth += 1
        elif ch == "}":
            depth -= 1
    return depth


def main(argv):
    args = argv[1:]
    sandbox_root = None
    sandbox_on = True
    allow_shell = False
    engine = "vm"
    target = None

    index = 0
    while index < len(args):
        item = args[index]
        if item == "--version" or item == "-v":
            print(VERSION)
            return 0
        if item in ("--help", "-h", "help"):
            print(HELP)
            return 0
        if item == "--no-sandbox":
            sandbox_on = False
            index += 1
            continue
        if item == "--allow-shell":
            allow_shell = True
            index += 1
            continue
        if item == "--fast":
            engine = "fast"
            index += 1
            continue
        if item == "--vm":
            engine = "vm"
            index += 1
            continue
        if item == "--python":
            if index + 1 >= len(args):
                sys.stderr.write("errorlang: --python needs a file\n")
                return 2
            source = read_source(args[index + 1])
            if source is None:
                return 2
            try:
                import fast
                text, _ = fast.debug_source(parse_only(source, args[index + 1]),
                                            os.path.basename(args[index + 1]))
            except ErrorReport as report:
                sys.stderr.write(report.render(source.splitlines()) + "\n")
                return 1
            print(text)
            return 0
        if item == "--sandbox":
            if index + 1 >= len(args):
                sys.stderr.write("errorlang: --sandbox needs a folder\n")
                return 2
            sandbox_root = args[index + 1]
            index += 2
            continue
        if item in ("--check", "--bytecode", "--ast", "-e"):
            if index + 1 >= len(args):
                sys.stderr.write("errorlang: %s needs an argument\n" % item)
                return 2
            value = args[index + 1]
            rest = args[index + 2:]
            if item == "--check":
                sandbox.configure(sandbox_root, sandbox_on)
                return check_file(value)
            if item in ("--bytecode", "--ast"):
                sandbox.configure(sandbox_root, sandbox_on)
                return dump(value, "bytecode" if item == "--bytecode" else "ast")
            sandbox.configure(sandbox_root, sandbox_on)
            os_mod.allow_shell(allow_shell)
            try:
                run_source(value, "<command line>", rest, engine=engine)
            except ErrorReport as report:
                sys.stderr.write(report.render(value.splitlines()) + "\n")
                return 1
            return 0
        if item == "repl":
            sandbox.configure(sandbox_root, sandbox_on)
            os_mod.allow_shell(allow_shell)
            return repl()
        target = item
        break

    if target is None:
        sandbox.configure(sandbox_root, sandbox_on)
        os_mod.allow_shell(allow_shell)
        return repl()

    if not sandbox_on:
        root = sandbox_root
    else:
        root = sandbox_root or os.path.dirname(os.path.abspath(target))
    sandbox.configure(root, sandbox_on)
    os_mod.allow_shell(allow_shell)
    return run_file(target, args[index + 1:], engine=engine)


if __name__ == "__main__":
    sys.exit(main(sys.argv))
