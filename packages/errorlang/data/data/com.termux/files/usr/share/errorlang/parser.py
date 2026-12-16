"""Stage 3b — parser: [Token] in, AST out.

Hand-written recursive descent, one function per grammar rule; precedence is
encoded by which rule calls which, so there is no precedence table to get wrong.

    program    -> stmt* EOF
    stmt       -> let | fn | give | show | if | while | loop | for
                | break | continue | try | raise | block | assignment | exprStmt
    let        -> ("let"|"var") IDENT "=" expr
    fn         -> ("def"|"fn") IDENT "(" params? ")" block
    give       -> ("return"|"give") expr?
    show       -> ("print"|"show") (expr ("," expr)*)?
    if         -> "if" expr block (("elif" expr block)* ("else" block)? | "else" block)?
    while      -> "while" expr block
    loop       -> "loop" IDENT "from" expr "to" expr block
    for        -> "for" IDENT "in" expr block
    try        -> "try" block ("catch" IDENT? block)
    raise      -> "raise" expr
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
    Assign, Binary, Block, Call, ExprStmt, Fn, FnExpr, ForEach, Give, If, Index, Let,
    Import, ListLit, Literal, Loop, MapLit, Member, Raise, Show, Skip, Stop, Try,
    Unary, Variable, While,
)
from errors import ErrorReport
from lexer import Lexer
from tokens import TT

COMPARISON_WORDS = {
    "bada": ">", "bada_ya_barabar": ">=", "chhota": "<",
    "chhota_ya_barabar": "<=", "barabar": "==", "nahi_barabar": "!=",
}

PHRASE_WORDS = {"ma", "se", "ko"}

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
        return self.tokens[min(self.i + n, len(self.tokens) - 1)]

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
        if t is TT.EXPORT:
            tok = self.advance()
            if not self.check(TT.FN):
                self.fail("E104", "'export' must come before a function declaration.",
                          tok, "write: export kaam name(...) { ... }")
            node = self.parse_fn()
            node.exported = True
            return node
        if t is TT.SHAMIL:
            tok = self.advance()
            names = None
            if self.check(TT.LBRACE):
                self.advance()
                names = []
                while True:
                    name = self.consume(TT.IDENT, "E106", "Expected a name to import")
                    names.append(name.lexeme)
                    if not self.match(TT.COMMA):
                        break
                self.consume(TT.RBRACE, "E107", "Expected '}' after the name list")
                word = self.peek()
                if word.lexeme != "from":
                    self.fail("E104", "Expected 'from' after the name list", word,
                              'write: shamil { a, b } from "mod"')
                self.advance()
            path = self.consume(TT.STRING, "E104",
                                "'shamil' needs a module name in quotes",
                                'write: shamil "mathx"')
            alias = None
            word = self.peek()
            if word.lexeme == "as":
                self.advance()
                alias = self.consume(TT.IDENT, "E106",
                                     "Expected a name after 'as'").lexeme
            node = Import(path.literal, tok.line, tok.col)
            node.names = names
            node.alias = alias
            return node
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
        if t is TT.DOHRAO:
            tok = self.advance()
            count = self.parse_expr()
            word = self.peek()
            if word.lexeme != "dafa":
                self.fail("E104", "Expected 'dafa' after the count", word,
                          "write: dohrao 3 dafa { ... }")
            self.advance()
            body = self.parse_block()
            return Loop("#dafa", Literal(0, tok.line, tok.col), count, body,
                        tok.line, tok.col)
        if t is TT.TRY:
            return self.parse_try()
        if t is TT.RAISE:
            return self.parse_raise()
        if t is TT.LBRACE:
            return self.parse_block()
        if t is TT.ELSE or t is TT.ELIF:
            self.fail("E104", "'%s' must follow an if-block." % tok.lexeme, tok)
        if t is TT.CATCH:
            self.fail("E104", "'catch' must follow a try-block.", tok)
        if t is TT.RBRACE:
            self.fail("E104", "There is a '}' here with no matching '{'.", tok)
        return self.parse_expr_stmt()

    def parse_let(self):
        tok = self.advance()
        if self.check(TT.LBRACKET):              # maan_lo [a, b] = xs
            self.advance()
            names = []
            while True:
                names.append(self.consume(TT.IDENT, "E106",
                                          "Expected a name in the pattern"))
                if not self.match(TT.COMMA):
                    break
            self.consume(TT.RBRACKET, "E109", "Expected ']' after the names")
            self.consume(TT.EQ, "E102", "Destructuring needs a value: [a, b] = ...")
            value = self.parse_expr()
            temp = "#destructure_%d" % len(names)
            stmts = [Let(temp, value, tok.line, tok.col)]
            for position, name in enumerate(names):
                stmts.append(Let(name.lexeme,
                                 Index(Variable(temp, tok.line, tok.col),
                                       Literal(position, tok.line, tok.col),
                                       tok.line, tok.col),
                                 tok.line, tok.col))
            block = Block(stmts, tok.line, tok.col)
            block.scoped = False          # a, b belong to the enclosing scope
            return block
        name = self.consume(TT.IDENT, "E106",
                            "'%s' needs a name after it, like: let total = 0"
                            % tok.lexeme)
        if not self.match(TT.EQ):
            self.fail("E102",
                      "'%s' needs a value: %s %s = ..."
                      % (tok.lexeme, tok.lexeme, name.lexeme),
                      None, "for example: let %s = 0" % name.lexeme)
        value = self.parse_expr()
        return Let(name.lexeme, value, tok.line, tok.col)

    def parse_fn(self):
        tok = self.advance()
        name = self.consume(TT.IDENT, "E106",
                            "A function needs a name: def add(a, b) { ... }")
        self.consume(TT.LPAREN, "E104",
                     "Expected '(' after the function name %s" % name.lexeme)
        params = []
        param_types = []
        if not self.check(TT.RPAREN):
            while True:
                p = self.consume(TT.IDENT, "E106", "Parameter names must be plain names")
                if any(p.lexeme == existing for existing in params):
                    self.fail("E104", "The parameter '%s' is listed twice." % p.lexeme,
                              p, "give each parameter its own name")
                params.append(p.lexeme)
                hint = "koi_bhi"
                if self.match(TT.COLON):        # optional type hint
                    hint = self.consume(TT.IDENT, "E106",
                                        "Expected a type name after ':'").lexeme
                param_types.append(hint)
                if not self.match(TT.COMMA):
                    break
        self.consume(TT.RPAREN, "E105", "Expected ')' after the parameter list")
        return_type = None
        if self.match(TT.COLON):                # optional return type hint
            return_type = self.consume(TT.IDENT, "E106",
                                       "Expected a type name after ':'").lexeme
        self.fn_depth += 1
        try:
            body = self.parse_block()
        finally:
            self.fn_depth -= 1
        node = Fn(name.lexeme, params, body, tok.line, tok.col)
        node.param_types = param_types
        node.return_type = return_type
        return node

    def parse_give(self):
        tok = self.advance()
        if self.fn_depth == 0:
            self.fail("E103",
                      "'%s' can only be used inside a function." % tok.lexeme,
                      tok, "declare it with def first, or use print to show a value")
        if self.check(TT.RBRACE, TT.EOF):
            return Give(None, tok.line, tok.col)
        return Give(self.parse_expr(), tok.line, tok.col)

    def parse_fn_expr(self):
        tok = self.advance()                      # def / fn
        self.consume(TT.LPAREN, "E104",
                     "Expected '(' after 'def' when making a function value")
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
        return FnExpr(params, body, tok.line, tok.col)

    def parse_show(self):
        tok = self.advance()
        values = []
        if not self.check(TT.RBRACE, TT.EOF):
            values.append(self.parse_expr())
            while self.match(TT.COMMA):
                values.append(self.parse_expr())
        return Show(values, tok.line, tok.col)

    def parse_if(self):
        tok = self.advance()
        cond = self.parse_expr()
        then_b = self.parse_block()
        else_b = None
        if self.match(TT.ELIF):
            self.i -= 1                       # treat 'elif' exactly like 'if'
            else_b = self.parse_if()
        elif self.match(TT.ELSE):
            if self.check(TT.IF):             # 'else if' works too
                else_b = self.parse_if()
            else:
                else_b = self.parse_block()
        return If(cond, then_b, else_b, tok.line, tok.col)

    def parse_while(self):
        tok = self.advance()
        cond = self.parse_expr()
        body = self.parse_block()
        return While(cond, body, tok.line, tok.col)

    def parse_loop(self):
        tok = self.advance()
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
        tok = self.advance()
        var = self.consume(TT.IDENT, "E106", "Expected a name after 'for'")
        self.consume(TT.IN, "E104", "Expected 'in' after the name",
                     "the shape is: for item in items { ... }")
        iterable = self.parse_expr()
        body = self.parse_block()
        return ForEach(var.lexeme, iterable, body, tok.line, tok.col)

    def parse_try(self):
        tok = self.advance()
        body = self.parse_block()
        if not self.match(TT.CATCH):
            self.fail("E104", "'try' needs a 'catch' block after it.",
                      None, "the shape is: try { ... } catch err { ... }")
        name = "err"
        if self.check(TT.IDENT):
            name = self.advance().lexeme
        catch_body = self.parse_block()
        return Try(body, name, catch_body, tok.line, tok.col)

    def parse_raise(self):
        tok = self.advance()
        value = self.parse_expr()
        return Raise(value, tok.line, tok.col)

    def parse_block(self):
        tok = self.consume(TT.LBRACE, "E101", "Expected '{' to start a block")
        stmts = []
        while not self.check(TT.RBRACE):
            if self.check(TT.EOF):
                self.fail("E107",
                          "This block is never closed. Add a '}' at the end.", tok)
            stmts.append(self.parse_stmt())
        self.advance()
        return Block(stmts, tok.line, tok.col)

    def parse_expr_stmt(self):
        expr = self.parse_expr()

        # natural-language statements, recognised by spelling so that words
        # like `add`, `ma`, `se` and `ko` stay usable as identifiers
        if (self.peek().type is TT.IDENT and self.peek().lexeme in PHRASE_WORDS) \
                or self.peek().type is TT.FROM:      # 'se' is also a loop keyword
            sugar = self.parse_phrase(expr)
            if sugar is not None:
                return sugar

        if self.peek().type is TT.IDENT and self.peek().lexeme == "ma":
            sugar = self.advance()
            if not isinstance(expr, (Variable, Index, Member)):
                self.fail("E108", "'... ma ... add karo' needs a name on the left.",
                          sugar, "for example: total ma 1 add karo")
            amount = self.parse_expr()
            word = self.peek()
            if not (word.type is TT.IDENT and word.lexeme == "add"):
                self.fail("E104",
                          "Expected 'add' in the phrase '<name> ma <value> add karo'",
                          word)
            self.advance()
            word = self.peek()
            if not (word.type is TT.IDENT and word.lexeme == "karo"):
                self.fail("E104", "Expected 'karo' to finish the phrase", word)
            self.advance()
            return Assign(expr, Binary(expr, "+", amount, sugar.line, sugar.col),
                          sugar.line, sugar.col)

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
    def parse_phrase(self, target):
        """x ma 1 add karo | x se 5 nikaalo | x ko 2 se zarb do | ..."""
        word = self.peek()
        if not isinstance(target, (Variable, Index, Member)):
            self.fail("E108",
                      "The phrase starting with '%s' needs a name on the left."
                      % word.lexeme, word,
                      "for example: total ma 1 add karo")
        self.advance()

        def binary(op, amount):
            return Assign(target, Binary(target, op, amount, word.line, word.col),
                          word.line, word.col)

        def expect(text):
            tok = self.peek()
            if tok.lexeme != text:          # 'se' lexes as a keyword, so match text
                self.fail("E104", "Expected '%s' to finish the phrase" % text, tok)

        if word.lexeme == "ma":
            amount = self.parse_expr()
            tok = self.peek()
            if tok.type is TT.IDENT and tok.lexeme == "add":
                self.advance()
                expect("karo")
                self.advance()
                return binary("+", amount)
            if tok.type is TT.IDENT and tok.lexeme == "daalo":
                self.advance()
                return ExprStmt(Call(Variable("push", word.line, word.col),
                                     [target, amount], word.line, word.col),
                                word.line, word.col)
            self.fail("E104",
                      "Expected 'add karo' or 'daalo' after '<name> ma <value>'", tok)

        if word.lexeme == "se":
            tok = self.peek()
            if tok.type is TT.IDENT and tok.lexeme == "aakhri":
                self.advance()
                expect("nikaalo")
                self.advance()
                return ExprStmt(Call(Variable("pop", word.line, word.col),
                                     [target], word.line, word.col),
                                word.line, word.col)
            amount = self.parse_expr()
            expect("nikaalo")
            self.advance()
            return binary("-", amount)

        # ko <value> se zarb do | ko <value> se taqseem karo
        amount = self.parse_expr()
        expect("se")
        self.advance()
        tok = self.peek()
        if tok.type is TT.IDENT and tok.lexeme == "zarb":
            self.advance()
            expect("do")
            self.advance()
            return binary("*", amount)
        if tok.type is TT.IDENT and tok.lexeme == "taqseem":
            self.advance()
            expect("karo")
            self.advance()
            return binary("/", amount)
        self.fail("E104", "Expected 'zarb do' or 'taqseem karo'", tok)

    def parse_expr(self):
        left = self.parse_or()
        if self.check(TT.DOTDOT):                 # 1..10  ->  range(1, 11)
            tok = self.advance()
            right = self.parse_or()
            return Call(Variable("range", tok.line, tok.col),
                        [left, Binary(right, "+", Literal(1, tok.line, tok.col),
                                      tok.line, tok.col)], tok.line, tok.col)
        return left

    def parse_or(self):
        left = self.parse_and()
        while self.check(TT.OR):
            tok = self.advance()
            left = Binary(left, "or", self.parse_and(), tok.line, tok.col)
        return left

    def parse_and(self):
        left = self.parse_equality()
        while self.check(TT.AND):
            tok = self.advance()
            left = Binary(left, "and", self.parse_equality(), tok.line, tok.col)
        return left

    def parse_equality(self):
        left = self.parse_comparison()
        while self.check(TT.EQEQ, TT.NEQ):
            tok = self.advance()
            op = "==" if tok.type is TT.EQEQ else "!="
            left = Binary(left, op, self.parse_comparison(), tok.line, tok.col)
        return left

    def parse_comparison(self):
        left = self.parse_term()
        chain = []
        while True:
            if self.check(TT.LT, TT.GT, TT.LE, TT.GE, TT.EQEQ, TT.NEQ) and not chain:
                tok = self.advance()
                op = {TT.LT: "<", TT.GT: ">", TT.LE: "<=", TT.GE: ">=",
                      TT.EQEQ: "==", TT.NEQ: "!="}[tok.type]
                right = self.parse_term()
                chain.append(Binary(left, op, right, tok.line, tok.col))
                left = right
                if self.check(TT.LT, TT.GT, TT.LE, TT.GE, TT.EQEQ, TT.NEQ):
                    continue
                return chain[0]
            if chain and self.check(TT.LT, TT.GT, TT.LE, TT.GE, TT.EQEQ, TT.NEQ):
                tok = self.advance()
                op = {TT.LT: "<", TT.GT: ">", TT.LE: "<=", TT.GE: ">=",
                      TT.EQEQ: "==", TT.NEQ: "!="}[tok.type]
                right = self.parse_term()
                chain.append(Binary(left, op, right, tok.line, tok.col))
                left = right
                continue
            if chain:
                node = chain[0]
                for piece in chain[1:]:
                    node = Binary(node, "and", piece, piece.line, piece.col)
                return node
            break
        while True:
            if self.check(TT.LT, TT.GT, TT.LE, TT.GE):
                tok = self.advance()
                op = {TT.LT: "<", TT.GT: ">", TT.LE: "<=", TT.GE: ">="}[tok.type]
                left = Binary(left, op, self.parse_term(), tok.line, tok.col)
                continue
            word = self.peek()
            if word.type is TT.IDENT and word.lexeme in COMPARISON_WORDS:
                self.advance()
                if self.check(TT.IDENT) and self.peek().lexeme == "hai":
                    self.advance()
                op = COMPARISON_WORDS[word.lexeme]
                left = Binary(left, op, self.parse_term(), word.line, word.col)
                continue
            return left

    def parse_term(self):
        left = self.parse_factor()
        while self.check(TT.PLUS, TT.MINUS):
            tok = self.advance()
            op = "+" if tok.type is TT.PLUS else "-"
            left = Binary(left, op, self.parse_factor(), tok.line, tok.col)
        return left

    def parse_factor(self):
        left = self.parse_unary()
        while self.check(TT.STAR, TT.SLASH, TT.PERCENT, TT.STARSTAR):
            tok = self.advance()
            if tok.type is TT.STARSTAR:           # a ** b  ->  math.pow(a, b)
                left = Call(Member(Variable("math", tok.line, tok.col), "pow",
                                   tok.line, tok.col),
                            [left, self.parse_unary()], tok.line, tok.col)
                continue
            op = {TT.STAR: "*", TT.SLASH: "/", TT.PERCENT: "%"}[tok.type]
            left = Binary(left, op, self.parse_unary(), tok.line, tok.col)
        return left

    def parse_unary(self):
        if self.check(TT.MINUS, TT.NOT):
            tok = self.advance()
            op = "-" if tok.type is TT.MINUS else "not"
            return Unary(op, self.parse_unary(), tok.line, tok.col)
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
                start = self.parse_expr()
                if self.check(TT.COLON):          # xs[a:b] -> slice(xs, a, b)
                    self.advance()
                    end = None
                    if not self.check(TT.RBRACKET):
                        end = self.parse_expr()
                    self.consume(TT.RBRACKET, "E109",
                                 "Expected ']' to close this slice")
                    args = [expr, start] if end is not None else [expr, start, Literal(None, tok.line, tok.col)]
                    if end is not None:
                        args = [expr, start, end]
                    expr = Call(Variable("slice", tok.line, tok.col), args,
                                tok.line, tok.col)
                    continue
                self.consume(TT.RBRACKET, "E109", "Expected ']' to close this index")
                expr = Index(expr, start, tok.line, tok.col)
            elif self.check(TT.DOT):
                tok = self.advance()
                name = self.consume(TT.IDENT, "E106", "Expected a field name after '.'")
                expr = Member(expr, name.lexeme, tok.line, tok.col)
            else:
                return expr

    def parse_primary(self):
        tok = self.peek()
        t = tok.type

        if t is TT.NUMBER:
            self.advance()
            return Literal(tok.literal, tok.line, tok.col)
        if t is TT.STRING:
            self.advance()
            if "{" in tok.literal:
                return self.interpolate(tok)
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
        if t is TT.FN:
            return self.parse_fn_expr()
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

    def interpolate(self, tok):
        """'Salaam, {naam}!' -> 'Salaam, ' + str(naam) + '!'"""
        text = tok.literal
        pieces = []
        buffer = ""
        index = 0
        while index < len(text):
            ch = text[index]
            nxt = text[index + 1] if index + 1 < len(text) else ""
            if ch in "{}" and nxt == ch:          # {{ and }} are literal braces
                buffer += ch
                index += 2
                continue
            if ch == "{" and "}" in text[index:]:
                end = text.index("}", index)
                inner = text[index + 1:end].strip()
                if buffer:
                    pieces.append(Literal(buffer, tok.line, tok.col))
                    buffer = ""
                if inner:
                    tokens = Lexer(inner, self.filename).tokenize()
                    pieces.append(Parser(tokens, self.filename).parse_expr())
                index = end + 1
                continue
            if ch == "}" and index + 1 < len(text) and text[index + 1] == "}":
                buffer += "}"
                index += 2
                continue
            buffer += ch
            index += 1
        if buffer:
            pieces.append(Literal(buffer, tok.line, tok.col))
        if not pieces:
            return Literal("", tok.line, tok.col)
        node = None
        for piece in pieces:
            if isinstance(piece, Literal):
                part = piece
            else:
                part = Call(Variable("str", tok.line, tok.col), [piece],
                            tok.line, tok.col)
            node = part if node is None else Binary(node, "+", part, tok.line, tok.col)
        return node

    def parse_list(self):
        tok = self.advance()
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
        tok = self.advance()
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
                pairs.append((key, self.parse_expr()))
                if not self.match(TT.COMMA):
                    break
                if self.check(TT.RBRACE):
                    break
        self.consume(TT.RBRACE, "E107", "Expected '}' to close this map")
        return MapLit(pairs, tok.line, tok.col)


def parse(tokens, filename="<input>"):
    return Parser(tokens, filename).parse_program()
