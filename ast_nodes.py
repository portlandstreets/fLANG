from dataclasses import dataclass
from typing import Any, List, Optional


class ASTNode:
    pass


@dataclass
class Program(ASTNode):
    body: List[ASTNode]


@dataclass
class Block(ASTNode):
    statements: List[ASTNode]


@dataclass
class FuncDecl(ASTNode):
    name: str
    params: List[str]
    body: Block


@dataclass
class VarDecl(ASTNode):
    name: str
    value: ASTNode


@dataclass
class AssignStmt(ASTNode):
    name: str
    value: ASTNode


@dataclass
class IfStmt(ASTNode):
    condition: ASTNode
    then_branch: Block
    elif_branches: List[tuple[ASTNode, Block]]
    else_branch: Optional[Block]


@dataclass
class WhileStmt(ASTNode):
    condition: ASTNode
    body: Block


@dataclass
class ForStmt(ASTNode):
    var_name: str
    iterable: ASTNode
    body: Block


@dataclass
class ReturnStmt(ASTNode):
    value: Optional[ASTNode]


@dataclass
class BreakStmt(ASTNode):
    pass


@dataclass
class ContinueStmt(ASTNode):
    pass


@dataclass
class ExprStmt(ASTNode):
    expr: ASTNode


@dataclass
class LambdaExpr(ASTNode):
    params: List[str]
    body: ASTNode


@dataclass
class BinaryExpr(ASTNode):
    left: ASTNode
    op: str
    right: ASTNode


@dataclass
class UnaryExpr(ASTNode):
    op: str
    operand: ASTNode


@dataclass
class CallExpr(ASTNode):
    callee: ASTNode
    args: List[ASTNode]


@dataclass
class IndexExpr(ASTNode):
    target: ASTNode
    index: ASTNode


@dataclass
class ListLiteral(ASTNode):
    elements: List[ASTNode]


@dataclass
class Literal(ASTNode):
    value: Any


@dataclass
class Identifier(ASTNode):
    name: str