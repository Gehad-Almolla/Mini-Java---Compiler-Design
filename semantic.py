"""Phase 3 semantic analysis core and shared symbol/scope definitions."""
from dataclasses import dataclass, field

# Shared type names and special values used by semantic checks.
ERROR_TYPE = "<error>"
NUMERIC = {"int", "float"}
PRIMITIVES = {"int", "float", "boolean", "char", "String"}
TYPE_NODE_NAMES = {"INT": "int", "FLOAT": "float", "BOOLEAN_TYPE": "boolean",
                   "CHAR": "char", "STRING_TYPE": "String", "VOID": "void"}

# One symbol stores information about a declared name.
@dataclass
class Symbol:
    name: str
    kind: str
    data_type: str
    scope: str
    line: int
    column: int
    parameter_types: tuple = ()
    return_type: str = None
    node: object = None

# A scope stores symbols and links to its parent and child scopes.
@dataclass
class Scope:
    name: str
    kind: str
    parent: object = None
    entries: dict = field(default_factory=dict)
    children: list = field(default_factory=list)

        # Register this scope under its parent when it is created.
    def __post_init__(self):
        if self.parent is not None:
            self.parent.children.append(self)

        # Search this scope first, then move outward through parent scopes.
    def lookup(self, name):
        scope = self
        while scope is not None:
            if name in scope.entries:
                return scope.entries[name]
            scope = scope.parent
        return None

# The analyzer is split into mixins to keep each semantic task separate.
from semantic_declarations import DeclarationMixin
from semantic_statements import StatementMixin
from semantic_expressions import ExpressionMixin
from semantic_output import OutputMixin

