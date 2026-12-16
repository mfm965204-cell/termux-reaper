# Errorlang v2.0 — a complete reference for an AI that has to write it

Errorlang compiles to native x86-64 machine code. `errorlang app.el` builds an
ELF executable and runs it. The produced binary contains no Python, no libc, no
dynamic loader: one file the kernel loads directly.

**Read §I.0 first.** It is the honest status of what compiles today. Everything
else in Part I explains how, and Part II is the language reference.

## Contents

**Part I — the compiler**
I.0 status board · I.1 what changed · I.2 install and use · I.3 Roman-Urdu and
the natural-language phrases · I.4 modules and the library toolchain · I.4b how
library code is compiled · I.4c library install security · I.5 how the compiler
works · I.5b encoder reference · I.5c how a runtime error finds its line ·
I.6 speed and size · I.7 limits · I.8 the value model and runtime plan ·
I.9 the runtime error box · I.10 test matrix · I.11 migrating from v1.0 ·
I.12 compatibility policy · I.13 benchmark details · I.14 bootstrap sequence

**Part II — the language reference** (sections 1–18). §1, §2, §12, §17 and §18
describe the v1.0 interpreter; Part I supersedes them where they disagree.

---

# Part I — The compiler

## I.0 Status board — read this before writing any code

| ✅ compiles to native machine code | notes |
|---|---|
| integers (64-bit), booleans, `nothing` | exact integer arithmetic, no overflow check |
| **strings** | literals, variables, `+` concatenation, `==` `!=`, `len()`, `str()`, printing |
| **lists** | `[1, 2, 3]`, `xs[i]` read and write, `push`, `pop`, `len`, `for x in xs` — of numbers or of strings |
| **keyboard input** | `padho()` / `read_int()` reads one integer from stdin |
| arithmetic, comparison, logic | `+ - * / %`, `< > <= >=`, `and or not` |
| `maan_lo` / `let`, assignment, `+=` family, `ma … add karo` | |
| `agar` / `warna` / `warna_agar`, `jab_tak`, `ginti … se … tak`, `ruk_jao`, `jaari_rakho` | |
| `kaam` functions, up to 6 parameters, recursion, mutual recursion | |
| top-level globals, function locals, block scoping, shadowing | |
| `shamil` imports: whole module, `{ a, b } from`, `as m` | compile-time, one binary |
| type hints (`: string`, `: number`) | used by the compiler, erased at run time |
| 5 natural-language statements, 6 comparison phrases | see I.3 |
| **runtime error box** | E303 (division) and E504 (out of memory) with code, position, source line, caret |
| **compile-time type checking** | `"a" + 5`, passing a number to a `: string` parameter, comparing a string with a number |
| `errorlang lib new/install/list/remove/pack` | manifest, `.elib` archives |

| ❌ refused with E501 (a clear message, never a wrong binary) | why it needs more |
|---|---|
| maps (`{"a": 1}`) | needs a hash table |
| floating point | needs SSE and a float printer |
| `koshish` / `pakdo` / `uthao` | needs unwinding and a handler table |
| closures, functions as values | needs a closure object and an indirect call |
| the v1.0 library: `file`, `http`, `json`, `time`, `os` | needs strings + a few syscalls (strings now exist; the modules do not) |
| more than 6 parameters | needs stack-passed arguments |

| 🚧 in progress | plan |
|---|---|
| garbage collector | bump allocator today (16 MB, never freed, but it reports E504 instead of crashing); mark-sweep next — §I.8 |
| full error box at run time | box exists for division by zero; other runtime errors next — §I.9 |
| separate compilation to `.eo` | every import is compiled into the one binary — §I.4b |

| 📅 roadmap | version |
|---|---|
| maps, `{ }` literals | v2.4 |
| floats | v2.5 |
| closures, `koshish`/`pakdo`, stack traces | v2.6 |
| the v1.0 stdlib modules, natively | v2.7 |
| compiler written in Errorlang (self-hosting) | v2.8 — §I.14 |

This document describes **v2.3.0 as shipped**: nothing in the 📅 rows exists yet.

**The compiler itself is still a Python program.** That is the one dependency
left: `pkg install python` is needed to *run the compiler*, never to run what it
produces. §19 is the bootstrap plan that removes it.

## I.1 What changed in v2.0

| | v1.0 | v2.0 |
|---|---|---|
| how a program runs | Python tree-walker or Python codegen | **native x86-64 machine code** |
| what ships | `.el` source + interpreter | `.el` source + **one executable** |
| run time dependency | Python 3 | **none** |
| surface syntax | English keywords | **Roman-Urdu** (English still accepted) |
| libraries | 121 builtins inside the interpreter | **importable modules** written in Errorlang |
| errors | box at run time | box at **compile time**, compact box at run time |
| speed (fib 30) | 12.4 s (VM) / 2.06 s (fast) | **0.006 s** |

## I.0b What v3.0 changed

**One engine, every machine.** `errorlang app.el` runs on the Python-codegen
engine on any CPU — arm64 phone, x86-64 laptop, anything CPython runs on. There
is no build step and nothing architecture-specific in your source. `--native`
still exists for x86-64 if you want a 3 KB binary; it is no longer the default.

**New syntax** (all desugared in the parser, so both engines run it):

| you write | it becomes |
|---|---|
| `"Salaam, {naam}!"` | `"Salaam, " + str(naam) + "!"` |
| `2 ** 10` | `math.pow(2, 10)` |
| `1..5` | `range(1, 6)` — a list |
| `har i mein 1..3 { }` | iterate that list |
| `dohrao 3 dafa { }` | `loop #dafa from 0 to 3` |
| `xs[1:3]`, `xs[2:]` | `slice(xs, 1, 3)` |
| `maan_lo [a, b] = xs` | two lets reading `xs[0]`, `xs[1]` |
| `agar 1 < x < 10 { }` | `(1 < x) and (x < 10)` |
| `{{` and `}}` in a string | a literal brace |

**The Roman dictionary grew.** New keyword spellings: `rakho` `banao` (let),
`amal` (def), `wapas_do` `lauta_do` (return), `dikhao` `chhapo` (print),
`nahi_to` (else), `jabtak` (while), `todo` (break), `aage_barho` (continue),
`ulta` (not), `sach` / `jhoot` (true/false), `lao` (import), `bhejo` (export),
`dohrao` (repeat n times).

Roman builtin names: `lambai` `daalo` `nikaalo` `kunjiyan` `qeemtein`
`maujood_hai` `tarteeb` `ulta_kar` `jama` `chhota` `bada` `mutlaq` `gol_karo`
`farsh` `chhat` `jazar` `taaqat` `ittefaqi` `adad_mein` `lafz_mein` `bade_harf`
`chhote_harf` `kaato` `todo_lafz` `jodo` `badlo` `hissa` `rupaye` `padho_line`.

Roman module names: `waqt` (time), `fail` (file), `hisab` (math), `naqsha`
(json), `web` (http), `nizaam` (os) — and Roman members inside them, e.g.
`waqt.aaj()`, `waqt.ab()`, `fail.padho()`, `naqsha.kholo()`.

**Library: 25 modules, 334 functions.** The 14 new ones:

| module | contents |
|---|---|
| `text` | pad_start, pad_end, title_case, capitalize, count, find_all, lines, words, chars, is_alpha, is_digit, is_space, reverse, base64_encode/decode, hex_encode/decode, escape, unescape, format |
| `fehrist` | flatten, unique, zip, chunk, group_by, shuffle, sample, find, find_index, any, all, reduce, take, drop, rotate, insert_at, remove_at, remove_value, index_of, count_value, sort_by |
| `naqsha` | merge, pick, omit, invert, items, from_list, to_list, has_all, has_any, get_path, set_path, delete_path |
| `regex` | match, test, find_all, replace, split, groups |
| `csv` | parse, stringify, read, write, select |
| `hash` | sha256, sha1, md5, hmac, uuid4, random_bytes |
| `unicode` | char_count, codepoint, char, is_letter, is_digit, is_urdu, normalize, reverse, width, urdu_digits |
| `stats` | mean, median, mode, variance, stddev |
| `decimal` | create, add, sub, mul, div, compare, round, to_str, format — exact money, no float error |
| `sqlite` | open, close, execute, query, tables, table_exists |
| `archive` | zip_create, zip_extract, zip_list |
| `log` | debug, info, warn, error, set_level, to_file |
| `cli` | args, flags, prompt, confirm, choose, table, color |
| `bench` | now, time, time_many |

**Still queued** (asked for, not built yet): `match`, default/named/variadic
arguments, comprehensions, records and enums, `const`, `finally`, typed catch,
method sugar, spread, loop labels, expression-`if`, `--trace`, `errorlang test`,
`errorlang fmt`, doc generator, the Python bridge, and the REPL upgrade. They are
the next push, not forgotten.

## I.1b Which machines run what

Machine code is per-architecture, so "runs everywhere" needs one backend per CPU
family. Today there is one:

| machine | native `errorlang build` | `errorlang app.el` | `errorlang --vm app.el` |
|---|---|---|---|
| x86-64 / amd64 (PC, most servers) | ✅ builds a binary | ✅ native | ✅ interpreter |
| arm64 / aarch64 (every modern phone, Termux, Apple silicon) | ❌ refuses, with an explanation | ✅ interpreter, automatically | ✅ interpreter |
| anything else (RISC-V, 32-bit ARM) | ❌ refuses | ✅ interpreter | ✅ interpreter |

`errorlang --version` prints which case you are in. On arm64 the CLI prints one
line before running, so it is never silent:

```
note: this device is aarch64 and the native compiler emits x86-64 code,
      so this program runs on the interpreter.
      (the native backend for arm64 is not written yet)
```

The interpreter is the portable path: the same source, the same language, every
CPU, no compilation step. It is 300–2000× slower than a native binary, and it
needs Python — that is the trade.

**Why arm64 is not there yet, honestly:** an AArch64 backend is a second
instruction encoder, a second calling convention and a second ELF machine type
(`e_machine = 183` instead of `0x3E`). It can be written, but it cannot be
verified in the environment this project was built in — no aarch64 emulator and
no aarch64 disassembler were available — and shipping untested machine code is
how you get another `Exec format error`. It is the next backend, and the tests
for it must run on real hardware.

## I.2 Install and use

```bash
pkg install python            # Termux: only to RUN the compiler
unzip errorlang-v2.0.0.zip -d ~
cd ~/errorlang && bash install.sh
```

```
errorlang app.el                  compile to ./app and run it
errorlang build app.el            write ./app, do not run
errorlang build app.el -o myapp   choose the output name
errorlang run app.el [args...]    compile, run, delete the binary
errorlang --check app.el          compile fully, write nothing, list imports
errorlang --emit-asm app.el       show the machine-code layout and symbols
errorlang -e "likho 6 * 7"        compile and run one line
errorlang lib <command>           library toolchain — see I.4
errorlang --version | --help
```

Exit codes: `0` success, `1` a compile error or a runtime error in the binary,
`2` a missing file or a bad flag.

## I.3 Roman-Urdu surface syntax

Every keyword has an Urdu spelling; English still works and the two mix freely.

| Roman-Urdu | English | meaning |
|---|---|---|
| `maan_lo` | `let` `var` | declare a variable |
| `kaam` | `def` `fn` | declare a function |
| `likho` | `print` `show` | print a line |
| `wapis_do` | `return` `give` | return |
| `agar` / `warna` / `warna_agar` | `if` / `else` / `elif` | conditionals |
| `jab_tak` | `while` | while loop |
| `ginti … se … tak` | `loop … from … to` | counting loop |
| `har … mein` | `for … in` | iterate (**lists: not native yet**) |
| `ruk_jao` / `jaari_rakho` | `break` `stop` / `continue` `skip` | loop control |
| `koshish` / `pakdo` / `uthao` | `try` / `catch` / `raise` | errors (**not native yet**) |
| `haan` `nahi` `kuch_nahi` | `yes` `True` / `no` `False` / `nothing` `None` | literals |
| `aur` `ya` `not` | `and` `or` `not` | logic |
| `shamil` | `import` | import a module |
| `export` | `export` | make a declaration public |

### The ten natural-language statements

Recognised **by spelling**, so `add`, `ma`, `se`, `ko`, `bada` stay usable as
ordinary identifiers. Each desugars to plain Errorlang:

| you write | it becomes |
|---|---|
| `total ma 5 add karo` | `total = total + 5` |
| `total se 3 nikaalo` | `total = total - 3` |
| `total ko 4 se zarb do` | `total = total * 4` |
| `total ko 5 se taqseem karo` | `total = total / 5` |
| `items ma "x" daalo` | `push(items, "x")` |
| `items se aakhri nikaalo` | `pop(items)` |

