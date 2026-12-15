# Errorlang v1.0

A small language you can read and write like Python, with a real standard
library, two execution engines, a file sandbox, and one error box that points at
the exact character that went wrong.

```
   source .el
       │
       ▼
   ┌────────┐   ┌────────┐   ┌────────┐   ┌───────────┐   ┌──────────────┐
   │ LEXER  │──▶│ PARSER │──▶│  AST   │──▶│ COMPILER  │──▶│  VM (stack)  │
   └────────┘   └────────┘   └────────┘   └─────┬─────┘   └──────────────┘
        tokens       tree         nodes          │
                                                 │  or, with --fast
                                                 ▼
                                          ┌──────────────┐   ┌───────────┐
                                          │ PYTHON CODEGEN│──▶│  CPython  │
                                          └──────────────┘   └───────────┘
```

Two engines, one language, one test suite (143 cases) that runs against both.

---

## 1. Install on Termux (Android)

```bash
pkg update
pkg install python ca-certificates
cd ~/errorlang          # the folder you unzipped
bash install.sh
errorlang --version
```

From a zip:

```bash
pkg install unzip
unzip errorlang-v1.0.0.zip -d ~
cd ~/errorlang && bash install.sh
```

`install.sh` puts the interpreter in `$PREFIX/share/errorlang` and the
`errorlang` command in `$PREFIX/bin`, which is already on your PATH.

On Linux or macOS the same script installs to `~/.local/share/errorlang` and
`~/.local/bin`.

## 2. First five commands

```bash
errorlang examples/hello.el          # a tour of the language
errorlang examples/calculator.el     # a calculator that stays open
errorlang examples/banking.el        # accounts saved to a JSON file
errorlang examples/billing.el        # an invoice with GST
errorlang                            # the REPL
```

Speed, when you want it:

```bash
errorlang --fast examples/hello.el   # Python-codegen engine, 2-5x faster
errorlang --bytecode examples/hello.el   # see what the VM will run
errorlang --python examples/hello.el     # see the Python --fast generates
```

## 3. Two syntaxes, one language

Write it the Python way or the original way — every pair below is an alias.

| Python style | Errorlang style |
|---|---|
| `def add(a, b) { return a + b }` | `fn add(a, b) { give a + b }` |
| `print "total: " + str(n)` | `show "total: " + str(n)` |
| `let x = 1` / `var x = 1` | `let x = 1` |
| `if x { } elif y { } else { }` | `if x { } else if y { } else { }` |
| `while x { }` | `while x { }` |
| `break` / `continue` | `stop` / `skip` |
| `True` / `False` / `None` | `yes` / `no` / `nothing` |

Blocks use braces; statements end at the end of the line; comments are `#` or
`//`.

```python
# values
42   3.14   "text"   True   False   None
[1, 2, 3]        {"name": "Asha", "total": 250}

# operators
+ - * / %   == != < > <= >=   and or not     x += 1   x -= 1   x *= 1   x /= 1

# control flow
if total > 1000 { print "big" } elif total > 100 { print "medium" } else { print "small" }

for item in items { print item }          # lists, map keys, strings
loop i from 0 to 5 { print i }            # 0 1 2 3 4 (end not included)
loop i from 5 to 0 { print i }            # counts down
while total > 0 { total -= 1 }

# functions are values and they close over what they use
def make_counter() {
    let n = 0
    return def() { n += 1  return n }
}
let next = make_counter()
print next(), next(), next()              # 1 2 3

# errors are catchable
try {
    print 10 / 0
} catch err {
    print err.code, err.message           # E303  Division by zero.
}
raise {"message": "not enough money", "code": "BANK01"}
```

`+` joins when either side is a string (`"total: " + 5` → `total: 5`), joins two
lists, and merges two maps. `and` / `or` return a value, not just true/false.

## 4. Standard library

45 plain builtins plus six modules. Module members are called with a dot.

| group | functions |
|---|---|
| basics | `len str num num_or bool type copy input error exit` |
| numbers | `abs min max sum floor ceil round num_fmt money` |
| strings | `upper lower trim split join replace contains index_of substr starts_with ends_with repeat pad_left pad_right chr ord` |
| lists | `push pop sort reverse slice range` |
| maps | `keys values has get` |
| `time.*` | `now clock sleep today stamp date time_str format year month day hour minute second weekday elapsed` |
| `os.*` | `args env set_env cwd chdir home platform prefix is_termux exit run which` |
| `file.*` | `read lines write append exists is_file is_dir remove mkdir listdir size copy move join basename dirname ext read_json write_json` |
| `math.*` | `sqrt pow sin cos tan log log10 exp pi e random random_int pick clamp round_to floor ceil round` |
| `json.*` | `parse stringify keys` |
| `http.*` | `get post put delete request safe_get get_json download` |

`money(1234567.5)` → `₹12,34,567.50` (Indian grouping).
`num_or(input("amount> "), 0)` is `num()` that falls back instead of failing.

