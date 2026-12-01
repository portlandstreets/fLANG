from typing import Any, Callable, List, Optional
from ast_nodes import (
    ASTNode, AssignStmt, BinaryExpr, Block, BreakStmt, CallExpr,
    ContinueStmt, ExprStmt, ForStmt, FuncDecl, Identifier, IfStmt,
    IndexExpr, LambdaExpr, ListLiteral, Literal, Program, ReturnStmt,
    UnaryExpr, VarDecl, WhileStmt
)


class FlangRuntimeError(Exception):
    pass


class _ReturnSignal(Exception):
    def __init__(self, value: Any):
        self.value = value


class _BreakSignal(Exception):
    pass


class _ContinueSignal(Exception):
    pass


class Environment:
    """Лексична область видимості (змінних та функцій)."""
    def __init__(self, parent: Optional["Environment"] = None):
        self.values: dict[str, Any] = {}
        self.parent = parent

    def define(self, name: str, value: Any) -> None:
        self.values[name] = value

    def assign(self, name: str, value: Any) -> None:
        if name in self.values:
            self.values[name] = value
            return
        if self.parent is not None:
            self.parent.assign(name, value)
            return
        raise FlangRuntimeError(f"Спроба присвоєння неоголошеній змінній '{name}'")

    def get(self, name: str) -> Any:
        if name in self.values:
            return self.values[name]
        if self.parent is not None:
            return self.parent.get(name)
        raise FlangRuntimeError(f"Невідомий ідентифікатор '{name}'")


class FlangFunction:
    """Об'єкт функції або лямбди зі збереженим замиканням (closure)."""
    def __init__(self, name: str, params: List[str], body: ASTNode, closure: Environment):
        self.name = name
        self.params = params
        self.body = body
        self.closure = closure

    def call(self, interpreter: "Interpreter", args: List[Any]) -> Any:
        if len(args) != len(self.params):
            raise FlangRuntimeError(
                f"Функція '{self.name}' очікує {len(self.params)} аргум., отримано {len(args)}"
            )
        local_env = Environment(parent=self.closure)
        for param, arg in zip(self.params, args):
            local_env.define(param, arg)

        try:
            if isinstance(self.body, Block):
                interpreter.execute_block(self.body, local_env)
                return None
            else:
                return interpreter.evaluate(self.body, local_env)
        except _ReturnSignal as ret:
            return ret.value

    def __repr__(self) -> str:
        return f"<fn {self.name}>"


class BuiltinFunction:
    def __init__(self, name: str, fn: Callable[..., Any]):
        self.name = name
        self.fn = fn

    def call(self, args: List[Any]) -> Any:
        try:
            return self.fn(*args)
        except TypeError as e:
            raise FlangRuntimeError(f"Помилка виклику '{self.name}': {e}")

    def __repr__(self) -> str:
        return f"<builtin {self.name}>"