### The six comparison phrases

| you write | it becomes |
|---|---|
| `a bada hai b` | `a > b` |
| `a chhota hai b` | `a < b` |
| `a barabar hai b` | `a == b` |
| `a bada_ya_barabar b` | `a >= b` |
| `a chhota_ya_barabar b` | `a <= b` |
| `a nahi_barabar b` | `a != b` |

`hai` is optional: `x bada 3` is the same as `x bada hai 3`.

```el-native
maan_lo total = 10
total ma 5 add karo
total se 3 nikaalo
total ko 4 se zarb do
likho "total:", total

agar total bada hai 40 { likho "bara hai" }
agar total barabar hai 48 { likho "barabar hai" }

maan_lo naam = "Ali"
likho "Salaam, " + naam + "!"
likho "length:", len(naam), "as text:", str(total)
```

Output:

```text
total: 48
bara hai
barabar hai
Salaam, Ali!
length: 3 as text: 48
```

### A warning about Urdu text and `len()`

Strings are UTF-8. An Urdu letter such as س is **two bytes**, so `len("سلام")`
is `8`, not `4`. This is byte length, like Python's `len()` on a `bytes` object
and unlike its `len()` on a `str`. A `chars()` builtin that counts code points
is planned for v2.3; until then, compare against byte counts.

### Type hints

`: string` is the only hint that changes code generation today (it tells the
compiler to print and compare that value as a string). `: number` is accepted
and erased.

```el-native
kaam greet(naam : string) : string {
    wapis_do "salaam " + naam
}
likho greet("duniya")
```

```text
salaam duniya
```

## I.4 Modules and libraries

A module is a `.el` file whose declarations are marked `export`.

```el-native
shamil "mathx"
likho gcd(48, 18)
```

```text
6
```

### Import forms

| form | meaning |
|---|---|
| `shamil "mathx"` | import every exported name into the program |
| `shamil { gcd, lcm } from "mathx"` | import only those names |
| `shamil "mathx" as m` | import under a namespace: `m.gcd(48, 18)` |
| `import "mathx"` | English spelling, identical |

A name that is not exported is E173 with the list of names that are.

### Search path

1. `./name.el` — the folder of the importing file
2. `./lib/name.el`
3. `./modules/name.el`
4. `<compiler>/lib/name.el` — the libraries shipped with Errorlang
5. `$ERRORLANG_PATH/name.el`, `$ERRORLANG_PATH/name/name.el`
6. `$ERRORLANG_HOME/…`
7. `~/.errorlang/lib/name/name.el` — installed libraries

First match wins. `--check` prints every resolved path.

### The library toolchain

```bash
errorlang lib new mycalc        # scaffold a folder with a manifest
errorlang lib install ./mycalc  # install into ~/.errorlang/lib
errorlang lib list              # name, version, description
errorlang lib pack ./mycalc     # -> mycalc-0.1.0.elib (one file)
errorlang lib install mycalc-0.1.0.elib
errorlang lib remove mycalc
```

`errorlang lib new mycalc` creates exactly this:

```text
mycalc/
  module.toml            name, version, author, description, entry, dependencies
  mycalc.el              one exported function to start from
  examples/try_it.el     a program that imports the library
                         (never name it after the module: it would import itself)
  README.md              install + run instructions
```

`module.toml` — a tiny TOML subset, parsed by the compiler itself:

```toml
name = "mycalc"
version = "0.1.0"
author = "you"
description = "a sample library"
entry = "mycalc.el"
dependencies = ["mathx"]
```

`dependencies` is a list of library names. `lib install` installs each one
first, looking for it next to the library being installed (`../mathx`), and
warns if it cannot find it. Version constraints (`>= 1.0`) are **not** parsed
yet — the version is recorded and displayed by `lib list`, but two libraries
that need different versions of the same dependency will use whichever was
installed last.

`.elib` is Errorlang's own archive:

```
"ELIB" | version:u16 | count:u16
  then per file: name_len:u16 | name | data_len:u32 | crc32:u32 | data
```

No tar, no zip, no compression. Every file carries a **CRC-32**, checked on
unpack: a corrupted archive is refused with `errorlang: <file> is corrupt
(checksum mismatch)` instead of installing garbage. Version 1 archives (no
checksum) still unpack; new ones are version 2.

### I.4b How library code is compiled

Imports are resolved at **compile time** and the imported functions are compiled
into the same binary. There is no object format, no linker and no runtime
loader — one program, one executable, exactly like Go's static linking.

Consequences, stated plainly:

| property | today |
|---|---|
| unused library functions | still compiled in — there is no dead-code elimination |
| binary growth | ~100–200 bytes per small function; `mathx` + `money` + `rand` = 6.9 KB total |
| compile time | linear in total function count; a 50-function library adds ~40 ms |
| module state | a module's top-level `maan_lo` becomes a program global, shared by its functions |
| transitive imports | followed depth-first; cycles are E170 |
| private helpers | compiled in (they are called by the exports) |
| duplicate names across modules | E171 — use `as m` to namespace instead |

Separate compilation to `.eo` objects, with a linker, is on the roadmap for
v2.4; it matters once programs grow past a few thousand lines.

## I.4c Library install security

`lib install` **compiles** the library (lex, parse, type-check, code generation,
fixup resolution) and refuses it if anything fails. It never **runs** it: no
function in the library executes at install time, and `module.toml` has no
build hooks, no scripts and no post-install step. The only files touched are the
ones inside the library folder, copied into `~/.errorlang/lib/<name>`.

What an install does *not* protect you from: the library's code runs when you
compile a program that imports it, and a native binary has no sandbox (I.7). Read
a library before you install it, exactly as you would a shell script.

## I.5 How the compiler works

```
app.el
  │  lexer.py      characters → tokens
  │  parser.py     tokens → AST (one function per grammar rule)
  │  native.py     AST → x86-64 instructions
  │  asm.py        instruction encoder (bytes, labels, fixups)
  │  elf.py        ELF64 header + one PT_LOAD segment
  ▼
./app   (static, self-contained, 600–7000 bytes)
```

**No external tools.** The compiler never invokes gcc, clang, `as`, `ld` or
LLVM. It writes every instruction byte itself and writes the ELF header itself.
The only thing it borrows from the machine is the kernel's syscall interface:
`write` (1) and `exit` (60).

**Code generation.** A stack discipline keeps the encoder honest: an expression
leaves its value in `rax`; a binary operator pushes the left operand, evaluates
the right into `rcx`, pops the left back and applies the operator. No register
allocator, no optimiser.

**Calling convention.** System V-like: arguments in `rdi, rsi, rdx, rcx, r8, r9`
(six maximum), result in `rax`, `rbp`-based frames, locals at negative offsets
from `rbp`. The caller pushes all arguments, then pops them into their registers
in reverse, so argument evaluation can use the stack freely. Only `rbp` is
preserved by callees; every other register is caller-saved.

**Layout of the produced file.**

```
0x400000  ELF header (64 bytes)
0x400040  program header (56 bytes: one PT_LOAD, RWX, p_memsz > p_filesz)
0x400078  _start          call __main; exit(0)
          __main          top-level statements
          fn_<name>       one block per function
          _rt_*           runtime routines
          strings, global slots, string values (data)
          heap            zero-filled by the kernel, 16 MB, bump-allocated
```

`--check` runs the **whole** compiler — lex, parse, resolve imports, generate
machine code, resolve fixups — and then throws the bytes away. It catches
everything `build` catches except a failure of the final file write, including
type errors and backend refusals (E501). It prints:

```text
ok: libs.el  (5531 bytes of code, 126 bytes of data)
  import mathx          -> /opt/errorlang/lib/mathx.el
  import money          -> /opt/errorlang/lib/money.el
```

`--emit-asm` prints a symbol table and a hex dump of the code, not a
disassembly:

```text
target: x86-64  (Errorlang's own encoder, no assembler)
code  : 923 bytes, data: 77 bytes

symbols:
  0x400078  _start
  0x40008d  __main
  0x400199  down_1

machine code:
  000000  48 e8 0f 00 00 00 48 c7 c7 00 00 00 00 48 c7 c0 3c
```

## I.5b Encoder reference — how to extend the assembler

`asm.py` is a byte emitter with labels and fixups. Everything the compiler emits
goes through it, and adding an instruction means adding one method.

### Instruction forms in use

| method | encoding | bytes |
|---|---|---|
| `mov_imm64(r, v)` | REX.W+B8+rd, imm64 | 10 |
| `mov_imm32(r, v)` | REX.W+C7 /0, imm32 | 7 |
| `mov_reg(dst, src)` | REX.W 89 /r | 3 |
| `mov_reg_mem_rbp(dst, off)` / `mov_mem_rbp_reg(off, src)` | REX.W 8B/89, modrm, disp8 or disp32 | 4 or 7 |
| `load_indirect(dst, ptr)` / `store_indirect(src, ptr)` | REX.W 8B/89, mod=00 | 3 |
| `load_byte(dst, ptr)` / `store_byte(src8, ptr)` | REX.W 0F B6 / 88, mod=00 | 4 / 3 |
| `store_byte_imm(ptr, v)` | C6 /0, imm8 | 4 |
| `add_reg` `sub_reg` `cmp_reg` `xor_reg` `test_reg` | REX.W 01/29/39/31/85 /r | 3 |
| `imul_reg(dst, src)` | REX.W 0F AF /r | 4 |
| `idiv_reg(r)` / `div_reg(r)` | REX.W F7 /7 (signed) or /6 (unsigned) | 3 |
| `cqo` | 48 99 | 2 |
| `neg_reg` `inc_reg` `dec_reg` | REX.W F7 /3, FF /0, FF /1 | 3 |
| `add_imm8` `sub_imm8` `and_imm8` `add_imm8_to_r8` | REX.W 83 /0 /5 /4, or 80 /0 | 4 / 3 |
| `setcc(cc, r)` | REX 0F 90+cc /0 | 4 |
| `movzx8(dst, src)` | REX.W 0F B6 /r | 4 |
| `push` / `pop` | 50+rd / 58+rd (41 prefix above r7) | 1–2 |
| `jmp` / `jcc(cc)` / `call` | E9 / 0F 80+cc / E8, rel32 | 5–6 |
| `lea_rip(dst, label)` | REX.W 8D /r, disp32 (RIP-relative) | 7 |
| `syscall` / `ret` | 0F 05 / C3 | 2 / 1 |
| `sub_rsp` / `add_rsp(n)` | REX.W 81 /5 or /0, imm32 | 7 |

Condition codes: `e z ne nz l ge le g s ns b ae be a`.

### Fixups

Three kinds, recorded as `(offset, kind, label)` and resolved in `layout()` once
every address is known:

| kind | meaning | patch |
|---|---|---|
| `rel32` | `call`, `jmp`, `jcc` | `target - (base + code_offset + offset + 4)` |
| `rel32_lea` | RIP-relative `lea` | same, measured from the end of the instruction |
| `abs64` | an absolute 8-byte address | the address itself |

`layout()` also defines the pseudo-label **`HEAP_START`** = the first byte after
the file image, which is where the kernel's zero-filled heap begins.

### Adding a syscall

Syscalls are plain numbers in registers, so no encoder change is needed — set
`rax` to the number and the arguments to `rdi, rsi, rdx, r10, r8, r9`. Known
numbers today: `1` write, `60` exit. For `mmap` (9), `socket` (41), `read` (0),
`open` (2), add the constant next to `SYS_WRITE` and emit the call. The register
convention is why `err_print_raw` moves the buffer into `rsi` and the count into
`rdx` explicitly.

## I.5c How a runtime error finds its line

There is no line table and no `.debug` section. Instead, **each failure site
passes its own position inline**:

```
   mov rsi, <line>            ; the source line number
   lea rdx, [rip + <string>]  ; that line's text, embedded in the binary
   mov rcx, <column>
   call _rt_err_divzero
```

So a program with three divisions carries three copies of that little sequence,
and one copy of each source line it can fail on (deduplicated when the same text
appears twice). A 100-site program adds roughly 100 strings; `str` dedupe in
`asm.value_string` keeps identical lines to one copy. That is why the box works
on a machine that never had the source, and why a program with no divisions pays
nothing.

Extending the box to a new error is therefore: give the routine a code, a
message and the same three registers. No table to maintain.

### A real program: the calculator

`examples/urdu/calculator.el` is a menu calculator — input, arithmetic, a
division-by-zero guard, a history list and a quit path. It compiles to a 6 KB
static binary and runs with no interpreter:

```bash
errorlang build examples/urdu/calculator.el -o calc
./calc
```

