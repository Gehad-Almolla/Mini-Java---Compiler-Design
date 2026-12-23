# Entry point: Phase 1 (lexer) -> Phase 2 (parser) -> Phase 3 (semantic analyzer).
# Usage: python main.py [source-file] [--tokens]
import sys
from lexer import tokenize
from output import print_tokens, print_errors, print_table
from parser import Parser
from parse_declarations import parse_program
from semantic import SemanticAnalyzer


def main():
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    show_tokens = "--tokens" in sys.argv
    phase2_only = "--phase2" in sys.argv
    filename = args[0] if args else "tests/phase3/valid/valid_all_rules.java"
    try:
        with open(filename, "r", encoding="utf-8") as f:
            source = f.read()
    except OSError:
        print(f"Cannot open file '{filename}'.")
        sys.exit(2)

    # Phase 1
    tokens, lex_errors, identifier_table = tokenize(source)
    if show_tokens:
        print_tokens(tokens)
        print_table(identifier_table)
    if lex_errors:
        print("--- LEXICAL ERRORS ---")
        print_errors(lex_errors)

    # Phase 2
    parser = Parser(tokens)
    tree = parse_program(parser)
    if parser.errors:
        print("--- SYNTAX ERRORS ---")
        for message in parser.errors:
            print(message)
        print(f"Syntax Analysis Failed: {len(parser.errors)} syntax error(s).")
        sys.exit(1)

    if lex_errors:
        print("Syntax Analysis finished (lexical errors were reported above).")
        print("Semantic Analysis skipped because lexical errors were found.")
        sys.exit(1)

    print("Syntax Analysis Successful.")
    if phase2_only:
        print("--- PARSE TREE ---")
        print(tree.pretty())
        return

    # Phase 3 consumes the exact ParseNode tree returned by Phase 2.
    analyzer = SemanticAnalyzer(tree, tokens)
    semantic_errors, _ = analyzer.analyze()
    if semantic_errors:
        print("--- SEMANTIC ERRORS ---")
        for message in semantic_errors:
            print(message)
        print(f"Semantic Analysis Failed: {len(semantic_errors)} semantic error(s).")
        sys.exit(1)

    print("Semantic Analysis Successful. Program is valid.")
    print(analyzer.symbol_dump())
    print(analyzer.annotated_tree())


if __name__ == "__main__":
    main()
