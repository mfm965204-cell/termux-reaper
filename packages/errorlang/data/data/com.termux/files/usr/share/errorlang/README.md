# Errorlang v0.2.0

A small programming language with a big error box — now with a standard library,
so you can build real tools with it: calculators, a banking system, billing,
HTTP clients.

```
error.el  ->  LOADER  ->  LEXER  ->  PARSER  ->  INTERPRETER  ->  output
              text       tokens      AST         tree-walk
```

Every stage raises the same structured error, so a mistake always comes back as
one readable box pointing at the exact character:

```
╔═ ERRORLANG ══════════════════════════════════════════════╗
║ E201 · RUNTIME ERROR                                      ║
║ at banking.el:6:8                                         ║
║                                                           ║
║    5 |     let name = trim(input("name> "))               ║
║ >  6 |     show nmae                                      ║
║              ^                                            ║
║                                                           ║
║  'nmae' was never declared.                               ║
║  Hint: did you mean 'name'?                               ║
╚═══════════════════════════════════════════════════════════╝
```

---

## 1. Install on Termux (Android)

Open Termux and paste this:

```bash
pkg update
pkg install python git ca-certificates
cd ~
# put the errorlang folder here, then:
cd errorlang
bash install.sh
```

`install.sh` copies the interpreter to `$PREFIX/share/errorlang` and puts the
`errorlang` command in `$PREFIX/bin`, which is already on your PATH. Now:

```bash
errorlang --version
errorlang examples/hello.el
errorlang examples/calculator.el
errorlang examples/banking.el
errorlang examples/billing.el
errorlang examples/http.el
errorlang                      # REPL: type code line by line
```

If you downloaded a zip instead of a folder:

```bash
pkg install unzip
unzip errorlang-v0.2.0.zip -d ~
cd ~/errorlang && bash install.sh
```

`ca-certificates` is the one extra package that matters: without it
`http.get("https://...")` cannot check the certificate.

## 2. Install on Linux / macOS

```bash
bash install.sh          # installs to ~/.local/share/errorlang + ~/.local/bin
```

or just run it in place without installing:

```bash
python3 main.py examples/hello.el
./errorlang examples/hello.el
```

---

## 3. The language in ten minutes

### Values

| kind | example |
|---|---|
| number | `42`, `3.14`, `-7` |
| string | `"hello"`, `'hello'`, `"line\nbreak"` |
| yes / no | `yes`, `no` |
| nothing | `nothing` |
| list | `[1, 2, 3]`, `["a", "b"]` |
| map | `{"name": "Asha", "total": 250}` |

`show 1, "two", yes` prints `1 two yes`. Strings can be indexed:
`"abc"[1]` is `b`.

### Variables and operators

```
let total = 0
total = total + 5
total += 5          // also -= *= /=
```

`+ - * / %`, `== != < > <= >=`, `and or not`.
`+` joins when either side is a string (`"total: " + 5` -> `total: 5`) and
concatenates two lists. `and` / `or` return a value, not just yes/no:
`nothing or "fallback"` gives `"fallback"`.

### Control flow

```
if total > 1000 { show "big" } else if total > 100 { show "medium" } else { show "small" }

while total > 0 {
    total = total - 1
    if total == 5 { stop }      // break
    if total % 2 == 0 { skip }  // continue
}

loop i from 0 to 5 { show i }    // 0 1 2 3 4   (end is not included)
loop i from 5 to 0 { show i }    // counts down
for item in items { show item }  // lists, map keys, strings
```

### Functions

```
fn add(a, b) {
    give a + b          // give = return; only allowed inside fn
}

fn counter() {
    let n = 0
    fn bump() { n = n + 1  give n }   // closes over n
    give bump
}

let next = counter()
show next(), next()     // 1 2
```

A function without `give` returns `nothing`. Functions are values: you can put
them in lists and maps.

### Collections

```
let fruits = ["mango", "banana"]
push(fruits, "guava")
show fruits[0], fruits[-1], len(fruits)
for f in sort(fruits) { show f }

let person = {"name": "Asha", "age": 28}
person.age = 29              // dot access on maps
person["city"] = "Pune"      // or brackets
show keys(person), has(person, "city")
```

Comments start with `//`.

---

## 4. Standard library

45 plain builtins plus six modules. Call a module member with a dot:
`time.now()`, `file.read(path)`, `http.get(url)`.

### core (no prefix)

| group | functions |
|---|---|
| basics | `len str num num_or bool type copy` |
| numbers | `abs min max sum floor ceil round num_fmt money` |
| strings | `upper lower trim split join replace contains index_of substr starts_with ends_with repeat pad_left pad_right chr ord` |
| lists | `push pop sort reverse slice range` |
| maps | `keys values has get` |
| program | `input error exit` |

```
show money(1234567.5)      // ₹12,34,567.50   (Indian grouping)
show num_fmt(1234567.5)    // 1,234,567.50
show num_or("abc", 0)      // 0   — safe parse for typed input
show pad_left("7", 3)      // "  7"   — align table columns
```

### time

`now clock sleep today stamp date time_str format year month day hour minute second weekday elapsed`

```
let t = time.clock()
...
show time.elapsed(t)       // seconds, 3 decimals
```

### os

`args env set_env cwd chdir home platform prefix is_termux exit run which`