`http.get()` returns a map `{ok, status, body, headers, url}`. A 404 is data, not
a crash; only a network failure raises, and `http.safe_get()` turns even that
into `{ok: false, error: "..."}`.

## 5. Security

A script can only touch one folder — its sandbox root. Every path from
`file.*`, `os.chdir` and `http.download` is resolved first, so `../../etc/passwd`,
an absolute path outside the root, or a symlink pointing out of it all fail with
E405 instead of opening the file. `os.home()` returns the sandbox root, so a
script that writes to `"~"` stays in its own folder.

```bash
errorlang examples/billing.el            # sandboxed to examples/
errorlang --sandbox ~/data tool.el       # a different folder
errorlang --no-sandbox tool.el           # off, for your own scripts
```

The shell is off by default: `os.run()` raises E406 unless the program was
started with `--allow-shell`.

## 6. Architecture

```
errorlang/
  errorlang / errorlang.bat    launchers
  main.py                      CLI: run / REPL / -e / --check / --bytecode
  tokens.py lexer.py           E0xx
  ast_nodes.py parser.py       E1xx
  compiler.py bytecode.py      AST -> instructions, disassembler
  vm.py                        stack machine, frames, upvalues, try/catch
  codegen.py fast.py           AST -> Python, and the driver for it
  runtime.py                   operator helpers shared by the fast engine
  values.py                    what a value is, how it prints
  sandbox.py                   the one-folder rule
  errors.py                    ErrorReport, the box, the call stack
  stdlib/                      core, time, os, file, math, json, http
  examples/ tests/ bench/
```

Design notes worth knowing:

- **Locals are slots, not dictionaries.** The compiler numbers each local into a
  frame slot; a captured slot is reserved forever so a closure can never be
  silently overwritten by a later local.
- **Closures capture by index** (`upvalues`), the way Lua and clox do.
- **Errors carry a position and a call stack.** Every instruction has a line and
  a column beside it, so the caret lands on the right character even though the
  AST is long gone.
- **The fast engine exists because a Python VM is not fast.** See the numbers.
- **Libraries register themselves.** A module is a file with `NAME` and `build()`
  returning `{name: python_function}`; add it to `MODULES` in `stdlib/__init__.py`.

### Error codes

| range | stage | examples |
|---|---|---|
| E0xx | lexer | E001 unknown character, E002 unterminated string |
| E1xx | parser | E101 expected `{`, E103 `return` outside a function, E107 unclosed block |
| E2xx | compiler | E201 too many locals, E203 `break` outside a loop |
| E3xx | runtime | E301 undefined name, E302 type mismatch, E303 divide by zero, E306 index out of range, E307 missing key |
| E4xx | system | E401 file problem, E402 network failure, E404 bad JSON, E405 sandbox blocked, E406 shell off |

Exit codes: `0` success, `1` error, `2` missing file.

## 7. Speed

Measured on this machine, Python 3.12, fastest of three runs, startup (about
60 ms of imports) removed. `--old` is v0.2, the tree-walking interpreter.

```
program          vm (s)   fast (s)    old (s)   fast speedup (work)
-------------------------------------------------------------------
fib.el            0.315      0.048      0.252   5.2x     (fib(22), recursion)
loop.el           1.235      0.110      0.340   3.1x     (200k iterations)
strings.el        0.194      0.025      0.050   2.1x     (20k strings, join)
```

Run it yourself:

```bash
python3 bench/bench.py --old ../old-errorlang/main.py
```

What the numbers mean, plainly:

- `--fast` is **2-5x faster than v0.2** on the work itself. That is real, and it
  is what code generation buys: CPython's own bytecode is written in C.
- The **VM is not faster** than v0.2. A bytecode interpreter written in Python
  pays a Python-level dispatch per instruction, which cancels out the work it
  saves. It is the default because it gives precise errors, a disassembler and
  `--bytecode`, not because it is quick.
- Neither engine is anywhere near C. Python is the host language; "as fast as
  C++" needs a C or C++ host, which this phone-friendly build deliberately is
  not. If you want that next, the compiler already produces bytecode — the VM is
  the only piece that would have to be rewritten in C.

## 8. Tests

```bash
python3 tests/run_tests.py            # bytecode VM
python3 tests/run_tests.py --fast     # Python-codegen engine
```

143 cases each, through the real command line: values, operators, both keyword
sets, closures, block scope, all seven libraries, try/catch, the sandbox, file
round-trips, every CLI flag, and one case per error code. Both engines must pass
the same suite — that is how they stay identical.

## 9. What is not there yet

- no `import` between `.el` files; a program is one file
- no classes; maps plus functions cover the same ground at this size
- no string interpolation (`"total: {grand}"`)
- the sandbox covers files, not network destinations
- `--fast` and the VM do not share a single implementation, so a new feature has
  to be added to both; the shared test suite is what keeps them honest
