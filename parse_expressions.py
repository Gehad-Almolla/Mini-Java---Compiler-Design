# Expression parser (recursive descent).
#
# Grammar (EBNF), lowest precedence first. Every binary level is left-associative:
#   Expression -> OrExpr
#   OrExpr     -> AndExpr  { '||' AndExpr }
#   AndExpr    -> EqExpr   { '&&' EqExpr }
#   EqExpr     -> RelExpr  { ('==' | '!=') RelExpr }
#   RelExpr    -> AddExpr  { ('<' | '>' | '<=' | '>=') AddExpr }
#   AddExpr    -> MulExpr  { ('+' | '-') MulExpr }
#   MulExpr    -> Unary    { ('*' | '/' | '%') Unary }
#   Unary      -> ('!' | '-' | '+') Unary | Postfix
#   Postfix    -> Primary { '[' Expression ']' | '.' IDENTIFIER [ Arguments ] }
#   Primary    -> NUMBER | STRING | BOOLEAN | '(' Expression ')'
#               | IDENTIFIER [ Arguments ]
#   Arguments  -> '(' [ Expression { ',' Expression } ] ')'
#
# The lexer gives all of + - * / % the type MATHOP and all comparison/logical
# operators (including '!') the type LOGOP, so levels are told apart by lexeme.

from parse_tree import ParseNode

# (token type, operators) for each binary level, lowest precedence first
BINARY_LEVELS = [
    ("LOGOP", {"||"}),
    ("LOGOP", {"&&"}),
    ("LOGOP", {"==", "!="}),
    ("LOGOP", {"<", ">", "<=", ">="}),
    ("MATHOP", {"+", "-"}),
    ("MATHOP", {"*", "/", "%"}),
]


def parse_expression(parser):
    """Expression -> OrExpr.  Returns an 'Expression' node wrapping the result."""
    node = ParseNode("Expression")
    node.children.append(_parse_binary(parser, 0))
    return node


def _parse_binary(parser, level):
    """One loop handles every binary level: parse the next-higher level,
    then keep folding  left op right  to the left (left associativity)."""
    if level == len(BINARY_LEVELS):
        return _parse_unary(parser)

    token_type, operators = BINARY_LEVELS[level]
    left = _parse_binary(parser, level + 1)
    while True:
        tok = parser.current()
        if tok is None or tok.type != token_type or tok.lexeme not in operators:
            return left
        parser.advance()
        right = _parse_binary(parser, level + 1)
        node = ParseNode("BinaryExpression", tok.lexeme, tok.line, tok.col)
        node.children.append(left)
        node.children.append(right)
        left = node


def _parse_unary(parser):
    """Unary -> ('!' | '-' | '+') Unary | Postfix"""
    tok = parser.current()
    is_not = tok is not None and tok.type == "LOGOP" and tok.lexeme == "!"
    is_sign = tok is not None and tok.type == "MATHOP" and tok.lexeme in ("-", "+")
    if is_not or is_sign:
        parser.advance()
        node = ParseNode("UnaryExpression", tok.lexeme, tok.line, tok.col)
        node.children.append(_parse_unary(parser))
        return node
    return _parse_postfix(parser)


def _parse_postfix(parser):
    """Primary followed by any number of  [index]  or  .name  or  .name(args)."""
    node = _parse_primary(parser)
    while True:
        if parser.match("LSQU"):
            access = ParseNode("ArrayAccess")
            access.children.append(node)
            access.children.append(parse_expression(parser))
            parser.expect("RSQU")
            node = access
        elif parser.match("DOT"):
            name = parser.expect("IDENTIFIER")
            if name is None:
                return node                       # error already reported
            tok = parser.current()
            if tok is not None and tok.type == "LPAR":
                call = ParseNode("MethodCall", name.lexeme, name.line, name.col)
                call.children.append(node)        # the object the method is called on
                call.children.append(_parse_arguments(parser))
                node = call
            else:
                field = ParseNode("FieldAccess", name.lexeme, name.line, name.col)
                field.children.append(node)
                node = field
        else:
            return node


def _parse_primary(parser):
    """Literals, identifiers, plain method calls and parenthesized expressions."""
    tok = parser.current()
    if tok is None:
        parser.report_error("an expression", None)
        return ParseNode("Error", "<missing expression>")

    if tok.type == "NUMBER":
        parser.advance()
        return ParseNode("NumberLiteral", tok.lexeme, tok.line, tok.col)
    if tok.type == "STRING":
        parser.advance()
        return ParseNode("StringLiteral", tok.lexeme, tok.line, tok.col)
    if tok.type == "BOOLEAN":
        parser.advance()
        return ParseNode("BooleanLiteral", tok.lexeme, tok.line, tok.col)

    if tok.type == "IDENTIFIER":
        parser.advance()
        nxt = parser.current()
        if nxt is not None and nxt.type == "LPAR":    # name(args) with no object
            call = ParseNode("MethodCall", tok.lexeme, tok.line, tok.col)
            call.children.append(_parse_arguments(parser))
            return call
        return ParseNode("Identifier", tok.lexeme, tok.line, tok.col)

    if tok.type == "LPAR":
        parser.advance()
        group = ParseNode("ParenExpression")
        group.children.append(parse_expression(parser))
        parser.expect("RPAR")
        return group

    # nothing here can start an expression; leave the token for the caller's recovery
    parser.report_error("an expression", tok)
    return ParseNode("Error", "<missing expression>")


def _parse_arguments(parser):
    """Arguments -> '(' [ Expression { ',' Expression } ] ')'  (current token is '(').
    Kept here because method calls live inside expressions - see note to Member 3."""
    node = ParseNode("ArgumentList")
    parser.expect("LPAR")
    tok = parser.current()
    if tok is not None and tok.type != "RPAR":
        node.children.append(parse_expression(parser))
        while parser.match("COMMA"):
            node.children.append(parse_expression(parser))
    parser.expect("RPAR")
    return node
