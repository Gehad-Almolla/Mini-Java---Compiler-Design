"""Phase 3 semantic analyzer component: expression."""
from semantic import ERROR_TYPE, NUMERIC

class ExpressionMixin:
        def _lvalue(self, node):
            self.location(node)
            if node.name == "Expression" and node.children:
                return self._lvalue(node.children[0])
            if node.name == "ParenExpression" and node.children:
                return self._lvalue(node.children[0])
            if node.name == "Identifier":
                sym = self.current_scope.lookup(str(node.value))
                if not sym or sym.kind == "method":
                    self.error(f"undeclared variable '{node.value}'", node)
                    self.node_types[id(node)] = ERROR_TYPE
                    return ERROR_TYPE
                self.node_symbols[id(node)] = sym
                self.node_types[id(node)] = sym.data_type
                return sym.data_type
            if node.name == "ArrayAccess":
                return self._expr(node)
            if node.name == "FieldAccess":
                return self._expr(node)
            self.error("left side of assignment is not assignable", node)
            return ERROR_TYPE

        def _expr(self, node):
            if node is None: return ERROR_TYPE
            self.location(node)  # keep token-to-node positions aligned even when no error occurs
            n, v = node.name, node.value
            if n == "Expression":
                typ = self._expr(node.children[0]) if node.children else ERROR_TYPE
            elif n == "NumberLiteral":
                typ = "float" if "." in str(v) else "int"
            elif n == "StringLiteral":
                text = str(v)
                typ = "char" if text.startswith("'") and len(text) == 3 else "String"
            elif n == "BooleanLiteral": typ = "boolean"
            elif n == "Identifier":
                sym = self.current_scope.lookup(str(v))
                if sym is None or sym.kind == "method":
                    self.error(f"undeclared variable '{v}'", node); typ = ERROR_TYPE
                else:
                    self.node_symbols[id(node)] = sym; typ = sym.data_type
            elif n == "ParenExpression": typ = self._expr(node.children[0]) if node.children else ERROR_TYPE
            elif n == "UnaryExpression":
                operand = self._expr(node.children[0]) if node.children else ERROR_TYPE
                if v == "!":
                    if operand not in ("boolean", ERROR_TYPE): self.error(f"logical '!' requires boolean operand, found {operand}", node)
                    typ = "boolean" if operand != ERROR_TYPE else ERROR_TYPE
                else:
                    if operand not in NUMERIC and operand != ERROR_TYPE: self.error(f"unary '{v}' requires a numeric operand, found {operand}", node)
                    typ = operand if operand in NUMERIC else ERROR_TYPE
            elif n == "BinaryExpression":
                left = self._expr(node.children[0]); right = self._expr(node.children[1])
                if v in ("+", "-", "*", "/", "%"):
                    typ = self._numeric_result(left, right, node)
                elif v in ("&&", "||"):
                    if left not in ("boolean", ERROR_TYPE) or right not in ("boolean", ERROR_TYPE): self.error(f"logical operator '{v}' requires boolean operands, found '{left}' and '{right}'", node)
                    typ = ERROR_TYPE if ERROR_TYPE in (left, right) else "boolean"
                else:
                    if not (self._compatible(left, right) or self._compatible(right, left)):
                        self.error(f"comparison operator '{v}' requires compatible operands, found '{left}' and '{right}'", node)
                    if v in ("<", ">", "<=", ">=") and (left not in NUMERIC or right not in NUMERIC) and ERROR_TYPE not in (left, right):
                        self.error(f"relational operator '{v}' requires numeric operands", node)
                    typ = ERROR_TYPE if ERROR_TYPE in (left, right) else "boolean"
            elif n == "ArrayAccess":
                arr = self._expr(node.children[0]); idx = self._expr(node.children[1])
                if idx not in ("int", ERROR_TYPE): self.error(f"array index must be int, found {idx}", node.children[1])
                if not arr.endswith("[]") and arr != ERROR_TYPE:
                    self.error(f"indexing requires an array, but expression has type {arr}", node)
                    typ = ERROR_TYPE
                else: typ = arr[:-2] if arr.endswith("[]") else ERROR_TYPE
            elif n == "FieldAccess":
                receiver = node.children[0] if node.children else None
                if receiver and receiver.name == "Identifier" and receiver.value == "System" and v == "out":
                    self.node_types[id(receiver)] = "System"
                    self.node_symbols[id(receiver)] = self.system_symbol
                    self.node_symbols[id(node)] = self.system_out_symbol
                    typ = "PrintStream"
                else:
                    recv_type = self._expr(receiver)
                    typ = ERROR_TYPE
                    # Class-typed field access is not part of the required primitive type set.
                    if recv_type in self.class_scopes:
                        found = self.class_scopes[recv_type].lookup(str(v))
                        if found: self.node_symbols[id(node)] = found; typ = found.data_type
                        else: self.error(f"class '{recv_type}' has no field '{v}'", node)
                    elif recv_type != ERROR_TYPE:
                        self.error(f"type '{recv_type}' has no accessible field '{v}'", node)
            elif n == "MethodCall":
                args_node = next((c for c in node.children if c.name == "ArgumentList"), None)
                arg_types = [self._expr(a) for a in args_node.children] if args_node else []
                receiver = node.children[0] if node.children and node.children[0].name != "ArgumentList" else None
                if receiver and receiver.name == "FieldAccess" and receiver.value == "out" and receiver.children and receiver.children[0].name == "Identifier" and receiver.children[0].value == "System" and v == "println":
                    self.node_symbols[id(receiver)] = self.system_out_symbol
                    self.node_types[id(receiver)] = "PrintStream"
                    self.node_symbols[id(node)] = self.println_symbol
                    typ = "void"  # documented built-in console output operation
                elif receiver is None:
                    candidates = []
                    s = self.current_scope
                    while s:
                        for k, val in s.entries.items():
                            if isinstance(k, tuple) and k[0] == str(v) and val.kind == "method":
                                candidates.append(val)
                        s = s.parent
                    found = next((m for m in candidates if len(m.parameter_types) == len(arg_types)
                                  and all(self._compatible(e, a) for e, a in zip(m.parameter_types, arg_types))), None)
                    if not candidates:
                        self.error(f"method '{v}' is not declared", node); typ = ERROR_TYPE
                    elif found is None:
                        same_arity = next((m for m in candidates if len(m.parameter_types) == len(arg_types)), None)
                        if same_arity is None:
                            self.error(f"method '{v}' expects {len(candidates[0].parameter_types)} argument(s), but {len(arg_types)} provided", node)
                        else:
                            for i, (expected, actual) in enumerate(zip(same_arity.parameter_types, arg_types), 1):
                                if not self._compatible(expected, actual): self.error(f"argument {i} of method '{v}' expects {expected}, but found {actual}", args_node.children[i-1])
                        typ = same_arity.return_type if same_arity else ERROR_TYPE
                    else:
                        self.node_symbols[id(node)] = found
                        typ = found.return_type
                else:
                    self._expr(receiver)
                    self.error(f"method '{v}' cannot be resolved for this receiver", node); typ = ERROR_TYPE
            else:
                typ = ERROR_TYPE
            self.node_types[id(node)] = typ
            return typ

