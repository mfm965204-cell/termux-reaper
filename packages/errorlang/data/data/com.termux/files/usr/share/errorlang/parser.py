"""Stage 3b — the parser: [Token] in, AST out.

Hand-written recursive descent, one function per grammar rule. Precedence is
encoded by which rule calls which; there is no precedence table.

Grammar (low -> high):

    program    -> stmt* EOF
    stmt       -> let | fn | give | show | if | while | loop | for
                | stop | skip | block | assignment | exprStmt
    let        -> "let" IDENT "=" expr
    fn         -> "fn" IDENT "(" params? ")" block
    give       -> "give" expr?
    show       -> "show" (expr ("," expr)*)?
    if         -> "if" expr block ("else" (block | if))?
    while      -> "while" expr block
    loop       -> "loop" IDENT "from" expr "to" expr block
    for        -> "for" IDENT "in" expr block
    block      -> "{" stmt* "}"
    expr       -> or
    or         -> and ("or" and)*
    and        -> equality ("and" equality)*
    equality   -> comparison (("==" | "!=") comparison)*
    comparison -> term (("<" | ">" | "<=" | ">=") term)*
    term       -> factor (("+" | "-") factor)*
    factor     -> unary (("*" | "/" | "%") unary)*
    unary      -> ("-" | "not") unary | call
    call       -> primary ( "(" args? ")" | "[" expr "]" | "." IDENT )*
    primary    -> NUMBER | STRING | yes | no | nothing | IDENT
                | "(" expr ")" | list | map
"""

from ast_nodes import (
    Assign, Binary, Block, Call, ExprStmt, Fn, ForEach, Give, If, Index, Let,
    ListLit, Literal, Loop, MapLit, Member, Show, Skip, Stop, Unary, Variable,
    While,
)
from errors import ErrorReport
from tokens import TT

ASSIGN_OPS = {
    TT.PLUS_EQ: "+",
    TT.MINUS_EQ: "-",
    TT.STAR_EQ: "*",
    TT.SLASH_EQ: "/",
}


