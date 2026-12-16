"""Token kinds and the keyword table.

Two keyword sets are accepted, so the language reads like Python and like the
original Errorlang at the same time:

    def / fn      return / give     print / show
    let / var     break / stop      continue / skip
    True / true / yes               False / false / no
    None / nothing / nil            elif / else if
"""

from enum import Enum, auto


class TT(Enum):
    NUMBER = auto()
    STRING = auto()
    IDENT = auto()

    LET = auto()
    FN = auto()
    GIVE = auto()
    SHOW = auto()
    IF = auto()
    ELIF = auto()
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
    DOHRAO = auto()
    TRY = auto()
    CATCH = auto()
    RAISE = auto()

    SHAMIL = auto()      # import
    EXPORT = auto()      # export

    # natural-language statement sugar:  x ma 1 add karo
    MA = auto()
    ADD = auto()
    KARO = auto()

    LPAREN = auto()
    RPAREN = auto()
    LBRACE = auto()
    RBRACE = auto()
    LBRACKET = auto()
    RBRACKET = auto()
    COMMA = auto()
    COLON = auto()
    DOT = auto()
    DOTDOT = auto()
    STARSTAR = auto()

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
    # --- Roman-Urdu surface syntax (the primary spelling in v2.0) ---------
    "maan_lo": TT.LET,          # let / var
    "kaam": TT.FN,              # def / fn
    "likho": TT.SHOW,           # print / show
    "wapis_do": TT.GIVE,        # return / give
    "agar": TT.IF,              # if
    "warna": TT.ELSE,           # else
    "warna_agar": TT.ELIF,      # elif
    "jab_tak": TT.WHILE,        # while
    "har": TT.FOR,              # for
    "mein": TT.IN,              # in
    "ginti": TT.LOOP,           # loop
    "se": TT.FROM,              # from
    "tak": TT.TO,               # to
    "ruk_jao": TT.STOP,         # break / stop
    "jaari_rakho": TT.SKIP,     # continue / skip
    "koshish": TT.TRY,          # try
    "pakdo": TT.CATCH,          # catch / except
    "uthao": TT.RAISE,          # raise
    "haan": TT.YES,             # true / yes
    "nahi": TT.NO,              # false / no
    "kuch_nahi": TT.NOTHING,    # none / nothing
    "aur": TT.AND,              # and
    "ya": TT.OR,                # or
    # --- more Roman spellings (every one is an alias, nothing is removed) ---
    "rakho": TT.LET, "banao": TT.LET,
    "amal": TT.FN,
    "wapas_do": TT.GIVE, "lauta_do": TT.GIVE,
    "dikhao": TT.SHOW, "chhapo": TT.SHOW,
    "nahi_to": TT.ELSE,
    "jabtak": TT.WHILE,
    "todo": TT.STOP, "aage_barho": TT.SKIP,
    "ulta": TT.NOT,
    "sach": TT.YES, "jhoot": TT.NO,
    "lao": TT.SHAMIL, "bhejo": TT.EXPORT,
    "dohrao": TT.DOHRAO,
    "shamil": TT.SHAMIL, "import": TT.SHAMIL,
    "export": TT.EXPORT,
    # declarations
    "let": TT.LET, "var": TT.LET,
    "fn": TT.FN, "def": TT.FN,
    # output and return
    "show": TT.SHOW, "print": TT.SHOW,
    "give": TT.GIVE, "return": TT.GIVE,
    # control flow
    "if": TT.IF, "elif": TT.ELIF, "else": TT.ELSE,
    "while": TT.WHILE, "for": TT.FOR, "in": TT.IN,
    "loop": TT.LOOP, "from": TT.FROM, "to": TT.TO,
    "break": TT.STOP, "stop": TT.STOP,
    "continue": TT.SKIP, "skip": TT.SKIP,
    # errors
    "try": TT.TRY, "catch": TT.CATCH, "except": TT.CATCH,
    "raise": TT.RAISE,
    # operators
    "and": TT.AND, "or": TT.OR, "not": TT.NOT,
    # literals
    "yes": TT.YES, "true": TT.YES, "True": TT.YES,
    "no": TT.NO, "false": TT.NO, "False": TT.NO,
    "nothing": TT.NOTHING, "None": TT.NOTHING, "nil": TT.NOTHING,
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
