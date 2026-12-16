"""Errorlang native backend — AST to x86-64 machine code to a static ELF binary.

No gcc, no clang, no `as`, no `ld`, no libc, no Python at run time. The output is
a file the kernel loads directly: one PT_LOAD segment mapped at 0x400000,
entered at _start, with the runtime routines assembled from the same instruction
encoder as user code.

What the backend covers today: 64-bit integers, string literals for printing,
booleans, `nothing` as 0, arithmetic, comparison, logic, if/elif/else, while,
`loop from to`, break/continue, functions with up to 6 parameters, recursion,
top-level globals, locals and block scoping, and printing. Anything outside that
raises E501 with a hint to run it on the interpreter, rather than producing a
binary that quietly does the wrong thing.
"""

import os
import struct

import elf
from asm import Asm, RAX, RCX, RDX, RSI, RDI, R8, R9, R10, R11, RBP, RSP
from ast_nodes import (
    Assign, Binary, Block, Call, ExprStmt, Fn, ForEach, Give, If, Import, Index,
    Let, ListLit, Literal, Loop, MapLit, Member, Raise, Show, Skip, Stop, Try,
    Unary, Variable, While,
)
from errors import ErrorReport

ARG_REGS = [RDI, RSI, RDX, RCX, R8, R9]
HEAP_SIZE = 16 * 1024 * 1024        # zero-filled by the kernel, bump-allocated
MAX_ARGS = len(ARG_REGS)
MAX_SLOTS = 256
DL = 2                       # low byte of rdx
SYS_WRITE = 1
SYS_EXIT = 60


