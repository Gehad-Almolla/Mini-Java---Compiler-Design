"""Phase 3 semantic analyzer component: declaration."""
from semantic import ERROR_TYPE, Symbol, Scope

class DeclarationMixin:
        def _has_valid_main(self, scope):
            for key, sym in scope.entries.items():
                if isinstance(key, tuple) and key[0] == "main":
                    mods = self._find_child(sym.node, "Modifiers")
                    names = {c.value for c in mods.children} if mods else set()
                    if sym.return_type == "void" and (not sym.parameter_types or sym.parameter_types == ("String[]",)) and {"public", "static"}.issubset(names):
                        return True
            return False

        def _analyze_class(self, class_node):
            self.current_class = self._identifier_child(class_node).value if self._identifier_child(class_node) else "<class>"
            self.current_scope = self.class_scopes[id(class_node)]
            body = self._find_child(class_node, "ClassBody")
            if not body:
                return
            for member in body.children:
                if member.name == "FieldDeclaration":
                    self._analyze_field(member)
                elif member.name == "MethodDeclaration":
                    self._analyze_method(member)
            self.current_scope = self.global_scope

        def _analyze_field(self, node):
            ident = self._identifier_child(node)
            sym = self.current_scope.entries.get(ident.value) if ident else None
            init = self._find_child(node, "Initializer")
            if init and init.children and sym:
                previous_field = self.current_field_symbol
                self.current_field_symbol = sym
                actual = self._expr(init.children[0])
                self.current_field_symbol = previous_field
                if not self._compatible(sym.data_type, actual):
                    self.error(f"type mismatch: field '{sym.name}' is declared as {sym.data_type}, but initializer has type {actual}", init.children[0])

        def _analyze_method(self, node):
            ident = self._identifier_child(node)
            method_name = ident.value if ident else "<method>"
            signature = self._method_signature(node)
            method_sym = self.method_symbols.get(id(node))
            self.current_method = method_sym
            self.method_scope = Scope(f"{self.current_class}.{method_name}()", "method", self.current_scope)
            old_scope = self.current_scope
            self.current_scope = self.method_scope
            params = self._find_child(node, "Parameters")
            if params:
                for p in self._children(params, "Parameter"):
                    pid = self._identifier_child(p)
                    typ = self._type_from_node(self._find_child(p, "Type"))
                    if pid:
                        ps = Symbol(pid.value, "parameter", typ, self.method_scope.name, *self.location(pid), node=p)
                        inserted = self._insert(self.method_scope, ps, pid)
                        self.node_symbols[id(pid)] = inserted
                        self.node_types[id(pid)] = typ
            block = self._find_child(node, "Block")
            if block:
                self._analyze_block(block, create_scope=True)
            if method_sym and method_sym.return_type != "void" and block and not self._definitely_returns(block):
                self.error(f"non-void method '{method_name}' may finish without returning a {method_sym.return_type} value", ident)
            self.current_scope = old_scope
            self.current_method = None
            self.method_scope = None

        def _definitely_returns(self, node):
            """Conservative control-flow check: every reachable path must return."""
            if node is None:
                return False
            if node.name == "ReturnStatement":
                return True
            if node.name in ("Block", "StatementList"):
                sl = self._find_child(node, "StatementList") if node.name == "Block" else node
                if not sl:
                    return False
                # A sequence definitely returns once any statement before the end
                # unconditionally terminates all paths through that sequence.
                return any(self._definitely_returns(stmt) for stmt in sl.children)
            if node.name == "IfStatement":
                branches = [c for c in node.children
                            if c.name not in ("Keyword", "Expression", "ElseBranch")]
                else_node = self._find_child(node, "ElseBranch")
                return (len(branches) == 1 and else_node is not None
                        and bool(else_node.children)
                        and self._definitely_returns(branches[0])
                        and self._definitely_returns(else_node.children[0]))
            if node.name == "ElseBranch":
                return bool(node.children) and self._definitely_returns(node.children[0])
            # Loops are not assumed to execute, even if their body returns.
            return False

        def _block_location(self, block):
            sl = self._find_child(block, "StatementList")
            if sl and sl.children:
                first = sl.children[0]
                if first.name == "VariableDeclaration":
                    ident = self._identifier_child(first)
                    if ident: return self.location(ident)
                if first.name in ("IfStatement", "WhileStatement", "ForStatement"):
                    kw = self._find_child(first, "Keyword")
                    if kw: return self.location(kw)
                if first.name == "ReturnStatement":
                    kw = self._find_child(first, "Keyword")
                    if kw: return self.location(kw)
                if first.name in ("Assignment", "ExpressionStatement") and first.children:
                    return self.location(first.children[0])
                return self.location(first)
            return self.location(block)

        def _analyze_block(self, block, create_scope=True):
            old = self.current_scope
            if create_scope:
                line, col = self._block_location(block)
                self.current_scope = Scope(f"block@{line}:{col}", "block", old)
            sl = self._find_child(block, "StatementList")
            if sl:
                for stmt in sl.children:
                    self._stmt(stmt)
            self.current_scope = old

        def _declare_local(self, node):
            typ = self._type_from_node(self._find_child(node, "Type"))
            ident = self._identifier_child(node)
            if not ident:
                return
            self.location(ident)  # reserve the declaration token in source order
            # Local names cannot redeclare a parameter or another local anywhere in this method.
            s = self.current_scope
            duplicate = None
            while s is not None and s.kind != "class":
                if ident.value in s.entries:
                    duplicate = s.entries[ident.value]
                    break
                s = s.parent
            if duplicate:
                self.error(f"variable '{ident.value}' is already declared in this method scope (first declared at line {duplicate.line})", ident)
                return
            init = self._find_child(node, "Initializer")
            if init and init.children:
                actual = self._expr(init.children[0])
                if not self._compatible(typ, actual):
                    self.error(f"type mismatch: variable '{ident.value}' is declared as {typ}, but initializer has type {actual}", init.children[0])
            sym = Symbol(ident.value, "variable", typ, self.current_scope.name, *self.location(ident), node=node)
            self.current_scope.entries[ident.value] = sym
            self.node_symbols[id(ident)] = sym
            self.node_types[id(ident)] = typ

