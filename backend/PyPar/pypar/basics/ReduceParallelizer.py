import ast

class ReduceParallelizer:
    def __init__(self, node):
        self.node = node
        self.target = None
        self.reduction_exprs = []

    def match(self):
        if not isinstance(self.node, ast.For):
            return False

        for stmt in self.node.body:
            if isinstance(stmt, ast.AugAssign) and isinstance(stmt.op, ast.Add):
                if isinstance(stmt.target, ast.Name):
                    if self.target is None:
                        self.target = stmt.target.id
                    elif self.target != stmt.target.id:
                        return False  # 多个目标变量
                    self.reduction_exprs.append(stmt)
                else:
                    return False
            else:
                return False  # 当前仅支持纯粹的累加

        return self.target is not None
