# Errorlang v2.2

A small language that compiles to native x86-64 machine code. Roman-Urdu
surface syntax, English keywords still accepted, importable libraries written in
Errorlang itself, and one readable error box.

```
errorlang app.el          # compile to ./app and run it
errorlang build app.el    # write ./app
errorlang --check app.el  # compile only
```

The produced binary is a static ELF file: no Python, no libc, no dynamic loader,
no runtime. 583 bytes for `likho "hello"`.

**Read `ERRORLANG.md`** — it is the complete reference: what the compiler accepts,
how it emits machine code, how modules and libraries work, and the measured
speed (369× faster than the Python codegen engine, 2000× faster than the
bytecode VM on `fib(30)`).

Quick start:

```bash
bash install.sh
errorlang examples/urdu/hello.el
errorlang build examples/urdu/fib.el && ./fib
python3 tests/run_native_tests.py
```

Status, honestly: the compiler covers integers, strings, booleans, control flow,
functions, printing, globals, block scoping, imports and a runtime error box. Lists, maps, floating
point, string values, closures and `try`/`catch` are specified but not compiled
yet — the compiler refuses them with E501 instead of producing a wrong binary.
`ERRORLANG.md` section I.0 is the status board and I.7 the exact limits.
