#el file da by2ra el tokens w yebne parse tree ll classes#
from parse_tree import ParseNode
from parse_expressions import parse_expression

# ---------------------------------------------------------------- token sets
TYPE_TOKENS = {"INT", "FLOAT", "BOOLEAN_TYPE", "CHAR", "STRING_TYPE"}
MODIFIER_TOKENS = {"PUBLIC", "STATIC"}
# tokens that can legally start a class member
MEMBER_START = MODIFIER_TOKENS | TYPE_TOKENS | {"VOID"}


# ------------------------------------------------------------------- helpers
def _type_at(parser, offset=0):
    """Type of the token `offset` places ahead, or 'EOF' past the end.
    Never consumes anything. Works whether or not the token list ends with EOF."""
    i = parser.pos + offset 
    if 0 <= i < len(parser.tokens): #if it is inside the list of tokens, return the type of the token at that index
        return parser.tokens[i].type
    return "EOF"


def _cur_type(parser):
    tok = parser.current()
    return tok.type if tok is not None else "EOF"


def _at_end(parser):  #hal el code khales w la2eet el EOF?
    return _cur_type(parser) == "EOF"


def _report(parser, expected): #btsagel el errors w btgeb el token el haly
    """Report 'expected <expected>, found <token>' for cases expect() can't
    express (e.g. 'any type'). Uses Parser.report_error(expected, token) if
    Member 1/5 provide it; otherwise appends the same message format itself."""
    tok = parser.current()
    if hasattr(parser, "report_error"): #law el parser aando error estkhdmo w ekhrog 
        parser.report_error(expected, tok) 
        return
    if tok is None: #ektb el error bnfsk
        parser.errors.append(f"Syntax error: expected {expected}, found end of input.")
    else:
        parser.errors.append(
            f"Syntax error: expected {expected}, found '{tok.lexeme}' ({tok.type}) "
            f"at line {tok.line}, column {tok.col}.")


def _type_failed(type_node): #el type feh error wla la2?
    return bool(type_node.children) and type_node.children[0].name == "Error"


def _leaf(token, name): #bthawel el tkon l leaf w lw mafish ektb missing
    """Make a leaf ParseNode from a consumed token (None-safe)."""
    return ParseNode(name, token.lexeme, token.line, token.col) if token is not None else ParseNode(name, "<missing>")


def _block(parser): #btdwar ala parse_block f 3 files w tnadeha law msh mawgoda btedena error
    """Member 5's parse_block. Imported lazily to avoid a circular import
    (statements -> declarations is not needed, but blocks -> statements -> ...)."""
    for module_name in ("parse_statements", "parse_tree", "error_handler"):
        try:
            module = __import__(module_name)
        except ImportError:
            continue
        if hasattr(module, "parse_block"):
            return module.parse_block(parser)
    raise ImportError("parse_block not found - agree with Member 5 where it lives")

#panic mode recovery de func bn3mlha ashan el compiler my2fsh aand kaza error w yebaa aandena errors stera w hya asln bsbb haga wahda
def _sync_to_member(parser): #recover from a syntax error inside a class body, skip tokens until we find a semicolon, closing brace, or the start of the next member
    """Panic-mode recovery inside a class body.
    Skip tokens until a ';' (consumed), a '}' (left for the class), or the
    start of the next member. Always makes progress unless already at a stop."""
    while not _at_end(parser): #yaane tol ma el code makhles4
        t = _cur_type(parser)
        if t == "SEMICOLON":
            parser.advance() #aadeha el ; w return 
            return
        if t == "RCUR" or t in MEMBER_START:
            return #return mn gher ma t3deha
        parser.advance() #yb2a el token msh mn el tokens elly btd5ol fe member, advance w edawar 3la el token elly bybd2 member


# ----------------------------------------------------------------- modifiers
#el func de bnshod el kelma el abl el type el hya modifier(public and static) w nt2kd en mafish haga metkrra
def parse_modifiers(parser):
    """Modifiers -> { PUBLIC | STATIC }.  Always returns a node (possibly empty)."""
    node = ParseNode("Modifiers")
    seen = set() #list bn3ml feha shofna eh
    while _cur_type(parser) in MODIFIER_TOKENS: #tol ma el token publi aw static
        tok = parser.current() 
        if tok.type in seen: #law shofnah abl kda, report error
            _dup_modifier(parser, tok) #btnadeha lel func elly bt3ml error
        seen.add(tok.type) #3mlna add lel list elly shofnah abl kda
        parser.advance() #khosh aal baado 
        node.children.append(ParseNode("Modifier", tok.lexeme, tok.line, tok.col)) #hna b3ml node lel modifier w add el token ely shofnah abl kda
    return node


def _dup_modifier(parser, tok): #bt3ml error lw el modifier metkrra 
    parser.errors.append(
        f"Syntax error: duplicate modifier '{tok.lexeme}' "
        f"at line {tok.line}, column {tok.col}.")


# ---------------------------------------------------------------------- type
def parse_type(parser, allow_void=False):
    """Type -> primitive { '[' ']' }   (or VOID when allow_void is True)."""
    node = ParseNode("Type") 
    t = _cur_type(parser)

    if t == "VOID" and allow_void:
        node.children.append(ParseNode("VOID", parser.current().lexeme, parser.current().line, parser.current().col))
        parser.advance()
        return node

    if t in TYPE_TOKENS:
        node.children.append(ParseNode(t, parser.current().lexeme, parser.current().line, parser.current().col))
        parser.advance()
    else:
        _report(parser, "a type (int, float, boolean, char, String)"
                + (" or void" if allow_void else ""))
        node.children.append(ParseNode("Error", "<missing type>"))
        return node

    # array dimensions:  int[]  String[][]
    while _cur_type(parser) == "LSQU":
        parser.advance()
        if parser.expect("RSQU") is None:
            break
        node.children.append(ParseNode("ArrayBrackets", "[]"))
    return node


