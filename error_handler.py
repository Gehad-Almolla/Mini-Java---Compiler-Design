# Member 5: error recovery, blocks, statement lists, statement dispatcher.
from parse_tree import ParseNode

TYPES = ["int", "float", "boolean", "char", "String"]
STARTERS = ["IF", "WHILE", "FOR", "RETURN", "LCUR", "RCUR"]


def synchronize(parser, start):
    """Panic mode: skip tokens until the next statement can begin.
    start = position where the broken statement began."""
    if parser.pos == start:         # always move, so we never loop forever
        parser.advance()
    # missing ';' case: the error token already starts the next line, so resume here
    if parser.current() is not None and parser.current().line > parser.tokens[parser.pos - 1].line:
        return
    while parser.current() is not None:
        previous = parser.tokens[parser.pos - 1]
        token = parser.current()
        if previous.type in ["SEMICOLON", "RCUR"]:      # statement ended
            return
        if token.type in STARTERS or token.lexeme in TYPES:
            return
        parser.advance()


def parse_block(parser):
    """Block -> '{' StatementList '}'"""
    node = ParseNode("Block")
    parser.expect("LCUR")
    node.add(parse_statement_list(parser))
    parser.expect("RCUR")
    return node


def parse_statement_list(parser):
    """StatementList -> Statement*"""
    node = ParseNode("StatementList")
    while parser.current() is not None and parser.current().type != "RCUR":
        start = parser.pos
        old_errors = len(parser.errors)
        node.add(parse_statement(parser))
        if len(parser.errors) > old_errors or parser.pos == start:
            synchronize(parser, start)
    return node


def is_assignment(parser):
    """Look ahead on the same line for '=' before the statement ends."""
    line = parser.current().line
    for token in parser.tokens[parser.pos:]:
        if token.line != line or token.type in ["SEMICOLON", "LCUR", "RCUR"]:
            return False
        if token.type == "ASSIGN":
            return True
    return False


def parse_statement(parser):
    """Look at the current token and call the right function."""
    # Imported here because parse_control.py also imports this file
    import parse_statements as basic
    import parse_control as control

    token = parser.current()
    if token is None:
        parser.report_error("a statement")
        return None
    if token.type == "LCUR":
        return parse_block(parser)
    if token.type == "IF":
        return control.parse_if_statement(parser)
    if token.type == "WHILE":
        return control.parse_while_statement(parser)
    if token.type == "FOR":
        return control.parse_for_statement(parser)
    if token.type == "RETURN":
        return basic.parse_return_statement(parser)
    if token.lexeme in TYPES:
        return basic.parse_variable_declaration(parser)
    if is_assignment(parser):
        return basic.parse_assignment(parser)
    return basic.parse_expression_statement(parser)