class NativeCompiler:
    def __init__(self, filename="<input>", directory="."):
        self.filename = filename
        self.directory = directory
        self.imported = {}           # resolved path -> module name
        self.import_stack = []       # for cycle detection
        self.resolved = []           # (module, path) for --check output
        self.module_lets = []        # top-level lets from imported modules
        self.aliases = {}            # module alias -> {name: function}
        self.asm = Asm()
        self.functions = {}          # source name -> assembly label
        self.globals = {}            # source name -> data label
        self.scopes = [{}]           # name -> frame offset (positive)
        self.slot_count = 0
        self.frame_patch = 0
        self.loops = []              # [(continue_label, break_label)]
        self.return_label = None
        self.strings = {}            # text -> label
        self.counter = 0
        self.types = {}              # local variable name -> "string" | "int"
        self.global_types = {}       # module-level variable types
        self.fn_returns = {}         # function name -> "string" | "int"
        self.fn_params = {}          # function name -> [types]
        self.heap_slot = None        # data slot holding the heap pointer
        self.list_hints = {}         # list name -> "list:string" found by prescan
        self.source_name = "<input>"
        self.source_lines = []       # embedded for runtime error messages

    # -- helpers -----------------------------------------------------------
    def fail(self, code, message, node, hint=None):
        line = getattr(node, "line", 0)
        col = getattr(node, "col", 0)
        raise ErrorReport(code, line, col, message, hint, self.filename)

    def unsupported(self, node, what):
        self.fail("E501",
                  "The native compiler cannot compile %s yet." % what,
                  node,
                  "run this file with the interpreter instead: "
                  "errorlang --vm %s" % self.filename)

    def new_label(self, hint="L"):
        self.counter += 1
        return "%s_%d" % (hint, self.counter)

    def string(self, text):
        if text not in self.strings:
            self.strings[text] = self.asm.string(text)
        return self.strings[text]

    def source_line_label(self, line):
        """The source text of `line`, embedded so a runtime error can show it."""
        if not self.source_lines or line < 1 or line > len(self.source_lines):
            return None
        text = self.source_lines[line - 1].replace("\t", "    ").rstrip()
        return self.value_string(text)

    def value_string(self, text):
        """A string as a *value*: [length][bytes] — what a variable can hold."""
        key = "value:" + text
        if key not in self.strings:
            self.strings[key] = self.asm.value_string(text)
        return self.strings[key]

    def patch_u32(self, offset, value):
        self.asm.code[offset:offset + 4] = struct.pack("<I", value & 0xFFFFFFFF)

    # -- scopes ------------------------------------------------------------
    def push_scope(self):
        self.scopes.append({})

    def pop_scope(self):
        self.scopes.pop()

    def alloc_slot(self, name, node):
        self.slot_count += 1
        if self.slot_count > MAX_SLOTS:
            self.fail("E503", "This function needs more than %d locals." % MAX_SLOTS,
                      node, "split the work into smaller functions")
        offset = self.slot_count * 8
        self.scopes[-1][name] = offset
        return offset

    def global_slot(self, name):
        if name not in self.globals:
            self.globals[name] = self.asm.string(b"\x00" * 8)
        return self.globals[name]

    def resolve(self, name, node):
        for scope in reversed(self.scopes):
            if name in scope:
                return "local", scope[name]
        if name in self.globals:
            return "global", self.globals[name]
        self.fail("E301", "'%s' was never declared." % name, node,
                  "declare it first with: maan_lo %s = ..." % name)

    def load_var(self, name, node):
        kind, slot = self.resolve(name, node)
        if kind == "local":
            self.asm.mov_reg_mem_rbp(RAX, -slot)
        else:
            self.asm.lea_rip(R11, slot)
            self.asm.load_indirect(RAX, R11)

    def store_var(self, name, node):
        """Value is in RAX."""
        kind, slot = self.resolve(name, node)
        if kind == "local":
            self.asm.mov_mem_rbp_reg(-slot, RAX)
        else:
            self.asm.lea_rip(R11, slot)
            self.asm.store_indirect(RAX, R11)

    # -- modules -----------------------------------------------------------
    def find_module(self, name, directory):
        """Search order: same folder, lib/, modules/, $ERRORLANG_PATH, $ERRORLANG_HOME."""
        candidates = []
        filename = name if name.endswith(".el") else name + ".el"
        if os.path.isabs(filename):
            candidates.append(filename)
        else:
            candidates.append(os.path.join(directory, filename))
            candidates.append(os.path.join(directory, "lib", filename))
            candidates.append(os.path.join(directory, "modules", filename))
            # the libraries shipped with the compiler
            here = os.path.dirname(os.path.abspath(__file__))
            candidates.append(os.path.join(here, "lib", filename))
            candidates.append(os.path.join(here, "stdlib", filename))
            for variable in ("ERRORLANG_PATH", "ERRORLANG_HOME"):
                root = os.environ.get(variable)
                if root:
                    candidates.append(os.path.join(root, filename))
                    candidates.append(os.path.join(root, name, filename))
                    candidates.append(os.path.join(root, name, "src", filename))
            installed = os.path.join(os.path.expanduser("~"), ".errorlang", "lib")
            candidates.append(os.path.join(installed, name, filename))
            candidates.append(os.path.join(installed, name, "src", filename))
        for candidate in candidates:
            if os.path.isfile(candidate):
                return os.path.realpath(candidate)
        raise ErrorReport("E172", 1, 1,
                          "The module '%s' was not found." % name,
                          "looked in: " + ", ".join(candidates[:3]) + " ...",
                          self.filename)

    def load_module(self, node, directory):
        """Parse an import and return the function declarations it exports."""
        from lexer import Lexer
        from parser import Parser

        path = self.find_module(node.path, directory)
        if path in self.import_stack:
            chain = " -> ".join(os.path.basename(p) for p in self.import_stack + [path])
            raise ErrorReport("E170", node.line, node.col,
                              "Cyclic import: %s" % chain,
                              "a module cannot import itself, directly or indirectly",
                              self.filename)
        if path in self.imported:
            return []

        self.import_stack.append(path)
        try:
            with open(path, "r", encoding="utf-8") as handle:
                source = handle.read()
            name = os.path.basename(path)
            tokens = Lexer(source, name).tokenize()
            statements = Parser(tokens, name).parse_program()
            folder = os.path.dirname(path)
            collected = self.flatten(statements, folder, collect_lets=True)
        finally:
            self.import_stack.pop()

        self.imported[path] = name
        self.resolved.append((node.path, path))

        exported = [fn for fn in collected if fn.exported]
        if not exported:
            exported = collected           # no 'export' at all: everything is public
        if node.names:
            wanted = set(node.names)
            missing = wanted - {fn.name for fn in exported}
            if missing:
                raise ErrorReport("E173", node.line, node.col,
                                  "The module '%s' does not export: %s"
                                  % (node.path, ", ".join(sorted(missing))),
                                  "exported names: "
                                  + ", ".join(sorted(fn.name for fn in exported)),
                                  self.filename)
            exported = [fn for fn in exported if fn.name in wanted]
        if node.alias:
            self.aliases[node.alias] = {fn.name for fn in exported}
        return exported

    def flatten(self, statements, directory, collect_lets=False):
        """Resolve imports depth-first and return every function to compile."""
        functions = []
        for stmt in statements:
            if isinstance(stmt, Import):
                functions.extend(self.load_module(stmt, directory))
            elif isinstance(stmt, Fn):
                functions.append(stmt)
            elif isinstance(stmt, Let) and collect_lets:
                self.module_lets.append(stmt)
        return functions

    # -- types -------------------------------------------------------------
    @staticmethod
    def is_list(kind):
        return kind.startswith("list:")

    @staticmethod
    def element_of(kind):
        return kind.split(":", 1)[1] if kind.startswith("list:") else "int"

    def type_of(self, node):
        """Static type of an expression: "string" or "int" (the only two)."""
        t = type(node)
        if t is Literal:
            return "string" if isinstance(node.value, str) else "int"
        if t is Variable:
            kind = self.types.get(node.name) or self.global_types.get(node.name)
            if kind in (None, "list:int") and node.name in self.list_hints:
                return self.list_hints[node.name]
            return kind or "int"
        if t is Binary:
            if node.op == "+":
                left, right = self.type_of(node.left), self.type_of(node.right)
                if left == "string" or right == "string":
                    return "string"
                return "int"
            return "int"
        if t is Unary:
            return "int"
        if t is ListLit:
            if node.items:
                return "list:" + self.type_of(node.items[0])
            return "list:int"
        if t is Index:
            return self.element_of(self.type_of(node.obj))
        if t is Call:
            if isinstance(node.callee, Variable):
                name = node.callee.name
                if name == "push":
                    return self.type_of(node.args[0]) if node.args else "list:int"
                if name == "pop":
                    return self.element_of(self.type_of(node.args[0])) \
                        if node.args else "int"
                if name in self.fn_returns:
                    return self.fn_returns[name]
                return BUILTIN_TYPES.get(name, "int")
            return "int"
        return "int"

    def note_type(self, name, node):
        self.types[name] = self.type_of(node)

    def check_string_operand(self, node):
        """A string may only be printed, compared, joined or measured."""
        if self.type_of(node) != "string":
            self.unsupported(node, "mixing a string with a number without str()")

    # -- program -----------------------------------------------------------
    def prescan_lists(self, statements):
        """An empty `[]` is list:int until something string-like is pushed into
        it. Look at the whole program first, so the type does not depend on
        whether the push is written before or after the loop that reads it."""
        from dataclasses import fields, is_dataclass

        def walk(node):
            if isinstance(node, list):
                for item in node:
                    yield from walk(item)
                return
            yield node
            if is_dataclass(node):
                for field in fields(node):
                    value = getattr(node, field.name)
                    if isinstance(value, list):
                        for item in value:
                            if is_dataclass(item):
                                yield from walk(item)
                            elif isinstance(item, tuple):
                                for part in item:
                                    if is_dataclass(part):
                                        yield from walk(part)
                    elif is_dataclass(value):
                        yield from walk(value)

        def looks_like_string(node):
            if isinstance(node, Literal):
                return isinstance(node.value, str)
            if isinstance(node, Binary) and node.op == "+":
                return looks_like_string(node.left) or looks_like_string(node.right)
            if isinstance(node, Call) and isinstance(node.callee, Variable):
                if node.callee.name == "str":
                    return True
                if node.callee.name == "padho":
                    return False
            return False

        for node in walk(statements):
            if isinstance(node, Call) and isinstance(node.callee, Variable) \
                    and node.callee.name == "push" and len(node.args) == 2 \
                    and isinstance(node.args[0], Variable) \
                    and looks_like_string(node.args[1]):
                self.list_hints[node.args[0].name] = "list:string"

    def compile_program(self, statements):
        self.prescan_lists(statements)
        all_functions = self.flatten(statements, self.directory)
        statements = [s for s in statements if not isinstance(s, Import)]

        for stmt in all_functions:
            if True:
                if stmt.name in self.functions:
                    self.fail("E171", "The function '%s' is declared twice "
                              "(possibly once in an imported module)." % stmt.name,
                              stmt, "rename one of them")
                if len(stmt.params) > MAX_ARGS:
                    self.fail("E502",
                              "%s() has %d parameters; the native compiler allows %d."
                              % (stmt.name, len(stmt.params), MAX_ARGS), stmt,
                              "pass a list, or run it on the interpreter")
                self.functions[stmt.name] = "fn_" + stmt.name
                types = stmt.param_types or ["koi_bhi"] * len(stmt.params)
                def hint_type(hint):
                    if hint in ("string", "lafz"):
                        return "string"
                    if hint in ("list", "fehrist"):
                        return "list:any"
                    return "int"
                self.fn_params[stmt.name] = [hint_type(h) for h in types]
                self.fn_returns[stmt.name] = (
                    "string" if stmt.return_type in ("string", "lafz") else "int")

        self.asm.label("_start")
        self.asm.call("__main")
        self.asm.mov_imm32(RDI, 0)
        self.asm.mov_imm32(RAX, SYS_EXIT)
        self.asm.syscall()

        self.begin_function("__main", [])
        for stmt in self.module_lets:        # imported modules' state first
            self.stmt(stmt)
        for stmt in statements:
            if not isinstance(stmt, (Fn, Import)):
                self.stmt(stmt)
        self.asm.mov_imm32(RAX, 0)
        self.end_function()

        for stmt in all_functions:
            self.compile_function(stmt)

        self.emit_runtime()
        self.asm.heap_size = HEAP_SIZE
        return self.asm.layout(elf.BASE, elf.CODE_OFFSET)

    def begin_function(self, label, params):
        self.asm.label(label)
        self.asm.push(RBP)
        self.asm.mov_reg(RBP, RSP)
        self.frame_patch = self.asm.here() + 3      # imm32 of `sub rsp, imm32`
        self.asm.sub_rsp(0)
        self.scopes = [{}]
        self.slot_count = 0
        self.return_label = label + "_ret"
        for index, param in enumerate(params):
            offset = self.alloc_slot(param, None)
            self.asm.mov_mem_rbp_reg(-offset, ARG_REGS[index])

    def end_function(self):
        self.asm.label(self.return_label)
        self.asm.mov_reg(RSP, RBP)
        self.asm.pop(RBP)
        self.asm.ret()
        size = self.slot_count * 8
        if size % 16:
            size += 8
        self.patch_u32(self.frame_patch, size)

    def compile_function(self, node):
        self.begin_function(self.functions[node.name], node.params)
        hints = node.param_types or []
        for index, param in enumerate(node.params):
            hint = hints[index] if index < len(hints) else "koi_bhi"
            if hint in ("string", "lafz"):
                self.types[param] = "string"
            elif hint in ("list", "fehrist"):
                self.types[param] = "list:int"      # element type unknown: numbers
            else:
                self.types[param] = "int"
        for stmt in node.body.stmts:
            self.stmt(stmt)
        self.asm.mov_imm32(RAX, 0)
        self.end_function()

    # -- statements --------------------------------------------------------
    def stmt(self, node):
        t = type(node)

        if t is Let:
            kind = self.type_of(node.value)
            if len(self.scopes) == 1 and self.return_label == "__main_ret":
                label = self.global_slot(node.name)
                self.expr(node.value)
                self.asm.lea_rip(R11, label)
                self.asm.store_indirect(RAX, R11)
            else:
                self.expr(node.value)
                offset = self.alloc_slot(node.name, node)
                self.asm.mov_mem_rbp_reg(-offset, RAX)
            if len(self.scopes) == 1 and self.return_label == "__main_ret":
                self.global_types[node.name] = kind
            else:
                self.types[node.name] = kind
            return

        if t is Assign:
            if isinstance(node.target, Index):
                self.assign_index(node)
                return
            if not isinstance(node.target, Variable):
                self.unsupported(node, "assignment to a field")
            self.expr(node.value)
            self.store_var(node.target.name, node)
            kind = self.type_of(node.value)
            if node.target.name in self.types:
                self.types[node.target.name] = kind
            else:
                self.global_types[node.target.name] = kind
            return

        if t is Show:
            self.show(node)
            return

        if t is If:
            else_label = self.new_label("else")
            end_label = self.new_label("endif")
            self.cond_jump_false(node.cond, else_label)
            self.block(node.then_b)
            if node.else_b is not None:
                self.asm.jmp(end_label)
                self.asm.label(else_label)
                if isinstance(node.else_b, If):
                    self.stmt(node.else_b)
                else:
                    self.block(node.else_b)
                self.asm.label(end_label)
            else:
                self.asm.label(else_label)
            return

        if t is While:
            top = self.new_label("while")
            end = self.new_label("endwhile")
            self.asm.label(top)
            self.cond_jump_false(node.cond, end)
            self.loops.append((top, end))
            self.block(node.body)
            self.loops.pop()
            self.asm.jmp(top)
            self.asm.label(end)
            return

        if t is Loop:
            self.loop_stmt(node)
            return

        if t is Stop:
            if not self.loops:
                self.fail("E203", "'break' is only allowed inside a loop.", node)
            self.asm.jmp(self.loops[-1][1])
            return

        if t is Skip:
            if not self.loops:
                self.fail("E203", "'continue' is only allowed inside a loop.", node)
            self.asm.jmp(self.loops[-1][0])
            return

        if t is Give:
            if node.value is None:
                self.asm.mov_imm32(RAX, 0)
            else:
                self.expr(node.value)
            self.asm.jmp(self.return_label)
            return

        if t is Block:
            self.block(node)
            return

        if t is ExprStmt:
            if not isinstance(node.expr, Call):
                self.unsupported(node, "an expression used as a statement")
            if isinstance(node.expr.callee, Variable) \
                    and node.expr.callee.name == "push":
                self.do_push(node.expr)
                return
            self.expr(node.expr)
            return

        if t is Fn:
            return                      # emitted separately

        if t is Import:
            return                      # resolved before code generation

        if t is ForEach:
            kind = self.type_of(node.iterable)
            if not self.is_list(kind):
                self.unsupported(node,
                                 "'for ... in ...' over a %s (only lists)" % kind)
            self.push_scope()
            list_slot = self.alloc_slot(self.new_label("#iter"), node)
            index_slot = self.alloc_slot(self.new_label("#idx"), node)
            self.expr(node.iterable)
            self.asm.mov_mem_rbp_reg(-list_slot, RAX)
            self.asm.mov_imm32(RAX, 0)
            self.asm.mov_mem_rbp_reg(-index_slot, RAX)
            top = self.new_label("for")
            end = self.new_label("endfor")
            step = self.new_label("forstep")
            self.asm.label(top)
            self.asm.mov_reg_mem_rbp(RDI, -list_slot)
            self.asm.call("_rt_list_len")
            self.asm.mov_reg_mem_rbp(RCX, -index_slot)
            self.asm.cmp_reg(RCX, RAX)
            self.asm.jcc("ge", end)
            self.asm.mov_reg_mem_rbp(RDI, -list_slot)
            self.asm.mov_reg_mem_rbp(RSI, -index_slot)
            self.asm.call("_rt_list_get")
            item_slot = self.alloc_slot(node.var, node)
            self.asm.mov_mem_rbp_reg(-item_slot, RAX)
            self.types[node.var] = self.element_of(kind)
            self.loops.append((step, end))
            self.block(node.body)
            self.loops.pop()
            self.asm.label(step)
            self.asm.mov_reg_mem_rbp(RAX, -index_slot)
            self.asm.inc_reg(RAX)
            self.asm.mov_mem_rbp_reg(-index_slot, RAX)
            self.asm.jmp(top)
            self.asm.label(end)
            self.pop_scope()
            return
        if t is Try:
            self.unsupported(node, "'try' / 'catch'")
        if t is Raise:
            self.unsupported(node, "'raise'")

        self.unsupported(node, type(node).__name__)

    def block(self, block):
        self.push_scope()
        for stmt in block.stmts:
            self.stmt(stmt)
        self.pop_scope()

    def write_string(self, label, length):
        self.asm.mov_imm32(RDI, 1)
        self.asm.lea_rip(RSI, label)
        self.asm.mov_imm32(RDX, length)
        self.asm.mov_imm32(RAX, SYS_WRITE)
        self.asm.syscall()

    def show(self, node):
        for index, value in enumerate(node.values):
            if index:
                self.asm.lea_rip(RDI, self.value_string(" "))
                self.asm.call("_rt_print_str")
            self.expr(value)
            self.asm.mov_reg(RDI, RAX)
            if self.type_of(value) == "string":
                self.asm.call("_rt_print_str")
            else:
                self.asm.call("_rt_print_int")
        self.asm.call("_rt_print_nl")

    def loop_stmt(self, node):
        """loop i from a to b — i, end and step live in their own slots."""
        self.push_scope()
        i_slot = self.alloc_slot(node.var, node)
        end_slot = self.alloc_slot("#end", node)
        step_slot = self.alloc_slot("#step", node)

        self.expr(node.start)
        self.asm.mov_mem_rbp_reg(-i_slot, RAX)
        self.expr(node.end)
        self.asm.mov_mem_rbp_reg(-end_slot, RAX)

        # step = (i <= end) ? 1 : -1
        negative = self.new_label("down")
        stored = self.new_label("step")
        self.asm.mov_reg_mem_rbp(RAX, -i_slot)
        self.asm.mov_reg_mem_rbp(RCX, -end_slot)
        self.asm.cmp_reg(RAX, RCX)
        self.asm.jcc("g", negative)
        self.asm.mov_imm32(RAX, 1)
        self.asm.jmp(stored)
        self.asm.label(negative)
        self.asm.mov_imm32(RAX, -1)
        self.asm.label(stored)
        self.asm.mov_mem_rbp_reg(-step_slot, RAX)

        top = self.new_label("loop")
        end = self.new_label("endloop")
        increment = self.new_label("incr")
        self.asm.label(top)
        self.asm.mov_reg_mem_rbp(RAX, -i_slot)
        self.asm.mov_reg_mem_rbp(RCX, -end_slot)
        self.asm.sub_reg(RAX, RCX)
        self.asm.mov_reg_mem_rbp(RCX, -step_slot)
        self.asm.imul_reg(RAX, RCX)
        self.asm.test_reg(RAX)
        self.asm.jcc("ge", end)

        self.loops.append((increment, end))
        self.block(node.body)
        self.loops.pop()

        self.asm.label(increment)
        self.asm.mov_reg_mem_rbp(RAX, -i_slot)
        self.asm.mov_reg_mem_rbp(RCX, -step_slot)
        self.asm.add_reg(RAX, RCX)
        self.asm.mov_mem_rbp_reg(-i_slot, RAX)
        self.asm.jmp(top)
        self.asm.label(end)
        self.pop_scope()

    # -- expressions -------------------------------------------------------
    def cond_jump_false(self, node, label):
        self.expr(node)
        self.asm.test_reg(RAX)
        self.asm.jcc("z", label)

    def expr(self, node):
        t = type(node)

        if t is Literal:
            value = node.value
            if value is True:
                self.asm.mov_imm32(RAX, 1)
            elif value is False:
                self.asm.mov_imm32(RAX, 0)
            elif value is None:
                self.asm.mov_imm32(RAX, 0)
            elif isinstance(value, int):
                self.asm.mov_imm64(RAX, value)
            elif isinstance(value, float):
                self.unsupported(node, "floating-point numbers")
            elif isinstance(value, str):
                self.asm.lea_rip(RAX, self.value_string(value))
            return

        if t is Variable:
            self.load_var(node.name, node)
            return

        if t is Binary:
            self.binary(node)
            return

        if t is Unary:
            self.expr(node.operand)
            if node.op == "-":
                self.asm.neg_reg(RAX)
            else:
                self.asm.test_reg(RAX)
                self.asm.setcc("e", RAX)
                self.asm.movzx8(RAX, RAX)
            return

        if t is Call:
            self.call(node)
            return

        if t is ListLit:
            self.list_literal(node)
            return
        if t is MapLit:
            self.unsupported(node, "maps")
        if t is Index:
            kind = self.type_of(node.obj)
            if not self.is_list(kind):
                self.unsupported(node, "indexing a %s (only lists have items)" % kind)
            self.expr(node.index)
            self.asm.push(RAX)
            self.expr(node.obj)
            self.asm.mov_reg(RDI, RAX)
            self.asm.pop(RSI)
            self.asm.call("_rt_list_get")
            return
        if t is Member:
            self.unsupported(node, "field access")

        self.unsupported(node, type(node).__name__)

    def assign_index(self, node):
        target = node.target
        kind = self.type_of(target.obj)
        if not self.is_list(kind):
            self.unsupported(node, "assignment into a %s" % kind)
        self.expr(node.value)
        self.asm.push(RAX)
        self.expr(target.index)
        self.asm.push(RAX)
        self.expr(target.obj)
        self.asm.mov_reg(RDI, RAX)
        self.asm.pop(RSI)
        self.asm.pop(RDX)
        self.asm.call("_rt_list_set")

    def do_push(self, node):
        """push(list, value) — the list may move, so store it back in the name."""
        if len(node.args) != 2:
            self.fail("E304", "push() takes a list and one value.", node)
        target = node.args[0]
        kind = self.type_of(target)
        if not self.is_list(kind):
            self.fail("E304", "push() needs a list, not a %s." % kind, node)
        self.expr(node.args[1])          # may call: keep it safe on the stack
        self.asm.push(RAX)
        self.expr(target)
        self.asm.mov_reg(RDI, RAX)
        self.asm.pop(RSI)
        self.asm.call("_rt_list_push")
        if isinstance(target, Variable):
            # an empty list literal is list:int; the first push decides its type
            value_kind = self.type_of(node.args[1])
            if self.element_of(kind) == "int" and value_kind == "string":
                kind = "list:string"
            self.store_var(target.name, node)
            if target.name in self.types:
                self.types[target.name] = kind
            else:
                self.global_types[target.name] = kind

    def list_literal(self, node):
        slot = self.alloc_slot(self.new_label("#list"), node)
        self.asm.mov_imm32(RDI, len(node.items))
        self.asm.call("_rt_list_new")
        self.asm.mov_mem_rbp_reg(-slot, RAX)
        for item in node.items:
            self.expr(item)
            self.asm.mov_reg(RSI, RAX)
            self.asm.mov_reg_mem_rbp(RDI, -slot)
            self.asm.call("_rt_list_push")
            self.asm.mov_mem_rbp_reg(-slot, RAX)
        self.asm.mov_reg_mem_rbp(RAX, -slot)

    def binary(self, node):
        op = node.op

        if op == "and":
            end = self.new_label("and")
            self.expr(node.left)
            self.asm.test_reg(RAX)
            self.asm.jcc("z", end)
            self.expr(node.right)
            self.asm.label(end)
            return

        if op == "or":
            end = self.new_label("or")
            self.expr(node.left)
            self.asm.test_reg(RAX)
            self.asm.jcc("nz", end)
            self.expr(node.right)
            self.asm.label(end)
            return

        self.expr(node.left)
        self.asm.push(RAX)
        self.expr(node.right)
        self.asm.mov_reg(RCX, RAX)
        self.asm.pop(RAX)

        if op == "+":
            left_type, right_type = self.type_of(node.left), self.type_of(node.right)
            if (left_type == "string") != (right_type == "string"):
                article = "an" if right_type[0] in "aeiou" else "a"
                self.fail("E156",
                          "Cannot add a %s and %s %s with '+'."
                          % (left_type, article, right_type),
                          node,
                          "wrap the number: \"...\" + str(n) — or make both numbers")
            if left_type == "string":
                self.asm.mov_reg(RDI, RAX)
                self.asm.mov_reg(RSI, RCX)
                self.asm.call("_rt_str_concat")
                return
            self.asm.add_reg(RAX, RCX)
        elif op == "-":
            self.asm.sub_reg(RAX, RCX)
        elif op == "*":
            self.asm.imul_reg(RAX, RCX)
        elif op == "/":
            self.divide(node)
        elif op == "%":
            self.divide(node)
            self.asm.mov_reg(RAX, RDX)
        elif op in ("==", "!=") and self.type_of(node.left) != self.type_of(node.right):
            # a string and a number are never equal (same rule as the interpreter)
            self.asm.mov_imm32(RAX, 1 if op == "!=" else 0)
        elif op in ("==", "!=") and self.type_of(node.left) == "string":
            self.asm.mov_reg(RDI, RAX)
            self.asm.mov_reg(RSI, RCX)
            self.asm.call("_rt_str_eq")
            if op == "!=":
                self.asm.test_reg(RAX)
                self.asm.setcc("e", RAX)
                self.asm.movzx8(RAX, RAX)
        elif op in ("==", "!=", "<", ">", "<=", ">="):
            self.asm.cmp_reg(RAX, RCX)
            self.asm.setcc({"==": "e", "!=": "ne", "<": "l", ">": "g",
                            "<=": "le", ">=": "ge"}[op], RAX)
            self.asm.movzx8(RAX, RAX)
        else:
            self.unsupported(node, "the operator '%s'" % op)

    def divide(self, node):
        ok = self.new_label("divok")
        self.asm.test_reg(RCX)
        self.asm.jcc("nz", ok)
        self.asm.mov_imm32(RSI, getattr(node, "line", 0))
        label = self.source_line_label(getattr(node, "line", 0))
        if label:
            self.asm.lea_rip(RDX, label)
        else:
            self.asm.mov_imm32(RDX, 0)
        self.asm.mov_imm32(RCX, getattr(node, "col", 1))
        self.asm.call("_rt_err_divzero")
        self.asm.label(ok)
        self.asm.cqo()
        self.asm.idiv_reg(RCX)

    BUILTIN_LABELS = {
        "len": "_rt_len",
        "pop": "_rt_list_pop",
        "str": "_rt_int_to_str",
        "padho": "_rt_read_int",
        "read_int": "_rt_read_int",
    }
    NULLARY = ("padho", "read_int")

    def alias_target(self, node):
        """`m.f(x)` where m is an import alias -> the function name f."""
        if isinstance(node, Member) and isinstance(node.obj, Variable):
            names = self.aliases.get(node.obj.name)
            if names is not None and node.name in names:
                return node.name
        return None

    def call(self, node):
        target = self.alias_target(node.callee)
        if target is not None and target in self.functions:
            if len(node.args) > MAX_ARGS:
                self.fail("E502", "%s() takes at most %d values."
                          % (target, MAX_ARGS), node)
            for arg in node.args:
                self.expr(arg)
                self.asm.push(RAX)
            for reg in reversed(ARG_REGS[:len(node.args)]):
                self.asm.pop(reg)
            self.asm.call(self.functions[target])
            return
        if isinstance(node.callee, Variable) and node.callee.name in self.BUILTIN_LABELS \
                and node.callee.name not in self.functions:
            name = node.callee.name
            if name in self.NULLARY:
                if node.args:
                    self.fail("E304", "%s() takes no values." % name, node)
                self.asm.call(self.BUILTIN_LABELS[name])
                return
            if name == "push":
                self.do_push(node)
                return
            if len(node.args) != 1:
                self.fail("E304", "%s() takes one value." % name, node)
            kind = self.type_of(node.args[0])
            self.expr(node.args[0])
            if name == "str" and kind == "string":
                return                       # already a string
            self.asm.mov_reg(RDI, RAX)
            if name == "len" and self.is_list(kind):
                self.asm.call("_rt_list_len")
                return
            if name in ("pop",) and not self.is_list(kind):
                self.fail("E304", "pop() needs a list, not a %s." % kind, node)
            self.asm.call(self.BUILTIN_LABELS[name])
            return
        if not isinstance(node.callee, Variable):
            self.unsupported(node, "calling a value that is not a function name")
        name = node.callee.name
        if name not in self.functions:
            hint = "functions here: " + ", ".join(sorted(self.functions)) \
                if self.functions else "declare it with kaam first"
            self.fail("E305",
                      "'%s' is not a function the native compiler knows." % name,
                      node, hint)
        if len(node.args) > MAX_ARGS:
            self.fail("E502",
                      "%s() takes at most %d values in the native compiler."
                      % (name, MAX_ARGS), node,
                      "run this file with the interpreter instead")
        params = self.fn_params.get(name, [])
        for index, arg in enumerate(node.args):
            if index >= len(params):
                break
            want, got = params[index], self.type_of(arg)
            if want == "list:any" and got.startswith("list:"):
                continue
            if want != got:
                self.fail("E156",
                          "%s() parameter %d expects a %s but this is a %s."
                          % (name, index + 1, want, got), arg,
                          "add ': string' to the parameter, or pass a %s" % want)
        for arg in node.args:
            self.expr(arg)
            self.asm.push(RAX)
        for reg in reversed(ARG_REGS[:len(node.args)]):
            self.asm.pop(reg)
        self.asm.call(self.functions[name])

    # -- runtime -----------------------------------------------------------
    def emit_runtime(self):
        asm = self.asm
        self.heap_slot = asm.string(b"\x00" * 8)     # heap pointer, starts at 0

        # ---- newline
        asm.label("_rt_print_nl")
        asm.mov_imm32(RDI, 1)
        asm.lea_rip(RSI, self.value_string("\n"))
        asm.mov_imm32(RDX, 1)                        # the newline itself
        asm.add_imm8(RSI, 8)
        asm.mov_imm32(RAX, SYS_WRITE)
        asm.syscall()
        asm.ret()

        # ---- print a string value (rdi = pointer)
        asm.label("_rt_print_str")
        asm.mov_reg(RSI, RDI)
        asm.add_imm8(RSI, 8)
        asm.load_indirect(RDX, RDI)
        asm.mov_imm32(RDI, 1)
        asm.mov_imm32(RAX, SYS_WRITE)
        asm.syscall()
        asm.ret()

        # ---- len(string) -> int
        asm.label("_rt_len")
        asm.load_indirect(RAX, RDI)
        asm.ret()

        # ---- alloc(rdi bytes) -> rax pointer  (bump allocator, no free)
        asm.label("_rt_alloc")
        asm.push(RBP)
        asm.mov_reg(RBP, RSP)
        asm.lea_rip(R11, self.heap_slot)
        asm.load_indirect(R8, R11)
        asm.test_reg(R8)
        first = self.new_label("heap_first")
        asm.jcc("nz", first)
        asm.lea_rip(R8, "HEAP_START")
        asm.label(first)
        asm.mov_reg(R9, R8)
        asm.add_reg(R8, RDI)
        asm.add_imm8(R8, 7)
        asm.and_imm8(R8, 0xF8)                       # 8-byte alignment
        asm.lea_rip(R10, "HEAP_END")
        asm.cmp_reg(R8, R10)
        room = self.new_label("heap_room")
        asm.jcc("be", room)
        asm.call("_rt_err_oom")
        asm.label(room)
        asm.lea_rip(R11, self.heap_slot)
        asm.store_indirect(R8, R11)
        asm.mov_reg(RAX, R9)
        asm.pop(RBP)
        asm.ret()

        # ---- memcpy(rdi=dst, rsi=src, rdx=count)
        asm.label("_rt_memcpy")
        asm.push(RBP)
        asm.mov_reg(RBP, RSP)
        asm.mov_reg(RCX, RDX)
        asm.test_reg(RCX)
        copy_done = self.new_label("copy_done")
        asm.jcc("z", copy_done)
        copy_loop = self.new_label("copy")
        asm.label(copy_loop)
        asm.load_byte(R8, RSI)
        asm.store_byte(R8, RDI)
        asm.inc_reg(RSI)
        asm.inc_reg(RDI)
        asm.dec_reg(RCX)
        asm.jcc("nz", copy_loop)
        asm.label(copy_done)
        asm.pop(RBP)
        asm.ret()

        # ---- concat(rdi=a, rsi=b) -> rax new string
        asm.label("_rt_str_concat")
        asm.push(RBP)
        asm.mov_reg(RBP, RSP)
        asm.sub_rsp(64)
        asm.mov_mem_rbp_reg(-8, RDI)
        asm.mov_mem_rbp_reg(-16, RSI)
        asm.load_indirect(RAX, RDI)
        asm.mov_mem_rbp_reg(-24, RAX)
        asm.load_indirect(RAX, RSI)
        asm.mov_mem_rbp_reg(-32, RAX)
        asm.mov_reg(RDI, RAX)
        asm.mov_reg_mem_rbp(RCX, -24)
        asm.add_reg(RDI, RCX)
        asm.add_imm8(RDI, 9)
        asm.call("_rt_alloc")
        asm.mov_mem_rbp_reg(-40, RAX)
        asm.mov_reg_mem_rbp(RCX, -24)
        asm.mov_reg_mem_rbp(RDX, -32)
        asm.add_reg(RCX, RDX)
        asm.store_indirect(RCX, RAX)
        asm.mov_reg_mem_rbp(RDI, -40)
        asm.add_imm8(RDI, 8)
        asm.mov_reg_mem_rbp(RSI, -8)
        asm.add_imm8(RSI, 8)
        asm.mov_reg_mem_rbp(RDX, -24)
        asm.call("_rt_memcpy")
        asm.mov_reg_mem_rbp(RDI, -40)
        asm.mov_reg_mem_rbp(RCX, -24)
        asm.add_reg(RDI, RCX)
        asm.add_imm8(RDI, 8)
        asm.mov_reg_mem_rbp(RSI, -16)
        asm.add_imm8(RSI, 8)
        asm.mov_reg_mem_rbp(RDX, -32)
        asm.call("_rt_memcpy")
        asm.mov_reg_mem_rbp(RDI, -40)
        asm.mov_reg_mem_rbp(RCX, -24)
        asm.add_reg(RDI, RCX)
        asm.mov_reg_mem_rbp(RCX, -32)
        asm.add_reg(RDI, RCX)
        asm.add_imm8(RDI, 8)
        asm.store_byte_imm(RDI, 0)
        asm.mov_reg_mem_rbp(RAX, -40)
        asm.mov_reg(RSP, RBP)
        asm.pop(RBP)
        asm.ret()

        # ---- equal(rdi=a, rsi=b) -> 1/0
        asm.label("_rt_str_eq")
        asm.push(RBP)
        asm.mov_reg(RBP, RSP)
        asm.sub_rsp(32)
        asm.mov_mem_rbp_reg(-8, RDI)
        asm.mov_mem_rbp_reg(-16, RSI)
        asm.load_indirect(RAX, RDI)
        asm.load_indirect(RCX, RSI)
        asm.cmp_reg(RAX, RCX)
        not_equal = self.new_label("ne")
        asm.jcc("ne", not_equal)
        asm.mov_mem_rbp_reg(-24, RAX)
        asm.mov_imm32(R8, 0)
        eq_loop = self.new_label("eq")
        asm.label(eq_loop)
        asm.mov_reg_mem_rbp(RCX, -24)
        asm.cmp_reg(R8, RCX)
        eq_done = self.new_label("eq_done")
        asm.jcc("ge", eq_done)
        asm.mov_reg_mem_rbp(R9, -8)
        asm.add_imm8(R9, 8)
        asm.add_reg(R9, R8)
        asm.load_byte(R10, R9)
        asm.mov_reg_mem_rbp(R11, -16)
        asm.add_imm8(R11, 8)
        asm.add_reg(R11, R8)
        asm.load_byte(RDX, R11)
        asm.cmp_reg(R10, RDX)
        asm.jcc("ne", not_equal)
        asm.inc_reg(R8)
        asm.jmp(eq_loop)
        asm.label(eq_done)
        asm.mov_imm32(RAX, 1)
        eq_end = self.new_label("eq_end")
        asm.jmp(eq_end)
        asm.label(not_equal)
        asm.mov_imm32(RAX, 0)
        asm.label(eq_end)
        asm.mov_reg(RSP, RBP)
        asm.pop(RBP)
        asm.ret()

        # ---- int -> string
        asm.label("_rt_int_to_str")
        asm.push(RBP)
        asm.mov_reg(RBP, RSP)
        asm.sub_rsp(96)
        asm.mov_reg(RAX, RDI)
        asm.mov_imm32(R8, 0)
        itoa_pos = self.new_label("itoa_pos")
        asm.test_reg(RAX)
        asm.jcc("ns", itoa_pos)
        asm.mov_imm32(R8, 1)
        asm.neg_reg(RAX)
        asm.label(itoa_pos)
        asm.mov_imm32(R9, 10)
        asm.mov_imm32(R10, 0)
        asm.mov_reg(R11, RBP)
        asm.sub_imm8(R11, 1)
        itoa_loop = self.new_label("itoa")
        asm.label(itoa_loop)
        asm.xor_reg(RDX, RDX)
        asm.div_reg(R9)
        asm.add_imm8_to_r8(DL, 48)
        asm.store_byte(DL, R11)
        asm.dec_reg(R11)
        asm.inc_reg(R10)
        asm.test_reg(RAX)
        asm.jcc("nz", itoa_loop)
        itoa_ready = self.new_label("itoa_ready")
        asm.test_reg(R8)
        asm.jcc("z", itoa_ready)
        asm.store_byte_imm(R11, 45)
        asm.dec_reg(R11)
        asm.inc_reg(R10)
        asm.label(itoa_ready)
        asm.inc_reg(R11)
        asm.mov_mem_rbp_reg(-72, R11)
        asm.mov_mem_rbp_reg(-80, R10)
        asm.mov_reg(RDI, R10)
        asm.add_imm8(RDI, 9)
        asm.call("_rt_alloc")
        asm.mov_mem_rbp_reg(-88, RAX)
        asm.mov_reg_mem_rbp(RCX, -80)
        asm.store_indirect(RCX, RAX)
        asm.mov_reg_mem_rbp(RDI, -88)
        asm.add_imm8(RDI, 8)
        asm.mov_reg_mem_rbp(RSI, -72)
        asm.mov_reg_mem_rbp(RDX, -80)
        asm.call("_rt_memcpy")
        asm.mov_reg_mem_rbp(RDI, -88)
        asm.mov_reg_mem_rbp(RCX, -80)
        asm.add_reg(RDI, RCX)
        asm.add_imm8(RDI, 8)
        asm.store_byte_imm(RDI, 0)
        asm.mov_reg_mem_rbp(RAX, -88)
        asm.mov_reg(RSP, RBP)
        asm.pop(RBP)
        asm.ret()

        # ---- print an integer (rdi = value)
        asm.label("_rt_print_int")
        asm.call("_rt_int_to_str")
        asm.mov_reg(RDI, RAX)
        asm.call("_rt_print_str")
        asm.ret()

        # ---- read one integer from stdin (padho / read_int)
        # one byte per syscall, so a pipe with several lines still works
        asm.label("_rt_read_int")
        asm.push(RBP)
        asm.mov_reg(RBP, RSP)
        asm.sub_rsp(96)
        asm.mov_imm32(R9, 0)                         # result
        asm.mov_imm32(R10, 0)                        # negative flag
        asm.mov_imm32(R8, 0)                         # digits seen
        read_loop = self.new_label("read_loop")
        read_finish = self.new_label("read_finish")
        read_skip = self.new_label("read_skip")
        read_digit_check = self.new_label("read_digit")
        asm.label(read_loop)
        asm.mov_imm32(RDI, 0)                        # stdin
        asm.mov_reg(RSI, RBP)
        asm.sub_imm8(RSI, 8)
        asm.mov_imm32(RDX, 1)
        asm.mov_imm32(RAX, 0)                        # SYS_read
        asm.syscall()
        asm.test_reg(RAX)
        asm.jcc("z", read_finish)                    # end of input
        asm.load_byte(RCX, RSI)
        asm.mov_imm32(RDI, 10)                       # '\n'
        asm.cmp_reg(RCX, RDI)
        asm.jcc("e", read_finish)
        asm.mov_imm32(RDI, 45)                       # '-'
        asm.cmp_reg(RCX, RDI)
        asm.jcc("ne", read_digit_check)
        asm.test_reg(R8)
        asm.jcc("nz", read_loop)                     # a '-' after digits: ignore
        asm.mov_imm32(R10, 1)
        asm.jmp(read_loop)
        asm.label(read_digit_check)
        asm.mov_imm32(RDI, 48)                       # '0'
        asm.cmp_reg(RCX, RDI)
        asm.jcc("l", read_skip)
        asm.mov_imm32(RDI, 57)                       # '9'
        asm.cmp_reg(RCX, RDI)
        asm.jcc("g", read_skip)
        asm.sub_imm8(RCX, 48)
        asm.mov_imm32(RDI, 10)
        asm.imul_reg(R9, RDI)
        asm.add_reg(R9, RCX)
        asm.inc_reg(R8)
        asm.jmp(read_loop)
        asm.label(read_skip)                         # spaces, CR, anything else
        asm.jmp(read_loop)
        asm.label(read_finish)
        read_positive = self.new_label("read_pos")
        asm.test_reg(R10)
        asm.jcc("z", read_positive)
        asm.neg_reg(R9)
        asm.label(read_positive)
        asm.mov_reg(RAX, R9)
        asm.mov_reg(RSP, RBP)
        asm.pop(RBP)
        asm.ret()

        # ---- lists: [length][capacity][slots...]
        asm.label("_rt_list_new")                    # rdi = capacity -> rax
        asm.push(RBP)
        asm.mov_reg(RBP, RSP)
        asm.sub_rsp(32)
        asm.mov_mem_rbp_reg(-8, RDI)
        asm.mov_imm32(R11, 8)
        asm.imul_reg(RDI, R11)
        asm.add_imm8(RDI, 16)
        asm.call("_rt_alloc")
        asm.mov_mem_rbp_reg(-16, RAX)
        asm.mov_imm32(RCX, 0)
        asm.store_indirect(RCX, RAX)                 # length = 0
        asm.mov_reg(R8, RAX)
        asm.add_imm8(R8, 8)
        asm.mov_reg_mem_rbp(RCX, -8)
        asm.store_indirect(RCX, R8)                  # capacity
        asm.mov_reg_mem_rbp(RAX, -16)
        asm.mov_reg(RSP, RBP)
        asm.pop(RBP)
        asm.ret()

        asm.label("_rt_list_len")                    # rdi = list -> rax
        asm.load_indirect(RAX, RDI)
        asm.ret()

        asm.label("_rt_list_get")                    # rdi = list, rsi = index
        asm.push(RBP)
        asm.mov_reg(RBP, RSP)
        asm.load_indirect(RAX, RDI)
        asm.test_reg(RSI)
        bad_index = self.new_label("bad_index")
        asm.jcc("l", bad_index)
        asm.cmp_reg(RSI, RAX)
        asm.jcc("ge", bad_index)
        get_ok = self.new_label("get_ok")
        asm.jmp(get_ok)
        asm.label(bad_index)
        asm.call("_rt_err_index")
        asm.label(get_ok)
        asm.mov_imm32(R11, 8)
        asm.mov_reg(R8, RSI)
        asm.imul_reg(R8, R11)
        asm.add_imm8(R8, 16)
        asm.add_reg(R8, RDI)
        asm.load_indirect(RAX, R8)
        asm.pop(RBP)
        asm.ret()

        asm.label("_rt_list_set")                    # rdi = list, rsi = index, rdx = value
        asm.push(RBP)
        asm.mov_reg(RBP, RSP)
        asm.load_indirect(RAX, RDI)
        asm.test_reg(RSI)
        bad_set = self.new_label("bad_set")
        asm.jcc("l", bad_set)
        asm.cmp_reg(RSI, RAX)
        asm.jcc("ge", bad_set)
        set_ok = self.new_label("set_ok")
        asm.jmp(set_ok)
        asm.label(bad_set)
        asm.call("_rt_err_index")
        asm.label(set_ok)
        asm.mov_imm32(R11, 8)
        asm.mov_reg(R8, RSI)
        asm.imul_reg(R8, R11)
        asm.add_imm8(R8, 16)
        asm.add_reg(R8, RDI)
        asm.store_indirect(RDX, R8)
        asm.pop(RBP)
        asm.ret()

        asm.label("_rt_list_push")                   # rdi = list, rsi = value -> rax = list
        asm.push(RBP)
        asm.mov_reg(RBP, RSP)
        asm.sub_rsp(64)
        asm.mov_mem_rbp_reg(-8, RDI)
        asm.mov_mem_rbp_reg(-16, RSI)
        asm.load_indirect(RAX, RDI)
        asm.mov_reg(R8, RDI)
        asm.add_imm8(R8, 8)
        asm.load_indirect(RCX, R8)                   # capacity
        asm.cmp_reg(RAX, RCX)
        push_store = self.new_label("push_store")
        asm.jcc("l", push_store)
        # grow: new capacity = capacity*2, at least 4
        asm.mov_imm32(R10, 4)
        asm.cmp_reg(RCX, R10)
        push_double = self.new_label("push_double")
        asm.jcc("ge", push_double)
        asm.mov_imm32(R10, 4)
        push_cap = self.new_label("push_cap")
        asm.jmp(push_cap)
        asm.label(push_double)
        asm.mov_reg(R10, RCX)
        asm.mov_imm32(R11, 2)
        asm.imul_reg(R10, R11)
        asm.label(push_cap)
        asm.mov_mem_rbp_reg(-32, R10)
        asm.mov_imm32(R11, 8)
        asm.mov_reg(RDI, R10)
        asm.imul_reg(RDI, R11)
        asm.add_imm8(RDI, 16)
        asm.call("_rt_alloc")
        asm.mov_mem_rbp_reg(-24, RAX)
        asm.mov_reg_mem_rbp(RDI, -24)
        asm.mov_reg_mem_rbp(RSI, -8)
        asm.load_indirect(RDX, RSI)
        asm.mov_imm32(R11, 8)
        asm.imul_reg(RDX, R11)
        asm.add_imm8(RDX, 16)
        asm.call("_rt_memcpy")
        asm.mov_reg_mem_rbp(RDI, -24)
        asm.mov_reg_mem_rbp(RCX, -8)
        asm.load_indirect(RAX, RCX)
        asm.store_indirect(RAX, RDI)
        asm.mov_reg(R8, RDI)
        asm.add_imm8(R8, 8)
        asm.mov_reg_mem_rbp(R10, -32)
        asm.store_indirect(R10, R8)
        asm.mov_reg_mem_rbp(RDI, -24)
        asm.mov_mem_rbp_reg(-8, RDI)
        asm.label(push_store)
        asm.mov_reg_mem_rbp(RDI, -8)
        asm.load_indirect(RAX, RDI)
        asm.mov_reg(R8, RAX)
        asm.mov_imm32(R11, 8)
        asm.imul_reg(R8, R11)
        asm.add_imm8(R8, 16)
        asm.add_reg(R8, RDI)
        asm.mov_reg_mem_rbp(RSI, -16)
        asm.store_indirect(RSI, R8)
        asm.load_indirect(RAX, RDI)
        asm.inc_reg(RAX)
        asm.store_indirect(RAX, RDI)
        asm.mov_reg(RAX, RDI)
        asm.mov_reg(RSP, RBP)
        asm.pop(RBP)
        asm.ret()

        asm.label("_rt_list_pop")                    # rdi = list -> rax
        asm.push(RBP)
        asm.mov_reg(RBP, RSP)
        asm.load_indirect(RAX, RDI)
        asm.test_reg(RAX)
        pop_bad = self.new_label("pop_bad")
        asm.jcc("z", pop_bad)
        asm.dec_reg(RAX)
        asm.store_indirect(RAX, RDI)
        asm.mov_reg(R8, RAX)
        asm.mov_imm32(R11, 8)
        asm.imul_reg(R8, R11)
        asm.add_imm8(R8, 16)
        asm.add_reg(R8, RDI)
        asm.load_indirect(RAX, R8)
        pop_ok = self.new_label("pop_ok")
        asm.jmp(pop_ok)
        asm.label(pop_bad)
        asm.call("_rt_err_index")
        asm.label(pop_ok)
        asm.pop(RBP)
        asm.ret()

        # ---- index out of range
        asm.label("_rt_err_index")
        asm.push(RBP)
        asm.mov_reg(RBP, RSP)
        self.err_text("errorlang: RUNTIME ERROR E306\n")
        self.err_text("  index out of range\n")
        asm.mov_imm32(RDI, 1)
        asm.mov_imm32(RAX, SYS_EXIT)
        asm.syscall()

        # ---- out of memory
        asm.label("_rt_err_oom")
        asm.push(RBP)
        asm.mov_reg(RBP, RSP)
        self.err_text("errorlang: RUNTIME ERROR E504\n")
        self.err_text("  out of memory: the 16 MB heap is full\n")
        self.err_text("  hint: build fewer strings in a loop; there is no collector yet\n")
        asm.mov_imm32(RDI, 1)
        asm.mov_imm32(RAX, SYS_EXIT)
        asm.syscall()

        # ---- the error box, written to stderr, then exit 1
        asm.label("_rt_err_divzero")
        asm.push(RBP)
        asm.mov_reg(RBP, RSP)
        asm.sub_rsp(48)
        asm.mov_mem_rbp_reg(-8, RSI)                 # line
        asm.mov_mem_rbp_reg(-16, RDX)                # source line pointer
        asm.mov_mem_rbp_reg(-24, RCX)                # column
        self.err_text("errorlang: RUNTIME ERROR E303\n")
        self.err_text("  at " + self.source_name + ":")
        asm.mov_reg_mem_rbp(RDI, -8)
        asm.call("_rt_int_to_str")
        asm.mov_reg(RDI, RAX)
        self.err_print_string()
        self.err_text(":")
        asm.mov_reg_mem_rbp(RDI, -24)
        asm.call("_rt_int_to_str")
        asm.mov_reg(RDI, RAX)
        self.err_print_string()
        self.err_text("\n")
        asm.mov_reg_mem_rbp(RDX, -16)
        skip_source = self.new_label("no_source")
        asm.test_reg(RDX)
        asm.jcc("z", skip_source)
        self.err_text("  ")
        asm.mov_reg_mem_rbp(RDI, -16)        # reload: err_text clobbers rdx
        self.err_print_string()
        self.err_text("\n  ")
        asm.mov_reg_mem_rbp(RSI, -24)
        asm.dec_reg(RSI)
        asm.lea_rip(RDI, self.string(" " * 64))
        self.err_print_raw()
        self.err_text("^\n")
        asm.label(skip_source)
        self.err_text("  division by zero\n")
        asm.mov_imm32(RDI, 1)
        asm.mov_imm32(RAX, SYS_EXIT)
        asm.syscall()

    def err_text(self, text):
        """write a value string to stderr"""
        self.asm.lea_rip(RDI, self.value_string(text))
        self.err_print_string()

    def err_print_string(self):
        """write(2, rdi+8, [rdi])"""
        self.asm.mov_reg(RSI, RDI)
        self.asm.add_imm8(RSI, 8)
        self.asm.load_indirect(RDX, RDI)
        self.asm.mov_imm32(RDI, 2)
        self.asm.mov_imm32(RAX, SYS_WRITE)
        self.asm.syscall()

    def err_print_raw(self):
        """write(2, rdi, rsi) — rdi is a raw pointer, rsi a length"""
        self.asm.mov_reg(R8, RDI)            # keep the pointer
        self.asm.mov_reg(RDX, RSI)           # count
        self.asm.mov_reg(RSI, R8)            # buffer
        self.asm.mov_imm32(RDI, 2)           # stderr
        self.asm.mov_imm32(RAX, SYS_WRITE)
        self.asm.syscall()


