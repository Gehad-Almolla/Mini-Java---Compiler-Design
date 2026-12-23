# Entry point: Phase 1 (lexer) -> Phase 2 (parser).
#   python main.py [file] [--tokens]

#to run open terminal: python main.py tests/valid/expressions_arrays_calls.txt --tokens     
import sys
from lexer import tokenize
from output import print_tokens, print_errors, print_table
from parser import Parser
from parse_declarations import parse_program


def main():
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    show_tokens = "--tokens" in sys.argv

    filename = args[0] if args else "tests/valid/control_flow.java"
    try:
        with open(filename, "r") as f:
            src = f.read()
    except OSError:
        print(f"Cannot open file '{filename}'.")
        sys.exit(2)

    # Phase 1: tokens + lexical errors (invalid tokens are dropped by the lexer)
    tokens, lex_errors, table = tokenize(src)
    if show_tokens:
        print_tokens(tokens)
        print_table(table)
    if lex_errors:
        print("--- LEXICAL ERRORS ---")
        print_errors(lex_errors)

    # Phase 2: parse the valid tokens
    parser = Parser(tokens)
    tree = parse_program(parser)

    if parser.errors:
        print("--- SYNTAX ERRORS ---")
        for message in parser.errors:
            print(message)
        print(f"Syntax Analysis Failed: {len(parser.errors)} syntax error(s).")
    else:
        if lex_errors:
            print("Syntax Analysis finished (lexical errors were reported above).")
        else:
            print("Syntax Analysis Successful.")
        print("--- PARSE TREE ---")
        if hasattr(tree, "pretty"):          # printing is Member 5's ParseNode
            print(tree.pretty())
        else:
            print("ParseNode has no pretty() method - agree the print method with Member 5.")

    sys.exit(1 if (parser.errors or lex_errors) else 0)


if __name__ == "__main__":
    main()