```text
===== errorlang calculator =====
  1  jama       (+)      2  nikaalo   (-)
  3  zarb       (*)      4  taqseem   (/)
  5  baaqi      (%)      6  power     (^)
  7  history             8  saaf karo
  9  band karo

apna chunav likho (1-9):
history:
  1. 5 + 3 = 8
  2. 6 * 7 = 42
  3. 2 ^ 10 = 1024
```

## I.6 Speed and size — measured

Same machine (Debian container, x86-64, CPython 3.12 for the interpreters),
`fib(30)` = 2,692,537 calls, best of three runs, whole process, source identical
across engines (`kaam fib(n) { agar n < 2 { wapis_do n } wapis_do fib(n-1) + fib(n-2) }`):

| engine | time | relative |
|---|---|---|
| **native binary** | **0.006 s** | 1× |
| `--fast` (Python codegen) | 2.059 s | 343× slower |
| `--vm` (bytecode) | 12.380 s | 2,063× slower |

Binary sizes:

| program | size |
|---|---|
| `likho "hello"` | 583 bytes |
| strings, `str()`, `len()`, concatenation | 2.1 KB |
| the Urdu demo (`gst`, `fib`, a loop) | 1.1 KB |
| all three shipped libraries | 6.9 KB |
| a runtime error box with a source line | 1.7 KB |

Startup is the kernel's `execve`: no interpreter, so a native program begins in
well under a millisecond. An interpreter run pays 60 ms of Python start-up
before the first line.

## I.7 Limits

Beyond the ❌ table in I.0:

- **Heap:** 16 MB, bump-allocated, never freed. Allocation past the end is
  caught — `_rt_alloc` compares against `HEAP_END` and prints an E504 box rather
  than writing off the mapping. There is no collector yet, so a program that
  builds strings in a loop for long enough still stops, just cleanly.
- **Lists** are `[length][capacity][slots…]`, 8 bytes per slot, allocated on the
  heap. `push` doubles the capacity when it is full and returns a possibly moved
  list, which is why the compiler writes the result back into the variable — so
  `push(x, v)` only works when `x` is a plain name. An empty `[]` is a list of
  numbers until something string-like is pushed into it.
- **A list parameter (`: list`) is assumed to hold numbers** inside the function;
  keep string-list handling in the function that owns the list.
- **Integers are 64-bit signed** and wrap silently on overflow.
- **`/` is integer division** natively (`7 / 2` is `3`); the interpreter returns
  `3.5`. Division by zero prints the error box and exits 1.
- **`haan` / `nahi` print as `1` / `0`** natively.
- **Strings are UTF-8 byte strings.** `len()` counts bytes, not characters.
- **No sandbox** in a native binary: it is your own machine code, not an
  interpreter that can refuse a path. The sandbox in Part II.11 belongs to the
  bootstrap interpreter.
- **No debug info beyond the error box:** no stack traces at run time.

## I.8 Runtime plan

What exists, and what comes next. This is the design, not a wish list.

**Value representation today.** Untyped 64-bit words. An integer *is* its value;
a string *is* a pointer to a header. **There is no runtime tag.** So how does
`likho x` know whether to print a number or a string, and how does `x == y`
avoid comparing an integer with a pointer?

*Static type inference, checked at every boundary.* The compiler computes a type
(`int` or `string`) for every expression, and it never guesses silently:

| where the type comes from | rule |
|---|---|
| a literal | `42` → int, `"hi"` → string |
| a variable | the type of the expression it was assigned; parameters take theirs from the `: string` hint, and are **int when unhinted** |
| `a + b` | string if either side is a string — and if the two sides disagree it is a **compile error E156**, so a pointer can never be added to an integer |
| `a == b` on different types | compiled to the constant `0` (`1` for `!=`) — never a pointer comparison. This matches the interpreter, where a string and a number are never equal |
| `str(x)` | `str` of a string is the identity (no code emitted); of an int it calls `_rt_int_to_str` |
| `len(s)` | reads the header word; the argument must be a string |
| a call | the argument's type is compared with the parameter's declared type — mismatch is **E156**, at the call site |
| a return | `: string` on the function makes its calls string-typed; without it, int |

That closes the hole without a tag: a value's type is a **compile-time fact**,
and the compiler refuses any program where it cannot prove the type. The cost is
that `: string` is mandatory on any parameter that receives a string — which is
a documented rule, not a hidden one (I.3).

The remaining weakness is honest: a 64-bit integer *could* hold the address of a
string, and the compiler would treat it as a number. Nothing prevents
`maan_lo p = 4194504` — but such a value would have to be a deliberate address,
and no Errorlang operation produces one.

**Why not a tag?** A tagged value costs a shift and a mask on every arithmetic
operation and doubles the code size of the operator table. The planned v2.3
collections will introduce a tagged object header (`[type][length][data]`) for
lists and maps, which is where a tag is genuinely needed; scalars stay untagged.

**String representation.**

```
        +0        length (int64, bytes, not characters)
        +8        UTF-8 bytes
        +8+len    NUL (convenience only; the length is authoritative)
pointer → header
```

Literals live in the data segment; anything built at run time is allocated.

**Heap.** `p_memsz` is set larger than `p_filesz`, so the kernel maps and
zero-fills 16 MB after the image. `_rt_alloc(n)` bump-allocates from
`HEAP_START`, keeping the pointer in a data slot, aligning to 8. No free, no
collector: allocation is 6 instructions.

**Planned: mark-sweep.** The next runtime step, in this order:
1. a free-list on top of the bump allocator;
2. precise roots — the compiler already knows every slot, so the root set is
   `[rbp-8 .. rbp-slot_count*8]` for each frame plus the globals area;
3. a mark bit in the object header (one spare byte after the NUL);
4. sweep at allocation when the heap passes a watermark;
5. `rt_gc` as a routine the allocator calls — no safepoints needed, because
   allocation is the only place that can trigger it.

**Planned: collections.** Lists are `[length][capacity][slots…]` of 64-bit
words; maps are open-addressed tables with FNV-1a hashing and string keys. Both
are already described by the same value model — a pointer to a header.

**Planned: floats.** XMM registers for arithmetic, boxed as an object for
storage, printed with `%.12g` to match the interpreter.

**Planned: closures.** A closure is `[code pointer][upvalue count][upvalues…]`;
calling one loads the environment pointer into a reserved register (`r15`) and
upvalue access becomes `[r15+n]`. That is why the calling convention reserves
`rbp` only: `r15` is free for the environment.

## I.9 The runtime error box

The signature feature survives into native code, in a compact form:

```text
errorlang: RUNTIME ERROR E303
  at boom.el:2:20
      wapis_do total / 0
                     ^
  division by zero
```

How it is produced, with no interpreter in the process:

1. at every site that can fail, the compiler passes the line, the column and the
   address of that source line to the error routine;
2. the source line is a string value embedded in the binary — no file is read at
   run time, so the box works on a machine that never had the source;
3. `_rt_err_divzero` writes the code, the position, the line and a caret built
   from a 64-space blob, then exits 1.

Today this covers division by zero (E303). The same routine will take a code
and a message argument for E306 (index), E302 (type) and E310 (recursion) as
those features land. Stack traces need the frame chain on the stack — planned
with the closures work in v2.3.

## I.10 Test matrix

| suite | cases | what it proves |
|---|---|---|
| `tests/run_native_tests.py` | **77** | the compiler: build a binary, run it, compare output |
| `tests/run_tests.py` | **171** | the interpreter (VM engine) |
| `tests/run_tests.py --fast` | **171** | the interpreter (codegen engine, the default) |

The 62 native cases cover, per feature:

| feature | cases |
|---|---|
| integers, arithmetic, comparison, logic | 8 |
| control flow: if/elif/else, while, loop up/down, break, continue, nesting, block scope | 10 |
| functions: call, recursion, mutual recursion, six parameters, type hints | 6 |
| **strings**: variable, concatenation, variable concat, `len`, `str`, equality, string-returning function, 2000 allocations | 8 |
| **natural language**: 4 statements, all 6 comparison phrases | 6 |
| Urdu and English keyword mixing | 2 |
| modules: import, `lib/` folder, module state, private helper, nested import, selective import, aliased import | 7 |
| errors: E170 cycle, E171 duplicate, E172 missing, E173 not exported, E301, E501 ×6, E502 | 11 |
| **type checking**: string+number, number to a `: string` parameter, mixed `==` | 4 |
| **runtime error box**: E303 position/source/caret/message, E504 out of memory | 2 |
| binary: ELF magic, under 4 KB, no dynamic section, runs with `env -i` from `/`, shipped libraries | 5 |

Every case builds a real executable and executes it. Nothing is mocked.

## I.11 Migration from v1.0

A v1.0 program uses the interpreter's library (`file`, `http`, `json`, `time`,
`os`), lists and maps. None of that compiles yet, so:

| your v1.0 program uses | today | what to do |
|---|---|---|
| integers, loops, functions, `print` | ✅ compiles | `errorlang app.el` |
| `let`/`fn`/`give`/`show` (English keywords) | ✅ compiles | keep them, or switch to Urdu |
| strings | ✅ compiles | `+` concatenation, `len`, `str`; **hint string parameters with `: string`** |
| lists (`push`, `for x in xs`) | ❌ E501 | rewrite with counters, or wait for v2.2 |
| maps | ❌ E501 | use parallel integers, or wait |
| `file.*`, `http.*`, `json.*` | ❌ E501 | keep the program on the interpreter |
| `koshish`/`pakdo` | ❌ E501 | check before acting (as `num_or` users already do) |
| floats, money in rupees | ❌ E501 | keep paise as integers; `lib/money.el` does this |

To run an old program unchanged, use the bootstrap interpreter:

```bash
errorlang --vm banking.el        # the v1.0 engine, still in the tree
errorlang --fast banking.el      # its faster codegen engine
```

`--vm` and `--fast` are development tools, not part of the language: they exist
until the native compiler covers the library.

## I.12 Compatibility policy

- **Versions** are `major.minor.patch`. v2.x will not break v2.0 source: a
  feature is only ever *added* inside a major version.
- **Keywords** are never removed inside a major version. A deprecation prints a
  warning for one minor version before it stops working in the next major.
- **Error codes** are stable. New codes are appended in their range; an existing
  code never changes meaning.
- **Experimental** features are marked in this document and may change: type
  hints, natural-language phrases, `--emit-asm` output.
- **Stable** today: integers, strings, control flow, functions, imports,
  `errorlang build`/`run`/`--check`, the `.elib` format, `module.toml`.

## I.13 Benchmark details

Reproduce every number in I.6:

```bash
cat > fib30.el <<'EOF'
kaam fib(n) { agar n < 2 { wapis_do n } wapis_do fib(n - 1) + fib(n - 2) }
likho fib(30)
EOF
errorlang build fib30.el -o fib30        # 583 bytes
time ./fib30                             # native
time errorlang --vm fib30.el             # bytecode VM
time errorlang --fast fib30.el           # Python codegen
```

What each number includes: the whole process — `execve`, runtime start-up,
`fib(30)`, printing. Compilation time is **not** included in the native number
(it is ~35 ms for this program). Best of three runs, same machine, no
optimisation flags because there is no external compiler to pass them to.

## I.14 Bootstrap sequence

The compiler is Python today. Removing it is a five-step plan; each step is
verifiable on its own.

| stage | what exists | how it is verified |
|---|---|---|
| **0 (now)** | Python compiler emits native binaries for the subset in I.0 | 62 native tests |
| **1** | Errorlang compiler source, written in Errorlang, compiled by stage 0 | it compiles a hello-world program identically to stage 0 |
| **2** | stage 1 compiles itself → `compiler.ex` | `compiler.ex hello.el` produces the same bytes as stage 0 |
| **3** | `compiler.ex` compiles itself → `compiler2.ex` | `compiler.ex` and `compiler2.ex` are byte-identical (reproducible build) |
| **4** | ship `compiler.ex`, delete Python | a machine with no Python installs Errorlang and compiles a program |
| **5** | self-host the standard library too | the same 62 tests run against `compiler.ex` |

What blocks stage 1 today: a compiler needs strings (✅ done), lists (❌ v2.2),
maps (❌), file reading (❌) and error handling (❌). Stage 1 cannot start before
v2.4. The order in the roadmap is the order the blockers fall.

---

# Part II — The language reference

Everything below is the language: syntax, values, semantics, error codes and the
standard library as defined. It is what the compiler is being built towards and
what the bootstrap interpreter implements in full. Where a section describes
something the native compiler refuses, I.0 lists it.
> **Part II describes the language, not today's compiler.** §1, §2, §12, §17 and
> §18 are the v1.0 interpreter's description and are superseded by Part I where
> they disagree (multi-file programs, the CLI, the pipeline, the file map). Every
> builtin listed here exists in the language; I.0 says which ones the native
> compiler accepts today.

## 1. What Errorlang is