BUILTIN_TYPES = {"len": "int", "str": "string",
                 "padho": "int", "read_int": "int"}


def compile_to_elf(statements, filename="<input>", output="a.out",
                   directory=None, source_lines=None):
    compiler = NativeCompiler(filename, directory or os.getcwd())
    compiler.source_name = filename
    compiler.source_lines = source_lines or []
    code, data, addresses = compiler.compile_program(statements)
    size = elf.write(output, code, data, heap=HEAP_SIZE)
    return output, size, addresses


def build_file(path, output=None):
    """Lex, parse and compile one .el file to a native executable."""
    from lexer import Lexer
    from parser import Parser

    with open(path, "r", encoding="utf-8") as handle:
        source = handle.read().replace("\r\n", "\n").replace("\r", "\n")
    name = os.path.basename(path)
    tokens = Lexer(source, name).tokenize()
    tree = Parser(tokens, name).parse_program()
    if output is None:
        output = os.path.splitext(path)[0]
    folder = os.path.dirname(os.path.abspath(path))
    compiler = NativeCompiler(name, folder)
    compiler.source_name = name
    compiler.source_lines = source.splitlines()
    code, data, addresses = compiler.compile_program(tree)
    size = elf.write(output, code, data, heap=HEAP_SIZE)
    return output, size, addresses
