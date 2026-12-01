import sys
from interpreter import FlangRuntimeError, Interpreter
from lexer import Lexer, LexerError
from parser import ParseError, Parser


DEMO_PROGRAM = """
fn filter_and_map(items, predicate, transform) =>
    let result = []
    for item in items =>
        if predicate(item) =>
            result = result + [transform(item)]
        <=
    <=
    return result
<=

fn main =>
    let numbers = [1, 2, 3, 4, 5, 6]

    let is_even = (n) -> n % 2 == 0
    let square_plus_one = fn(x) =>
        let sq = x * x
        return sq + 1
    <=

    let processed = filter_and_map(numbers, is_even, square_plus_one)
    print("Оброблений список:", processed)

    let i = 0
    while i =< 2 =>
        print("Елемент [" + i + "] =", processed[i])
        i = i + 1
    <=
<=
"""


def run_source(source: str, interpreter: Interpreter, auto_run_main: bool = True) -> None:
    try:
        tokens = Lexer(source).tokenize()
        ast = Parser(tokens).parse()
        result = interpreter.interpret(ast, auto_run_main=auto_run_main)
        if not auto_run_main and result is not None:
            print(interpreter._stringify(result))
    except (LexerError, ParseError, FlangRuntimeError) as err:
        print(f"[Помилка fLANG] {err}", file=sys.stderr)


def run_repl() -> None:
    print("fLANG REPL v0.1 (введіть 'exit' для виходу, використовуйте => та <= для блоків)")
    interpreter = Interpreter()
    buffer: list[str] = []
    open_blocks = 0

    while True:
        try:
            prompt = "... " if open_blocks > 0 else ">>> "
            line = input(prompt)
        except (EOFError, KeyboardInterrupt):
            print()
            break

        if open_blocks == 0 and line.strip() == "exit":
            break

        open_blocks += line.count("=>") - line.count("<=")
        buffer.append(line)

        if open_blocks <= 0:
            open_blocks = 0
            code = "\n".join(buffer)
            buffer.clear()
            if code.strip():
                run_source(code, interpreter, auto_run_main=False)


if __name__ == "__main__":
    if len(sys.argv) == 1:
        with open("test.fl", "r", encoding="utf-8") as f:
            run_source(f.read(), Interpreter(), auto_run_main=True)
    elif sys.argv[1] == "--repl":
        run_repl()
    else:
        file_path = sys.argv[1]
        with open(file_path, "r", encoding="utf-8") as f:
            run_source(f.read(), Interpreter(), auto_run_main=True)