# ---------------------------------------------------------------- parameters
def _parse_parameter(parser):
    node = ParseNode("Parameter")
    ty = parse_type(parser)
    node.children.append(ty)
    if not _type_failed(ty):
        node.children.append(_leaf(parser.expect("IDENTIFIER"), "Identifier")) #lw salem e2ra el esm el hoto capitalized
    return node


def parse_parameters(parser):
    """Parameters -> '(' [ Param { ',' Param } ] ')'.  Consumes both parentheses."""
    node = ParseNode("Parameters")
    if parser.expect("LPAR") is None:
        return node

    if _cur_type(parser) != "RPAR":
        node.children.append(_parse_parameter(parser))
        while parser.match("COMMA"):
            node.children.append(_parse_parameter(parser))

    if parser.expect("RPAR") is None:
        # skip to something we can resume from: '{' (body) or ';'
        while not _at_end(parser) and _cur_type(parser) not in ("LCUR", "SEMICOLON", "RCUR"):
            parser.advance()
    return node


# -------------------------------------------------------------------- fields
def parse_field_declaration(parser):
    """FieldDecl -> Modifiers Type IDENTIFIER [ '=' Expression ] ';'"""
    node = ParseNode("FieldDeclaration")
    node.children.append(parse_modifiers(parser))

    if _cur_type(parser) == "VOID":
        tok = parser.current()
        parser.errors.append(
            f"Syntax error: a field cannot have type 'void' "
            f"at line {tok.line}, column {tok.col}.")
        ty = parse_type(parser, allow_void=True)
    else:
        ty = parse_type(parser)
    node.children.append(ty)
    if _type_failed(ty):
        return node                      # class loop will resynchronise
    node.children.append(_leaf(parser.expect("IDENTIFIER"), "Identifier"))

    if parser.match("ASSIGN"):
        init = ParseNode("Initializer")
        init.children.append(parse_expression(parser))
        node.children.append(init)

    parser.expect("SEMICOLON")
    return node


# ------------------------------------------------------------------- methods
def parse_method_declaration(parser):
    """MethodDecl -> Modifiers ReturnType IDENTIFIER Parameters Block"""
    node = ParseNode("MethodDeclaration")
    node.children.append(parse_modifiers(parser))

    ret = parse_type(parser, allow_void=True)
    ret.name = "ReturnType"
    node.children.append(ret)

    node.children.append(_leaf(parser.expect("IDENTIFIER"), "Identifier"))
    node.children.append(parse_parameters(parser))
    node.children.append(_block(parser))
    return node


# ------------------------------------------------------------------- members
def _member_is_method(parser):
    """Pure lookahead (consumes nothing): after modifiers, a type and a name,
    does '(' follow?  Decides field vs. method."""
    i = 0
    while _type_at(parser, i) in MODIFIER_TOKENS:
        i += 1
    if _type_at(parser, i) == "VOID" or _type_at(parser, i) in TYPE_TOKENS:
        i += 1
    while _type_at(parser, i) == "LSQU" and _type_at(parser, i + 1) == "RSQU":
        i += 2
    if _type_at(parser, i) == "IDENTIFIER":
        i += 1
    return _type_at(parser, i) == "LPAR"


def parse_member(parser):
    """Member -> FieldDecl | MethodDecl  (decided by lookahead)."""
    if _member_is_method(parser):
        return parse_method_declaration(parser)
    return parse_field_declaration(parser)


# ------------------------------------------------------------- class/program
def parse_class(parser):
    """ClassDecl -> 'class' IDENTIFIER '{' { Member } '}'"""
    node = ParseNode("ClassDeclaration")
    parser.expect("CLASS")
    node.children.append(_leaf(parser.expect("IDENTIFIER"), "Identifier"))

    if parser.expect("LCUR") is None:
        # no body opener: resync to the first member or the closing brace
        _sync_to_member(parser)

    body = ParseNode("ClassBody")
    while not _at_end(parser) and _cur_type(parser) != "RCUR":
        start = parser.pos
        errors_before = len(parser.errors)

        if _cur_type(parser) in MEMBER_START:
            body.children.append(parse_member(parser))
        else:
            # not the start of any member: report once, then recover
            _report(parser, "a member declaration (modifier, type or void) or '}'")
            _sync_to_member(parser)

        # a member that produced errors -> resynchronise
        if len(parser.errors) > errors_before:
            _sync_to_member(parser)
        # guarantee progress (no infinite loops)
        if parser.pos == start:
            parser.advance()

    node.children.append(body)
    parser.expect("RCUR")
    return node


def parse_program(parser):
    """Program -> ClassDecl { ClassDecl }.  Root node of the parse tree."""
    program = ParseNode("Program")

    if _at_end(parser):
        parser.expect("CLASS")          # empty input -> 'expected class'
        return program

    while not _at_end(parser):
        start = parser.pos
        if _cur_type(parser) == "CLASS":
            program.children.append(parse_class(parser))
        else:
            parser.expect("CLASS")      # report, then skip to the next 'class'
            while not _at_end(parser) and _cur_type(parser) != "CLASS":
                parser.advance()
        if parser.pos == start:
            parser.advance()
    return program