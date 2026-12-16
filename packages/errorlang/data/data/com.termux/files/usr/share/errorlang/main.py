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
import platform
import subprocess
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

VERSION = "Errorlang v3.0.0"

NATIVE_ARCHES = ("x86_64", "amd64")


def host_arch():
    forced = os.environ.get("_ERRORLANG_FORCE_ARCH")
    if forced:
        return forced
    return platform.machine().lower()


def native_available():
    """The native backend emits x86-64 machine code, so it only runs there."""
    return host_arch() in NATIVE_ARCHES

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
  errorlang build <file.el> [-o NAME]   compile to a native executable
  errorlang run <file.el> [args...]     compile, run the binary, delete it
  errorlang --emit-asm <file.el>        show the native code layout
  errorlang lib new NAME               scaffold a library folder
  errorlang lib install PATH           install a folder or a .elib archive
  errorlang lib list                   show installed libraries
  errorlang lib remove NAME            uninstall one
  errorlang lib pack PATH              package a library to .elib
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


def native_check(path):
    """Compile without writing an executable: syntax, imports and backend limits."""
    import tempfile

    import native

    source = read_source(path)
    if source is None:
        return 2
    try:
        tokens = Lexer(source, os.path.basename(path)).tokenize()
        tree = Parser(tokens, os.path.basename(path)).parse_program()
        compiler = native.NativeCompiler(os.path.basename(path),
                                         os.path.dirname(os.path.abspath(path)))
        handle, temp = tempfile.mkstemp(prefix="el-check-")
        os.close(handle)
        try:
            code, data, _ = compiler.compile_program(tree)
        finally:
            try:
                os.unlink(temp)
            except OSError:
                pass
    except ErrorReport as report:
        sys.stderr.write(report.render(source.splitlines()) + "\n")
        return 1
    print("ok: %s  (%d bytes of code, %d bytes of data)"
          % (path, len(code), len(data)))
    for name, resolved in compiler.resolved:
        print("  import %-14s -> %s" % (name, resolved))
    return 0


def native_command(command, args):
    """build / run / --emit-asm: the native x86-64 backend."""
    import native

    if not native_available() and "--force" not in args:
        if command == "run" and args and args[0] != "-e" and os.path.exists(args[0]):
            sys.stderr.write(
                "note: this device is %s; the native compiler emits x86-64 code,\n"
                "      so this file runs on the interpreter instead.\n"
                "      (the arm64 backend is not written yet)\n" % host_arch())
            return run_file(args[0], args[1:], engine="vm")
        sys.stderr.write(
            "errorlang: this device is %s, and the native compiler only produces\n"
            "           x86-64 machine code. A binary built here would not run.\n"
            "\n"
            "  run the program instead:      errorlang --vm %s\n"
            "  or cross-compile on purpose:  errorlang build %s --force\n"
            % (host_arch(), args[0] if args else "file.el",
               args[0] if args else "file.el"))
        return 1

    if not args:
        sys.stderr.write("errorlang: %s needs a .el file\n" % command)
        return 2

    path = args[0]
    inline = None
    if path == "-e":
        if len(args) < 2:
            sys.stderr.write("errorlang: -e needs code in quotes\n")
            return 2
        inline = args[1]
        args = args[1:]
        path = "<command line>"
    output = None
    rest = []
    index = 1
    while index < len(args):
        item = args[index]
        if item in ("-o", "--output"):
            if index + 1 >= len(args):
                sys.stderr.write("errorlang: -o needs a name\n")
                return 2
            output = args[index + 1]
            index += 2
            continue
        rest.append(item)
        index += 1

    if inline is None and not os.path.exists(path):
        sys.stderr.write("errorlang: there is no file at '%s'\n" % path)
        return 2

    source = inline if inline is not None else read_source(path)
    if source is None:
        return 2

    try:
        label = "<command line>" if inline is not None else os.path.basename(path)
        tokens = Lexer(source, label).tokenize()
        tree = Parser(tokens, label).parse_program()
        if command == "--emit-asm":
            compiler = native.NativeCompiler(os.path.basename(path))
            code, data, addresses = compiler.compile_program(tree)
            print("target: x86-64  (Errorlang's own encoder, no assembler)")
            print("code  : %d bytes, data: %d bytes" % (len(code), len(data)))
            print("")
            print("symbols:")
            for name, address in sorted(addresses.items(),
                                        key=lambda pair: pair[1]):
                print("  0x%06x  %s" % (address, name))
            print("")
            print("machine code:")
            for start in range(0, len(code), 16):
                chunk = code[start:start + 16]
                print("  %06x  %s" % (start, " ".join("%02x" % b for b in chunk)))
            return 0

        target = output
        if target is None:
            target = os.path.splitext(path)[0]
        if inline is not None:
            target = None
        if command == "run":
            import tempfile
            handle, target = tempfile.mkstemp(prefix="errorlang-", suffix=".bin")
            os.close(handle)
            os.unlink(target)

        folder = os.getcwd() if inline is not None \
            else os.path.dirname(os.path.abspath(path))
        built, size, _addresses = native.compile_to_elf(
            tree, label, target, folder, source.splitlines())

    except ErrorReport as report:
        sys.stderr.write(report.render(source.splitlines()) + "\n")
        return 1

    if command == "build":
        print("built %s (%d bytes, native x86-64, no runtime)" % (built, size))
        if not os.access(built, os.X_OK):
            sys.stderr.write(
                "\nwarning: %s was built but is not executable.\n"
                "  This folder does not let you run programs — Android shared\n"
                "  storage (/sdcard, ~/storage/shared) refuses the execute bit.\n"
                "  Build inside your home folder instead:\n"
                "      cd ~ && errorlang build %s -o %s\n"
                "  or copy it out and mark it executable:\n"
                "      cp %s ~/%s && chmod +x ~/%s && ~/%s\n"
                % (built, os.path.basename(path),
                   os.path.splitext(os.path.basename(path))[0] or "app",
                   built, os.path.basename(built), os.path.basename(built),
                   os.path.basename(built)))
        return 0

    if command == "run":
        try:
            result = subprocess.run([built] + rest)
            return result.returncode
        finally:
            try:
                os.unlink(built)
            except OSError:
                pass

    return 0