# Combine declaration, statement, expression, and output behavior.
class SemanticAnalyzer(DeclarationMixin, StatementMixin, ExpressionMixin, OutputMixin):
                # Keep the parse tree, tokens, errors, and current analysis context.
        def __init__(self, tree, tokens):
            self.tree = tree
            self.tokens = tokens
            self.errors = []
                        # Start with the global scope and track the active scope.
            self.global_scope = Scope("global", "global")
            self.current_scope = self.global_scope
            self.current_class = None
            self.current_method = None
            self.method_scope = None
                        # Maps connect class/method nodes and tree nodes to semantic data.
            self.class_scopes = {}
            self.class_scopes_by_name = {}
            self.method_symbols = {}
            self.node_types = {}
            self.node_symbols = {}
            self._locations = self._make_location_index()
            self._used_locations = {}
            self._node_locations = {}
            self.current_field_symbol = None
                        # Add built-in symbols so System.out.println(...) is recognized.
            # Small predefined environment for the console-output expression already
            # accepted by the Phase 2 grammar (System.out.println(...)).
            self.system_symbol = Symbol("System", "class", "System", "global", 0, 0)
            self.global_scope.entries["System"] = self.system_symbol
            self.system_scope = Scope("System", "class", self.global_scope)
            self.system_out_symbol = Symbol("out", "field", "PrintStream", "System", 0, 0)
            self.system_scope.entries["out"] = self.system_out_symbol
            self.println_symbol = Symbol("println", "method", "void", "System.out", 0, 0,
                                         parameter_types=("any",), return_type="void")
            self.system_scope.entries[("println", ("any",))] = self.println_symbol

                # Index token locations so semantic errors can show line and column.
        def _make_location_index(self):
            result = {}
            for t in self.tokens:
                result.setdefault((t.type, t.lexeme), []).append((t.line, t.col))
            return result

                # Find the source location belonging to a parse-tree node.
        def location(self, node):
            if node is None:
                return (1, 1)
            if id(node) in self._node_locations:
                return self._node_locations[id(node)]
            if getattr(node, "line", None) is not None and getattr(node, "col", None) is not None:
                result = (node.line, node.col)
                self._node_locations[id(node)] = result
                return result
                        # Match common tree node names to their lexer token types.
            # Prefer token-type-aware locations for the common identifier/literal leaves.
            typemap = {"Identifier": "IDENTIFIER", "NumberLiteral": "NUMBER",
                       "StringLiteral": "STRING", "BooleanLiteral": "BOOLEAN",
                       "MethodCall": "IDENTIFIER", "FieldAccess": "IDENTIFIER"}
            key = (typemap.get(node.name), str(node.value))
            if key[0] is None:
                # Type and keyword leaves have lexer token names as their node names.
                key = (node.name, str(node.value))
            locs = self._locations.get(key, [])
            if node.value is None and node.children:
                result = self.location(node.children[0])
                self._node_locations[id(node)] = result
                return result
            if locs:
                                # Use each repeated token occurrence in source order.
                # AST traversal is source ordered for semantic leaves. Keep occurrence counts.
                k = (key, str(node.value))
                idx = self._used_locations.get(k, 0)
                self._used_locations[k] = idx + 1
                result = locs[min(idx, len(locs)-1)]
                self._node_locations[id(node)] = result
                return result
            # A useful fallback for synthesized nodes: first token with the same lexeme.
            for t in self.tokens:
                if node.value is not None and t.lexeme == str(node.value):
                    result = (t.line, t.col)
                    self._node_locations[id(node)] = result
                    return result
            self._node_locations[id(node)] = (1, 1)
            return (1, 1)

                # Add a semantic error with the location of the relevant node.
        def error(self, message, node=None):
            line, col = self.location(node)
            self.errors.append(f"Semantic Error: {message} at line {line}, column {col}.")

                # Add a symbol unless the same name/signature already exists here.
        def _insert(self, scope, symbol, node=None, duplicate_key=None):
            key = duplicate_key if duplicate_key is not None else symbol.name
            if key in scope.entries:
                old = scope.entries[key]
                self.error(f"'{symbol.name}' is already declared in this scope (first declared at line {old.line})", node)
                return old
            scope.entries[key] = symbol
            return symbol

                # Convert a Type parse-tree node into a type name, including arrays.
        def _type_from_node(self, node):
            if node is None:
                return ERROR_TYPE
            base = None
            dims = 0
            for child in node.children:
                if child.name in TYPE_NODE_NAMES:
                    base = TYPE_NODE_NAMES[child.name]
                elif child.name == "ArrayBrackets":
                    dims += 1
            return (base or ERROR_TYPE) + "[]" * dims

                # Allow exact matches and widening int to float.
        def _compatible(self, target, source):
            if ERROR_TYPE in (target, source):
                return True
            return target == source or (target == "float" and source == "int")

                # Check arithmetic operands and determine the resulting numeric type.
        def _numeric_result(self, a, b, node):
            if ERROR_TYPE in (a, b):
                return ERROR_TYPE
            if a not in NUMERIC or b not in NUMERIC:
                self.error(f"arithmetic operator requires numeric operands, found '{a}' and '{b}'", node)
                return ERROR_TYPE
            return "float" if "float" in (a, b) else "int"

                # Create a child scope under the current scope unless parent is given.
        def _new_scope(self, name, kind, parent=None):
            return Scope(name, kind, parent if parent is not None else self.current_scope)

                # Small helpers for finding children in the parse tree.
        def _find_child(self, node, name):
            return next((c for c in node.children if c.name == name), None)

        def _children(self, node, name):
            return [c for c in node.children if c.name == name]

        def _identifier_child(self, node):
            return self._find_child(node, "Identifier")

                # Get a method's parameter types to build its signature.
        def _method_signature(self, method_node):
            params = self._find_child(method_node, "Parameters")
            types = []
            if params:
                for p in self._children(params, "Parameter"):
                    types.append(self._type_from_node(self._find_child(p, "Type")))
            return tuple(types)

                # Register all classes, fields, and method signatures first.
        def _collect_classes(self):
            for class_node in self._children(self.tree, "ClassDeclaration"):
                ident = self._identifier_child(class_node)
                name = ident.value if ident else "<missing-class>"
                sym = Symbol(name, "class", name, "global", *(self.location(ident)), node=class_node)
                if name in self.global_scope.entries:
                    self.error(f"class '{name}' is already declared (first declared at line {self.global_scope.entries[name].line})", ident)
                else:
                    self.global_scope.entries[name] = sym
                    if ident: self.node_symbols[id(ident)] = sym; self.node_types[id(ident)] = name
                cls_scope = Scope(name, "class", self.global_scope)
                self.class_scopes[id(class_node)] = cls_scope
                self.class_scopes_by_name[name] = cls_scope
                body = self._find_child(class_node, "ClassBody")
                if not body:
                    continue
                                # Collect signatures first so calls can refer to later methods.
                # Fields and method signatures are collected before any body is checked.
                for member in body.children:
                    if member.name == "FieldDeclaration":
                        ident = self._identifier_child(member)
                        typ = self._type_from_node(self._find_child(member, "Type"))
                        if ident:
                            fs = Symbol(ident.value, "field", typ, name, *self.location(ident), node=member)
                            inserted = self._insert(cls_scope, fs, ident)
                            self.node_symbols[id(ident)] = inserted
                            self.node_types[id(ident)] = typ
                    elif member.name == "MethodDeclaration":
                        ident = self._identifier_child(member)
                        ret = self._type_from_node(self._find_child(member, "ReturnType"))
                        params = self._method_signature(member)
                        if ident:
                            key = (ident.value, params)
                            ms = Symbol(ident.value, "method", ret, name, *self.location(ident),
                                        parameter_types=params, return_type=ret, node=member)
                            inserted = self._insert(cls_scope, ms, ident, key)
                            self.node_symbols[id(ident)] = inserted
                            self.node_types[id(ident)] = ret
                            self.method_symbols[id(member)] = ms

                # Run semantic checks for every class and verify that main exists.
        def analyze(self):
            self._collect_classes()
            for class_node in self._children(self.tree, "ClassDeclaration"):
                self._analyze_class(class_node)
            if not any(self._has_valid_main(s) for s in self.class_scopes.values()):
                self.error("program must contain an entry-point method 'public static void main'", self.tree)
            return self.errors, self.global_scope

