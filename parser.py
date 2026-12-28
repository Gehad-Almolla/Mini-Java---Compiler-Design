# Shared Parser object: owns the token list, the cursor and the error list.
# Every parsing function (all members) receives this same object.

# Human-readable names for tokens expected by the parser.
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


# Shared parser state used by all parsing functions.
class Parser:
        # Keep the tokens, current position, and collected errors.
    def __init__(self, tokens):
        self.tokens = tokens      # list of Token (type, lexeme, line, col) from Phase 1
        self.pos = 0              # index of the current token
        self.errors = []          # syntax error messages (strings), in order found

        # Return the current token without consuming it.
    def current(self):
        """Current token, or None when all tokens have been consumed."""
        if self.pos < len(self.tokens):
            return self.tokens[self.pos]
        return None

        # Move to the next token and return the old current token.
    def advance(self):
        """Consume the current token and return it (None at the end)."""
        tok = self.current()
        if tok is not None:
            self.pos += 1
        return tok

        # Consume the token only when its type matches.
    def match(self, token_type):
        """Consume and return the current token if it has this type, else None."""
        tok = self.current()
        if tok is not None and tok.type == token_type:
            return self.advance()
        return None

        # Require a token; report an error if it is missing.
    def expect(self, token_type):
        """Like match(), but reports a syntax error when the token is missing.
        Nothing is consumed on failure; the caller decides how to recover."""
        tok = self.match(token_type)
        if tok is None:
            self.report_error(EXPECTED_TEXT.get(token_type, token_type), self.current())
        return tok

        # Save an error message with the token's source location.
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