class Interpreter:
    def __init__(self):
        self.globals = Environment()
        self._register_builtins()

    def _register_builtins(self) -> None:
        self.globals.define("print", BuiltinFunction("print", self._builtin_print))
        self.globals.define("len", BuiltinFunction("len", lambda x: len(x)))
        self.globals.define("range", BuiltinFunction("range", lambda *a: list(range(*a))))
        self.globals.define("push", BuiltinFunction("push", lambda lst, val: lst.append(val) or lst))
        self.globals.define("type", BuiltinFunction("type", lambda x: type(x).__name__))
        self.globals.define("str", BuiltinFunction("str", lambda x: self._stringify(x)))
        self.globals.define("int", BuiltinFunction("int", lambda x: int(x)))
        self.globals.define("float", BuiltinFunction("float", lambda x: float(x)))

    def _stringify(self, val: Any) -> str:
        if val is None:
            return "null"
        if isinstance(val, bool):
            return "true" if val else "false"
        if isinstance(val, list):
            return "[" + ", ".join(self._stringify(el) for el in val) + "]"
        return str(val)

    def _builtin_print(self, *args: Any) -> None:
        print(" ".join(self._stringify(a) for a in args))

    def interpret(self, program: Program, auto_run_main: bool = True) -> Any:
        last_val = None
        for node in program.body:
            last_val = self.execute(node, self.globals)

        if auto_run_main and "main" in self.globals.values:
            main_fn = self.globals.get("main")
            if isinstance(main_fn, FlangFunction):
                return main_fn.call(self, [])
        return last_val

    def execute_block(self, block: Block, env: Environment) -> None:
        for stmt in block.statements:
            self.execute(stmt, env)

    def execute(self, node: ASTNode, env: Environment) -> Any:
        if isinstance(node, FuncDecl):
            fn = FlangFunction(node.name, node.params, node.body, env)
            env.define(node.name, fn)
            return fn

        if isinstance(node, VarDecl):
            val = self.evaluate(node.value, env)
            env.define(node.name, val)
            return val

        if isinstance(node, AssignStmt):
            val = self.evaluate(node.value, env)
            env.assign(node.name, val)
            return val

        if isinstance(node, Block):
            self.execute_block(node, Environment(parent=env))
            return None

        if isinstance(node, IfStmt):
            if self._is_truthy(self.evaluate(node.condition, env)):
                self.execute_block(node.then_branch, Environment(parent=env))
                return None
            for elif_cond, elif_block in node.elif_branches:
                if self._is_truthy(self.evaluate(elif_cond, env)):
                    self.execute_block(elif_block, Environment(parent=env))
                    return None
            if node.else_branch is not None:
                self.execute_block(node.else_branch, Environment(parent=env))
            return None

        if isinstance(node, WhileStmt):
            while self._is_truthy(self.evaluate(node.condition, env)):
                try:
                    self.execute_block(node.body, Environment(parent=env))
                except _BreakSignal:
                    break
                except _ContinueSignal:
                    continue
            return None

        if isinstance(node, ForStmt):
            iterable = self.evaluate(node.iterable, env)
            if not isinstance(iterable, (list, str)):
                raise FlangRuntimeError("Цикл 'for' підтримує лише списки та рядки")
            for item in iterable:
                loop_env = Environment(parent=env)
                loop_env.define(node.var_name, item)
                try:
                    self.execute_block(node.body, loop_env)
                except _BreakSignal:
                    break
                except _ContinueSignal:
                    continue
            return None

        if isinstance(node, ReturnStmt):
            val = self.evaluate(node.value, env) if node.value is not None else None
            raise _ReturnSignal(val)

        if isinstance(node, BreakStmt):
            raise _BreakSignal()

        if isinstance(node, ContinueStmt):
            raise _ContinueSignal()

        if isinstance(node, ExprStmt):
            return self.evaluate(node.expr, env)

        raise FlangRuntimeError(f"Невідомий вузол інструкції: {type(node).__name__}")

    def evaluate(self, node: ASTNode, env: Environment) -> Any:
        if isinstance(node, Literal):
            return node.value

        if isinstance(node, Identifier):
            return env.get(node.name)

        if isinstance(node, ListLiteral):
            return [self.evaluate(el, env) for el in node.elements]

        if isinstance(node, LambdaExpr):
            return FlangFunction("<lambda>", node.params, node.body, env)

        if isinstance(node, UnaryExpr):
            right = self.evaluate(node.operand, env)
            if node.op == "-":
                if not isinstance(right, (int, float)):
                    raise FlangRuntimeError("Унарний '-' застосовується лише до чисел")
                return -right
            if node.op == "!":
                return not self._is_truthy(right)

        if isinstance(node, BinaryExpr):
            if node.op == "&&":
                left = self.evaluate(node.left, env)
                return self._is_truthy(self.evaluate(node.right, env)) if self._is_truthy(left) else False
            if node.op == "||":
                left = self.evaluate(node.left, env)
                return True if self._is_truthy(left) else self._is_truthy(self.evaluate(node.right, env))

            left = self.evaluate(node.left, env)
            right = self.evaluate(node.right, env)
            return self._apply_binary(node.op, left, right)

        if isinstance(node, CallExpr):
            callee = self.evaluate(node.callee, env)
            args = [self.evaluate(arg, env) for arg in node.args]
            if isinstance(callee, FlangFunction):
                return callee.call(self, args)
            if isinstance(callee, BuiltinFunction):
                return callee.call(args)
            raise FlangRuntimeError(f"Об'єкт {callee!r} не є функцією")

        if isinstance(node, IndexExpr):
            target = self.evaluate(node.target, env)
            index = self.evaluate(node.index, env)
            if not isinstance(target, (list, str)):
                raise FlangRuntimeError("Індексація підтримується лише для списків та рядків")
            if not isinstance(index, int):
                raise FlangRuntimeError("Індекс має бути цілим числом")
            try:
                return target[index]
            except IndexError:
                raise FlangRuntimeError(f"Індекс {index} виходить за межі діапазону")

        raise FlangRuntimeError(f"Невідомий вираз: {type(node).__name__}")

    def _apply_binary(self, op: str, left: Any, right: Any) -> Any:
        try:
            if op == "+":
                if isinstance(left, str) or isinstance(right, str):
                    return self._stringify(left) + self._stringify(right)
                return left + right
            if op == "-":
                return left - right
            if op == "*":
                return left * right
            if op == "/":
                if right == 0:
                    raise FlangRuntimeError("Ділення на нуль")
                return left / right
            if op == "%":
                return left % right
            if op == "==":
                return left == right
            if op == "!=":
                return left != right
            if op == "<":
                return left < right
            if op == ">":
                return left > right
            if op == "=<":
                return left <= right
            if op == ">=":
                return left >= right
        except TypeError:
            raise FlangRuntimeError(
                f"Несумісні типи для оператора '{op}': {type(left).__name__} та {type(right).__name__}"
            )
        raise FlangRuntimeError(f"Невідомий оператор '{op}'")

    def _is_truthy(self, val: Any) -> bool:
        if val is None or val is False:
            return False
        if val == 0 or val == "" or val == []:
            return False
        return True