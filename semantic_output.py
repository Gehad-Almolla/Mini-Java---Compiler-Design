"""Phase 3 semantic analyzer component: output."""


# Methods used to display the semantic analysis results.
class OutputMixin:
        # Print every scope and the symbols stored inside it.
    def symbol_dump(self):
        lines = ["--- SYMBOL TABLE ---"]

                # Walk through the scope tree recursively.
        def walk(scope, depth=0):
            pad = "  " * depth
            lines.append(f"{pad}Scope: {scope.name} ({scope.kind})")

                        # Include parameter and return types for methods.
            for key, symbol in scope.entries.items():
                signature = (
                    f" params={list(symbol.parameter_types)} return={symbol.return_type}"
                    if symbol.kind == "method"
                    else ""
                )
                lines.append(
                    f"{pad}  {symbol.name:<16} kind={symbol.kind:<9} "
                    f"type={symbol.data_type:<8} scope={symbol.scope} "
                    f"declared={symbol.line}:{symbol.column}{signature}"
                )

            for child in scope.children:
                walk(child, depth + 1)

        walk(self.global_scope)
        return "\n".join(lines)

        # Print the original parse tree with semantic information attached.
    def annotated_tree(self):
        """Return a connector-based Parse Tree with clearly nested semantic details."""
        lines = ["--- ANNOTATED PARSE TREE ---"]

                # Visit each node and draw its children as a readable tree.
        def walk(node, prefix="", is_last=True, is_root=False):
            label = node.name
            if node.value is not None:
                label += f": {node.value}"

            if is_root:
                lines.append(label)
                child_prefix = ""
            else:
                lines.append(prefix + ("└── " if is_last else "├── ") + label)
                child_prefix = prefix + ("    " if is_last else "│   ")

                        # Get any type and symbol information recorded for this node.
            # Semantic annotations are represented as branches of their own, so
            # the original syntax-tree hierarchy remains easy to distinguish.
            details = []
            typ = self.node_types.get(id(node))
            symbol = self.node_symbols.get(id(node))

            if typ:
                details.append(("text", f"Type: {typ}"))

            if symbol:
                details.append(("text", f"Symbol: {symbol.kind} '{symbol.name}'"))
                details.append(("text", f"Declared at: {symbol.line}:{symbol.column}"))
                details.append(("text", f"Scope: {symbol.scope}"))

                        # Keep semantic details beside the node's normal children.
            children = [("node", child) for child in node.children]
            items = details + children

            for index, (kind, value) in enumerate(items):
                last = index == len(items) - 1
                branch = "└── " if last else "├── "
                next_prefix = child_prefix + ("    " if last else "│   ")

                if kind == "text":
                    lines.append(child_prefix + branch + value)
                else:
                    walk(value, child_prefix, last)

                # Start from the root of the parse tree.
        walk(self.tree, is_root=True)
        return "\n".join(lines)
