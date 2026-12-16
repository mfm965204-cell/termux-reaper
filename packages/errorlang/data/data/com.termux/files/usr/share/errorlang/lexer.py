"""Stage 2 — lexer: characters in, [Token] out.

Hand-written scanner, one pass, line and column tracked on every character so
errors can point at the exact spot. Comments are `//` or `#`.
"""

from errors import ErrorReport
from tokens import TT, KEYWORDS, Token

SINGLE = {
    "(": TT.LPAREN, ")": TT.RPAREN, "{": TT.LBRACE, "}": TT.RBRACE,
    "[": TT.LBRACKET, "]": TT.RBRACKET, ",": TT.COMMA, ":": TT.COLON,
    ".": TT.DOT, "+": TT.PLUS, "-": TT.MINUS, "*": TT.STAR, "/": TT.SLASH,
    "%": TT.PERCENT, "=": TT.EQ, "<": TT.LT, ">": TT.GT, "!": TT.BANG,
}

DOUBLE = {
    "..": TT.DOTDOT,
    "**": TT.STARSTAR,
    "==": TT.EQEQ, "!=": TT.NEQ, "<=": TT.LE, ">=": TT.GE,
    "+=": TT.PLUS_EQ, "-=": TT.MINUS_EQ, "*=": TT.STAR_EQ, "/=": TT.SLASH_EQ,
}

ESCAPES = {"n": "\n", "t": "\t", "r": "\r", "0": "\0", "\\": "\\",
           '"': '"', "'": "'"}


class Lexer:
    def __init__(self, source, filename="<input>"):
        self.src = source.replace("\r\n", "\n").replace("\r", "\n")
        self.filename = filename
        self.pos = 0
        self.line = 1
        self.col = 1
        self.tokens = []

    def peek(self, n=0):
        i = self.pos + n
        return self.src[i] if i < len(self.src) else ""

    def advance(self):
        ch = self.src[self.pos]
        self.pos += 1
        if ch == "\n":
            self.line += 1
            self.col = 1
        else:
            self.col += 1
        return ch

    def add(self, ttype, lexeme, literal, line, col):
        self.tokens.append(Token(ttype, lexeme, literal, line, col))

    def fail(self, code, message, line, col, hint=None):
        raise ErrorReport(code, line, col, message, hint, self.filename)

    def tokenize(self):
        src = self.src
        while self.pos < len(src):
            ch = self.peek()
            line, col = self.line, self.col

            if ch in " \t\n":
                self.advance()
                continue

            # comments
            if (ch == "/" and self.peek(1) == "/") or ch == "#":
                while self.pos < len(src) and self.peek() != "\n":
                    self.advance()
                continue

            # numbers
            if ch.isdigit():
                start = self.pos
                while self.peek().isdigit():
                    self.advance()
                is_float = False
                if self.peek() == "." and self.peek(1).isdigit():
                    is_float = True
                    self.advance()
                    while self.peek().isdigit():
                        self.advance()
                text = src[start:self.pos]
                try:
                    value = float(text) if is_float else int(text)
                except ValueError:
                    self.fail("E003", "Could not read the number '%s'." % text, line, col)
                self.add(TT.NUMBER, text, value, line, col)
                continue

            # strings
            if ch in "\"'":
                quote = ch
                self.advance()
                buf = []
                closed = False
                while self.pos < len(src):
                    c = self.advance()
                    if c == "\\":
                        nxt = self.peek()
                        if nxt in ESCAPES:
                            buf.append(ESCAPES[nxt])
                            self.advance()
                        elif nxt == "u" and len(src) >= self.pos + 5:
                            hexpart = src[self.pos + 1:self.pos + 5]
                            try:
                                buf.append(chr(int(hexpart, 16)))
                                for _ in range(5):
                                    self.advance()
                            except ValueError:
                                buf.append("\\u")
                        else:
                            buf.append(nxt)
                            if nxt:
                                self.advance()
                        continue
                    if c == quote:
                        closed = True
                        break
                    if c == "\n":
                        break
                    buf.append(c)
                if not closed:
                    self.fail("E002",
                              "This string is never closed with %s." % quote,
                              line, col,
                              "every string needs its closing %s on the same line"
                              % quote)
                self.add(TT.STRING, "".join(buf), "".join(buf), line, col)
                continue

            # names and keywords
            if ch.isalpha() or ch == "_":
                start = self.pos
                while self.peek().isalnum() or self.peek() == "_":
                    self.advance()
                text = src[start:self.pos]
                self.add(KEYWORDS.get(text, TT.IDENT), text, None, line, col)
                continue

            pair = src[self.pos:self.pos + 2]
            if pair in DOUBLE:
                self.advance()
                self.advance()
                self.add(DOUBLE[pair], pair, None, line, col)
                continue

            if ch in SINGLE:
                self.advance()
                self.add(SINGLE[ch], ch, None, line, col)
                continue

            hint = None
            if ch in "&|":
                hint = "use 'and' / 'or' instead of %s" % ch
            elif ch == ";":
                hint = "Errorlang does not need semicolons — one statement per line"
            self.fail("E001", "I don't know the character '%s'." % ch, line, col, hint)

        self.add(TT.EOF, "", None, self.line, self.col)
        return self.tokens


def tokenize(source, filename="<input>"):
    return Lexer(source, filename).tokenize()
