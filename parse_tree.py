# Member 5: the tree node used by every parsing function.

class ParseNode:
    def __init__(self, name, value=None, line=None, col=None):
        self.name = name
        self.value = value
        self.line = line
        self.col = col
        self.children = []

    def add(self, child):
        if child is not None:
            self.children.append(child)

    def pretty(self, level=0):
        """Return the tree as indented text."""
        text = "  " * level + self.name
        if self.value is not None:
            text += ": " + self.value
        for child in self.children:
            text += "\n" + child.pretty(level + 1)
        return text
