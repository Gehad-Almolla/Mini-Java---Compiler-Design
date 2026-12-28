""" Run these commands in the terminal from the project folder:

PHASE 2 : Syntax Analysis

1. VALID - Control Flow:
   python main.py tests/valid/control_flow.txt --phase2
   (Tests if/else, nested if, dangling else, while, and for loops.)

2. VALID - Expressions, Arrays & Calls:
   python main.py tests/valid/expressions_arrays_calls.txt --phase2
  (Tests operator precedence, expressions, arrays, method calls, nested loops, field access, and multiple classes.)

3. INVALID - Control Flow Errors:
   python main.py tests/invalid/control_flow_errors.txt --phase2
   (Tests missing parentheses, malformed conditions, incorrect for-loop syntax, and misplaced else.)

4. INVALID - Syntax Error Recovery:
   python main.py tests/invalid/missing_semicolon_recovery.txt --phase2
   (Tests missing semicolons, invalid expressions, and whether the parser can recover and continue detecting errors.)


PHASE 3 : Semantic Analysis

VALID PROGRAMS:

5. All Semantic Rules:
   python main.py tests/phase3/valid/valid_all_rules.java
   (Tests declarations, types, arrays, expressions, scopes, assignments, loops, conditions, and method calls.)

6. Main Arguments & Forward Calls:
   python main.py tests/phase3/valid/valid_main_args_and_forward_call.java
   (Tests main with String[] arguments and calling a method declared later in the class.)

7. Method Overloading:
   python main.py tests/phase3/valid/valid_overloads.java
   (Tests methods with the same name but different parameter types and correct overload resolution.)

8. Scopes & Method Calls:
   python main.py tests/phase3/valid/valid_scopes_and_calls.java
   (Tests nested scopes, variable shadowing, type widening, method calls, and return statements.)


INVALID PROGRAMS:

9. Guideline Sample:
   python main.py tests/phase3/invalid/guideline_sample.java
   (Tests assignment type mismatch, non-Boolean conditions, and undeclared variables.)

10. Missing Main:
    python main.py tests/phase3/invalid/missing_main.java
    (Tests whether the required public static void main entry-point method exists.)

11. Operator & Return Errors:
    python main.py tests/phase3/invalid/operator_and_return_errors.java
    (Tests invalid operator operands, incorrect return types, missing return paths, non-Boolean conditions, and undeclared identifiers.)

12. Redeclaration & Return Errors:
    python main.py tests/phase3/invalid/redeclaration_and_returns.java
    (Tests duplicate fields, methods, and variables, missing return paths, and invalid array access.)

13. Scope & Method Errors:
    python main.py tests/phase3/invalid/scope_and_methods.java
    (Tests scope violations, variable redeclaration, incorrect method argument counts, and argument types.)

14. General Semantic Errors:
    python main.py tests/phase3/invalid/semantic_errors.java
    (Tests type mismatches, undeclared identifiers, invalid method calls, array indexing, and assignment compatibility.)


OPTIONAL FLAGS:

--phase2 : Runs Phase 1 and Phase 2 only (skips Phase 3).
--tokens : Also displays Phase 1 tokens and identifier table.

(Without --phase2, the compiler runs all three phases. for phase 2 tests, use --phase2 flag)   """

# Imports for the lexer, parser, and semantic analyzer.
import sys
from lexer import tokenize
from output import print_tokens, print_errors, print_table
from parser import Parser
from parse_declarations import parse_program
from semantic import SemanticAnalyzer


# Main entry point: reads the file and runs the compiler phases.
def main():
        # Separate the input filename from optional flags.
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    show_tokens = "--tokens" in sys.argv
    phase2_only = "--phase2" in sys.argv
    filename = args[0] if args else "tests/phase3/valid/valid_all_rules.java"
        # Read the source program from the given file.
    try:
        with open(filename, "r", encoding="utf-8") as f:
            source = f.read()
    except OSError:
        print(f"Cannot open file '{filename}'.")
        sys.exit(2)

        # Phase 1 converts source code into tokens.
    # Phase 1
    tokens, lex_errors, identifier_table = tokenize(source)
    if show_tokens:
        print_tokens(tokens)
        print_table(identifier_table)
    if lex_errors:
        print("--- LEXICAL ERRORS ---")
        print_errors(lex_errors)

        # Phase 2 parses the tokens and builds the parse tree.
    # Phase 2
    parser = Parser(tokens)
    tree = parse_program(parser)
        # Stop if the parser found syntax errors.
    if parser.errors:
        print("--- SYNTAX ERRORS ---")
        for message in parser.errors:
            print(message)
        print(f"Syntax Analysis Failed: {len(parser.errors)} syntax error(s).")
        sys.exit(1)

        # Semantic analysis needs clean lexical and syntax input.
    if lex_errors:
        print("Syntax Analysis finished (lexical errors were reported above).")
        print("Semantic Analysis skipped because lexical errors were found.")
        sys.exit(1)

        # Stop after Phase 2 when this flag is enabled.
    print("Syntax Analysis Successful.")
    if phase2_only:
        print("--- PARSE TREE ---")
        print(tree.pretty())
        return

        # Phase 3 checks types, declarations, and scopes using the same tree.
    # Phase 3 consumes the exact ParseNode tree returned by Phase 2.
    analyzer = SemanticAnalyzer(tree, tokens)
    semantic_errors, _ = analyzer.analyze()
        # Print semantic errors instead of success output.
    if semantic_errors:
        print("--- SEMANTIC ERRORS ---")
        for message in semantic_errors:
            print(message)
        print(f"Semantic Analysis Failed: {len(semantic_errors)} semantic error(s).")
        sys.exit(1)

        # Successful programs show the symbol table and annotated tree.
    print("Semantic Analysis Successful. Program is valid.")
    print(analyzer.symbol_dump())
    print(analyzer.annotated_tree())


# Run main only when this file is executed directly.
if __name__ == "__main__":
    main()
