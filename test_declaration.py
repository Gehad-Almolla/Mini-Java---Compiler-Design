import os, sys, types, glob
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
from lexer import tokenize

def _have(name):
    try:
        __import__(name); return True
    except ImportError:
        return False

if not _have("parse_tree"):
    m = types.ModuleType("parse_tree")
    class ParseNode:
        def __init__(self, name, lexeme=None, children=None):
            self.name, self.lexeme, self.children = name, lexeme, children or []
        def pretty(self, d=0):
            s = "  " * d + self.name + (f": {self.lexeme}" if self.lexeme is not None else "") + "\n"
            return s + "".join(c.pretty(d + 1) for c in self.children)
    m.ParseNode = ParseNode; sys.modules["parse_tree"] = m
if not _have("parse_expressions"):
    m = types.ModuleType("parse_expressions")
    def parse_expression(p):                      # stand-in: eat tokens up to ; , )
        from parse_tree import ParseNode
        n = ParseNode("Expression")
        while p.current() is not None and p.current().type not in ("SEMICOLON", "COMMA", "RPAR"):
            n.children.append(ParseNode(p.current().type, p.current().lexeme)); p.advance()
        return n
    m.parse_expression = parse_expression; sys.modules["parse_expressions"] = m
if not _have("parse_statements"):
    m = types.ModuleType("parse_statements")
    def parse_block(p):                           # stand-in: balanced { ... }
        from parse_tree import ParseNode
        n = ParseNode("Block")
        if p.expect("LCUR") is None: return n
        depth = 1
        while p.current() is not None and depth:
            depth += {"LCUR": 1, "RCUR": -1}.get(p.current().type, 0); p.advance()
        return n
    m.parse_block = parse_block; sys.modules["parse_statements"] = m

try:
    from parser import Parser                     # NOTE: shadows stdlib 'parser' on py<3.10 only
except Exception:
    class Parser:                                 # stand-in matching the plan's interface
        def __init__(self, tokens): self.tokens, self.pos, self.errors = tokens, 0, []
        def current(self): return self.tokens[self.pos] if self.pos < len(self.tokens) else None
        def advance(self):
            t = self.current(); self.pos += 1; return t
        def match(self, ty):
            if self.current() is not None and self.current().type == ty: return self.advance()
            return None
        def expect(self, ty):
            t = self.match(ty)
            if t is None:
                c = self.current()
                self.errors.append(f"Syntax error: expected {ty}, found "
                    + (f"'{c.lexeme}' at line {c.line}, column {c.col}." if c else "end of input."))
            return t

from parse_declarations import parse_program

def run(path):
    tokens, lex_errors, _ = tokenize(open(path).read())
    p = Parser(tokens)
    tree = parse_program(p)
    return tree, p.errors, lex_errors

def main():
    ok = True
    for f in sorted(glob.glob(os.path.join(ROOT, "tests/valid/decl_*.txt"))):
        tree, errs, lex = run(f)
        good = not errs and not lex
        ok &= good
        print(("PASS " if good else "FAIL ") + os.path.basename(f), errs if not good else "")
    for f in sorted(glob.glob(os.path.join(ROOT, "tests/invalid/decl_*.txt"))):
        tree, errs, lex = run(f)
        good = bool(errs)
        ok &= good
        print(("PASS " if good else "FAIL ") + os.path.basename(f) + f"  -> {len(errs)} error(s)")
        for e in errs: print("      ", e)
    if "-v" in sys.argv:
        tree, _, _ = run(os.path.join(ROOT, "tests/valid/decl_full.txt"))
        if hasattr(tree, "pretty"): print(tree.pretty())
    print("\nALL OK" if ok else "\nSOME FAILED"); sys.exit(0 if ok else 1)

if __name__ == "__main__":
    main()