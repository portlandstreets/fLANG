from typing import List
from tokens import KEYWORDS, Token, TokenType


class LexerError(Exception):
    pass


class Lexer:
    def __init__(self, source: str):
        self.source = source
        self.pos = 0
        self.line = 1
        self.col = 1

    def _peek(self, offset: int = 0) -> str:
        idx = self.pos + offset
        return self.source[idx] if idx < len(self.source) else "\0"

    def _advance(self) -> str:
        ch = self._peek()
        self.pos += 1
        if ch == "\n":
            self.line += 1
            self.col = 1
        else:
            self.col += 1
        return ch

    def tokenize(self) -> List[Token]:
        tokens: List[Token] = []

        while self.pos < len(self.source):
            ch = self._peek()
            line, col = self.line, self.col

            if ch.isspace():
                self._advance()
                continue

            if ch == "/" and self._peek(1) == "/":
                while self._peek() not in ("\n", "\0"):
                    self._advance()
                continue

            if ch == "/" and self._peek(1) == "*":
                self._advance()
                self._advance()
                while not (self._peek() == "*" and self._peek(1) == "/"):
                    if self._peek() == "\0":
                        raise LexerError(f"Незакритий коментар на рядку {line}")
                    self._advance()
                self._advance()
                self._advance()
                continue

            two_char = ch + self._peek(1)
            two_char_map = {
                "=>": TokenType.LBLOCK,
                "<=": TokenType.RBLOCK,
                "=<": TokenType.LE,
                ">=": TokenType.GE,
                "==": TokenType.EQ,
                "!=": TokenType.NEQ,
                "&&": TokenType.AND,
                "||": TokenType.OR,
                "->": TokenType.ARROW,
            }
            if two_char in two_char_map:
                self._advance()
                self._advance()
                tokens.append(Token(two_char_map[two_char], two_char, line, col))
                continue

            one_char_map = {
                "+": TokenType.PLUS,
                "-": TokenType.MINUS,
                "*": TokenType.STAR,
                "/": TokenType.SLASH,
                "%": TokenType.PERCENT,
                "<": TokenType.LT,
                ">": TokenType.GT,
                "!": TokenType.BANG,
                "=": TokenType.ASSIGN,
                "(": TokenType.LPAREN,
                ")": TokenType.RPAREN,
                "[": TokenType.LBRACKET,
                "]": TokenType.RBRACKET,
                ",": TokenType.COMMA,
                ";": TokenType.SEMICOLON,
            }
            if ch in one_char_map:
                self._advance()
                tokens.append(Token(one_char_map[ch], ch, line, col))
                continue

            if ch == '"':
                tokens.append(self._read_string(line, col))
                continue

            if ch.isdigit():
                tokens.append(self._read_number(line, col))
                continue

            if ch.isalpha() or ch == "_":
                tokens.append(self._read_ident(line, col))
                continue

            raise LexerError(f"Невідомий символ '{ch}' на рядку {line}, позиція {col}")

        tokens.append(Token(TokenType.EOF, None, self.line, self.col))
        return tokens

    def _read_string(self, line: int, col: int) -> Token:
        self._advance()
        chars = []
        while self._peek() != '"':
            if self._peek() == "\0":
                raise LexerError(f"Незакритий рядок, початий на рядку {line}")
            if self._peek() == "\\":
                self._advance()
                esc = self._advance()
                escape_map = {"n": "\n", "t": "\t", '"': '"', "\\": "\\"}
                chars.append(escape_map.get(esc, esc))
            else:
                chars.append(self._advance())
        self._advance()
        return Token(TokenType.STRING, "".join(chars), line, col)

    def _read_number(self, line: int, col: int) -> Token:
        num_str = ""
        is_float = False
        while self._peek().isdigit():
            num_str += self._advance()
        if self._peek() == "." and self._peek(1).isdigit():
            is_float = True
            num_str += self._advance()
            while self._peek().isdigit():
                num_str += self._advance()
        val = float(num_str) if is_float else int(num_str)
        return Token(TokenType.NUMBER, val, line, col)

    def _read_ident(self, line: int, col: int) -> Token:
        ident = ""
        while self._peek().isalnum() or self._peek() == "_":
            ident += self._advance()
        tok_type = KEYWORDS.get(ident, TokenType.IDENT)
        return Token(tok_type, ident, line, col)