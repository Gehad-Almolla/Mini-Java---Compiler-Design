"""Phase 3 semantic analyzer component: statement."""
from semantic import ERROR_TYPE, Scope

class StatementMixin:
        def _stmt(self, node):
            if node.name == "VariableDeclaration":
                self._declare_local(node)
            elif node.name == "Assignment":
                if len(node.children) >= 3:
                    target, value = node.children[0], node.children[2]
                    target_type = self._lvalue(target)
                    value_type = self._expr(value)
                    if target_type != ERROR_TYPE and value_type != ERROR_TYPE and not self._compatible(target_type, value_type):
                        self.error(f"assignment type mismatch: target has type {target_type}, expression has type {value_type}", value)
            elif node.name == "ReturnStatement":
                expr = next((c for c in node.children if c.name == "Expression"), None)
                expected = self.current_method.return_type if self.current_method else "void"
                if expected == "void" and expr:
                    self.error("void method must not return a value", expr)
                elif expected != "void" and not expr:
                    self.error(f"method must return a value of type {expected}", node)
                elif expr:
                    actual = self._expr(expr)
                    if actual != ERROR_TYPE and not self._compatible(expected, actual):
                        self.error(f"return type mismatch: method expects {expected}, but expression has type {actual}", expr)
            elif node.name == "ExpressionStatement":
                if node.children: self._expr(node.children[0])
            elif node.name == "Block":
                self._analyze_block(node, True)
            elif node.name == "IfStatement":
                expr = next((c for c in node.children if c.name == "Expression"), None)
                if expr and self._expr(expr) not in ("boolean", ERROR_TYPE):
                    self.error("if condition must be boolean", expr)
                for c in node.children:
                    if c.name in ("Block", "IfStatement", "WhileStatement", "ForStatement", "Assignment", "ReturnStatement", "VariableDeclaration", "ExpressionStatement"):
                        self._stmt(c)
                    elif c.name == "ElseBranch": self._stmt(c)
            elif node.name == "ElseBranch":
                if node.children: self._stmt(node.children[0])
            elif node.name == "WhileStatement":
                expr = next((c for c in node.children if c.name == "Expression"), None)
                if expr and self._expr(expr) not in ("boolean", ERROR_TYPE): self.error("while condition must be boolean", expr)
                for c in node.children:
                    if c is not expr and c.name != "Keyword": self._stmt(c)
            elif node.name == "ForStatement":
                old = self.current_scope
                self.current_scope = Scope(f"for@{self.location(node)[0]}:{self.location(node)[1]}", "block", old)
                init = self._find_child(node, "ForInit")
                if init:
                    for c in init.children: self._stmt(c) if c.name != "Expression" else self._expr(c)
                cond = self._find_child(node, "ForCondition")
                if cond and cond.children:
                    ct = self._expr(cond.children[0])
                    if ct not in ("boolean", ERROR_TYPE): self.error("for condition must be boolean", cond.children[0])
                upd = self._find_child(node, "ForUpdate")
                if upd:
                    for c in upd.children: self._stmt(c) if c.name == "Assignment" else self._expr(c)
                for c in node.children:
                    if c.name not in ("Keyword", "ForInit", "ForCondition", "ForUpdate"): self._stmt(c)
                self.current_scope = old