A small general-purpose scripting language with:

- **Python-like readability** — `def`, `return`, `print`, `True`, `False`,
  `None`, `elif`, `break`, `continue`, `#` comments — and the original
  Errorlang spelling (`fn`, `give`, `show`, `yes`, `no`, `nothing`, `stop`,
  `skip`, `//` comments) accepted as exact aliases in the same file.
- **A real standard library** — 45 global builtins plus six modules (`time`,
  `os`, `file`, `math`, `json`, `http`), 121 functions in total. Enough to write
  a calculator, a bank, a billing tool, a file converter or an HTTP client
  without any package installation.
- **Errors as the main feature** — every mistake, at any stage, comes back as one
  structured box with an error code, the exact line and column, a caret under
  the offending character, a plain-English message, a "did you mean" hint, and
  the call stack. Programs can also catch errors with `try` / `catch`.
- **Two engines over one language** — a bytecode VM (default; precise errors,
  disassembler) and a Python code-generation engine (`--fast`; 2–6× faster).
  Both must pass the same 143-case test suite.
- **A file sandbox** — a script may only touch one folder. Paths that escape it
  are refused. The shell is off unless explicitly enabled.

### What it is built for

1. **Learning how a language works.** Every stage is a separate, readable file:
   lexer, parser, compiler, VM, codegen. `--bytecode` and `--python` show you
   what the machine will actually do.
2. **Small tools on a phone.** It is designed to install and run inside Termux
   with nothing but `pkg install python`. A bank ledger, a GST invoice, a
   calculator, a JSON cleaner, an HTTP ping — one file each, no build step.
3. **Scripts that must fail clearly.** The error box is the product. A stack
   trace in a 4-line tool is worth more than a silent wrong answer.

### What it is not

- **Not fast like C.** Python is the host. See section 13 for exact numbers and
  the honest reason. Nothing here is within an order of magnitude of C.
- **Not a Python replacement.** No classes, no generators, no `import`, no list
  comprehensions, no decorators, no exceptions-as-classes, no `with`.
- **Multi-file is supported by the compiler**, not by a runtime: `shamil`
  imports are resolved at compile time and every module is compiled into the one
  binary (I.4).
- **Not sandboxed against everything.** Files are confined; network destinations
  are not, and `--allow-shell` hands the machine to the script.

---

## 2. Quick start

### Install (Termux)

```bash
pkg update
pkg install python ca-certificates
unzip errorlang-v1.0.0.zip -d ~
cd ~/errorlang && bash install.sh
errorlang --version
```

`install.sh` copies the interpreter to `$PREFIX/share/errorlang` and puts the
`errorlang` command in `$PREFIX/bin` (already on `PATH`). On Linux/macOS it uses
`~/.local/share/errorlang` and `~/.local/bin`. Without installing, `./errorlang`
or `python3 main.py` work in place.

### Command line

```
errorlang <file.el> [args...]     run a program (args become os.args())
errorlang                          REPL (VM engine, globals persist)
errorlang -e "<code>" [args...]    run one line of code
errorlang --check <file.el>        lex+parse+compile only; prints "ok: <file>"
errorlang --bytecode <file.el>     print the compiled instructions
errorlang --python <file.el>       print the Python the fast engine generates
errorlang --ast <file.el>          print the parsed tree (repr of each statement)
errorlang --fast <file.el>         use the Python-codegen engine
errorlang --vm <file.el>           use the bytecode VM (default)
errorlang --sandbox DIR <file.el>  run with DIR as the sandbox root
errorlang --no-sandbox <file.el>   switch the file sandbox off
errorlang --allow-shell <file.el>  permit os.run() inside the program
errorlang --version | --help
```

Flags may appear before the file name. `--check`, `--bytecode`, `--python`,
`--ast` and `-e` take the next argument as their subject and then stop.

### Exit codes

| code | meaning |
|---|---|
| 0 | success |
| 1 | any Errorlang error (parse, compile, runtime, sandbox, raised) |
| 2 | missing/unreadable file, or a flag used without its argument |
| 130 | interrupted with Ctrl-C |

### The smallest program

```el
print "hello, world"
```

```el
def add(a, b) { return a + b }
let total = add(2, 3)
print "total: " + str(total)
```

Output:

```text
total: 5
```

---

## 3. Lexical structure

### 3.1 Source encoding

UTF-8. `\r\n` and `\r` are normalised to `\n` before lexing, so line numbers are
stable on Windows. Line numbers start at 1, columns at 1.

### 3.2 Comments

Two forms, identical meaning, both end at the newline:

```
// this is a comment
# this is also a comment
```

There are **no block comments**.

### 3.3 Whitespace and newlines

Whitespace and newlines are insignificant *inside* an expression and *between*
statements. There are **no semicolons**; a `;` is a lexer error (E001) with the
hint "Errorlang does not need semicolons".

Because newlines carry no meaning, a statement continues until the grammar says
it is finished. This is why `print` can take a comma-separated list and why an
expression may span lines:

```el
let total = 100
    + 250
    + 50
print total
```

Output:

```text
400
```

The practical consequence: **do not start a new statement with a token that can
continue the previous expression** (`+`, `-`, `(`, `[`, `.`). Write one
statement per line and the language stays predictable.

### 3.4 Numbers

Decimal only: `42`, `0`, `3.14`, `.5` is **not** valid, `1.` is **not** valid
(it lexes as `1` then `.`).

- No exponent notation: `1e9` lexes as the number `1` followed by the name `e9`.
  Write `1000000000`.
- No hex, octal or binary literals.
- A literal with a `.` is a float, otherwise an integer. Integers are Python
  `int` (arbitrary precision); floats are IEEE-754 doubles.
- A number too large for `float` (e.g. `1` followed by 400 digits with a decimal
  point) is an E003 lexer error.

### 3.5 Strings

Delimited by `"` or `'`, single-line. Escapes:

| escape | meaning |
|---|---|
| `\n` | newline |
| `\t` | tab |
| `\r` | carriage return |
| `\0` | NUL |
| `\\` | backslash |
| `\"` `\'` | the quote itself |
| `\uXXXX` | a Unicode code point from 4 hex digits |

Any other escaped character yields the character itself (`\q` → `q`). A newline
inside a string is not allowed: the string is unterminated (E002). There is no
string interpolation — build text with `+` and `str()`.

```el
print "tab:\there"
print "quote: \" and backslash: \\"
print "unicode: \u20b9"
```

Output:

```text
tab:	here
quote: " and backslash: \
unicode: ₹
```

### 3.6 Names

`[A-Za-z_][A-Za-z0-9_]*`. No `$`, no Unicode identifiers. Keywords (below) are
reserved and cannot be used as variable names.

### 3.7 Keywords — both spellings are always accepted

| meaning | accepted spellings |
|---|---|
| declare | `let` `var` |
| function | `def` `fn` |
| return | `return` `give` |
| print | `print` `show` |
| conditional | `if` `elif` `else` |
| loops | `while` `for` `in` `loop` `from` `to` |
| loop control | `break` `stop` `continue` `skip` |
| errors | `try` `catch` `except` `raise` |
| logic | `and` `or` `not` |
| literals | `True` `true` `yes` · `False` `false` `no` · `None` `nothing` `nil` |

`elif` and `else if` are both accepted and identical. Mixing spellings in one
file is legal, but pick one style per project.

### 3.8 Operators and punctuation

```
( ) { } [ ] , : .        grouping, blocks, lists, maps, calls, indexing, fields
+ - * / %                arithmetic
= += -= *= /=           assignment and compound assignment
== != < > <= >=          comparison
```

`!` alone, `&&`, `||`, `;`, `$`, `@`, `?`, `&`, `|`, `~`, `^` are lexer errors
(E001). `!` is only valid as part of `!=`.

---

## 4. Grammar

Complete, in precedence order. Every rule is a function in `parser.py`.

```
program    -> stmt* EOF

stmt       -> let | fn | give | show | if | while | loop | for
            | stop | skip | try | raise | block | assign | exprStmt

let        -> ("let"|"var") IDENT "=" expr
fn         -> ("def"|"fn") IDENT "(" params? ")" block
give       -> ("return"|"give") expr?
show       -> ("print"|"show") (expr ("," expr)*)?
if         -> "if" expr block (("elif" expr block)* ("else" block)? | "else" block)?
while      -> "while" expr block
loop       -> "loop" IDENT "from" expr "to" expr block
for        -> "for" IDENT "in" expr block
try        -> "try" block ("catch"|"except") IDENT? block
raise      -> "raise" expr
block      -> "{" stmt* "}"
assign     -> expr ("=" | "+=" | "-=" | "*=" | "/=") expr
exprStmt   -> expr

expr       -> or
or         -> and ("or" and)*
and        -> equality ("and" equality)*
equality   -> comparison (("==" | "!=") comparison)*
comparison -> term (("<" | ">" | "<=" | ">=") term)*
term       -> factor (("+" | "-") factor)*
factor     -> unary (("*" | "/" | "%") unary)*
unary      -> ("-" | "not") unary | call
call       -> primary ( "(" args? ")" | "[" expr "]" | "." IDENT )*
primary    -> NUMBER | STRING | "yes" | "no" | "nothing" | IDENT
            | "(" expr ")" | list | map
            | ("def"|"fn") "(" params? ")" block     // anonymous function
list       -> "[" (expr ("," expr)* ","?)? "]"
map        -> "{" (pair ("," pair)* ","?)? "}"
pair       -> (IDENT | expr) ":" expr
```

Notes a generator must not forget:

- **Blocks always use braces.** A newline does not open a block; `:` does not
  exist in this position. `def f(x):` is a parse error (E101).
- **`{` in expression position is a map literal.** `{` in statement position
  starts a block. `if x { }` therefore parses the `{` as the block, and
  `print {}` prints an empty map.
- **`else if` is `else` followed by `if`**, and `elif` is a keyword that behaves
  exactly like `if` in that position.
- **Trailing commas** are allowed in lists and maps.
- **`catch` may omit the name** (`catch { }`), in which case the error is bound
  to a hidden name and simply discarded.
- **Assignment is a statement, not an expression.** `let x = (y = 1)` does not
  parse.

---

## 5. Types

| type | `type(v)` | literal | notes |
|---|---|---|---|
| number | `"number"` | `42`, `3.14`, `-7` | int or float; both are "number" |
| string | `"string"` | `"hi"`, `'hi'` | indexable, `len()`, `+` |
| yes/no | `"yesno"` | `yes` `no` `True` `False` | Python `bool` |
| nothing | `"nothing"` | `nothing` `None` `nil` | Python `None` |
| list | `"list"` | `[1, 2, 3]` | ordered, mutable, mixed types |
| map | `"map"` | `{"a": 1}` | string keys, insertion-ordered |
| function | `"function"` | `def() { }` | first-class, closes over scope |
| builtin | `"builtin"` | `len` | a library function value |
| module | `"module"` | `time` | namespace; not callable |

There are no classes, no user-defined types, no `null` other than `nothing`.

### 5.1 Truthiness

False: `nothing`, `no`, `0`, `0.0`, `""`, `[]`, `{}`.
True: everything else, including `-1` and `"0"`.

```el
if [] { print "yes" } else { print "empty list is false" }
if "0" { print "non-empty string is true" }
```

Output:

```text
empty list is false
non-empty string is true
```

This matches Python exactly, which is why `and` / `or` / `not` behave like
Python's (section 6.4).

### 5.2 Map keys are strings

Every map key is coerced to a string on the way in:

- `true`/`false` → `"yes"` / `"no"`
- numbers → their printed form: `1` → `"1"`, `2.5` → `"2.5"`
- strings unchanged

So `m[1]`, `m["1"]` and `m[1.0]` are the same entry, and `m.yes` and `m[True]`
are the same entry.

```el
let m = {}
m[1] = "one"
m[yes] = "agreed"
print m["1"], m["yes"], keys(m)
```

Output:

```text
one agreed ["1", "yes"]
```

`.field` needs a plain name, so a key that is itself a keyword (`yes`, `no`,
`if`, `for`, `in`, `to`, `from`, `loop`, `not`, `and`, `or`, `try`, `catch`,
`raise`, `def`, `fn`, `let`, `var`, `print`, `show`, `return`, `give`, `break`,
`stop`, `continue`, `skip`, `while`, `else`, `elif`, `True`, `False`, `None`)
can only be read with brackets: `m["yes"]`, never `m.yes`.

### 5.3 Numbers print without a trailing `.0`

`2.0` prints `2`; `2.5` prints `2.5`; very large floats use 12 significant
digits (`%.12g`). `nan` and `inf` print as those words. Integer arithmetic is
exact and unbounded; division of two integers that divides exactly returns an
integer (`10 / 2` → `5`, not `5.0`), otherwise a float (`10 / 4` → `2.5`).

