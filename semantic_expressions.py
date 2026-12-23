"""Phase 3 semantic analyzer component: expression."""
from semantic import ERROR_TYPE, NUMERIC


class ExpressionMixin:
    def _literal_type(self, node):
        """Return the Mini Java type of a quoted literal and validate char literals."""
        text = str(node.value)
        if not text.startswith("'"):
            return "String"
        content = text[1:-1]
        # A single ordinary character or one escaped character is a char literal.
        if len(content) == 1:
            return "char"
        if len(content) == 2 and content[0] == "\\":
            return "char"
        self.error("character literal must contain exactly one character", node)
        return ERROR_TYPE

    def _lvalue(self, node):
        if node is None:
            return ERROR_TYPE
        self.location(node)
        if node.name == "Expression" and node.children:
            typ = self._lvalue(node.children[0])
            self.node_types[id(node)] = typ
            return typ
        if node.name == "ParenExpression" and node.children:
            typ = self._lvalue(node.children[0])
            self.node_types[id(node)] = typ
            return typ
        if node.name == "Identifier":
            sym = self.current_scope.lookup(str(node.value))
            if sym is None:
                self.error(f"undeclared variable '{node.value}'", node)
                self.node_types[id(node)] = ERROR_TYPE
                return ERROR_TYPE
            if sym.kind in ("method", "class"):
                self.error(f"'{node.value}' is not an assignable variable", node)
                self.node_types[id(node)] = ERROR_TYPE
                return ERROR_TYPE
            self.node_symbols[id(node)] = sym
            self.node_types[id(node)] = sym.data_type
            return sym.data_type
        if node.name in ("ArrayAccess", "FieldAccess"):
            typ = self._expr(node)
            if node.name == "FieldAccess" and typ != ERROR_TYPE:
                sym = self.node_symbols.get(id(node))
                if sym and sym.kind == "method":
                    self.error("method is not an assignable field", node)
                    return ERROR_TYPE
            return typ
        self.error("left side of assignment is not assignable", node)
        self.node_types[id(node)] = ERROR_TYPE
        return ERROR_TYPE

    def _resolve_method(self, candidates, arg_types):
        """Prefer exact overloads; use int-to-float widening only as a fallback."""
        viable = [m for m in candidates if len(m.parameter_types) == len(arg_types)]
        exact = [m for m in viable if all(e == a or a == ERROR_TYPE
                                         for e, a in zip(m.parameter_types, arg_types))]
        if exact:
            return exact[0]
        widened = [m for m in viable if all(self._compatible(e, a)
                                           for e, a in zip(m.parameter_types, arg_types))]
        return widened[0] if widened else None

    def _expr(self, node):
        if node is None:
            return ERROR_TYPE
        self.location(node)
        n, v = node.name, node.value

        if n == "Expression":
            typ = self._expr(node.children[0]) if node.children else ERROR_TYPE
        elif n == "NumberLiteral":
            typ = "float" if "." in str(v) else "int"
        elif n == "StringLiteral":
            typ = self._literal_type(node)
        elif n == "BooleanLiteral":
            typ = "boolean"
        elif n == "Identifier":
            sym = self.current_scope.lookup(str(v))
            if sym is None:
                # A class name is a valid receiver in a qualified static access.
                sym = self.global_scope.entries.get(str(v))
            if sym is None or sym.kind == "method":
                self.error(f"undeclared variable '{v}'", node)
                typ = ERROR_TYPE
            else:
                if (self.current_field_symbol is not None and sym.kind == "field"
                        and (sym.line, sym.column) > (self.current_field_symbol.line, self.current_field_symbol.column)):
                    self.error(f"field '{v}' is used before its declaration", node)
                    typ = ERROR_TYPE
                else:
                    self.node_symbols[id(node)] = sym
                    typ = sym.data_type
        elif n == "ParenExpression":
            typ = self._expr(node.children[0]) if node.children else ERROR_TYPE
        elif n == "UnaryExpression":
            operand = self._expr(node.children[0]) if node.children else ERROR_TYPE
            if operand == ERROR_TYPE:
                typ = ERROR_TYPE
            elif v == "!":
                if operand != "boolean":
                    self.error(f"logical '!' requires boolean operand, found {operand}", node)
                    typ = ERROR_TYPE
                else:
                    typ = "boolean"
            elif operand not in NUMERIC:
                self.error(f"unary '{v}' requires a numeric operand, found {operand}", node)
                typ = ERROR_TYPE
            else:
                typ = operand
        elif n == "BinaryExpression":
            left = self._expr(node.children[0])
            right = self._expr(node.children[1])
            if ERROR_TYPE in (left, right):
                typ = ERROR_TYPE
            elif v in ("+", "-", "*", "/", "%"):
                typ = self._numeric_result(left, right, node)
            elif v in ("&&", "||"):
                if left != "boolean" or right != "boolean":
                    self.error(f"logical operator '{v}' requires boolean operands, found '{left}' and '{right}'", node)
                    typ = ERROR_TYPE
                else:
                    typ = "boolean"
            else:
                compatible = self._compatible(left, right) or self._compatible(right, left)
                relational = v in ("<", ">", "<=", ">=")
                if not compatible or (relational and (left not in NUMERIC or right not in NUMERIC)):
                    if relational:
                        self.error(f"relational operator '{v}' requires compatible numeric operands, found '{left}' and '{right}'", node)
                    else:
                        self.error(f"comparison operator '{v}' requires compatible operands, found '{left}' and '{right}'", node)
                    typ = ERROR_TYPE
                else:
                    typ = "boolean"
        elif n == "ArrayAccess":
            arr = self._expr(node.children[0])
            idx = self._expr(node.children[1])
            if ERROR_TYPE in (arr, idx):
                typ = ERROR_TYPE
            else:
                if idx != "int":
                    self.error(f"array index must be int, found {idx}", node.children[1])
                    typ = ERROR_TYPE
                elif not arr.endswith("[]"):
                    self.error(f"indexing requires an array, but expression has type {arr}", node)
                    typ = ERROR_TYPE
                else:
                    typ = arr[:-2]
        elif n == "FieldAccess":
            receiver = node.children[0] if node.children else None
            if receiver and receiver.name == "Identifier" and receiver.value == "System" and v == "out":
                self.node_types[id(receiver)] = "System"
                self.node_symbols[id(receiver)] = self.system_symbol
                self.node_symbols[id(node)] = self.system_out_symbol
                typ = "PrintStream"
            elif receiver and receiver.name == "Identifier" and str(receiver.value) in self.class_scopes_by_name:
                class_sym = self.global_scope.entries.get(str(receiver.value))
                if class_sym:
                    self.node_symbols[id(receiver)] = class_sym
                    self.node_types[id(receiver)] = class_sym.data_type
                found = self.class_scopes_by_name[str(receiver.value)].lookup(str(v))
                if found and found.kind == "field":
                    self.node_symbols[id(node)] = found
                    typ = found.data_type
                else:
                    self.error(f"class '{receiver.value}' has no field '{v}'", node)
                    typ = ERROR_TYPE
            else:
                recv_type = self._expr(receiver)
                typ = ERROR_TYPE
                if recv_type in self.class_scopes_by_name:
                    found = self.class_scopes_by_name[recv_type].lookup(str(v))
                    if found and found.kind == "field":
                        self.node_symbols[id(node)] = found
                        typ = found.data_type
                    else:
                        self.error(f"class '{recv_type}' has no field '{v}'", node)
                elif recv_type != ERROR_TYPE:
                    self.error(f"type '{recv_type}' has no accessible field '{v}'", node)
        elif n == "MethodCall":
            args_node = next((c for c in node.children if c.name == "ArgumentList"), None)
            arg_nodes = args_node.children if args_node else []
            arg_types = [self._expr(a) for a in arg_nodes]
            receiver = node.children[0] if node.children and node.children[0].name != "ArgumentList" else None

            if (receiver and receiver.name == "FieldAccess" and receiver.value == "out"
                    and receiver.children and receiver.children[0].name == "Identifier"
                    and receiver.children[0].value == "System" and v == "println"):
                self.node_types[id(receiver.children[0])] = "System"
                self.node_symbols[id(receiver.children[0])] = self.system_symbol
                self.node_symbols[id(receiver)] = self.system_out_symbol
                self.node_types[id(receiver)] = "PrintStream"
                if len(arg_types) != 1:
                    self.error(f"System.out.println expects exactly 1 argument, but {len(arg_types)} provided", node)
                    typ = ERROR_TYPE
                elif ERROR_TYPE in arg_types:
                    typ = ERROR_TYPE
                else:
                    self.node_symbols[id(node)] = self.println_symbol
                    typ = "void"
            else:
                class_scope = None
                if receiver is None:
                    class_scope = self.current_scope
                    while class_scope is not None and class_scope.kind != "class":
                        class_scope = class_scope.parent
                elif receiver.name == "Identifier" and str(receiver.value) in self.class_scopes_by_name:
                    class_scope = self.class_scopes_by_name[str(receiver.value)]
                    class_sym = self.global_scope.entries.get(str(receiver.value))
                    if class_sym:
                        self.node_symbols[id(receiver)] = class_sym
                        self.node_types[id(receiver)] = class_sym.data_type
                else:
                    recv_type = self._expr(receiver)
                    class_scope = self.class_scopes_by_name.get(recv_type)

                if class_scope is None:
                    if receiver is not None and not (receiver.name == "Identifier" and str(receiver.value) in self.class_scopes_by_name):
                        self.error(f"method '{v}' cannot be resolved for this receiver", node)
                    else:
                        self.error(f"method '{v}' is not declared", node)
                    typ = ERROR_TYPE
                else:
                    candidates = [sym for key, sym in class_scope.entries.items()
                                  if isinstance(key, tuple) and key[0] == str(v) and sym.kind == "method"]
                    if not candidates:
                        self.error(f"method '{v}' is not declared", node)
                        typ = ERROR_TYPE
                    elif ERROR_TYPE in arg_types:
                        typ = ERROR_TYPE
                    else:
                        found = self._resolve_method(candidates, arg_types)
                        if found is not None:
                            self.node_symbols[id(node)] = found
                            typ = found.return_type
                        else:
                            same_arity = next((m for m in candidates if len(m.parameter_types) == len(arg_types)), None)
                            if same_arity is None:
                                expected_counts = sorted({len(m.parameter_types) for m in candidates})
                                expected_text = "/".join(map(str, expected_counts))
                                self.error(f"method '{v}' expects {expected_text} argument(s), but {len(arg_types)} provided", node)
                            else:
                                mismatch_reported = False
                                for i, (expected, actual) in enumerate(zip(same_arity.parameter_types, arg_types), 1):
                                    if not self._compatible(expected, actual):
                                        self.error(f"argument {i} of method '{v}' expects {expected}, but found {actual}", arg_nodes[i-1])
                                        mismatch_reported = True
                                if not mismatch_reported:
                                    self.error(f"no matching overload for method '{v}'", node)
                            typ = ERROR_TYPE
        else:
            typ = ERROR_TYPE

        self.node_types[id(node)] = typ
        return typ
