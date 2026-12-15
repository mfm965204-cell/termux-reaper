"""Token types and the keyword table for Errorlang."""

from enum import Enum, auto


class TT(Enum):
    # literals and names
    NUMBER = auto()
    STRING = auto()
    IDENT = auto()

    # keywords
    LET = auto()
    FN = auto()
    GIVE = auto()
    SHOW = auto()
    IF = auto()
    ELSE = auto()
    WHILE = auto()
    LOOP = auto()
    FROM = auto()
    TO = auto()
    FOR = auto()
    IN = auto()
    YES = auto()
    NO = auto()
    NOTHING = auto()
    AND = auto()
    OR = auto()
    NOT = auto()
    STOP = auto()
    SKIP = auto()

    # punctuation
    LPAREN = auto()
    RPAREN = auto()
    LBRACE = auto()
    RBRACE = auto()
    LBRACKET = auto()
    RBRACKET = auto()
    COMMA = auto()
    COLON = auto()
    DOT = auto()

    # operators
    PLUS = auto()
    MINUS = auto()
    STAR = auto()
    SLASH = auto()
    PERCENT = auto()
    PLUS_EQ = auto()
    MINUS_EQ = auto()
    STAR_EQ = auto()
    SLASH_EQ = auto()
    EQ = auto()
    EQEQ = auto()
    BANG = auto()
    NEQ = auto()
    LT = auto()
    GT = auto()
    LE = auto()
    GE = auto()

    EOF = auto()


KEYWORDS = {
    "let": TT.LET,
    "fn": TT.FN,
    "give": TT.GIVE,
    "show": TT.SHOW,
    "if": TT.IF,
    "else": TT.ELSE,
    "while": TT.WHILE,
    "loop": TT.LOOP,
    "from": TT.FROM,
    "to": TT.TO,
    "for": TT.FOR,
    "in": TT.IN,
    "yes": TT.YES,
    "no": TT.NO,
    "nothing": TT.NOTHING,
    "and": TT.AND,
    "or": TT.OR,
    "not": TT.NOT,
    "stop": TT.STOP,
    "skip": TT.SKIP,
}


class Token:
    __slots__ = ("type", "lexeme", "literal", "line", "col")

    def __init__(self, type, lexeme, literal, line, col):
        self.type = type
        self.lexeme = lexeme
        self.literal = literal
        self.line = line
        self.col = col

    def __repr__(self):
        return "Token(%s, %r, %d:%d)" % (self.type.name, self.lexeme, self.line, self.col)