```
let who = os.args()                    // errorlang tool.el asha  -> ["asha"]
let r = os.run("ls -l")                // {status, out, err}, never raises
if r.status != 0 { show r.err }
```

### file

`read lines write append exists is_file is_dir remove mkdir listdir size copy move join basename dirname ext read_json write_json`

```
file.mkdir(folder)
file.write(path, text)
let data = file.read_json(path)        // map/list straight from disk
file.write_json(path, data)            // pretty-printed, safe to edit
```

### math

`sqrt pow sin cos tan log log10 exp pi e random random_int pick clamp round_to floor ceil round`

### json

`parse stringify keys`

```
let reply = json.parse(http.get(url).body)
show reply.name
```

### http

`get post put delete request safe_get get_json download`

Every call returns a map:

```
{ ok: yes, status: 200, body: "...", headers: {...}, url: "..." }
```

A non-2xx status is data, not a crash — `ok` is `no` and the program keeps
going. Only a network failure raises E302, and `http.safe_get()` turns even that
into `{ok: no, error: "..."}`.

```
let r = http.get("https://api.github.com/zen")
show r.status, r.body

let repo = http.get_json("https://api.github.com/repos/python/cpython")
show repo.data.stargazers_count

let form = http.post("https://httpbin.org/post", {"a": 1})
```

---

## 5. Architecture

```
errorlang/
  errorlang           launcher (bash)          errorlang.bat   launcher (Windows)
  main.py             loader + CLI: run / REPL / -e / --check / --version
  tokens.py           TokenType enum + keyword table
  lexer.py            Scanner                       -> E0xx
  ast_nodes.py        Expr/Stmt dataclasses (no logic)
  parser.py           recursive descent             -> E1xx
  interpreter.py      tree-walker + Environment     -> E2xx
  values.py           NativeFn, Module, Function, truthiness, printing
  errors.py           ErrorReport + render() + code map + "did you mean"
  stdlib/
    __init__.py       registry: core + MODULES list
    core.py           the 45 global builtins
    time_mod.py       time.*
    os_mod.py         os.*
    file_mod.py       file.*
    math_mod.py       math.*
    json_mod.py       json.*
    http_mod.py       http.*
  examples/           hello, calculator, banking, billing, http, files_time
  tests/run_tests.py  107 cases, all run through the real CLI
```

Two design decisions worth knowing:

- **Signals instead of plumbing.** `give`, `stop` and `skip` are tiny exceptions
  caught at the function or loop boundary, so `execute()` never has to thread
  return values through nested blocks.
- **Libraries register themselves.** A module only needs `NAME` and `build()`
  returning `{name: python_function}`; `stdlib/__init__.py` wraps each one in a
  `NativeFn` and puts it in the global scope. Adding a library means adding one
  file and one line in `MODULES`.

### Error codes

| range | stage | examples |
|---|---|---|
| E0xx | lexer | E001 unknown character, E002 unterminated string |
| E1xx | parser | E101 expected `{`, E102 `let` needs a value, E103 `give` outside a function |
| E2xx | runtime | E201 undefined variable, E202 type mismatch, E203 divide by zero, E204 wrong number of values, E206 index out of range, E207 missing key |
| E3xx | stdlib | E301 file problem, E302 network failure, E303 system call, E304 bad JSON |

Exit code is `1` for any errorlang error, `2` for a missing file, `0` on success.

---

## 6. Build your own tool

The four examples are the templates. Each is one file:

| example | shows you |
|---|---|
| `examples/calculator.el` | menu loop, `input()`, safe number parsing, history in a list |
| `examples/banking.el` | accounts in a JSON file, `fn` per operation, money formatting, transfer |
| `examples/billing.el` | line items, discount + GST, aligned invoice text saved to a file |
| `examples/http.el` | GET, JSON API, status handling, offline-safe request |
| `examples/files_time.el` | write / append / read / listdir / delete, timing a job |

A tool is usually this shape:

```
load state from a file      (file.read_json)
show a menu                 (show, input)
change the state            (maps, lists, functions)
save it back                (file.write_json)
repeat until the user quits (while)
```

### Add your own library

`stdlib/sqlite_mod.py`:

```python
from errors import NativeError
from values import NativeFn

NAME = "sqlite"

def build():
    def open_db(path):
        return {"path": path}
    return {"open": NativeFn("open", open_db, NAME)}
```

then in `stdlib/__init__.py`:

```python
from . import sqlite_mod
MODULES = [..., sqlite_mod]
```

and `sqlite.open("x.db")` works. Run `python3 tests/run_tests.py` after any change.

---

## 7. What is not there yet

- no `try` / `catch` — a failed file read or a bad number stops the program, so
  the examples check with `file.exists()` and `num_or()` first
- no `import` between `.el` files — everything is one file
- no bytecode, no JIT; it is a tree-walker and it is meant to be readable
- no classes — maps plus functions cover the same ground for tools this size

Next steps, in the order they would help most: `try { } catch err { }`, `import`
for splitting a project into files, and string interpolation
(`"total: {grand}"`).

## 8. Tests

```bash
python3 tests/run_tests.py
```

107 cases through the real command line: values, operators, control flow,
closures, collections, every library, file round-trips, all four CLI modes and
one case per error code.
