"""Errorlang error system.

One structured ErrorReport is raised by every stage (lexer, parser, interpreter,
stdlib) and rendered as a single boxed report. This is the signature feature of
the language, so every error carries a code, a position, a plain-English message
and an optional hint.
"""

from __future__ import annotations

import textwrap

# code -> (stage label, short description)
CODE_INFO = {
    # E0xx lexer
    "E001": ("LEXER ERROR", "Unknown character"),
    "E002": ("LEXER ERROR", "Unterminated string"),
    "E003": ("LEXER ERROR", "Malformed number"),
    # E1xx parser
    "E101": ("PARSE ERROR", "Expected '{'"),
    "E102": ("PARSE ERROR", "Missing value"),
    "E103": ("PARSE ERROR", "'give' outside function"),
    "E104": ("PARSE ERROR", "Unexpected token"),
    "E105": ("PARSE ERROR", "Expected ')'"),
    "E106": ("PARSE ERROR", "Expected a name"),
    "E107": ("PARSE ERROR", "Expected '}'"),
    "E108": ("PARSE ERROR", "Invalid assignment target"),
    "E109": ("PARSE ERROR", "Expected ']'"),
    "E110": ("PARSE ERROR", "Expected ':'"),
    # E2xx runtime
    "E201": ("RUNTIME ERROR", "Undefined variable"),
    "E202": ("RUNTIME ERROR", "Type mismatch"),
    "E203": ("RUNTIME ERROR", "Division by zero"),
    "E204": ("RUNTIME ERROR", "Bad arguments"),
    "E205": ("RUNTIME ERROR", "Not a function"),
    "E206": ("RUNTIME ERROR", "Index out of range"),
    "E207": ("RUNTIME ERROR", "Missing key"),
    "E208": ("RUNTIME ERROR", "Cannot assign"),
    "E209": ("RUNTIME ERROR", "User error"),
    # E3xx stdlib / system
    "E301": ("FILE ERROR", "File problem"),
    "E302": ("NETWORK ERROR", "Request failed"),
    "E303": ("SYSTEM ERROR", "System call failed"),
    "E304": ("DATA ERROR", "Invalid JSON"),
    "E999": ("INTERNAL ERROR", "Interpreter bug"),
}


def levenshtein(a, b):
    """Small edit-distance used for 'did you mean' hints."""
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
    """Nearest candidate within `limit` edits, or None."""
    best, best_d = None, limit + 1
    for cand in candidates:
        d = levenshtein(word, cand)
        if d < best_d:
            best, best_d = cand, d
    return best if best_d <= limit else None


class ErrorReport(Exception):
    """A structured error: code, position, message, optional hint."""

    def __init__(self, code, line=1, col=1, message="", hint=None,
                 filename="<input>", length=1):
        super().__init__(message)
        self.code = code
        self.line = line if line and line > 0 else 1
        self.col = col if col and col > 0 else 1
        self.message = message
        self.hint = hint
        self.filename = filename
        self.length = max(1, int(length or 1))

    @property
    def stage(self):
        return CODE_INFO.get(self.code, ("ERROR", ""))[0]

    def headline(self):
        return "%s · %s" % (self.code, self.stage)

    def render(self, source_lines=None, width=58):
        """Draw the boxed report. `source_lines` is the original file, split."""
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

        out.append("╚" + "═" * (total - 2) + "╝")
        return "\n".join(out)


class NativeError(Exception):
    """Raised inside a native (Python) builtin; the caller adds line/col."""

    def __init__(self, code, message, hint=None):
        super().__init__(message)
        self.code = code
        self.message = message
        self.hint = hint
