"""Stage 5 — the VM: bytecode in, execution out.

A stack machine with numbered local slots. The hot operators (int arithmetic,
comparison) have a fast path that never leaves the dispatch loop; anything else
falls through to a helper that does the type work.

Runtime errors are raised as ELRuntimeError and either unwind to the nearest
`try` block (the handler stack) or come back out as an ErrorReport with a call
stack attached.
"""

from bytecode import Op
from errors import ErrorReport, closest
from values import (
    Closure, Module, NativeFn, is_num, to_text, truthy, type_name, values_equal,
)


class ELRuntimeError(Exception):
    """An error travelling through the VM. `value` is what `catch` receives."""

    def __init__(self, code, message, hint, line, col, value, trace):
        super().__init__(message)
        self.code = code
        self.message = message
        self.hint = hint
        self.line = line
        self.col = col
        self.value = value
        self.trace = trace


class Frame:
    __slots__ = ("closure", "ip", "slots")

    def __init__(self, closure, ip, slots):
        self.closure = closure
        self.ip = ip
        self.slots = slots


class Iter:
    __slots__ = ("items", "index")

    def __init__(self, items):
        self.items = items
        self.index = 0


class VM:
    def __init__(self, filename="<input>", out=None, args=None):
        self.filename = filename
        self.out = out if out is not None else (lambda text: print(text))
        self.args = list(args or [])
        self.globals = {}
        self.stack = []
        self.frames = []
        self.handlers = []
        self.steps = 0
        self.step_limit = 50_000_000
        self.max_frames = 2000

        from stdlib import install
        install(self)

    # -- public ------------------------------------------------------------
    def define(self, name, value):
        self.globals[name] = value

    def define_module(self, name, members):
        self.globals[name] = Module(name, dict(members))

    def execute(self, proto):
        self.stack = []
        self.handlers = []
        self.frames = [Frame(Closure(proto, []), 0, [None] * proto.slot_count)]
        self.steps = 0
        try:
            return self.run()
        except ELRuntimeError as err:
            raise ErrorReport(err.code, err.line, err.col, err.message,
                              err.hint, self.filename, trace=err.trace)
        except RecursionError:
            raise ErrorReport("E310", 1, 1,
                              "This program recursed too deeply and was stopped.",
                              "a recursive function needs a stop condition",
                              self.filename)

    # -- helpers -----------------------------------------------------------
    def fail(self, code, message, hint=None, line=None, col=None, value=None):
        if line is None:
            line = self.current_line()
        if col is None:
            col = self.current_col()
        if value is None:
            value = {"message": message, "code": code, "line": line}
        raise ELRuntimeError(code, message, hint, line, col, value,
                             self.trace(line))

    def current_line(self):
        if not self.frames:
            return 1
        frame = self.frames[-1]
        proto = frame.closure.proto
        index = frame.ip - 1
        if 0 <= index < len(proto.lines):
            return proto.lines[index]
        return 1

    def current_col(self):
        if not self.frames:
            return 1
        frame = self.frames[-1]
        proto = frame.closure.proto
        index = frame.ip - 1
        if 0 <= index < len(proto.cols):
            return proto.cols[index]
        return 1

    def trace(self, top_line=None):
        """The call stack, innermost first. `top_line` is the exact line of the
        error, which the dispatch knows even when frame.ip is not yet saved."""
        out = []
        for position, frame in enumerate(reversed(self.frames)):
            proto = frame.closure.proto
            if position == 0 and top_line:
                line = top_line
            else:
                index = frame.ip - 1
                line = proto.lines[index] if 0 <= index < len(proto.lines) else 0
            out.append((proto.name, line))
        return out[:12]

    # -- the dispatch loop -------------------------------------------------
    def run(self):
        stack = self.stack
        frames = self.frames
        globals_ = self.globals
        out = self.out

        while True:
            frame = frames[-1]
            proto = frame.closure.proto
            code = proto.code
            consts = proto.constants
            lines = proto.lines
            cols = proto.cols
            ip = frame.ip

            try:
                while True:
                    op = code[ip]
                    ip += 1

                    if op == Op.CONST:
                        stack.append(consts[code[ip]])
                        ip += 1

                    elif op == Op.GET_LOCAL:
                        stack.append(frame.slots[code[ip]])
                        ip += 1

                    elif op == Op.SET_LOCAL:
                        frame.slots[code[ip]] = stack.pop()
                        ip += 1

                    elif op == Op.GET_GLOBAL:
                        name = consts[code[ip]]
                        ip += 1
                        try:
                            stack.append(globals_[name])
                        except KeyError:
                            frame.ip = ip
                            near = closest(name, list(globals_.keys()))
                            self.fail("E301", "'%s' was never declared." % name,
                                      ("did you mean '%s'?" % near) if near
                                      else "declare it first with: let %s = ..." % name,
                                      lines[ip - 2], cols[ip - 2])

                    elif op == Op.SET_GLOBAL:
                        name = consts[code[ip]]
                        ip += 1
                        if name in globals_:
                            globals_[name] = stack.pop()
                        else:
                            frame.ip = ip
                            near = closest(name, list(globals_.keys()))
                            self.fail("E301",
                                      "Cannot assign to '%s' because it was never declared."
                                      % name,
                                      ("did you mean '%s'?" % near) if near
                                      else "declare it first with: let %s = ..." % name,
                                      lines[ip - 2], cols[ip - 2])

                    elif op == Op.DEFINE_GLOBAL:
                        globals_[consts[code[ip]]] = stack.pop()
                        ip += 1

                    elif op == Op.GET_UPVAL:
                        stack.append(frame.closure.upvalues[code[ip]])
                        ip += 1

                    elif op == Op.SET_UPVAL:
                        frame.closure.upvalues[code[ip]] = stack.pop()
                        ip += 1

                    elif op == Op.NONE:
                        stack.append(None)

                    elif op == Op.TRUE:
                        stack.append(True)

                    elif op == Op.FALSE:
                        stack.append(False)

                    elif op == Op.POP:
                        stack.pop()

                    elif op == Op.ADD:
                        b = stack.pop()
                        a = stack.pop()
                        if type(a) is int and type(b) is int:
                            stack.append(a + b)
                        else:
                            stack.append(self.add_slow(a, b, lines[ip - 1], cols[ip - 1]))

                    elif op == Op.SUB:
                        b = stack.pop()
                        a = stack.pop()
                        if type(a) is int and type(b) is int:
                            stack.append(a - b)
                        else:
                            stack.append(self.arith("-", a, b, lines[ip - 1], cols[ip - 1]))

                    elif op == Op.MUL:
                        b = stack.pop()
                        a = stack.pop()
                        if type(a) is int and type(b) is int:
                            stack.append(a * b)
                        else:
                            stack.append(self.arith("*", a, b, lines[ip - 1], cols[ip - 1]))

                    elif op == Op.DIV:
                        b = stack.pop()
                        a = stack.pop()
                        stack.append(self.arith("/", a, b, lines[ip - 1], cols[ip - 1]))

                    elif op == Op.MOD:
                        b = stack.pop()
                        a = stack.pop()
                        stack.append(self.arith("%", a, b, lines[ip - 1], cols[ip - 1]))

                    elif op == Op.NEG:
                        value = stack.pop()
                        if type(value) is int:
                            stack.append(-value)
                        elif is_num(value):
                            stack.append(-value)
                        else:
                            self.fail("E302", "Cannot negate a %s." % type_name(value),
                                      None, lines[ip - 1], cols[ip - 1])

                    elif op == Op.NOT:
                        stack.append(not truthy(stack.pop()))

                    elif op == Op.EQ:
                        b = stack.pop()
                        a = stack.pop()
                        stack.append(values_equal(a, b))

                    elif op == Op.NE:
                        b = stack.pop()
                        a = stack.pop()
                        stack.append(not values_equal(a, b))

                    elif op == Op.LT:
                        b = stack.pop()
                        a = stack.pop()
                        if type(a) is int and type(b) is int:
                            stack.append(a < b)
                        else:
                            stack.append(self.compare("<", a, b, lines[ip - 1], cols[ip - 1]))

                    elif op == Op.GT:
                        b = stack.pop()
                        a = stack.pop()
                        if type(a) is int and type(b) is int:
                            stack.append(a > b)
                        else:
                            stack.append(self.compare(">", a, b, lines[ip - 1], cols[ip - 1]))

                    elif op == Op.LE:
                        b = stack.pop()
                        a = stack.pop()
                        if type(a) is int and type(b) is int:
                            stack.append(a <= b)
                        else:
                            stack.append(self.compare("<=", a, b, lines[ip - 1], cols[ip - 1]))

                    elif op == Op.GE:
                        b = stack.pop()
                        a = stack.pop()
                        if type(a) is int and type(b) is int:
                            stack.append(a >= b)
                        else:
                            stack.append(self.compare(">=", a, b, lines[ip - 1], cols[ip - 1]))

                    elif op == Op.PRINT:
                        count = code[ip]
                        ip += 1
                        if count == 1:
                            out(to_text(stack.pop()))
                        else:
                            values = stack[-count:]
                            del stack[-count:]
                            out(" ".join(to_text(v) for v in values))

                    elif op == Op.JUMP:
                        ip = code[ip]

                    elif op == Op.JUMP_IF_FALSE:
                        if not truthy(stack.pop()):
                            ip = code[ip]
                        else:
                            ip += 1

                    elif op == Op.JUMP_IF_FALSE_KEEP:
                        if not truthy(stack[-1]):
                            ip = code[ip]
                        else:
                            ip += 1

                    elif op == Op.JUMP_IF_TRUE_KEEP:
                        if truthy(stack[-1]):
                            ip = code[ip]
                        else:
                            ip += 1

                    elif op == Op.LOOP:
                        self.steps += 1
                        if self.steps > self.step_limit:
                            self.fail("E310",
                                      "This loop ran too long and was stopped.",
                                      "check that the loop can end",
                                      lines[ip - 1], cols[ip - 1])
                        ip = code[ip]

                    elif op == Op.CALL:
                        argc = code[ip]
                        ip += 1
                        base = len(stack) - argc - 1
                        callee = stack[base]
                        line = lines[ip - 2]
                        col = cols[ip - 2]

                        if type(callee) is Closure:
                            target = callee.proto
                            if argc != target.arity:
                                frame.ip = ip
                                self.fail("E304",
                                          "%s() takes %d value%s but got %d."
                                          % (target.name, target.arity,
                                             "" if target.arity == 1 else "s", argc),
                                          None, line, col)
                            if len(frames) >= self.max_frames:
                                frame.ip = ip
                                self.fail("E310", "Too many nested calls.",
                                          "a recursive function needs a stop condition",
                                          line, col)
                            slots = [None] * target.slot_count
                            for index in range(argc):
                                slots[index] = stack[base + 1 + index]
                            del stack[base:]
                            frame.ip = ip
                            frames.append(Frame(callee, 0, slots))
                            break

                        if isinstance(callee, NativeFn):
                            args = stack[base + 1:]
                            del stack[base:]
                            try:
                                result = callee.call(args, line, col, self.filename)
                            except ErrorReport as report:
                                frame.ip = ip
                                raise ELRuntimeError(
                                    report.code, report.message, report.hint,
                                    report.line, report.col,
                                    {"message": report.message,
                                     "code": report.code,
                                     "line": report.line},
                                    self.trace())
                            stack.append(result)
                            continue

                        frame.ip = ip
                        if isinstance(callee, Module):
                            self.fail("E305",
                                      "'%s' is a module, not a function." % callee.name,
                                      "call one of its members, like %s.%s()"
                                      % (callee.name,
                                         next(iter(callee.members), "member")),
                                      line, col)
                        self.fail("E305",
                                  "Cannot call a %s — it is not a function."
                                  % type_name(callee), None, line, col)

                    elif op == Op.CLOSURE:
                        target = consts[code[ip]]
                        ip += 1
                        captured = []
                        for is_local, index in target.upvalues:
                            if is_local:
                                captured.append(frame.slots[index])
                            else:
                                captured.append(frame.closure.upvalues[index])
                        stack.append(Closure(target, captured))

                    elif op == Op.RETURN:
                        value = stack.pop()
                        frames.pop()
                        if not frames:
                            return value
                        stack.append(value)
                        break

                    elif op == Op.BUILD_LIST:
                        count = code[ip]
                        ip += 1
                        if count:
                            items = stack[-count:]
                            del stack[-count:]
                        else:
                            items = []
                        stack.append(items)

                    elif op == Op.BUILD_MAP:
                        count = code[ip]
                        ip += 1
                        result = {}
                        if count:
                            pairs = stack[-count * 2:]
                            del stack[-count * 2:]
                            for index in range(0, len(pairs), 2):
                                result[self.map_key(pairs[index])] = pairs[index + 1]
                        stack.append(result)

                    elif op == Op.GET_INDEX:
                        key = stack.pop()
                        obj = stack.pop()
                        stack.append(self.index_value(obj, key, lines[ip - 1], cols[ip - 1]))

                    elif op == Op.SET_INDEX:
                        value = stack.pop()
                        key = stack.pop()
                        obj = stack.pop()
                        self.set_index(obj, key, value, lines[ip - 1], cols[ip - 1])

                    elif op == Op.GET_PROP:
                        name = consts[code[ip]]
                        ip += 1
                        obj = stack.pop()
                        stack.append(self.prop_value(obj, name, lines[ip - 2], cols[ip - 2]))

                    elif op == Op.SET_PROP:
                        name = consts[code[ip]]
                        ip += 1
                        value = stack.pop()
                        obj = stack.pop()
                        if isinstance(obj, dict):
                            obj[name] = value
                        else:
                            self.fail("E308",
                                      "Cannot set '.%s' on a %s."
                                      % (name, type_name(obj)),
                                      "only maps have settable fields, e.g. m.%s = 1" % name,
                                      lines[ip - 2], cols[ip - 2])

                    elif op == Op.ITER_INIT:
                        value = stack.pop()
                        if isinstance(value, list):
                            stack.append(Iter(value))
                        elif isinstance(value, dict):
                            stack.append(Iter(list(value.keys())))
                        elif isinstance(value, str):
                            stack.append(Iter(list(value)))
                        else:
                            self.fail("E302",
                                      "'for ... in ...' needs a list, map or string, not a %s."
                                      % type_name(value), None,
                                      lines[ip - 1], cols[ip - 1])

                    elif op == Op.ITER_NEXT:
                        iterator = stack[-1]
                        self.steps += 1
                        if self.steps > self.step_limit:
                            self.fail("E310", "This loop ran too long and was stopped.",
                                      "check that the loop can end",
                                      lines[ip - 1], cols[ip - 1])
                        if iterator.index < len(iterator.items):
                            stack.append(iterator.items[iterator.index])
                            iterator.index += 1
                            ip += 1
                        else:
                            ip = code[ip]

                    elif op == Op.TRY:
                        self.handlers.append((len(frames) - 1, code[ip], len(stack)))
                        ip += 1

                    elif op == Op.END_TRY:
                        if self.handlers:
                            self.handlers.pop()

                    elif op == Op.RAISE:
                        value = stack.pop()
                        if isinstance(value, dict):
                            message = to_text(value.get("message", value))
                            code_name = to_text(value.get("code", "E309"))
                        else:
                            message = to_text(value)
                            code_name = "E309"
                            value = {"message": message, "code": code_name,
                                     "line": lines[ip - 1]}
                        frame.ip = ip
                        raise ELRuntimeError(code_name, message, None,
                                             lines[ip - 1], cols[ip - 1],
                                             value, self.trace(lines[ip - 1]))

                    elif op == Op.HALT:
                        return stack.pop() if stack else None

                    else:                              # pragma: no cover
                        frame.ip = ip
                        self.fail("E999", "Unknown instruction %d." % op)

            except ELRuntimeError as err:
                frame.ip = ip
                if not self.handlers:
                    raise
                frame_index, address, height = self.handlers.pop()
                del frames[frame_index + 1:]
                del stack[height:]
                frames[-1].ip = address
                stack.append(err.value)
                continue

    # -- operator helpers --------------------------------------------------
    def add_slow(self, a, b, line, col):
        if isinstance(a, str) or isinstance(b, str):
            return to_text(a) + to_text(b)
        if isinstance(a, list) and isinstance(b, list):
            return a + b
        if isinstance(a, dict) and isinstance(b, dict):
            merged = dict(a)
            merged.update(b)
            return merged
        if is_num(a) and is_num(b):
            return a + b
        self.fail("E302",
                  "Cannot use '+' between a %s and a %s." % (type_name(a), type_name(b)),
                  'convert first, e.g. num("...") or str(...)', line, col)

    def arith(self, op, a, b, line, col):
        if not (is_num(a) and is_num(b)):
            self.fail("E302",
                      "Cannot use '%s' between a %s and a %s."
                      % (op, type_name(a), type_name(b)),
                      'convert first, e.g. num("...") or str(...)', line, col)
        if op == "-":
            return a - b
        if op == "*":
            return a * b
        if op == "/":
            if b == 0:
                self.fail("E303", "Division by zero.",
                          "check the value on the right of '/'", line, col)
            if isinstance(a, int) and isinstance(b, int) and a % b == 0:
                return a // b
            return a / b
        if b == 0:
            self.fail("E303", "Division by zero.",
                      "check the value on the right of '%'", line, col)
        return a % b

    def compare(self, op, a, b, line, col):
        if is_num(a) and is_num(b):
            pass
        elif isinstance(a, str) and isinstance(b, str):
            pass
        else:
            self.fail("E302",
                      "Cannot compare a %s with a %s using '%s'."
                      % (type_name(a), type_name(b), op), None, line, col)
        if op == "<":
            return a < b
        if op == ">":
            return a > b
        if op == "<=":
            return a <= b
        return a >= b

    # -- containers --------------------------------------------------------
    def map_key(self, key):
        if isinstance(key, bool):
            return "yes" if key else "no"
        if isinstance(key, (int, float)):
            return str(int(key)) if float(key).is_integer() else str(key)
        return key

    def index_value(self, obj, key, line, col):
        if isinstance(obj, list):
            return obj[self.list_index(obj, key, line, col)]
        if isinstance(obj, dict):
            name = self.map_key(key)
            if name in obj:
                return obj[name]
            near = closest(str(name), [str(k) for k in obj.keys()])
            self.fail("E307", "This map has no key '%s'." % to_text(key),
                      ("did you mean '%s'?" % near) if near
                      else ("keys here: " + ", ".join(str(k) for k in obj.keys())
                            if obj else "the map is empty"),
                      line, col)
        if isinstance(obj, str):
            return obj[self.list_index(list(obj), key, line, col)]
        self.fail("E302", "Cannot index into a %s." % type_name(obj),
                  "only lists, maps and strings have items", line, col)

    def set_index(self, obj, key, value, line, col):
        if isinstance(obj, list):
            obj[self.list_index(obj, key, line, col)] = value
            return
        if isinstance(obj, dict):
            obj[self.map_key(key)] = value
            return
        self.fail("E308", "Cannot assign into a %s." % type_name(obj),
                  "only lists and maps hold items you can set", line, col)

    def list_index(self, items, key, line, col):
        if not is_num(key):
            self.fail("E306", "A list index must be a number, not a %s."
                      % type_name(key), None, line, col)
        index = int(key)
        if index < 0:
            index += len(items)
        if index < 0 or index >= len(items):
            self.fail("E306",
                      "Index %s is outside this list (it has %d item%s)."
                      % (to_text(key), len(items), "" if len(items) == 1 else "s"),
                      "valid indexes are 0 to %d" % (len(items) - 1) if items
                      else "the list is empty",
                      line, col)
        return index

    def prop_value(self, obj, name, line, col):
        if isinstance(obj, Module):
            try:
                return obj.get(name, line, col, self.filename)
            except ErrorReport as report:
                raise ELRuntimeError(report.code, report.message, report.hint,
                                     report.line, report.col,
                                     {"message": report.message,
                                      "code": report.code, "line": report.line},
                                     self.trace(report.line))
        if isinstance(obj, dict):
            if name in obj:
                return obj[name]
            near = closest(name, list(obj.keys()))
            self.fail("E307", "This map has no field '%s'." % name,
                      ("did you mean '%s'?" % near) if near
                      else ("fields here: " + ", ".join(str(k) for k in obj.keys())
                            if obj else "the map is empty"),
                      line, col)
        if isinstance(obj, str):
            self.fail("E302", "A string has no fields, so '.%s' does not work." % name,
                      "use a builtin instead, e.g. upper(s), len(s), substr(s, 0, 3)",
                      line, col)
        self.fail("E302", "A %s has no field '%s'." % (type_name(obj), name),
                  None, line, col)
