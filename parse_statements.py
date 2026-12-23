
# Member 3: Basic Statements

from parse_tree import ParseNode
from parse_expressions import parse_expression
from parse_declarations import parse_type


def _current_type(parser):
    token = parser.current()
    return token.type if token is not None else "EOF"


def _type_failed(node):
    return bool(node.children) and node.children[0].name == "Error"


def _inside_for_header(parser):
    """Check whether the current statement is inside a for header."""
    depth = 0

    for token in parser.tokens[:parser.pos]:
        if token.type == "LPAR":
            depth += 1
        elif token.type == "RPAR":
            depth = max(0, depth - 1)

    if depth == 0:
        return False

    # Find the unmatched opening parenthesis.
    open_index = None
    depth = 0

    for i in range(parser.pos - 1, -1, -1):
        token = parser.tokens[i]
        if token.type == "RPAR":
            depth += 1
        elif token.type == "LPAR":
            if depth == 0:
                open_index = i
                break
            depth -= 1

    if open_index is None or open_index == 0:
        return False

    return parser.tokens[open_index - 1].type == "FOR"


def parse_variable_declaration(parser, consume_semicolon=None):
    node = ParseNode("VariableDeclaration")

    if consume_semicolon is None:
        consume_semicolon = not _inside_for_header(parser)

    type_node = parse_type(parser)
    node.add(type_node)

    if _type_failed(type_node):
        return node

    token = parser.expect("IDENTIFIER")
    if token is not None:
        node.add(ParseNode("Identifier", token.lexeme, token.line, token.col))

    if parser.match("ASSIGN"):
        initializer = ParseNode("Initializer")
        initializer.add(parse_expression(parser))
        node.add(initializer)

    if consume_semicolon:
        parser.expect("SEMICOLON")

    return node


def parse_assignment(parser, consume_semicolon=None):
    node = ParseNode("Assignment")

    if consume_semicolon is None:
        consume_semicolon = not _inside_for_header(parser)

    # target can be x, a[i] or obj.field: parse it as an expression (stops before '=')
    node.add(parse_expression(parser))

    operator = parser.expect("ASSIGN")
    if operator is not None:
        node.add(ParseNode("AssignmentOperator", operator.lexeme, operator.line, operator.col))

    node.add(parse_expression(parser))

    if consume_semicolon:
        parser.expect("SEMICOLON")

    return node


def parse_return_statement(parser):
    node = ParseNode("ReturnStatement")

    token = parser.expect("RETURN")
    if token is not None:
        node.add(ParseNode("Keyword", token.lexeme, token.line, token.col))

    if _current_type(parser) != "SEMICOLON":
        node.add(parse_expression(parser))

    parser.expect("SEMICOLON")
    return node


def parse_expression_statement(parser):
    node = ParseNode("ExpressionStatement")
    node.add(parse_expression(parser))
    parser.expect("SEMICOLON")
    return node


def parse_argument_list(parser):
    node = ParseNode("ArgumentList")

    parser.expect("LPAR")

    if _current_type(parser) != "RPAR":
        node.add(parse_expression(parser))

        while parser.match("COMMA"):
            node.add(parse_expression(parser))

    parser.expect("RPAR")
    return node