### 5.4 How values print

`print` and `str()` use the same rendering:

| value | prints |
|---|---|
| `nothing` | `nothing` |
| `yes` / `no` | `yes` / `no` |
| `42`, `2.5` | `42`, `2.5` |
| `"text"` | `text` (no quotes) |
| `[1, "a", yes]` | `[1, "a", yes]` (strings quoted inside) |
| `{"a": 1}` | `{"a": 1}` |
| a function | `<fn name>` |
| a builtin | `<builtin len>` |
| a module | `<module time>` |

`print` joins its arguments with a single space and writes one newline:

```el
print "a", 1, [2], {"k": "v"}, nothing
```

Output:

```text
a 1 [2] {"k": "v"} nothing
```

---

## 6. Operators, with exact semantics

### 6.1 Arithmetic

| op | operands | result |
|---|---|---|
| `+` | string on either side | string concatenation, the other side via `str()` |
| `+` | list + list | new concatenated list |
| `+` | map + map | new merged map, right side wins |
| `+` | number + number | sum |
| `-` `*` | number, number | difference, product |
| `/` | number, number | exact → int, otherwise float; `x/0` → E303 |
| `%` | number, number | remainder, Python semantics; `x%0` → E303 |
| `-x` | number | negation |

Anything else is E302 ("Cannot use '+' between a string and a number", with the
hint to convert). There is no implicit numeric conversion: `"5" + 1` is `"51"`,
`"5" - 1` is E302. Use `num("5")`.

```el
print "total: " + 5
print 10 / 2, 10 / 4, 7 % 3
print [1] + [2], {"a": 1} + {"b": 2}
```

Output:

```text
total: 5
5 2.5 1
[1, 2] {"a": 1, "b": 2}
```

### 6.2 Comparison

`<` `>` `<=` `>=` work on **number-number** or **string-string** (lexicographic).
Mixing types is E302. There is no `<` on lists or maps.

### 6.3 Equality

`==` and `!=` never raise; they compare by type and value:

- number vs number: numeric (`1 == 1.0` is `yes`)
- yesno vs yesno, string vs string, nothing vs nothing
- list vs list and map vs map: deep, element by element
- **different types are never equal** (`1 == yes` is `no`, `1 == "1"` is `no`)

```el
print 1 == 1.0, 1 == yes, 1 == "1", [1] == [1], {"a": 1} == {"a": 1}
```

Output:

```text
yes no no yes yes
```

### 6.4 Logic — they return values, not just booleans

- `a and b` → `a` if `a` is falsy, otherwise `b`
- `a or b` → `a` if `a` is truthy, otherwise `b`
- `not a` → `yes` / `no`
- Both short-circuit: the right side is not evaluated when the result is already
  known.

```el
print nothing or "fallback"
print 0 and missing_name
let name = "" or "anonymous"
print name
```

Output:

```text
fallback
0
anonymous
```

### 6.5 Precedence

Low to high: `or` → `and` → `==` `!=` → `<` `>` `<=` `>=` → `+` `-` → `*` `/`
`%` → unary `-` `not` → call/index/field. Use parentheses when in doubt; they
cost nothing.

---

## 7. Statements and scoping

### 7.1 Declare and assign

```
let x = 5          var x = 5      # identical
x = 10
x += 5             x -= 5   x *= 2   x /= 4
```

`let` always requires a value. Assignment to an undeclared name is E301
("Cannot assign to 'y' because it was never declared"), not an implicit global.

Compound assignment is sugar: `x += e` is `x = x + e` (the target is evaluated
twice when it is an index or a field).

```el
let n = 2
n += 3
n *= 2
print n
```

Output:

```text
10
```

### 7.2 Blocks and scope

Every `{ }` block is a new scope. A `let` inside a block is invisible outside
and **shadows** rather than overwrites. Loop variables are scoped to the loop
body. Function parameters are locals of that function.

```el
let x = 1
if yes {
    let x = 99
    print x
}
print x
```

Output:

```text
99
1
```

A function may assign to a name from an enclosing **function** (that is a
closure write) or to a top-level name (a global write). Both work:

```el
let calls = 0
def bump() { calls += 1 }
bump()
bump()
print calls
```

Output:

```text
2
```

### 7.3 Conditionals

```
if cond { } elif cond { } else { }
if cond { } else if cond { } else { }
```

Only the first true branch runs. The condition is any value; truthiness decides.

### 7.4 `while`

```
while cond { }
```

Re-evaluated before every pass. `break`/`stop` leaves, `continue`/`skip` jumps
to the condition.

### 7.5 `loop … from … to …` — a counting loop

```
loop i from 0 to 5 { }      # 0 1 2 3 4     (end NOT included)
loop i from 5 to 0 { }      # 5 4 3 2 1     (counts down when start > end)
```

- Both bounds are evaluated **once**, before the first pass.
- The step is `+1` when `start <= end`, `-1` otherwise.
- `continue` still performs the increment (it cannot hang the loop).
- Non-numeric bounds are E302.
- Assigning to the loop variable inside the body changes the exit test, so the
  loop can end early. Do not assign to it.

```el
let total = 0
loop i from 1 to 5 { total += i }
print total
loop i from 3 to 0 { print i }
```

Output:

```text
10
3
2
1
```

### 7.6 `for … in …` — iterate a container

```
for item in [1, 2, 3] { }
for key in {"a": 1} { }        # iterates KEYS, insertion order
for ch in "abc" { }            # iterates characters
```

Any other type is E302. Mutating the list while iterating is not detected; copy
first if you need to remove items.

```el
let fruits = ["mango", "banana"]
for fruit in sort(fruits) { print fruit }
for k in {"a": 1, "b": 2} { print k }
```

Output:

```text
banana
mango
a
b
```

### 7.7 `break` / `continue`

`break`/`stop` and `continue`/`skip` must be inside a loop. Using them outside
is a **compile-time** E203, in both engines. They work correctly from inside
`try` blocks and `if` blocks.

### 7.8 `print` / `show`

Prints its arguments separated by one space, then a newline. `print` with no
arguments prints an empty line. It always writes to standard output.

---

## 8. Functions

### 8.1 Declaration, parameters, return

```
def name(a, b) { return a + b }        # or: fn name(a, b) { give a + b }
```

- Arity is fixed and checked at call time: wrong count is E304.
- Duplicate parameter names are a parse error.
- A function with no `return` returns `nothing`.
- `return` with no value returns `nothing`.
- `return` / `give` outside a function is a parse error (E103).
- Execution stops at the first `return`, including from inside `if`, loops and
  `try`.

```el
def classify(n) {
    if n > 0 { return "positive" }
    if n < 0 { return "negative" }
    return "zero"
}
print classify(5), classify(-2), classify(0)
```

Output:

```text
positive negative zero
```

### 8.2 Functions are values

A function can be stored, passed, returned, and put in a list or map. Anonymous
functions are written `def(...) { ... }` in expression position.

```el
def apply(f, value) { return f(value) }
let double = def(x) { return x * 2 }
print apply(double, 21)
let ops = {"add": def(a, b) { return a + b }}
print ops.add(2, 3)
```

Output:

```text
42
5
```

### 8.3 Closures

A function captures the variables it uses from the enclosing function, and
**shares** them: two closures made by the same call see the same variable, and
writing in one is visible in the other.

```el
def counter() {
    let n = 0
    return def() { n += 1  return n }
}
let next = counter()
print next(), next(), next()
```

Output:

```text
1 2 3
```

```el
def pair() {
    let n = 0
    let bump = def() { n += 1 }
    let get = def() { return n }
    return [bump, get]
}
let p = pair()
p[0]()
p[0]()
print p[1]()
```

Output:

```text
2
```

Nested closures work to any depth (`def a() { let x = 1  return def() { return def() { return x } } }`).

### 8.4 Recursion

Recursion works, including mutual recursion between top-level functions.

```el
def fact(n) {
    if n <= 1 { return 1 }
    return n * fact(n - 1)
}
print fact(10)
```

Output:

```text
3628800
```

**Depth limits differ between engines** (see section 14.1): the VM allows about
2000 nested calls, the fast engine about 400. Exceeding it is E310. Prefer
iteration for anything deep.

### 8.5 Nothing is hoisted

Declarations happen where they appear. A function must be declared before it is
*called*, and a top-level `let` before any function that reads it runs.
---

## 9. Errors

### 9.1 The box

Every error — lexer, parser, compiler, runtime, library, sandbox — is rendered
identically. This is a real, unedited box from the shipped interpreter:

```text
╔═ ERRORLANG ══════════════════════════════════════════════╗
║ E302 · RUNTIME ERROR                                      ║
║ at e.el:2:18                                              ║
║                                                           ║
║    1 | def charge(total, rate) {                          ║
║ >  2 |     return total * rate                            ║
║                        ^                                  ║
║    3 | }                                                  ║
║                                                           ║
║  Cannot use '*' between a string and a number.            ║
║  Hint: convert first, e.g. num("...") or str(...)         ║
║                                                           ║
║  call stack:                                              ║
║    charge             line 2                              ║
║    <main>             line 5                              ║
╚═══════════════════════════════════════════════════════════╝
```

Parts: code and stage, `file:line:column`, one line of context above and below,
a `>` marker on the failing line, a caret under the exact column, the message
wrapped to the box width, an optional hint, and — for runtime errors — the call
stack, innermost first, with `<main>` for top-level code. The box goes to
standard error; the process exits 1.

### 9.2 Every error code

| code | stage | raised when |
|---|---|---|
| E001 | lexer | unknown character (`$`, `;`, `&&`, a lone `!`, …) |
| E002 | lexer | string not closed on the same line |
| E003 | lexer | number literal cannot be read |
| E101 | parser | expected `{` (block missing) |
| E102 | parser | `let` without `=` or without a value |
| E103 | parser | `return` / `give` outside a function |
| E104 | parser | unexpected token (`else` alone, `print 1 +`, …) |
| E105 | parser | expected `)` |
| E106 | parser | expected a name |
| E107 | parser | block or map never closed |
| E108 | parser | assignment to something that cannot be assigned |
| E109 | parser | expected `]` |
| E110 | parser | expected `:` in a map literal |
| E111 | parser | misplaced keyword (defined, not currently raised) |
| E201 | compiler | more than 250 locals in one function |
| E202 | compiler | more than 65535 constants in one function |
| E203 | compiler | `break` / `continue` outside a loop |
| E301 | runtime | undefined name, or assignment to an undeclared name |
| E302 | runtime | type mismatch (arithmetic, comparison, indexing, iteration) |
| E303 | runtime | division or modulo by zero |
| E304 | runtime | wrong number of arguments |
| E305 | runtime | calling something that is not a function |
| E306 | runtime | list/string index out of range, or a non-numeric index |
| E307 | runtime | map key or module member does not exist |
| E308 | runtime | assignment into something that cannot hold items |
| E309 | runtime | an error raised by the program (`raise`) |
| E310 | runtime | recursion too deep, or a loop that ran too long |
| E401 | file | file missing, unreadable, not a file, OS refused |
| E402 | network | host unreachable, DNS failure, TLS failure |
| E403 | system | a system call inside a builtin failed |
| E404 | data | invalid JSON |
| E405 | sandbox | a path outside the sandbox root |
| E406 | sandbox | `os.run()` used without `--allow-shell` |
| E156 | type error | a string and a number where one type is required |
| E170 | module | an import cycle (a imports b imports a) |
| E171 | module | two functions with the same name, possibly from different modules |
| E172 | module | an imported module was not found on the search path |
| E173 | module | `shamil { x } from "m"` where `m` does not export `x` |
| E501 | native | the native compiler does not implement this feature yet |
| E502 | native | more than 6 parameters, which the native calling convention allows |
| E503 | native | more than 256 local variables in one function |
| E504 | native | the 16 MB heap is full (raised at run time, in the binary) |
| E999 | internal | a bug in the interpreter (also: program ran 50M steps) |

The stage word in the box comes from this table, so an unknown code prints
`ERROR` instead of a stage name.

### 9.3 `try` / `catch`

`try` catches **runtime and library** errors and everything `raise` produces. It
does **not** catch lexer, parser or compiler errors — those happen before the
program runs, so a syntax error is always fatal.

The caught value is a map with at least `message`, `code` and `line`. It is bound
to the name you give and is scoped to the catch block.

```
try {
    <statements>
} catch err {
    <statements>
}
```

```el
try {
    print 10 / 0
} catch err {
    print err.code, "-", err.message
}
```

Output:

```text
E303 - Division by zero.
```

`raise` takes a string or a map. A map is passed to the catcher unchanged, so
you can attach your own fields:

