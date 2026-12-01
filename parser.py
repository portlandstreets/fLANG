from typing import List
from ast_nodes import (
    ASTNode, AssignStmt, BinaryExpr, Block, BreakStmt, CallExpr,
    ContinueStmt, ExprStmt, ForStmt, FuncDecl, Identifier, IfStmt,
    IndexExpr, LambdaExpr, ListLiteral, Literal, Program, ReturnStmt,
    UnaryExpr, VarDecl, WhileStmt
)
from tokens import Token, TokenType


class ParseError(Exception):
    pass


class Parser:
    def __init__(self, tokens: List[Token]):
        self.tokens = tokens
        self.pos = 0

    def _current(self) -> Token:
        return self.tokens[self.pos]

    def _peek(self, offset: int = 1) -> Token:
        idx = self.pos + offset
        return self.tokens[idx] if idx < len(self.tokens) else self.tokens[-1]

    def _check(self, *types: TokenType) -> bool:
        return self._current().type in types

    def _advance(self) -> Token:
        tok = self._current()
        if tok.type != TokenType.EOF:
            self.pos += 1
        return tok

    def _match(self, *types: TokenType) -> bool:
        if self._check(*types):
            self._advance()
            return True
        return False

    def _consume(self, tok_type: TokenType, message: str) -> Token:
        if self._check(tok_type):
            return self._advance()
        curr = self._current()
        raise ParseError(f"{message} (рядок {curr.line}, позиція {curr.col}, отримано {curr.type.name})")

    def _consume_optional_semicolon(self) -> None:
        self._match(TokenType.SEMICOLON)

    def parse(self) -> Program:
        body: List[ASTNode] = []
        while not self._check(TokenType.EOF):
            body.append(self._declaration_or_statement())
        return Program(body)

    def _declaration_or_statement(self) -> ASTNode:
        if self._check(TokenType.FN) and self._peek().type == TokenType.IDENT:
            return self._func_decl()
        if self._check(TokenType.LET):
            return self._var_decl()
        return self._statement()

    def _func_decl(self) -> FuncDecl:
        self._consume(TokenType.FN, "Очікувалося 'fn'")
        name = self._consume(TokenType.IDENT, "Очікувалося ім'я функції").value
        params: List[str] = []
        if self._match(TokenType.LPAREN):
            if not self._check(TokenType.RPAREN):
                params = self._param_list()
            self._consume(TokenType.RPAREN, "Очікувалася ')' після параметрів функції")
        body = self._block()
        return FuncDecl(name, params, body)

    def _param_list(self) -> List[str]:
        params = [self._consume(TokenType.IDENT, "Очікувалося ім'я параметра").value]
        while self._match(TokenType.COMMA):
            params.append(self._consume(TokenType.IDENT, "Очікувалося ім'я параметра після ','").value)
        return params

    def _var_decl(self) -> VarDecl:
        self._consume(TokenType.LET, "Очікувалося 'let'")
        name = self._consume(TokenType.IDENT, "Очікувалося ім'я змінної").value
        self._consume(TokenType.ASSIGN, "Очікувалося '=' при оголошенні змінної")
        value = self._expression()
        self._consume_optional_semicolon()
        return VarDecl(name, value)

    def _block(self) -> Block:
        self._consume(TokenType.LBLOCK, "Очікувалося '=>' для початку блоку")
        statements: List[ASTNode] = []
        while not self._check(TokenType.RBLOCK, TokenType.EOF):
            statements.append(self._declaration_or_statement())
        self._consume(TokenType.RBLOCK, "Очікувалося '<=' для закриття блоку")
        return Block(statements)

    def _statement(self) -> ASTNode:
        if self._check(TokenType.IF):
            return self._if_stmt()
        if self._check(TokenType.WHILE):
            return self._while_stmt()
        if self._check(TokenType.FOR):
            return self._for_stmt()
        if self._check(TokenType.RETURN):
            return self._return_stmt()
        if self._match(TokenType.BREAK):
            self._consume_optional_semicolon()
            return BreakStmt()
        if self._match(TokenType.CONTINUE):
            self._consume_optional_semicolon()
            return ContinueStmt()
        if self._check(TokenType.LBLOCK):
            return self._block()
        if self._check(TokenType.IDENT) and self._peek().type == TokenType.ASSIGN:
            return self._assign_stmt()
        return self._expr_stmt()

    def _assign_stmt(self) -> AssignStmt:
        name = self._consume(TokenType.IDENT, "Очікувався ідентифікатор").value
        self._consume(TokenType.ASSIGN, "Очікувалося '='")
        value = self._expression()
        self._consume_optional_semicolon()
        return AssignStmt(name, value)

    def _if_stmt(self) -> IfStmt:
        self._consume(TokenType.IF, "Очікувалося 'if'")
        condition = self._expression()
        then_branch = self._block()

        elif_branches: List[tuple[ASTNode, Block]] = []
        while self._match(TokenType.ELIF):
            elif_cond = self._expression()
            elif_block = self._block()
            elif_branches.append((elif_cond, elif_block))

        else_branch = self._block() if self._match(TokenType.ELSE) else None
        return IfStmt(condition, then_branch, elif_branches, else_branch)

    def _while_stmt(self) -> WhileStmt:
        self._consume(TokenType.WHILE, "Очікувалося 'while'")
        condition = self._expression()
        body = self._block()
        return WhileStmt(condition, body)

    def _for_stmt(self) -> ForStmt:
        self._consume(TokenType.FOR, "Очікувалося 'for'")
        var_name = self._consume(TokenType.IDENT, "Очікувалася змінна циклу").value
        self._consume(TokenType.IN, "Очікувалося 'in'")
        iterable = self._expression()
        body = self._block()
        return ForStmt(var_name, iterable, body)

    def _return_stmt(self) -> ReturnStmt:
        self._consume(TokenType.RETURN, "Очікувалося 'return'")
        if self._check(TokenType.RBLOCK, TokenType.SEMICOLON, TokenType.EOF):
            self._consume_optional_semicolon()
            return ReturnStmt(None)
        value = self._expression()
        self._consume_optional_semicolon()
        return ReturnStmt(value)

    def _expr_stmt(self) -> ExprStmt:
        expr = self._expression()
        self._consume_optional_semicolon()
        return ExprStmt(expr)

    def _expression(self) -> ASTNode:
        if self._check(TokenType.FN):
            self._advance()
            self._consume(TokenType.LPAREN, "Очікувалася '(' в анонімній функції")
            params = [] if self._check(TokenType.RPAREN) else self._param_list()
            self._consume(TokenType.RPAREN, "Очікувалася ')' після параметрів лямбди")
            body = self._block()
            return LambdaExpr(params, body)

        if self._is_arrow_lambda():
            self._consume(TokenType.LPAREN, "Очікувалася '('")
            params = [] if self._check(TokenType.RPAREN) else self._param_list()
            self._consume(TokenType.RPAREN, "Очікувалася ')'")
            self._consume(TokenType.ARROW, "Очікувалася '->'")
            body_expr = self._expression()
            return LambdaExpr(params, body_expr)

        return self._logic_or()

    def _is_arrow_lambda(self) -> bool:
        if not self._check(TokenType.LPAREN):
            return False
        offset = 1
        if self._peek(offset).type != TokenType.RPAREN:
            while True:
                if self._peek(offset).type != TokenType.IDENT:
                    return False
                offset += 1
                if self._peek(offset).type == TokenType.COMMA:
                    offset += 1
                elif self._peek(offset).type == TokenType.RPAREN:
                    break
                else:
                    return False
        return self._peek(offset + 1).type == TokenType.ARROW

    def _logic_or(self) -> ASTNode:
        expr = self._logic_and()
        while self._match(TokenType.OR):
            expr = BinaryExpr(expr, "||", self._logic_and())
        return expr

    def _logic_and(self) -> ASTNode:
        expr = self._equality()
        while self._match(TokenType.AND):
            expr = BinaryExpr(expr, "&&", self._equality())
        return expr

    def _equality(self) -> ASTNode:
        expr = self._relational()
        while self._check(TokenType.EQ, TokenType.NEQ):
            op = self._advance().value
            expr = BinaryExpr(expr, op, self._relational())
        return expr

    def _relational(self) -> ASTNode:
        expr = self._additive()
        while self._check(TokenType.LT, TokenType.GT, TokenType.LE, TokenType.GE):
            op = self._advance().value
            expr = BinaryExpr(expr, op, self._additive())
        return expr

    def _additive(self) -> ASTNode:
        expr = self._multiplicative()
        while self._check(TokenType.PLUS, TokenType.MINUS):
            op = self._advance().value
            expr = BinaryExpr(expr, op, self._multiplicative())
        return expr

    def _multiplicative(self) -> ASTNode:
        expr = self._unary()
        while self._check(TokenType.STAR, TokenType.SLASH, TokenType.PERCENT):
            op = self._advance().value
            expr = BinaryExpr(expr, op, self._unary())
        return expr

    def _unary(self) -> ASTNode:
        if self._check(TokenType.BANG, TokenType.MINUS):
            op = self._advance().value
            return UnaryExpr(op, self._unary())
        return self._call_or_index()

    def _call_or_index(self) -> ASTNode:
        expr = self._primary()
        while True:
            if self._match(TokenType.LPAREN):
                args = [] if self._check(TokenType.RPAREN) else self._arg_list()
                self._consume(TokenType.RPAREN, "Очікувалася ')' після аргументів виклику")
                expr = CallExpr(expr, args)
            elif self._match(TokenType.LBRACKET):
                index = self._expression()
                self._consume(TokenType.RBRACKET, "Очікувалася ']' після індексу")
                expr = IndexExpr(expr, index)
            else:
                break
        return expr

    def _arg_list(self) -> List[ASTNode]:
        args = [self._expression()]
        while self._match(TokenType.COMMA):
            args.append(self._expression())
        return args

    def _primary(self) -> ASTNode:
        if self._check(TokenType.NUMBER, TokenType.STRING):
            return Literal(self._advance().value)
        if self._match(TokenType.TRUE):
            return Literal(True)
        if self._match(TokenType.FALSE):
            return Literal(False)
        if self._match(TokenType.NULL):
            return Literal(None)
        if self._check(TokenType.IDENT):
            return Identifier(self._advance().value)
        if self._match(TokenType.LBRACKET):
            elements = [] if self._check(TokenType.RBRACKET) else self._arg_list()
            self._consume(TokenType.RBRACKET, "Очікувалася ']' в кінці списку")
            return ListLiteral(elements)
        if self._match(TokenType.LPAREN):
            expr = self._expression()
            self._consume(TokenType.RPAREN, "Очікувалася ')' після виразу")
            return expr

        curr = self._current()
        raise ParseError(f"Неочікуваний токен {curr.type.name} ({curr.value!r}) на рядку {curr.line}")