def main(argv):
    args = argv[1:]
    sandbox_root = None
    sandbox_on = True
    allow_shell = False
    engine = "fast"          # v3.0: the Python-codegen engine is the default
    force = False
    target = None

    index = 0
    while index < len(args):
        item = args[index]
        if item in ("--version", "-version", "-v"):
            print(VERSION)
            print("  machine: %s" % host_arch())
            if native_available():
                print("  native: yes — builds x86-64 machine code here")
            else:
                print("  native: no  — this build emits x86-64 only, so programs")
                print("                run on the portable interpreter (--vm)")
            return 0
        if item in ("--help", "-help", "-h", "help"):
            print(HELP)
            return 0
        if item == "--force":
            force = True
            index += 1
            continue
        if item == "--no-sandbox":
            sandbox_on = False
            index += 1
            continue
        if item == "--allow-shell":
            allow_shell = True
            index += 1
            continue
        if item in ("--fast", "--native", "--vm"):
            engine = {"--fast": "fast", "--vm": "vm", "--native": "native"}[item]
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
                return native_check(value)
            if item in ("--bytecode", "--ast"):
                sandbox.configure(sandbox_root, sandbox_on)
                return dump(value, "bytecode" if item == "--bytecode" else "ast")
            sandbox.configure(sandbox_root, sandbox_on)
            os_mod.allow_shell(allow_shell)
            if engine != "native":
                try:
                    run_source(value, "<command line>", rest, engine=engine)
                except ErrorReport as report:
                    sys.stderr.write(report.render(value.splitlines()) + "\n")
                    return 1
                return 0
            return native_command("run", ["-e", value])
        if item == "repl":
            sandbox.configure(sandbox_root, sandbox_on)
            os_mod.allow_shell(allow_shell)
            return repl()
        if item == "lib":
            import libtool
            return libtool.run(args[index + 1:])
        if item in ("build", "run", "--emit-asm"):
            return native_command(item, args[index + 1:])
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
    if engine == "native":
        return native_command("run", [target] + args[index + 1:])
    return run_file(target, args[index + 1:], engine=engine)


if __name__ == "__main__":
    sys.exit(main(sys.argv))