```el
def withdraw(balance, amount) {
    if amount > balance {
        raise {"message": "not enough money", "code": "BANK01", "short": amount - balance}
    }
    return balance - amount
}

try {
    print withdraw(100, 500)
} catch err {
    print err.code, "-", err.message, "- short by", err.short
}
```

Output:

```text
BANK01 - not enough money - short by 400
```

`raise "text"` produces `code: "E309"`. An uncaught `raise` ends the program with
exit code 1 and an E309 box.

Rules and limits:

- `try` needs a `catch` (parse error otherwise); `catch` may omit the name.
- Catching continues at the statement after the `try`/`catch`.
- `return`, `break` and `continue` work from inside `try` and `catch`.
- Nested `try` blocks re-raise correctly; the innermost matching handler wins.
- There is no `finally` and no typed catch — one handler catches everything.
- The library's `error("message")` builtin also raises (code E209, which is not
  in the table above, so its box shows `ERROR` instead of a stage word — see
  section 14.4). Prefer `raise`.

---

## 10. Standard library — complete reference

121 functions. Global builtins are called bare; module functions are called with
a dot: `time.now()`, `file.read(path)`, `http.get(url)`.

Calling a module itself (`time()`) is E305; calling a member that does not exist
(`time.noww()`) is E307 with a "did you mean" hint.

### 10.1 Global builtins (45)

#### Basics

| signature | returns | notes |
|---|---|---|
| `len(v)` | number | length of a string, list or map; else E302 |
| `str(v)` | string | the printed form of any value |
| `num(v)` | number | parses a string (`" 42 "`, `"3.5"`, `"1,234"` ok); else E302 |
| `num_or(v, fallback)` | number or fallback | `num()` that never raises |
| `bool(v)` | yes/no | truthiness |
| `type(v)` | string | see the type table |
| `copy(v)` | same type | deep copy; mutations do not alias |
| `input(prompt="")` | string | one line from stdin, without the newline |
| `error(message)` | — | raises; code E209 |
| `exit(code=0)` | — | ends the program with that exit code |

#### Numbers

| signature | notes |
|---|---|
| `abs(v)` | absolute value |
| `min(a, b, ...)` or `min(list)` | smallest; empty list is E302 |
| `max(a, b, ...)` or `max(list)` | largest |
| `sum(list)` | total of a list of numbers |
| `floor(v)` / `ceil(v)` | integer |
| `round(v, digits=0)` | `digits=0` returns an integer |
| `num_fmt(v, decimals=2)` | `"1,234.50"` — international grouping |
| `money(v, symbol="₹")` | `"₹12,34,567.50"` — Indian grouping, 2 decimals |
| `range(n)` / `range(a, b)` / `range(a, b, step)` | a list of numbers |

#### Strings

| signature | notes |
|---|---|
| `upper(s)` `lower(s)` | case |
| `trim(s, chars=" ")` | strip both ends |
| `split(s, sep=None)` | list; `sep=None` splits on any whitespace |
| `join(list, sep=" ")` | string |
| `replace(s, old, new)` | all occurrences |
| `contains(haystack, needle)` | works on string, list and map |
| `index_of(haystack, needle)` | position or `-1` |
| `substr(s, start, length=None)` | negative `start` counts from the end |
| `starts_with(s, prefix)` `ends_with(s, suffix)` | yes/no |
| `repeat(s, times)` | string |
| `pad_left(s, width, fill=" ")` `pad_right(s, width, fill=" ")` | align columns |
| `chr(n)` `ord(s)` | code point conversion |

#### Lists and maps

| signature | notes |
|---|---|
| `push(list, value, ...)` | appends one or more, returns the list |
| `pop(list, index=-1)` | removes and returns |
| `sort(list)` | **new** sorted list; all numbers or all strings |
| `reverse(list)` | new list (also reverses a string) |
| `slice(seq, start, end=None)` | list or string |
| `keys(map)` | list of keys, insertion order |
| `values(map)` | list of values |
| `has(map, key)` | also works on a list (membership) and a string (substring) |
| `get(map, key, default=nothing)` | never raises on a missing key |

### 10.2 `time` (16)

| signature | notes |
|---|---|
| `time.now()` | seconds since 1970, as a number |
| `time.clock()` | monotonic counter for timing |
| `time.elapsed(start)` | seconds since a `clock()` reading, 3 decimals |
| `time.sleep(seconds)` | float; negative is E302 |
| `time.today()` | `"2026-12-15"` |
| `time.stamp()` | `"2026-12-15 17:05:09"` |
| `time.date(fmt="%Y-%m-%d")` | `strftime` on now |
| `time.time_str(fmt="%H:%M:%S")` | clock time |
| `time.format(epoch, fmt="%Y-%m-%d %H:%M:%S")` | format a timestamp |
| `time.year()` `month()` `day()` `hour()` `minute()` `second()` | numbers |
| `time.weekday()` | 1 = Monday … 7 = Sunday |

### 10.3 `os` (12)

| signature | notes |
|---|---|
| `os.args()` | list of the values after the script name |
| `os.env(name, default=nothing)` | environment variable |
| `os.set_env(name, value)` | sets one for this process |
| `os.cwd()` | working directory |
| `os.chdir(path)` | sandbox-checked; returns the new directory |
| `os.home()` | the sandbox root (the real home with `--no-sandbox`) |
| `os.platform()` | `"linux"`, `"darwin"`, `"windows"` |
| `os.is_termux()` | yes/no |
| `os.prefix()` | `$PREFIX` or `""` |
| `os.which(name)` | full path of an executable or `nothing` |
| `os.run(command, timeout=60)` | needs `--allow-shell`, else E406; returns `{status, out, err}` and never raises on a non-zero status |
| `os.exit(code=0)` | ends the program |

### 10.4 `file` (19)

Every path is sandbox-checked (section 11). All of these can raise E401.

| signature | notes |
|---|---|
| `file.read(path)` | whole file as a string |
| `file.lines(path)` | list of lines without newlines |
| `file.write(path, text)` | creates parent folders, overwrites, returns the path |
| `file.append(path, text)` | appends |
| `file.exists(path)` `file.is_file(path)` `file.is_dir(path)` | yes/no |
| `file.remove(path)` | file or folder (folders are removed recursively) |
| `file.mkdir(path)` | creates parents, no error if it exists |
| `file.listdir(path=".")` | sorted list of names |
| `file.size(path)` | bytes |
| `file.copy(src, dst)` `file.move(src, dst)` | returns the destination |
| `file.join(a, b, ...)` | joins path parts |
| `file.basename(p)` `file.dirname(p)` `file.ext(p)` | path pieces |
| `file.read_json(path)` | map/list; E404 if the text is not JSON |
| `file.write_json(path, value, pretty=True)` | writes JSON, returns the path |

### 10.5 `math` (18)

`sqrt pow sin cos tan log(v, base=None) log10 exp pi() e() random() random_int(low, high) pick(list) clamp(v, low, high) round_to(v, step) floor ceil round(v, digits=0)`

`math.sqrt` of a negative number is E302; `math.log` of a value ≤ 0 is E302.
`math.pi()` and `math.e()` are functions, not values.

### 10.6 `json` (3)

| signature | notes |
|---|---|
| `json.parse(text)` | map/list/number/string; E404 on bad JSON |
| `json.stringify(value, pretty=False)` | text; `pretty=yes` indents 2 spaces |
| `json.keys(value)` | keys of a map, else `[]` |

Round trip: `json.parse(json.stringify(v))` equals `v` for numbers, strings,
yes/no, nothing, lists and string-keyed maps.

### 10.7 `http` (8)

Every call returns a map:

```
{ ok: yes|no, status: 200, body: "...", headers: {...}, url: "..." }
```

A non-2xx status is **data**, not an error: `ok` is `no` and the program keeps
going. Only a network failure raises (E402). `http.safe_get()` turns even that
into `{ok: no, status: 0, body: "", error: "..."}`.

| signature | notes |
|---|---|
| `http.get(url, headers=nothing, timeout=15)` | |
| `http.post(url, body=nothing, headers=nothing, timeout=15)` | a map body is sent as JSON |
| `http.put(...)` `http.delete(url, ...)` | |
| `http.request(method, url, body, headers, timeout)` | any method |
| `http.safe_get(url, headers, timeout)` | never raises |
| `http.get_json(url, ...)` | the same map plus `data` = parsed JSON; E404 if the body is not JSON |
| `http.download(url, path, timeout=60)` | writes the body; returns `{ok, path, size}` |

A URL without a scheme gets `https://` prepended. Requests send
`User-Agent: Errorlang/1.0`. HTTPS needs working CA certificates (on Termux:
`pkg install ca-certificates`).

```el-net
let reply = http.safe_get("https://api.github.com/zen")
if reply.ok {
    print reply.status, reply.body
} else {
    print "offline or refused:", get(reply, "error", "status " + str(reply.status))
}
```

---

## 11. Security model

### 11.1 The file sandbox

**On by default for every run.** A script may only touch one folder: its
sandbox root.

