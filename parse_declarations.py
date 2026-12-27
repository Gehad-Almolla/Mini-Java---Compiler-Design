"""Parses classes, fields, methods, parameters and types."""
from parse_tree import ParseNode
from parse_expressions import parse_expression

TYPE_TOKENS = {"INT", "FLOAT", "BOOLEAN_TYPE", "CHAR", "STRING_TYPE"}
MODIFIER_TOKENS = {"PUBLIC", "STATIC"}
MEMBER_START = MODIFIER_TOKENS | TYPE_TOKENS | {"VOID"}


def _type(parser, offset=0):
    """Type of the current token (or one further ahead), 'EOF' past the end."""
    i = parser.pos + offset
    return parser.tokens[i].type if i < len(parser.tokens) else "EOF"


def _leaf(token, name):
    """Turn a token into a tree node."""
    if token is None:
        return ParseNode(name, "<missing>")
    return ParseNode(name, token.lexeme, token.line, token.col)


def _recover(parser):
    """Skip to the next safe place: after ';', or before '}' or a new member."""
    while _type(parser) not in MEMBER_START | {"RCUR", "EOF"}:
        if parser.advance().type == "SEMICOLON":
            return


def parse_modifiers(parser):
    node = ParseNode("Modifiers")
    seen = set()
    while _type(parser) in MODIFIER_TOKENS:
        tok = parser.advance()
        if tok.type in seen:
            parser.errors.append(f"Syntax error: duplicate modifier '{tok.lexeme}' "
                                 f"at line {tok.line}, column {tok.col}.")
        seen.add(tok.type)
        node.children.append(_leaf(tok, "Modifier"))
    return node


def parse_type(parser, allow_void=False):
    node = ParseNode("Type")
    kind = _type(parser)

    if kind == "VOID" and allow_void:
        node.children.append(_leaf(parser.advance(), "VOID"))
        return node

    if kind not in TYPE_TOKENS:
        expected = "a type (int, float, boolean, char, String)"
        if allow_void:
            expected += " or void"
        parser.report_error(expected, parser.current())
        node.children.append(ParseNode("Error", "<missing type>"))
        return node

    node.children.append(_leaf(parser.advance(), kind))
    while parser.match("LSQU") and parser.expect("RSQU"):
        node.children.append(ParseNode("ArrayBrackets", "[]"))
    return node


def _type_failed(node):
    return bool(node.children) and node.children[0].name == "Error"


def parse_parameter(parser):
    node = ParseNode("Parameter")
    type_node = parse_type(parser)
    node.children.append(type_node)
    if not _type_failed(type_node):
        node.children.append(_leaf(parser.expect("IDENTIFIER"), "Identifier"))
    return node


def parse_parameters(parser):
    node = ParseNode("Parameters")
    if not parser.expect("LPAR"):
        return node

    if _type(parser) != "RPAR":
        node.children.append(parse_parameter(parser))
        while parser.match("COMMA"):
            node.children.append(parse_parameter(parser))

    if not parser.expect("RPAR"):
        while _type(parser) not in {"LCUR", "SEMICOLON", "RCUR", "EOF"}:
            parser.advance()
    return node


def parse_field_declaration(parser):
    node = ParseNode("FieldDeclaration")
    node.children.append(parse_modifiers(parser))

    is_void = _type(parser) == "VOID"
    if is_void:
        tok = parser.current()
        parser.errors.append(f"Syntax error: a field cannot have type 'void' "
                             f"at line {tok.line}, column {tok.col}.")
    type_node = parse_type(parser, allow_void=is_void)
    node.children.append(type_node)
    if _type_failed(type_node):
        return node

    node.children.append(_leaf(parser.expect("IDENTIFIER"), "Identifier"))
    if parser.match("ASSIGN"):
        value = ParseNode("Initializer")
        value.children.append(parse_expression(parser))
        node.children.append(value)
    parser.expect("SEMICOLON")
    return node


def parse_method_declaration(parser):
    from error_handler import parse_block  # imported here to avoid a circular import

    node = ParseNode("MethodDeclaration")
    node.children.append(parse_modifiers(parser))
    return_type = parse_type(parser, allow_void=True)
    return_type.name = "ReturnType"
    node.children.append(return_type)
    node.children.append(_leaf(parser.expect("IDENTIFIER"), "Identifier"))
    node.children.append(parse_parameters(parser))
    node.children.append(parse_block(parser))
    return node


def _is_method(parser):
    """Look ahead without consuming: does '(' come after the type and name?"""
    i = 0
    while _type(parser, i) in MODIFIER_TOKENS:
        i += 1
    if _type(parser, i) in TYPE_TOKENS | {"VOID"}:
        i += 1
    while _type(parser, i) == "LSQU" and _type(parser, i + 1) == "RSQU":
        i += 2
    if _type(parser, i) == "IDENTIFIER":
        i += 1
    return _type(parser, i) == "LPAR"


def parse_class(parser):
    node = ParseNode("ClassDeclaration")
    parser.expect("CLASS")
    node.children.append(_leaf(parser.expect("IDENTIFIER"), "Identifier"))
    if not parser.expect("LCUR"):
        _recover(parser)

    body = ParseNode("ClassBody")
    while _type(parser) not in {"RCUR", "EOF"}:
        start = parser.pos
        errors_before = len(parser.errors)

        if _type(parser) in MEMBER_START:
            parse = parse_method_declaration if _is_method(parser) else parse_field_declaration
            body.children.append(parse(parser))
        else:
            parser.report_error("a member declaration (modifier, type or void) or '}'",
                                parser.current())
            _recover(parser)

        if len(parser.errors) > errors_before:
            _recover(parser)
        if parser.pos == start:  # never loop forever
            parser.advance()

    node.children.append(body)
    parser.expect("RCUR")
    return node


def parse_program(parser):
    program = ParseNode("Program")
    if _type(parser) == "EOF":
        parser.expect("CLASS")

    while _type(parser) != "EOF":
        if _type(parser) == "CLASS":
            program.children.append(parse_class(parser))
        else:
            parser.expect("CLASS")
            while _type(parser) not in {"CLASS", "EOF"}:
                parser.advance()
    return program