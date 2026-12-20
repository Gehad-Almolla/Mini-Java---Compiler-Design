# Shared Parser object: owns the token list, the cursor and the error list.
# Every parsing function (all members) receives this same object.

# How expected tokens are shown in error messages
EXPECTED_TEXT = {
    "SEMICOLON": "';'", "COMMA": "','", "DOT": "'.'", "ASSIGN": "'='",
    "LPAR": "'('", "RPAR": "')'", "LCUR": "'{'", "RCUR": "'}'",
    "LSQU": "'['", "RSQU": "']'",
    "CLASS": "'class'", "IF": "'if'", "ELSE": "'else'", "WHILE": "'while'",
    "FOR": "'for'", "RETURN": "'return'", "VOID": "'void'",
    "IDENTIFIER": "an identifier", "NUMBER": "a number",
    "STRING": "a string", "BOOLEAN": "'true' or 'false'",
}


class Parser:
    def __init__(self, tokens):
        self.tokens = tokens      # list of Token (type, lexeme, line, col) from Phase 1
        self.pos = 0              # index of the current token
        self.errors = []          # syntax error messages (strings), in order found

    def current(self):
        """Current token, or None when all tokens have been consumed."""
        if self.pos < len(self.tokens):
            return self.tokens[self.pos]
        return None

    def advance(self):
        """Consume the current token and return it (None at the end)."""
        tok = self.current()
        if tok is not None:
            self.pos += 1
        return tok

    def match(self, token_type):
        """Consume and return the current token if it has this type, else None."""
        tok = self.current()
        if tok is not None and tok.type == token_type:
            return self.advance()
        return None

    def expect(self, token_type):
        """Like match(), but reports a syntax error when the token is missing.
        Nothing is consumed on failure; the caller decides how to recover."""
        tok = self.match(token_type)
        if tok is None:
            self.report_error(EXPECTED_TEXT.get(token_type, token_type), self.current())
        return tok

    def report_error(self, expected, token=None):
        """Record 'Expected <expected> at line L, column C, but found <token>'.
        `expected` is already readable text, e.g. "';'" or "an expression"."""
        if token is not None:
            line, col, found = token.line, token.col, f"'{token.lexeme}'"
        elif self.tokens:
            # ran out of tokens: point just after the last one
            last = self.tokens[-1]
            line, col, found = last.line, last.col + len(last.lexeme), "end of input"
        else:
            line, col, found = 1, 1, "end of input"
        self.errors.append(
            f"Syntax Error: Expected {expected} at line {line}, column {col}, but found {found}.")
