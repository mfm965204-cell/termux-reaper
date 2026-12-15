"""The fast engine: generate Python, run it, map any error back to the source.

Same language, same errors, same library — only the engine differs. A failure
inside generated Python carries a line number in the generated file, so the
traceback is walked and translated back to the .el line and column before the
report is built.
"""

import sys
import traceback

import runtime
from codegen import generate
from errors import ErrorReport
from vm import VM


def _clean_name(py_name):
    name = py_name
    if name.startswith("f_"):
        name = name[2:]
    if name == "anonymous" or name.startswith("anonymous_"):
        return "<fn>"
    parts = name.rsplit("_", 1)
    if len(parts) == 2 and parts[1].isdigit():
        name = parts[0]
    return name


def _translate(exc, mapping, filename, line_offset=0):
    """Turn a traceback into (line, col, [(function, line), ...])."""
    frames = [f for f in traceback.extract_tb(exc.__traceback__)
              if f.filename.startswith("<errorlang:")]
    if not frames:
        return 1, 1, []
    trace = []
    line = 1
    col = 1
    for frame in frames:
        index = frame.lineno - 1
        if 0 <= index < len(mapping):
            source_line, source_col = mapping[index]
        else:
            source_line, source_col = 1, 1
        trace.append((_clean_name(frame.name), source_line))
        line, col = source_line, source_col
    trace.reverse()
    return line, col, trace[:12]


def run(statements, filename="<input>", args=None, out=None):
    machine = VM(filename=filename, args=args, out=out)
    globals_ = dict(machine.globals)
    source, mapping = generate(statements, filename, known=set(globals_))

    namespace = {("_" + name): value for name, value in runtime.HELPERS.items()}
    namespace["_G"] = globals_
    namespace["__name__"] = "__errorlang__"

    try:
        code = compile(source, "<errorlang:%s>" % filename, "exec")
    except SyntaxError as exc:                        # a bug in the generator
        raise ErrorReport("E999", 1, 1,
                          "The generated Python did not compile: %s" % exc,
                          "this is a bug in the fast engine — try without --fast",
                          filename)

    try:
        exec(code, namespace)
    except (runtime.RuntimeFault, ErrorReport) as exc:
        line, col, trace = _translate(exc, mapping, filename)
        message = getattr(exc, "message", str(exc))
        hint = getattr(exc, "hint", None)
        code_name = getattr(exc, "code", "E999")
        raise ErrorReport(code_name, line, col, message, hint, filename,
                          trace=trace)
    except SystemExit:
        raise
    except RecursionError:
        raise ErrorReport("E310", 1, 1,
                          "This program recursed too deeply and was stopped.",
                          "a recursive function needs a stop condition",
                          filename)
    except BrokenPipeError:
        raise
    except Exception as exc:                          # a real Python error
        line, col, trace = _translate(exc, mapping, filename)
        raise ErrorReport("E999", line, col,
                          "%s: %s" % (type(exc).__name__, exc),
                          "this is a bug in the fast engine — try without --fast",
                          filename, trace=trace)
    return machine


def debug_source(statements, filename="<input>"):
    """The generated Python, for --python."""
    machine = VM(filename=filename)
    return generate(statements, filename, known=set(machine.globals))
