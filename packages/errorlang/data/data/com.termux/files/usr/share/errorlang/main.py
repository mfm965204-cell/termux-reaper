#!/usr/bin/env python3
"""Stage 1 — the loader and CLI.

    errorlang file.el        run a program
    errorlang                open the REPL
    errorlang -e "show 1+1"  run one line
    errorlang --check f.el   parse only, print nothing
    errorlang --version
    errorlang --help
"""

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from errors import ErrorReport                      # noqa: E402
from interpreter import Interpreter                 # noqa: E402
from lexer import Lexer                             # noqa: E402
from parser import Parser                           # noqa: E402
from stdlib import os_mod                           # noqa: E402

VERSION = "Errorlang v0.2.0"

HELP = """\
Errorlang — a small language with a big error box.

usage:
  errorlang <file.el> [args...]   run a program
  errorlang                       start the REPL
  errorlang -e "<code>"           run one line of code
  errorlang --check <file.el>     check syntax only
  errorlang --version             print the version
  errorlang --help                this text

examples:
  errorlang examples/hello.el
  errorlang examples/calculator.el
  errorlang examples/banking.el
  errorlang examples/billing.el
  errorlang examples/http.el
"""


def build(source, filename):
    """text -> tokens -> AST. Raises ErrorReport."""
    tokens = Lexer(source, filename).tokenize()
    return Parser(tokens, filename).parse_program()


def run_source(source, filename, args=None, out=None):
    program = build(source, filename)
    os_mod.set_args(args or [])
    machine = Interpreter(filename=filename, out=out, args=args)
    machine.run(program)
    return machine


def run_file(path, args=None):
    try:
        with open(path, "r", encoding="utf-8") as handle:
            source = handle.read()
    except FileNotFoundError:
        sys.stderr.write("errorlang: there is no file at '%s'\n" % path)
        return 2
    except OSError as exc:
        sys.stderr.write("errorlang: cannot read '%s': %s\n" % (path, exc))
        return 2

    source = source.replace("\r\n", "\n").replace("\r", "\n")
    source_lines = source.splitlines()
    try:
        run_source(source, os.path.basename(path), args)
    except ErrorReport as report:
        sys.stderr.write(report.render(source_lines) + "\n")
        return 1
    except KeyboardInterrupt:
        sys.stderr.write("\nstopped.\n")
        return 130
    except RecursionError:
        sys.stderr.write("errorlang: this program recursed too deeply.\n")
        return 1
    except SystemExit as exc:
        return int(exc.code or 0)
    return 0


def check_file(path):
    try:
        with open(path, "r", encoding="utf-8") as handle:
            source = handle.read()
    except OSError as exc:
        sys.stderr.write("errorlang: cannot read '%s': %s\n" % (path, exc))
        return 2
    try:
        build(source, os.path.basename(path))
    except ErrorReport as report:
        sys.stderr.write(report.render(source.splitlines()) + "\n")
        return 1
    print("ok: %s" % path)
    return 0


def repl():
    print(VERSION)
    print("type a line and press enter. 'give' works inside fn only. ctrl-d to leave.")
    buffer = []
    machine = Interpreter(filename="<repl>", out=print)
    depth = 0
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
            depth = 0
            continue

        buffer.append(line)
        text = "\n".join(buffer)
        depth = _brace_depth(text)
        if depth > 0:
            continue

        buffer = []
        if not text.strip():
            continue
        try:
            program = build(text, "<repl>")
            machine.run(program)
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

    if not args:
        return repl()

    first = args[0]
    if first in ("--version", "-v"):
        print(VERSION)
        return 0
    if first in ("--help", "-h", "help"):
        print(HELP)
        return 0
    if first == "--check":
        if len(args) < 2:
            sys.stderr.write("errorlang: --check needs a file\n")
            return 2
        return check_file(args[1])
    if first == "-e":
        if len(args) < 2:
            sys.stderr.write("errorlang: -e needs code in quotes\n")
            return 2
        code = args[1]
        try:
            run_source(code, "<command line>")
        except ErrorReport as report:
            sys.stderr.write(report.render(code.splitlines()) + "\n")
            return 1
        return 0
    if first in ("repl",):
        return repl()

    return run_file(first, args[1:])


if __name__ == "__main__":
    sys.exit(main(sys.argv))
