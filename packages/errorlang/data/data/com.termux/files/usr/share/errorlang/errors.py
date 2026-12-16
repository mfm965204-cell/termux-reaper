"""Errorlang error system.

One ErrorReport for every stage — lexer, parser, compiler, VM, stdlib — rendered
as one box. A runtime report also carries a call stack, so you can see how the
program got there.
"""

from __future__ import annotations

import textwrap

CODE_INFO = {
    # E0xx lexer
    "E001": ("LEXER ERROR", "Unknown character"),
    "E002": ("LEXER ERROR", "Unterminated string"),
    "E003": ("LEXER ERROR", "Malformed number"),
    # E1xx parser
    "E101": ("PARSE ERROR", "Expected '{'"),
    "E102": ("PARSE ERROR", "Missing value"),
    "E103": ("PARSE ERROR", "'return' outside function"),
    "E104": ("PARSE ERROR", "Unexpected token"),
    "E105": ("PARSE ERROR", "Expected ')'"),
    "E106": ("PARSE ERROR", "Expected a name"),
    "E107": ("PARSE ERROR", "Expected '}'"),
    "E108": ("PARSE ERROR", "Invalid assignment target"),
    "E109": ("PARSE ERROR", "Expected ']'"),
    "E110": ("PARSE ERROR", "Expected ':'"),
    "E111": ("PARSE ERROR", "Misplaced keyword"),
    # E2xx compile
    "E201": ("COMPILE ERROR", "Too many locals"),
    "E202": ("COMPILE ERROR", "Too many constants"),
    "E203": ("COMPILE ERROR", "Loop control outside a loop"),
    # E3xx runtime
    "E301": ("RUNTIME ERROR", "Undefined name"),
    "E302": ("RUNTIME ERROR", "Type mismatch"),
    "E303": ("RUNTIME ERROR", "Division by zero"),
    "E304": ("RUNTIME ERROR", "Bad arguments"),
    "E305": ("RUNTIME ERROR", "Not a function"),
    "E306": ("RUNTIME ERROR", "Index out of range"),
    "E307": ("RUNTIME ERROR", "Missing key"),
    "E308": ("RUNTIME ERROR", "Cannot assign"),
    "E309": ("RUNTIME ERROR", "Raised by the program"),
    "E310": ("RUNTIME ERROR", "Recursion too deep"),
    # E4xx system
    "E401": ("FILE ERROR", "File problem"),
    "E402": ("NETWORK ERROR", "Request failed"),
    "E403": ("SYSTEM ERROR", "System call failed"),
    "E404": ("DATA ERROR", "Invalid JSON"),
    "E405": ("SANDBOX ERROR", "Blocked by the sandbox"),
    "E406": ("SANDBOX ERROR", "Shell is switched off"),
    # E5xx native compiler
    "E501": ("NATIVE ERROR", "Not supported by the native compiler"),
    "E502": ("NATIVE ERROR", "Too many parameters"),
    "E503": ("NATIVE ERROR", "Too many locals"),
    "E504": ("NATIVE ERROR", "Out of memory"),
    "E156": ("TYPE ERROR", "Type mismatch"),
    # E1xx modules
    "E170": ("MODULE ERROR", "Cyclic import"),
    "E171": ("MODULE ERROR", "Duplicate function or export"),
    "E172": ("MODULE ERROR", "Module not found"),
    "E999": ("INTERNAL ERROR", "Interpreter bug"),
}


def levenshtein(a, b):
    if a == b:
        return 0
    if not a:
        return len(b)
    if not b:
        return len(a)
    prev = list(range(len(b) + 1))
    for i, ca in enumerate(a, 1):
        cur = [i]
        for j, cb in enumerate(b, 1):
            cur.append(min(prev[j] + 1, cur[j - 1] + 1, prev[j - 1] + (ca != cb)))
        prev = cur
    return prev[-1]


def closest(word, candidates, limit=2):
    best, best_d = None, limit + 1
    for cand in candidates:
        d = levenshtein(word, cand)
        if d < best_d:
            best, best_d = cand, d
    return best if best_d <= limit else None


class ErrorReport(Exception):
    """A structured error: code, position, message, hint, optional call stack."""

    def __init__(self, code, line=1, col=1, message="", hint=None,
                 filename="<input>", length=1, trace=None):
        super().__init__(message)
        self.code = code
        self.line = line if line and line > 0 else 1
        self.col = col if col and col > 0 else 1
        self.message = message
        self.hint = hint
        self.filename = filename
        self.length = max(1, int(length or 1))
        self.trace = list(trace or [])

    @property
    def stage(self):
        return CODE_INFO.get(self.code, ("ERROR", ""))[0]

    def headline(self):
        return "%s · %s" % (self.code, self.stage)

    def render(self, source_lines=None, width=58):
        total = width + 3

        def row(text=""):
            text = str(text)
            if len(text) > width:
                text = text[: width - 1] + "…"
            return "║ " + text.ljust(width) + "║"

        title = " ERRORLANG "
        out = ["╔═" + title + "═" * (total - 4 - len(title)) + "╗"]
        out.append(row(self.headline()))
        out.append(row("at %s:%d:%d" % (self.filename, self.line, self.col)))
        out.append(row())

        if source_lines:
            idx = self.line - 1
            start = max(0, idx - 1)
            stop = min(len(source_lines), idx + 2)
            for n in range(start, stop):
                code_line = source_lines[n].replace("\t", "    ").rstrip("\n")
                marker = ">" if n == idx else " "
                out.append(row("%s%3d | %s" % (marker, n + 1, code_line)))
                if n == idx:
                    pad = " " * (6 + max(0, self.col - 1))
                    out.append(row(pad + "^" * min(self.length, 30)))
            out.append(row())

        for para in textwrap.wrap(self.message, width - 3) or [""]:
            out.append(row(" " + para))
        if self.hint:
            for para in textwrap.wrap("Hint: " + self.hint, width - 3):
                out.append(row(" " + para))

        if self.trace:
            out.append(row())
            out.append(row(" call stack:"))
            for name, line in self.trace:
                out.append(row("   %-18s line %d" % (name, line)))

        out.append("╚" + "═" * (total - 2) + "╝")
        return "\n".join(out)


class NativeError(Exception):
    """Raised inside a Python builtin; the VM adds position and stack."""

    def __init__(self, code, message, hint=None):
        super().__init__(message)
        self.code = code
        self.message = message
        self.hint = hint