- Running `errorlang path/to/tool.el` → root is `path/to/` (the script's folder).
- `--sandbox DIR` → root is `DIR`.
- `-e` code and the REPL → root is the current directory.
- `--no-sandbox` → no restriction.

Within the sandbox:

| path | resolves to |
|---|---|
| `"note.txt"` | `ROOT/note.txt` |
| `"sub/note.txt"` | `ROOT/sub/note.txt` |
| `"~/note.txt"` | `ROOT/note.txt` |
| `os.home()` | `ROOT` |
| an absolute path inside ROOT | allowed |
| `"../../etc/passwd"` | **E405** |
| `"/etc/passwd"` | **E405** |
| a symlink pointing outside ROOT | **E405** |

The check resolves symlinks (`realpath`) before comparing, so it cannot be
talked out of the root. Applies to every `file.*` function, `os.chdir` and
`http.download`.

```el-sandbox
print file.write("note.txt", "hello")
print file.read("note.txt")
print file.read("../../etc/passwd")
```

Output (with the sandbox on, from a folder):

```text
/…/note.txt
hello
```

…and the third line stops the program with E405. (The first two lines are shown
first because output is unbuffered.)

### 11.2 The shell

`os.run()` raises E406 unless the program was started with `--allow-shell`. When
allowed it runs a command through the system shell and returns
`{status, out, err}` — a non-zero exit status is data, not an error. A timeout
returns `status: -1`.

```el-shell
let r = os.run("echo hi")
print r.status, trim(r.out)
```

Output (with `--allow-shell`):

```text
0 hi
```

### 11.3 What the sandbox does not cover

- **Network destinations.** `http.*` can reach any host. There is no domain
  allowlist.
- **Environment variables.** `os.env()` reads the real environment, including
  anything secret in it.
- **CPU and memory.** There is a 50-million-instruction budget per run (E999)
  and a recursion cap, but no memory limit.
- **`--allow-shell` is a full escape.** With it, a script can do anything the
  user can.

### 11.4 Recommended posture

Run untrusted `.el` files with the defaults (sandbox on, shell off). Never pass
`--allow-shell` to a file you did not write.
---

## 12. How it compiles and runs

> **The pipeline below is the bootstrap interpreter's.** The compiler's own
> pipeline is `lexer → parser → native → asm → elf` and is described in §I.5;
> §I.5b documents the encoder and §I.5c how a runtime error finds its line.

### 12.1 The pipeline

```
source .el
   │
   ├─ Lexer      (lexer.py, tokens.py)      chars  → [Token]           E0xx
   ├─ Parser     (parser.py, ast_nodes.py)  tokens → AST (dataclasses)  E1xx
   ├─ Compiler   (compiler.py, bytecode.py) AST    → Proto (bytecode)   E2xx
   └─ VM         (vm.py)                    Proto  → execution         E3xx/E4xx
```

or, with `--fast`, the last two steps are replaced by:

```
   ├─ Codegen    (codegen.py, runtime.py)   AST    → Python source
   └─ CPython    (fast.py)                  source → execution         E3xx/E4xx
```

The first three stages are shared. `main.py` is the loader and CLI.

### 12.2 Lexer

Single pass, one character at a time, tracking `line` and `col` on every
character so a token always knows exactly where it started. It emits a final
`EOF` token so the parser has a clean stop. Comments are skipped; whitespace is
skipped; numbers, strings and names are scanned by their own small loops; two
character operators are matched before one character operators.

### 12.3 Parser

Hand-written recursive descent, one method per grammar rule (section 4).
Precedence is encoded by which rule calls which — there is no precedence table to
disagree with the grammar. It produces plain dataclasses (`ast_nodes.py`) with no
behaviour attached.

### 12.4 Compiler

One pass over the AST producing a `Proto` per function:

```
Proto: name, arity, code[ints], lines[], cols[], constants[], slot_count,
       upvalues[(is_local, index)], filename
```

Key decisions:

- **Locals are numbered slots**, not dictionary entries. Slot `i` of a frame is
  one variable; reading is a list index. Parameters take slots `0..n-1`.
- **Scopes reuse slots.** Leaving a block frees its slots for the next block.
- **A captured slot is reserved forever.** If a closure captured local slot `i`,
  that slot is never handed to another local, so a closure can never silently
  observe a different variable.
- **Closures capture by index** (`upvalues`), the way Lua and clox do: a
  `CLOSURE` instruction carries the prototype, and for each upvalue either
  "take slot `i` of my frame" or "take upvalue `i` of my enclosing closure".
- **Control flow is jumps.** `if` is `JUMP_IF_FALSE`, `while` is a backwards
  `LOOP`, `and`/`or` are `JUMP_IF_FALSE_KEEP` / `JUMP_IF_TRUE_KEEP` so the
  operand value survives the branch.
- **`loop i from a to b` is desugared** into: store `a` in the loop slot, store
  `b` in a hidden slot, compute `step = 1 if i <= b else -1`, then a `while` over
  `(i - b) * step < 0`, incrementing by `step`. This is why the end is exclusive
  and why it counts down automatically.
- **`try` uses a handler stack.** `TRY <addr>` records the frame, the address of
  the catch body and the stack height; `END_TRY` pops it; an error unwinds to the
  nearest handler. `return`, `break` and `continue` emit `END_TRY` for every
  handler they jump out of, so the handler stack cannot leak.
- **No optimisation pass.** Dead code after a `return` is still emitted, and
  constants are deduplicated but nothing else is folded.

### 12.5 The instruction set

Stack machine. `code` is a flat list of ints; operands follow their opcode.

| op | operands | effect |
|---|---|---|
| `CONST c` | const index | push constant |
| `NONE` `TRUE` `FALSE` | — | push the literal |
| `POP` | — | discard top |
| `GET_LOCAL s` / `SET_LOCAL s` | slot | push slot / store into slot |
| `GET_GLOBAL c` / `DEFINE_GLOBAL c` / `SET_GLOBAL c` | name const | read / create / assign a global |
| `GET_UPVAL i` / `SET_UPVAL i` | upvalue | read / assign a captured variable |
| `ADD SUB MUL DIV MOD NEG NOT` | — | binary and unary operators |
| `EQ NE LT GT LE GE` | — | comparisons |
| `PRINT n` | count | pop `n` values, print joined by spaces |
| `JUMP a` / `LOOP a` | target | unconditional jump |
| `JUMP_IF_FALSE a` | target | pop, jump when falsy |
| `JUMP_IF_TRUE_KEEP a` / `JUMP_IF_FALSE_KEEP a` | target | jump keeping the value (and/or) |
| `CALL n` | argc | call the value below the `n` arguments |
| `CLOSURE p` | proto const | build a closure, capturing upvalues |
| `RETURN` | — | pop the return value, leave the frame |
| `BUILD_LIST n` / `BUILD_MAP n` | count | pop `n` (or `2n`) values, push the container |
| `GET_INDEX` / `SET_INDEX` | — | `obj[key]` read / write |
| `GET_PROP c` / `SET_PROP c` | name const | `obj.field` read / write |
| `ITER_INIT` / `ITER_NEXT a` | target | start iteration / next item or jump out |
| `TRY a` / `END_TRY` / `RAISE` | target | error handling |
| `HALT` | — | end of the main function |

`--bytecode` prints this. A real dump of

```el-dump
let n = 3
def twice(x) { return x * 2 }
print twice(n)
```

```text
== <main> (arity 0, slots 0, constants 4) ==
  const 0   3
  const 1   'n'
  const 2   <proto twice/1>
  const 3   'twice'
     0  L1    CONST              0   ; 3
     2  L1    DEFINE_GLOBAL      1   ; n
     4  L2    CLOSURE            2   ; twice
     6  L2    DEFINE_GLOBAL      3   ; twice
     8  L3    GET_GLOBAL         3   ; twice
    10  L3    GET_GLOBAL         1   ; n
    12  L3    CALL               1
    14  L3    PRINT              1
    16  L0    HALT

== twice (arity 1, slots 1, constants 1) ==
  const 0   2
     0  L2    GET_LOCAL          0
     2  L2    CONST              0   ; 2
     4  L2    MUL
     5  L2    RETURN
     6  L2    NONE
     7  L2    RETURN
```

Note `slots 0` for `<main>`: top-level names are globals, not slots. Note also
the unreachable `NONE`/`RETURN` after the explicit `RETURN` — the compiler emits
an implicit return at the end of every function and does not remove dead code.

### 12.6 The VM

- One `list` holds the operand stack for all frames; each `Frame` owns its own
  `slots` list (sized from `proto.slot_count`), its `ip`, and its `Closure`.
- Dispatch is an `if/elif` chain over integer opcodes inside a `while True`.
  Integer arithmetic, `int` comparison and local access have fast paths that
  never call a helper; everything else falls through to a method.
- Function calls push a frame; `RETURN` pops it and pushes the value on the
  caller's stack. Native (Python) builtins are called directly.
- Runtime errors are `ELRuntimeError` carrying code, message, hint, line, column
  and the call stack. With a handler on the stack the VM restores the frame
  depth, truncates the operand stack to the recorded height and pushes the error
  map at the catch address; without one it leaves `run()` and becomes an
  `ErrorReport` that `main.py` renders.
- Guards: at most 2000 frames (E310), 50,000,000 loop steps (E999).

### 12.7 The fast engine

`codegen.py` walks the same AST and emits Python source; `fast.py` compiles and
executes it.

- Each `let` gets a **unique Python name** (`v_total_4`), so block scoping is
  preserved even though Python locals are function-scoped.
- A name assigned inside a nested function is declared `nonlocal`; a top-level
  name assigned inside a function is declared `global`. The analysis is a scope
  stack in the generator, not a separate pass.
- **Every operator goes through a helper** in `runtime.py` (`_add`, `_div`,
  `_lt`, `_get_index`, `_call`, …) so both engines agree on string concatenation,
  exact division, map key coercion, error codes and messages.
- Builtin names known at generation time compile to `_G["push"]`; unknown names
  compile to `_get_global(_G, "name")`, which raises E301 with a hint.
- Blocks become Python `if`/`while`/`for`; `loop i from a to b` becomes
  `for i in _loop_range(a, b)`, which is why `continue` behaves correctly.
- Errors: helpers raise `RuntimeFault`; the driver walks the Python traceback,
  maps each generated line back to the `.el` line and column through the
  generator's line table, and builds the same `ErrorReport` — box, caret and
  call stack included.

`--python` shows the output. For the same three-line program:

```text
v_n_1 = 3
def v_twice_3(v_x_4):
    return _mul(v_x_4, 2)
    return None
_print_values(_call(v_twice_3, [v_n_1]))
```

The generated code is deliberately plain: no constant folding, no inlining, and
the implicit `return None` is emitted even after an explicit `return`.

### 12.8 Choosing an engine

| | VM (default) | `--fast` |
|---|---|---|
| speed | baseline | 2–6× faster |
| error line and column | exact | exact (mapped from the traceback) |
| call stack in the box | yes | yes |
| `--bytecode` | yes | n/a |
| recursion depth | ~2000 calls | ~400 calls |
| REPL | yes | the REPL always uses the VM |
| trust | reference semantics | same semantics, verified by the shared suite |

Rule of thumb: develop and debug on the VM, ship with `--fast`.

---

## 13. Performance — exact numbers

### 13.1 Method

Three programs, each run three times, fastest kept, on the same machine
(Debian container, CPython 3.12, x86-64, no JIT, single thread). Python's own
startup and the interpreter's imports are measured separately and **subtracted**,
so the numbers are the cost of the program, not of loading Python. `old` is
Errorlang v0.2, the tree-walking interpreter this version replaced.

| program | work done | VM | `--fast` | v0.2 (tree-walk) | fast vs v0.2 |
|---|---|---|---|---|---|
| `fib.el` | `fib(22)` = 57,313 calls | 0.264 s | **0.045 s** | 0.259 s | **5.7×** |
| `loop.el` | 200,000 iterations of 3 ops | 1.231 s | **0.112 s** | 0.341 s | **3.1×** |
| `strings.el` | 20,000 concatenations + join | 0.170 s | **0.021 s** | 0.058 s | **2.8×** |

Startup overhead measured separately: **68 ms** for both engines (58–68 ms
across runs); bare `python3 -c pass` is 7 ms. Run-to-run variance is about ±10%,
so treat 5.7× as "5–6×" and 3.1× as "3×". An earlier run of the same suite on the
same machine gave 5.2× / 3.1× / 2.1×.

Reproduce it:

```bash
python3 bench/bench.py --old ../v0.2/main.py
```

### 13.2 Derived rates

From `loop.el` (200,000 iterations, roughly 12 VM instructions each): the VM
executes about **2 million instructions per second**, i.e. ~500 ns per
instruction. The fast engine does the same loop in 0.112 s, about **1.8 million
iterations per second**.

### 13.3 Why the VM is not faster than the old tree-walker

A bytecode VM is the right architecture for a compiled host, but here the
dispatch loop is itself Python: each instruction costs an `if/elif` chain of
integer comparisons, a list append or pop, and an index. That is ~0.5 µs. A
tree-walker executes fewer "steps" per source operation but each step is a
Python function call doing several things at once. The two come out roughly
equal — measured, not assumed. The VM is still the default because it gives
exact positions, a disassembler and a clean `try` implementation.

### 13.4 Why nothing here is C-speed

Python is the host language: every Errorlang operation is ultimately interpreted
by CPython, which is 30–100× slower than compiled C for tight numeric loops.
`--fast` gets you to CPython speed (that is what the 2–6× is), not beyond it. To
approach C you would keep the compiler and rewrite the VM in C — the bytecode
format in section 12.5 is already the interface that rewrite would consume.

### 13.5 Where time actually goes

| cost | size | note |
|---|---|---|
| Python startup | 7 ms | unavoidable |
| importing the standard library | ~60 ms | 121 builtins built at import |
| your program | the table above | |

For a script that runs in 20 ms, startup dominates: a 40 ms tool spends two
thirds of its time starting. That is the price of a Python host, and the reason
`--fast` matters for loops but not for short scripts.

---

## 14. Known differences and warts (read this before debugging)

### 14.1 Recursion depth

The VM allows ~2000 nested calls; the fast engine ~400 (it spends two Python
frames per Errorlang call, and CPython's own limit is 1000). Both raise E310, but
at different depths. A program that recurses 1000 deep works on the VM and fails
with `--fast`. Write loops instead of deep recursion if both engines must run it.

### 14.2 Two implementations, one suite

`--fast` is a second implementation, not a compiler for the VM. A new language
feature must be added to `compiler.py`/`vm.py` **and** `codegen.py`/`runtime.py`.
The 143-case suite runs against both and is what keeps them identical. If you
change the language, run both:

```bash
python3 tests/run_tests.py
python3 tests/run_tests.py --fast
```

### 14.3 The REPL is VM-only

`errorlang` with no arguments always uses the bytecode VM; `--fast` does not
affect it. Definitions persist between lines, and input is accumulated until the
braces balance.

### 14.4 Two cosmetic defects in v1.0.0

Both are messages, not behaviour — do not design around them, but do not be
surprised by them:

1. `error("message")` raises code **E209**, which is not in the error table, so
   its box shows `E209 · ERROR` instead of a stage word. Use `raise` instead,
   which gives `E309 · RUNTIME ERROR`.
2. `input()` at end of input raises **E303** (the divide-by-zero code) with the
   message "There is no more input to read." The message is right; the code is
   borrowed. Catch it with `try`/`catch` if a script may run without a terminal.

### 14.5 Native binary vs interpreter — the divergences

| behaviour | native binary | interpreter |
|---|---|---|
| `haan` / `nahi` printed | `1` / `0` | `yes` / `no` |
| `str(haan)` | `"1"` | `"yes"` |
| `7 / 2` | `3` (integer division) | `3.5` |
| `len("سلام")` | `8` (bytes) | `4` (characters) |
| `1 == "1"` | `0` | `no` (same answer, different spelling) |
| string + number | **E156 at compile time** | concatenates |
| integer overflow | wraps silently | Python bignum |
| heap | 16 MB, then E504 | Python's allocator |

Everything else — arithmetic on integers, control flow, functions, recursion,
printing, string concatenation, `==` on two strings — is identical, and the
shared test cases prove it.

### 14.6 Fractional `loop` bounds diverge

`loop i from 0.5 to 3` keeps the fractions on the VM (`0.5 1.5 2.5`) but
truncates to whole numbers with `--fast` (`0 1 2`). Use whole-number bounds if
both engines must agree.

### 14.6 Deliberate limitations

- No `import`, no classes, no `finally`, no typed catch, no generators, no
  comprehensions, no decorators, no `with`, no `async`.
- One file per program.
- Strings are single-line and have no interpolation.
- Numbers have no exponent, hex, octal or binary literals.
- Maps are string-keyed only.

---

## 15. Writing correct Errorlang — pitfalls

These are the mistakes that produce working-looking code that fails. Each row is
a real failure mode, not a hypothetical.

| # | wrong | right | why |
|---|---|---|---|
| 1 | `def f(x):` | `def f(x) {` | blocks use braces; a colon is a parse error (E101) |
| 2 | `let x = 1;` | `let x = 1` | no semicolons; `;` is E001 |
| 3 | `x = 1` (no `let`) | `let x = 1` | assignment to an undeclared name is E301 |
| 4 | `let a = 1`<br>`+ 2` | `let a = 1 + 2` | a line starting with `+` continues the previous statement |
| 5 | `print "a" "b"` | `print "a", "b"` | separate arguments with commas |
| 6 | `print "total: " 5` | `print "total: " + str(5)` | no implicit concatenation in `print` |
| 7 | `"5" - 1` | `num("5") - 1` | `-` needs numbers; only `+` concatenates |
| 8 | `m[1]` expecting a separate entry from `m["1"]` | pick one | map keys are coerced to strings |
| 9 | `if count { }` where `count` is `[]` | `if len(count) > 0 { }` | an empty list is false |
| 10 | `if x = 5 { }` | `if x == 5 { }` | `=` is assignment; the parser hints at `==` |
| 11 | `loop i from 0 to len(xs)` expecting the last item | `loop i from 0 to len(xs)` **is** correct for a 0-based list | the end is exclusive, matching `len` |
| 12 | `for k, v in m` | `for k in m { print k, m[k] }` | `for` binds one name |
| 13 | `for x in xs { remove(xs, x) }` | iterate over `copy(xs)` | mutation during iteration is undefined |
| 14 | `let s = sort(xs)` then expecting `xs` sorted | `sort` returns a new list | `push`/`pop` mutate; `sort`/`reverse`/`slice` do not |
| 15 | `has(list, 3)` for "does it contain" | correct — `has` works on lists | but on a string it means substring |
| 16 | `num(input("n> "))` | `num_or(input("n> "), 0)` | `num` raises on bad input |
| 17 | calling a function declared later at top level | declare before use | no hoisting; only *inside* a function body may a later sibling be called |
| 18 | `m.missing` | `get(m, "missing", default)` | a missing key raises E307, it does not give `nothing` |
| 19 | `xs[10]` on a short list | check `len` first | out of range is E306, not `nothing` |
| 20 | `print "a\nb"` split across lines | keep it on one line | strings cannot span lines |
| 21 | `1e9` | `1000000000` | no exponent notation |
| 22 | `.5` | `0.5` | a number must start with a digit |
| 23 | `"total: {x}"` | `"total: " + str(x)` | no interpolation |
| 24 | relying on `try` to catch a typo'd keyword | — | syntax errors are fatal; `try` only catches runtime errors |
| 25 | `catch err { }` then using `err` after the block | keep the value in a variable declared outside | the catch name is scoped to the block |
| 26 | `os.run("ls")` | `os.run("ls")` **with** `--allow-shell` | the shell is off by default (E406) |
| 27 | `file.read("data.txt")` expecting the cwd | it is relative to the **script's folder** | the sandbox root is the script folder |
| 28 | `file.read("/etc/hosts")` | copy it inside the sandbox, or `--no-sandbox` | absolute paths outside the root are E405 |
| 29 | `os.home()` expecting `$HOME` | it is the sandbox root | by design |
| 30 | `x += 1` where `x` is `f()` | store it first | compound assignment evaluates the target twice |
| 31 | `-7 % 3` expecting `-1` | it is `2` | Python's modulo takes the divisor's sign |
| 32 | `print 0.1 + 0.2` expecting `0.3` | it prints `0.3` | but it *is* 0.30000000000000004; use `round` for money |
| 33 | `let t = 0`<br>`loop i from 0 to n { t = t + i }` with `n` a float | use integers | bounds are truncated to int for the loop |
| 34 | mixing `yes`/`True` and `no`/`False` in one file | pick one | both work, but consistency avoids confusion |
| 35 | `print` with no newline control | `print` always ends the line | build a string and print once if you need one line |
| 36 | `m.yes`, `m.no`, `m.if` | `m["yes"]`, `m["no"]`, `m["if"]` | `.field` needs a plain name; keywords are not names |
| 37 | `m.error` on a map whose key is `error` | fine — `error` is not a keyword | only the reserved words in section 3.7 are barred |
| 38 | `print` inside a loop expecting a spinner | nothing is buffered | output is line-buffered per `print` |
| 39 | assigning to the loop variable inside `loop` | leave it alone | it changes the exit test and can end the loop early |
| 40 | `loop i from 0.5 to 3` | whole-number bounds | fractions behave differently on the two engines (14.5) |

### 15.1 Money arithmetic

Floats lose paise. For money, keep amounts as paise (integers) or round at every
step:

```el
def gst(paise) { return round(paise * 18 / 100) }
let subtotal = 134550          // ₹1,345.50 in paise
let tax = gst(subtotal)
print money((subtotal + tax) / 100)
```

Output:

```text
₹1,587.69
```

### 15.2 Reading user input safely

```el-fragment
let raw = trim(input("amount> "))
let amount = num_or(raw, nothing)
if amount == nothing {
    print "that is not a number"
} else {
    print "you entered", money(amount)
}
```

### 15.3 The shape of a tool

Almost every Errorlang tool is this, and `examples/banking.el` is a worked
example of it:

```el-fragment
// 1. locate state inside the sandbox
let data_path = file.join(os.home(), "state.json")

// 2. load with a default
def load() {
    if not file.exists(data_path) { return {"items": []} }
    return file.read_json(data_path)
}

// 3. change it in small functions that return a result map
def add_item(state, name) {
    if trim(name) == "" { return {"ok": no, "error": "a name is needed"} }
    push(state.items, {"name": name, "at": time.stamp()})
    return {"ok": yes}
}

// 4. save, print a menu, loop until the user quits
```

Use the `{"ok": yes/no, "error": "..."}` result map for expected failures and
`raise` for the unexpected. That keeps the happy path linear and still lets a
caller tell "the user typed a bad amount" from "the file is gone".

---

## 16. Verifying Errorlang you have written

In order of cost:

1. **Compile only.** `errorlang --check file.el` — catches every lexical, parse
   and compile error without running anything. Prints `ok: file.el` or the box.
2. **Run it.** `errorlang file.el`. Any error prints the box with line, column,
   caret and stack.
3. **Run it on both engines.** `errorlang file.el` and `errorlang --fast file.el`
   must produce identical output. If they differ, you have found a divergence —
   report it rather than working around it.
4. **Read the machine.** `errorlang --bytecode file.el` shows what the VM will
   execute; `errorlang --python file.el` shows the Python the fast engine will
   run. Both are how you confirm that a construct desugars the way you think.
5. **Feed it fixed input.** Programs that call `input()` can be tested by piping:
   `printf '1\nAsha\n8\n' | errorlang examples/banking.el`.
6. **Run the suite** after any change to the interpreter:
   `python3 tests/run_tests.py` and `python3 tests/run_tests.py --fast`. 143 cases
   each, all through the real CLI.

What the suite covers: every operator and coercion; both keyword sets; closures,
shared upvalues and block shadowing; all seven libraries; `try`/`catch`/`raise`
including nested and in-function; the sandbox (inside, `..`, absolute, symlink);
file round-trips; every CLI flag; stdin and script arguments; and one case per
error code that must fail.

---

## 17. What does not exist — do not invent it

If you are asked for any of these, say it is not in Errorlang and offer the
workaround.

| asked for | status | workaround |
|---|---|---|
| `import` / multiple files | **yes, in the compiler** (`shamil`, §I.4) | the interpreter has no import; the native compiler does |
| classes / objects | no | maps plus functions; a map of functions is a namespace |
| `finally` | no | repeat cleanup after the `try` block |
| typed catch (`catch E302`) | no | inspect `err.code` inside the handler |
| list/dict comprehensions | no | build with a loop and `push` |
| generators / `yield` | no | return a list |
| `with` / context managers | no | call open/close helpers yourself |
| string interpolation / f-strings | no | `+` and `str()` |
| multi-line strings, heredocs | no | `join(list, "\n")` |
| exponent / hex / binary literals | no | decimal digits |
| `switch` / `match` | no | `if` / `elif` chain |
| `%` string formatting | no | `num_fmt`, `money`, `pad_left`, `pad_right` |
| ternary `a if c else b` | no | `if` statement, or `c and a or b` (careful when `a` is falsy) |
| slices with a step (`xs[::2]`) | no | `slice(xs, a, b)`, or a loop |
| `None`-safe navigation (`a?.b`) | no | `has(m, "b")` then `m.b` |
| integer division operator `//` | no | `floor(a / b)` |
| bit operations (`&`, `|`, `^`, `<<`) | no | arithmetic only |
| variadic user functions (`...args`) | no | pass a list |
| default parameter values | no | check for `nothing` inside the function |
| `assert` | no | `if not cond { raise "..." }` |
| threading / async | no | sequential only |
| regex | no | `contains`, `starts_with`, `ends_with`, `split`, `replace` |
| a package manager / modules | **yes** (`errorlang lib`, §I.4) | install, pack, list, remove; no version constraints yet |

---

## 18. Appendix

### 18.1 File map

```
main.py         CLI, loader, REPL
tokens.py       TokenType enum, keyword table
lexer.py        chars → tokens                    E0xx
ast_nodes.py    AST dataclasses
parser.py       tokens → AST                      E1xx
compiler.py     AST → Proto (slots, upvalues)     E2xx
bytecode.py     Op enum, Proto, disassembler
vm.py           stack machine, frames, handlers   E3xx
codegen.py      AST → Python source
runtime.py      operator helpers for the fast engine
fast.py         runs generated Python, maps errors back
values.py       what a value is, how it prints
sandbox.py      the one-folder rule               E405
errors.py       ErrorReport, the box, the stack
stdlib/         core, time_mod, os_mod, file_mod, math_mod, json_mod, http_mod
examples/       hello, calculator, banking, billing, http, files_time,
                try_catch, python_style
tests/          run_tests.py — 143 cases, both engines
bench/          fib.el, loop.el, strings.el, bench.py
install.sh      Termux / Linux / macOS installer
errorlang       launcher (bash)      errorlang.bat  launcher (Windows)
```

### 18.2 Counts (v2.2)

| item | count |
|---|---|
| global builtins (interpreter) | 45 |
| module functions (interpreter) | 76 — time 16, os 12, file 19, math 18, json 3, http 8 |
| library functions in total (interpreter) | 121 |
| functions that compile to native code | strings, integers, control flow, functions, imports, `len`, `str` (see §I.0) |
| shipped native libraries | 3 — `mathx` 18, `money` 9, `rand` 3 = 30 functions |
| error codes | 42 |
| bytecode instructions (interpreter) | 46 |
| x86-64 instruction forms (encoder) | one method per form, listed in §I.5b |
| native test cases | 68 |
| interpreter test cases | 143 (VM) + 143 (codegen) = 286 |
| lines of Python | ~7800 |

### 18.3 Ten lines that compile to a native binary

```el-native
maan_lo x = 5                               # declare
kaam f(a) { wapis_do a * 2 }                # function
likho f(x), "ok"                            # output
agar x > 3 { likho "bara" } warna { likho "chhota" }
ginti i se 0 tak 3 { likho i }              # 0 1 2
jab_tak x > 0 { x se 1 nikaalo }            # natural language
x ma 1 add karo                             # natural language
kaam greet(s : string) : string { wapis_do "salam " + s }
likho greet("duniya"), len(greet("duniya"))
```

then: `errorlang build app.el && ./app` — build once, run forever.

### 18.4 Ten lines that need the interpreter (`--vm`)

```el-fragment
let items = [1, 2, 3]                       # lists
for item in items { print item }
let m = {"a": 1}                            # maps
push(items, 4)                              # list mutation
try { print 1 / 0 } catch e { print e.code } # error handling
raise {"message": "stop", "code": "X1"}     # your own error
file.write_json("state.json", {"n": 1})     # files (sandboxed)
let r = http.safe_get("https://example.com") # network
print time.stamp()                          # clock
print money(1234567.5)                      # ₹12,34,567.50
```

Both blocks are the same language; the second is refused by the native compiler
with E501 and a hint to run `errorlang --vm file.el`.