class Parser:
    def __init__(self, tokens, filename="<input>"):
        self.tokens = tokens
        self.i = 0
        self.filename = filename
        self.fn_depth = 0

    # -- token helpers -----------------------------------------------------
    def peek(self, n=0):
        idx = min(self.i + n, len(self.tokens) - 1)
        return self.tokens[idx]

    def previous(self):
        return self.tokens[self.i - 1]

    def check(self, *types):
        return self.peek().type in types

    def match(self, *types):
        if self.peek().type in types:
            self.i += 1
            return True
        return False

    def advance(self):
        tok = self.peek()
        if tok.type is not TT.EOF:
            self.i += 1
        return tok

    def fail(self, code, message, tok=None, hint=None):
        tok = tok or self.peek()
        raise ErrorReport(code, tok.line, tok.col, message, hint, self.filename)

    def consume(self, ttype, code, message, hint=None):
        if self.check(ttype):
            return self.advance()
        self.fail(code, message, None, hint)

    # -- statements --------------------------------------------------------
    def parse_program(self):
        stmts = []
        while not self.check(TT.EOF):
            stmts.append(self.parse_stmt())
        return stmts

    def parse_stmt(self):
        tok = self.peek()
        t = tok.type

        if t is TT.LET:
            return self.parse_let()
        if t is TT.FN:
            return self.parse_fn()
        if t is TT.GIVE:
            return self.parse_give()
        if t is TT.SHOW:
            return self.parse_show()
        if t is TT.IF:
            return self.parse_if()
        if t is TT.WHILE:
            return self.parse_while()
        if t is TT.LOOP:
            return self.parse_loop()
        if t is TT.FOR:
            return self.parse_for()
        if t is TT.STOP:
            self.advance()
            return Stop(tok.line, tok.col)
        if t is TT.SKIP:
            self.advance()
            return Skip(tok.line, tok.col)
        if t is TT.LBRACE:
            return self.parse_block()
        if t is TT.ELSE:
            self.fail("E104", "'else' must follow an if-block.", tok)
        if t is TT.RBRACE:
            self.fail("E104", "There is a '}' here with no matching '{'.", tok)
        return self.parse_expr_stmt()

    def parse_let(self):
        tok = self.advance()                      # let
        name = self.consume(TT.IDENT, "E106",
                            "'let' needs a name after it, like: let total = 0")
        if not self.match(TT.EQ):
            self.fail("E102", "'%s' needs a value: let %s = ..." % (name.lexeme, name.lexeme),
                      None, "for example: let %s = 0" % name.lexeme)
        value = self.parse_expr()
        return Let(name.lexeme, value, tok.line, tok.col)

    def parse_fn(self):
        tok = self.advance()                      # fn
        name = self.consume(TT.IDENT, "E106",
                            "A function needs a name: fn add(a, b) { ... }")
        self.consume(TT.LPAREN, "E104", "Expected '(' after the function name %s" % name.lexeme)
        params = []
        if not self.check(TT.RPAREN):
            while True:
                p = self.consume(TT.IDENT, "E106", "Parameter names must be plain names")
                params.append(p.lexeme)
                if not self.match(TT.COMMA):
                    break
        self.consume(TT.RPAREN, "E105", "Expected ')' after the parameter list")
        self.fn_depth += 1
        try:
            body = self.parse_block()
        finally:
            self.fn_depth -= 1
        return Fn(name.lexeme, params, body, tok.line, tok.col)

    def parse_give(self):
        tok = self.advance()                      # give
        if self.fn_depth == 0:
            self.fail("E103", "'give' can only be used inside a function.",
                      tok, "declare it with fn first, or use 'show' to print")
        if self.check(TT.RBRACE, TT.EOF):
            return Give(None, tok.line, tok.col)
        return Give(self.parse_expr(), tok.line, tok.col)

    def parse_show(self):
        tok = self.advance()                      # show
        values = []
        if not self.check(TT.RBRACE, TT.EOF):
            values.append(self.parse_expr())
            while self.match(TT.COMMA):
                values.append(self.parse_expr())
        return Show(values, tok.line, tok.col)

    def parse_if(self):
        tok = self.advance()                      # if
        cond = self.parse_expr()
        then_b = self.parse_block()
        else_b = None
        if self.match(TT.ELSE):
            if self.check(TT.IF):
                else_b = self.parse_if()
            else:
                else_b = self.parse_block()
        return If(cond, then_b, else_b, tok.line, tok.col)

    def parse_while(self):
        tok = self.advance()                      # while
        cond = self.parse_expr()
        body = self.parse_block()
        return While(cond, body, tok.line, tok.col)

    def parse_loop(self):
        tok = self.advance()                      # loop
        var = self.consume(TT.IDENT, "E106", "Expected a loop variable after 'loop'")
        self.consume(TT.FROM, "E104", "Expected 'from' after the loop variable",
                     "the shape is: loop i from 0 to 10 { ... }")
        start = self.parse_expr()
        self.consume(TT.TO, "E104", "Expected 'to' in the loop header",
                     "the shape is: loop i from 0 to 10 { ... }")
        end = self.parse_expr()
        body = self.parse_block()
        return Loop(var.lexeme, start, end, body, tok.line, tok.col)

    def parse_for(self):
        tok = self.advance()                      # for
        var = self.consume(TT.IDENT, "E106", "Expected a name after 'for'")
        self.consume(TT.IN, "E104", "Expected 'in' after the name",
                     "the shape is: for item in items { ... }")
        iterable = self.parse_expr()
        body = self.parse_block()
        return ForEach(var.lexeme, iterable, body, tok.line, tok.col)

    def parse_block(self):
        tok = self.consume(TT.LBRACE, "E101", "Expected '{' to start a block", None)
        stmts = []
        while not self.check(TT.RBRACE):
            if self.check(TT.EOF):
                self.fail("E107", "This block is never closed. Add a '}' at the end.",
                          tok)
            stmts.append(self.parse_stmt())
        self.advance()                            # }
        return Block(stmts, tok.line, tok.col)

    def parse_expr_stmt(self):
        expr = self.parse_expr()
        t = self.peek()
        if t.type is TT.EQ or t.type in ASSIGN_OPS:
            self.advance()
            if not isinstance(expr, (Variable, Index, Member)):
                self.fail("E108",
                          "You can only assign to a name, an item (a[0]) or a field (m.key).",
                          t)
            value = self.parse_expr()
            if t.type is not TT.EQ:
                value = Binary(expr, ASSIGN_OPS[t.type], value, t.line, t.col)
            return Assign(expr, value, t.line, t.col)
        return ExprStmt(expr, expr.line, expr.col)

    # -- expressions -------------------------------------------------------
    def parse_expr(self):
        return self.parse_or()

    def parse_or(self):
        left = self.parse_and()
        while self.check(TT.OR):
            tok = self.advance()
            right = self.parse_and()
            left = Binary(left, "or", right, tok.line, tok.col)
        return left

    def parse_and(self):
        left = self.parse_equality()
        while self.check(TT.AND):
            tok = self.advance()
            right = self.parse_equality()
            left = Binary(left, "and", right, tok.line, tok.col)
        return left

    def parse_equality(self):
        left = self.parse_comparison()
        while self.check(TT.EQEQ, TT.NEQ):
            tok = self.advance()
            op = "==" if tok.type is TT.EQEQ else "!="
            right = self.parse_comparison()
            left = Binary(left, op, right, tok.line, tok.col)
        return left

    def parse_comparison(self):
        left = self.parse_term()
        while self.check(TT.LT, TT.GT, TT.LE, TT.GE):
            tok = self.advance()
            op = {TT.LT: "<", TT.GT: ">", TT.LE: "<=", TT.GE: ">="}[tok.type]
            right = self.parse_term()
            left = Binary(left, op, right, tok.line, tok.col)
        return left

    def parse_term(self):
        left = self.parse_factor()
        while self.check(TT.PLUS, TT.MINUS):
            tok = self.advance()
            op = "+" if tok.type is TT.PLUS else "-"
            right = self.parse_factor()
            left = Binary(left, op, right, tok.line, tok.col)
        return left

    def parse_factor(self):
        left = self.parse_unary()
        while self.check(TT.STAR, TT.SLASH, TT.PERCENT):
            tok = self.advance()
            op = {TT.STAR: "*", TT.SLASH: "/", TT.PERCENT: "%"}[tok.type]
            right = self.parse_unary()
            left = Binary(left, op, right, tok.line, tok.col)
        return left

    def parse_unary(self):
        if self.check(TT.MINUS, TT.NOT):
            tok = self.advance()
            op = "-" if tok.type is TT.MINUS else "not"
            operand = self.parse_unary()
            return Unary(op, operand, tok.line, tok.col)
        return self.parse_call()

    def parse_call(self):
        expr = self.parse_primary()
        while True:
            if self.check(TT.LPAREN):
                tok = self.advance()
                args = []
                if not self.check(TT.RPAREN):
                    args.append(self.parse_expr())
                    while self.match(TT.COMMA):
                        args.append(self.parse_expr())
                self.consume(TT.RPAREN, "E105", "Expected ')' to close this call")
                expr = Call(expr, args, tok.line, tok.col)
            elif self.check(TT.LBRACKET):
                tok = self.advance()
                index = self.parse_expr()
                self.consume(TT.RBRACKET, "E109", "Expected ']' to close this index")
                expr = Index(expr, index, tok.line, tok.col)
            elif self.check(TT.DOT):
                tok = self.advance()
                name = self.consume(TT.IDENT, "E106", "Expected a field name after '.'")
                expr = Member(expr, name.lexeme, tok.line, tok.col)
            else:
                return expr

    def parse_primary(self):
        tok = self.peek()
        t = tok.type

        if t is TT.NUMBER or t is TT.STRING:
            self.advance()
            return Literal(tok.literal, tok.line, tok.col)
        if t is TT.YES:
            self.advance()
            return Literal(True, tok.line, tok.col)
        if t is TT.NO:
            self.advance()
            return Literal(False, tok.line, tok.col)
        if t is TT.NOTHING:
            self.advance()
            return Literal(None, tok.line, tok.col)
        if t is TT.IDENT:
            self.advance()
            return Variable(tok.lexeme, tok.line, tok.col)
        if t is TT.LPAREN:
            self.advance()
            expr = self.parse_expr()
            self.consume(TT.RPAREN, "E105", "Expected ')' to close this group")
            return expr
        if t is TT.LBRACKET:
            return self.parse_list()
        if t is TT.LBRACE:
            return self.parse_map()

        hint = None
        if t is TT.EQ:
            hint = "use '==' to compare two values"
        elif t is TT.EOF:
            hint = "the file ends in the middle of an expression"
        self.fail("E104", "I did not expect '%s' here." % (tok.lexeme or tok.type.name),
                  tok, hint)

    def parse_list(self):
        tok = self.advance()                      # [
        items = []
        if not self.check(TT.RBRACKET):
            items.append(self.parse_expr())
            while self.match(TT.COMMA):
                if self.check(TT.RBRACKET):
                    break
                items.append(self.parse_expr())
        self.consume(TT.RBRACKET, "E109", "Expected ']' to close this list")
        return ListLit(items, tok.line, tok.col)

    def parse_map(self):
        tok = self.advance()                      # {
        pairs = []
        if not self.check(TT.RBRACE):
            while True:
                if self.check(TT.IDENT) and self.peek(1).type is TT.COLON:
                    key_tok = self.advance()
                    key = Literal(key_tok.lexeme, key_tok.line, key_tok.col)
                else:
                    key = self.parse_expr()
                self.consume(TT.COLON, "E110", "Expected ':' after the key in this map",
                             'the shape is: {"name": "asha", "age": 20}')
                value = self.parse_expr()
                pairs.append((key, value))
                if not self.match(TT.COMMA):
                    break
                if self.check(TT.RBRACE):
                    break
        self.consume(TT.RBRACE, "E107", "Expected '}' to close this map")
        return MapLit(pairs, tok.line, tok.col)


def parse(tokens, filename="<input>"):
    return Parser(tokens, filename).parse_program()
