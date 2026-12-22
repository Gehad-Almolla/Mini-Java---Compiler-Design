# Member 4: control-flow statements (if/else, while, for, for_init, for_update).
from parse_tree import ParseNode
from parse_expressions import parse_expression
from error_handler import parse_statement, TYPES, is_assignment
import parse_statements as basic


def parse_if_statement(parser):
    """IfStatement -> 'if' '(' Expression ')' Statement [ 'else' Statement ]
    Greedily consumes 'else' so it binds to the nearest unmatched 'if'."""
    node = ParseNode("IfStatement")

    tok = parser.expect("IF")
    if tok is not None:
        node.add(ParseNode("Keyword", tok.lexeme))

    parser.expect("LPAR")
    node.add(parse_expression(parser))
    parser.expect("RPAR")

    node.add(parse_statement(parser))

    if parser.match("ELSE"):
        else_node = ParseNode("ElseBranch")
        else_node.add(parse_statement(parser))
        node.add(else_node)

    return node


def parse_while_statement(parser):
    """WhileStatement -> 'while' '(' Expression ')' Statement"""
    node = ParseNode("WhileStatement")

    tok = parser.expect("WHILE")
    if tok is not None:
        node.add(ParseNode("Keyword", tok.lexeme))

    parser.expect("LPAR")
    node.add(parse_expression(parser))
    parser.expect("RPAR")

    node.add(parse_statement(parser))

    return node


def parse_for_init(parser):
    """ForInit -> VariableDeclaration | Assignment | Expression | empty
    Stops before ';'."""
    node = ParseNode("ForInit")
    tok = parser.current()

    if tok is None or tok.type == "SEMICOLON":
        return node  # empty init

    if tok.lexeme in TYPES:
        node.add(basic.parse_variable_declaration(parser))
    elif is_assignment(parser):
        node.add(basic.parse_assignment(parser))
    else:
        node.add(parse_expression(parser))

    return node


def parse_for_update(parser):
    """ForUpdate -> Assignment | Expression | empty
    Stops before ')'."""
    node = ParseNode("ForUpdate")
    tok = parser.current()

    if tok is None or tok.type == "RPAR":
        return node  # empty update

    if is_assignment(parser):
        node.add(basic.parse_assignment(parser))
    else:
        node.add(parse_expression(parser))

    return node


def parse_for_statement(parser):
    """ForStatement -> 'for' '(' ForInit ';' [Expression] ';' ForUpdate ')' Statement"""
    node = ParseNode("ForStatement")

    tok = parser.expect("FOR")
    if tok is not None:
        node.add(ParseNode("Keyword", tok.lexeme))

    parser.expect("LPAR")

    # 1. Init
    node.add(parse_for_init(parser))
    # Only expect ';' if Member 3's function didn't already consume it
    if parser.current() is not None and parser.current().type == "SEMICOLON":
        parser.advance()
    else:
        parser.expect("SEMICOLON")

    # 2. Condition (optional)
    cond_node = ParseNode("ForCondition")
    if parser.current() is not None and parser.current().type != "SEMICOLON":
        cond_node.add(parse_expression(parser))
    node.add(cond_node)
    parser.expect("SEMICOLON")

    # 3. Update (optional)
    node.add(parse_for_update(parser))
    parser.expect("RPAR")

    # 4. Body
    node.add(parse_statement(parser))

    return node