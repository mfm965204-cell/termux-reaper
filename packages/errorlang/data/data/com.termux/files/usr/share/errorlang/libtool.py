"""The library toolchain: new / list / install / remove / pack.

A library is a folder with a manifest:

    my_lib/
      module.toml      name, version, author, description, entry
      my_lib.el        the module (declarations marked `export`)
      demo.el          a program that uses it

`errorlang lib install ./my_lib` copies it into the library root (default
`~/.errorlang/lib`, or `$ERRORLANG_PATH`), after which any program can
`shamil "my_lib"`.

`.elib` is Errorlang's own archive: a header, then for each file a name length,
the name, a data length and the data. No tar, no zip, no external tool.
"""

import os
import shutil
import struct
import zlib

MANIFEST = "module.toml"
MAGIC = b"ELIB"
VERSION = 2                 # 2 adds a CRC-32 per file


def library_root():
    root = os.environ.get("ERRORLANG_PATH")
    if root:
        return os.path.abspath(os.path.expanduser(root))
    return os.path.join(os.path.expanduser("~"), ".errorlang", "lib")


def read_manifest(folder):
    """A tiny TOML subset: key = "value" and key = [] lines."""
    path = os.path.join(folder, MANIFEST)
    if not os.path.isfile(path):
        return None
    info = {}
    with open(path, "r", encoding="utf-8") as handle:
        for line in handle:
            line = line.strip()
            if not line or line.startswith("#") or "=" not in line:
                continue
            key, _, value = line.partition("=")
            key = key.strip()
            value = value.split("#")[0].strip()
            if value.startswith('"') and value.endswith('"'):
                value = value[1:-1]
            elif value.startswith("[") and value.endswith("]"):
                inner = value[1:-1].strip()
                value = [part.strip().strip('"') for part in inner.split(",") if part.strip()]
            info[key] = value
    return info


def entry_file(folder, info=None):
    info = info or read_manifest(folder) or {}
    entry = info.get("entry")
    if entry:
        return os.path.join(folder, entry)
    name = info.get("name") or os.path.basename(folder)
    candidate = os.path.join(folder, name + ".el")
    if os.path.isfile(candidate):
        return candidate
    for filename in sorted(os.listdir(folder)):
        if filename.endswith(".el"):
            return os.path.join(folder, filename)
    return None


def cmd_new(name):
    root = os.getcwd()
    folder = os.path.join(root, name)
    if os.path.exists(folder):
        raise SystemExit("errorlang: '%s' already exists" % folder)
    os.makedirs(folder)
    with open(os.path.join(folder, MANIFEST), "w", encoding="utf-8") as handle:
        handle.write('name = "%s"\nversion = "0.1.0"\nauthor = "you"\n'
                     'description = "a new Errorlang library"\n'
                     'entry = "%s.el"\ndependencies = []\n' % (name, name))
    with open(os.path.join(folder, name + ".el"), "w", encoding="utf-8") as handle:
        handle.write("# %s — write your library here.\n"
                     "# Anything marked 'export' can be imported.\n\n"
                     "export kaam hello(name : string) : string {\n"
                     '    wapis_do "salam, " + name\n'
                     "}\n")
    # the example must not share the module's name, or importing "name" from
    # the examples folder would resolve to the example itself (a cycle)
    os.makedirs(os.path.join(folder, "examples"))
    with open(os.path.join(folder, "examples", "try_it.el"), "w", encoding="utf-8") as handle:
        handle.write('shamil "%s"\nlikho hello("duniya")\n' % name)
    with open(os.path.join(folder, "README.md"), "w", encoding="utf-8") as handle:
        handle.write("# %s\n\nAn Errorlang library.\n\n"
                     "Install it, then run the example:\n\n"
                     "```bash\nerrorlang lib install .\n"
                     "errorlang examples/try_it.el\n```\n\n"
                     "Or import it from any project with `shamil \"%s\"`.\n"
                     % (name, name))
    print("created %s" % folder)
    for path in (MANIFEST, name + ".el", "examples/try_it.el", "README.md"):
        print("  " + path)
    print("")
    print("try:")
    print("  cd %s" % name)
    print("  errorlang lib install .        # install it, then the example can import it")
    print("  errorlang examples/try_it.el")
    return 0


def cmd_list():
    root = library_root()
    print("library root: %s" % root)
    if not os.path.isdir(root):
        print("  (no libraries installed)")
        return 0
    names = sorted(entry for entry in os.listdir(root)
                   if os.path.isdir(os.path.join(root, entry)))
    if not names:
        print("  (no libraries installed)")
        return 0
    for name in names:
        info = read_manifest(os.path.join(root, name)) or {}
        print("  %-16s %-8s %s" % (name, info.get("version", "-"),
                                   info.get("description", "")))
    return 0


def cmd_install(path):
    path = os.path.abspath(os.path.expanduser(path))
    info = read_manifest(path)
    if info is None:
        print("errorlang: %s has no %s" % (path, MANIFEST))
        return 1
    name = info.get("name") or os.path.basename(path)
    entry = entry_file(path, info)
    if not entry or not os.path.isfile(entry):
        print("errorlang: %s has no module file" % path)
        return 1
    # install declared dependencies first (looked for next to this library)
    dependencies = info.get("dependencies") or []
    if isinstance(dependencies, str):
        dependencies = [dependencies]
    for dependency in dependencies:
        already = os.path.join(library_root(), dependency)
        if os.path.isdir(already):
            continue
        sibling = os.path.join(os.path.dirname(path), dependency)
        if os.path.isdir(sibling) and read_manifest(sibling):
            print("installing dependency %s first" % dependency)
            code = cmd_install(sibling)
            if code != 0:
                return code
        else:
            print("warning: dependency '%s' is not installed and was not found "
                  "next to %s" % (dependency, path))

    # a library that does not compile is not installed
    problem = verify(path, entry)
    if problem:
        print("errorlang: %s does not compile:" % path)
        print(problem)
        return 1

    root = library_root()
    target = os.path.join(root, name)
    os.makedirs(root, exist_ok=True)
    if os.path.isdir(target):
        shutil.rmtree(target)
    shutil.copytree(path, target)
    print("installed %s %s -> %s" % (name, info.get("version", ""), target))
    return 0


def verify(folder, entry):
    """Compile the library without running it. Returns None or a message."""
    import tempfile

    import native
    from errors import ErrorReport
    from lexer import Lexer
    from parser import Parser

    try:
        with open(entry, "r", encoding="utf-8") as handle:
            source = handle.read()
        tokens = Lexer(source, os.path.basename(entry)).tokenize()
        tree = Parser(tokens, os.path.basename(entry)).parse_program()
        compiler = native.NativeCompiler(os.path.basename(entry), folder)
        compiler.source_name = os.path.basename(entry)
        compiler.source_lines = source.splitlines()
        compiler.compile_program(tree)
    except ErrorReport as report:
        return report.render(source.splitlines() if "source" in dir() else None)
    except OSError as exc:
        return str(exc)
    return None


def cmd_remove(name):
    target = os.path.join(library_root(), name)
    if not os.path.isdir(target):
        print("errorlang: '%s' is not installed" % name)
        return 1
    shutil.rmtree(target)
    print("removed %s" % target)
    return 0


def cmd_pack(path):
    path = os.path.abspath(os.path.expanduser(path))
    info = read_manifest(path)
    if info is None:
        print("errorlang: %s has no %s" % (path, MANIFEST))
        return 1
    name = info.get("name") or os.path.basename(path)
    version = info.get("version", "0.0.0")
    out = os.path.join(os.getcwd(), "%s-%s.elib" % (name, version))

    files = []
    for folder, _dirs, names in os.walk(path):
        for filename in sorted(names):
            full = os.path.join(folder, filename)
            files.append((os.path.relpath(full, path), full))

    with open(out, "wb") as handle:
        handle.write(MAGIC + struct.pack("<HH", VERSION, len(files)))
        for relative, full in files:
            with open(full, "rb") as source:
                data = source.read()
            encoded = relative.encode("utf-8")
            handle.write(struct.pack("<H", len(encoded)))
            handle.write(encoded)
            handle.write(struct.pack("<I", len(data)))
            handle.write(struct.pack("<I", zlib.crc32(data) & 0xFFFFFFFF))
            handle.write(data)
    print("packed %s %s -> %s (%d files, %d bytes)"
          % (name, version, out, len(files), os.path.getsize(out)))
    return 0


def cmd_unpack(archive, into):
    """Read a .elib back out — used by `lib install x.elib`."""
    with open(archive, "rb") as handle:
        magic = handle.read(4)
        if magic != MAGIC:
            raise SystemExit("errorlang: %s is not an .elib archive" % archive)
        version, count = struct.unpack("<HH", handle.read(4))
        if version not in (1, VERSION):
            raise SystemExit("errorlang: .elib version %d is not supported" % version)
        os.makedirs(into, exist_ok=True)
        for _ in range(count):
            name_length = struct.unpack("<H", handle.read(2))[0]
            name = handle.read(name_length).decode("utf-8")
            size = struct.unpack("<I", handle.read(4))[0]
            expected = None
            if version >= 2:
                expected = struct.unpack("<I", handle.read(4))[0]
            data = handle.read(size)
            if expected is not None and (zlib.crc32(data) & 0xFFFFFFFF) != expected:
                raise SystemExit("errorlang: %s is corrupt (checksum mismatch)" % name)
            target = os.path.join(into, name)
            os.makedirs(os.path.dirname(target), exist_ok=True)
            with open(target, "wb") as out:
                out.write(data)
    return count


def run(argv):
    if not argv:
        print("usage: errorlang lib <new|list|install|remove|pack> ...")
        return 2
    command, rest = argv[0], argv[1:]
    if command == "new":
        if not rest:
            print("errorlang: lib new needs a name")
            return 2
        return cmd_new(rest[0])
    if command == "list":
        return cmd_list()
    if command == "install":
        if not rest:
            print("errorlang: lib install needs a folder or an .elib file")
            return 2
        target = rest[0]
        if target.endswith(".elib"):
            import tempfile
            folder = tempfile.mkdtemp(prefix="elib-")
            try:
                cmd_unpack(target, folder)
                return cmd_install(folder)
            finally:
                shutil.rmtree(folder, ignore_errors=True)
        return cmd_install(target)
    if command == "remove":
        if not rest:
            print("errorlang: lib remove needs a name")
            return 2
        return cmd_remove(rest[0])
    if command == "pack":
        if not rest:
            print("errorlang: lib pack needs a folder")
            return 2
        return cmd_pack(rest[0])
    print("errorlang: unknown lib command '%s'" % command)
    return 2
