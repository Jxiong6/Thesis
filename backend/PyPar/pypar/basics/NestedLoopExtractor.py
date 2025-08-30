import ast
from pypar.basics.utils import getstr

class NestedLoopExtractor:
    """
    Extract different types of nested for loops for parallelization analysis.
    Supports:
    1. Perfectly nested loops (all loops have the same iteration count)
    2. Imperfectly nested loops (loops have different iteration counts)
    3. Mixed nested loops (combination of for and while loops)
    4. Loop-carried dependencies analysis
    """
    
    def __init__(self, root):
        self.nested_loops = []
        self.loop_hierarchy = {}
        self.loop_dependencies = {}
        self.getNestedLoops(root.body, root, "body", depth=0)
        
    def getNestedLoops(self, stmtList, parent, branch, depth):
        """Recursively extract nested loops and build hierarchy"""
        for stmt in stmtList:
            if (isinstance(stmt, ast.FunctionDef) or isinstance(stmt, ast.ClassDef)):
                self.getNestedLoops(stmt.body, stmt, "body", depth)
            elif isinstance(stmt, ast.For):
                # Found a for loop
                loop_info = {
                    'loop': stmt,
                    'parent': (parent, branch),
                    'depth': depth,
                    'type': 'for',
                    'nested_loops': [],
                    'iteration_count': self.estimateIterationCount(stmt.iter),
                    'dependencies': set()
                }
                
                # Check for nested loops in the body
                nested_depth = depth + 1
                self.getNestedLoops(stmt.body, stmt, "body", nested_depth)
                
                # Find immediate nested loops
                for nested_stmt in stmt.body:
                    if isinstance(nested_stmt, (ast.For, ast.While)):
                        loop_info['nested_loops'].append(nested_stmt)
                
                self.nested_loops.append(loop_info)
                self.loop_hierarchy[stmt] = loop_info
                
            elif isinstance(stmt, ast.While):
                # Found a while loop
                loop_info = {
                    'loop': stmt,
                    'parent': (parent, branch),
                    'depth': depth,
                    'type': 'while',
                    'nested_loops': [],
                    'iteration_count': None,  # Cannot estimate for while loops
                    'dependencies': set()
                }
                
                # Check for nested loops in the body
                nested_depth = depth + 1
                self.getNestedLoops(stmt.body, stmt, "body", nested_depth)
                
                # Find immediate nested loops
                for nested_stmt in stmt.body:
                    if isinstance(nested_stmt, (ast.For, ast.While)):
                        loop_info['nested_loops'].append(nested_stmt)
                
                self.nested_loops.append(loop_info)
                self.loop_hierarchy[stmt] = loop_info
                
            elif isinstance(stmt, ast.If):
                self.getNestedLoops(stmt.body, stmt, "body", depth)
                self.getNestedLoops(stmt.orelse, stmt, "orelse", depth)
            elif isinstance(stmt, (ast.Return, ast.Break, ast.Assert, ast.Continue)):
                continue
            elif isinstance(stmt, (ast.Assign, ast.Expr, ast.Import, ast.ImportFrom, 
                                  ast.AugAssign, ast.Raise, ast.With, ast.Try)):
                continue
            else:
                continue
    
    def estimateIterationCount(self, iter_expr):
        """Estimate the number of iterations for a for loop"""
        try:
            if isinstance(iter_expr, ast.Call):
                if isinstance(iter_expr.func, ast.Name):
                    if iter_expr.func.id == 'range':
                        if len(iter_expr.args) == 1:
                            # range(n) -> n iterations
                            if isinstance(iter_expr.args[0], ast.Constant):
                                return iter_expr.args[0].value
                        elif len(iter_expr.args) == 2:
                            # range(start, stop) -> stop - start iterations
                            if (isinstance(iter_expr.args[0], ast.Constant) and 
                                isinstance(iter_expr.args[1], ast.Constant)):
                                return iter_expr.args[1].value - iter_expr.args[0].value
                        elif len(iter_expr.args) == 3:
                            # range(start, stop, step) -> (stop - start) / step iterations
                            if (isinstance(iter_expr.args[0], ast.Constant) and 
                                isinstance(iter_expr.args[1], ast.Constant) and
                                isinstance(iter_expr.args[2], ast.Constant)):
                                return (iter_expr.args[1].value - iter_expr.args[0].value) // iter_expr.args[2].value
            elif isinstance(iter_expr, ast.Name):
                # Could be a list or other iterable
                return None
        except:
            pass
        return None
    
    def classifyNestedLoop(self, loop_info):
        """Classify the type of nested loop"""
        nested_loops = loop_info['nested_loops']
        
        if not nested_loops:
            return 'simple'
        
        # Check if all nested loops are at the same depth
        depths = [self.loop_hierarchy.get(nested, {}).get('depth', 0) for nested in nested_loops]
        if len(set(depths)) == 1:
            return 'perfectly_nested'
        else:
            return 'imperfectly_nested'
    
    def analyzeLoopDependencies(self, loop_info, read_write_analyzer):
        """Analyze dependencies between nested loops"""
        loop = loop_info['loop']
        dependencies = set()
        
        # Analyze dependencies within the loop body
        for stmt in loop.body:
            if stmt in read_write_analyzer.Read and stmt in read_write_analyzer.Write:
                read_vars = read_write_analyzer.Read[stmt]
                write_vars = read_write_analyzer.Write[stmt]
                
                # Check for loop-carried dependencies
                for other_stmt in loop.body:
                    if other_stmt != stmt and other_stmt in read_write_analyzer.Read:
                        other_read_vars = read_write_analyzer.Read[other_stmt]
                        if write_vars & other_read_vars:
                            dependencies.add((stmt, other_stmt))
        
        loop_info['dependencies'] = dependencies
        return dependencies
    
    def getParallelizableNestedLoops(self):
        """Get nested loops that can be parallelized"""
        parallelizable = []
        
        for loop_info in self.nested_loops:
            loop_type = self.classifyNestedLoop(loop_info)
            nested_count = len(loop_info['nested_loops'])
            
            # Enhanced criteria for parallelization
            if self._is_parallelizable_loop(loop_info):
                parallelizable.append(loop_info)
        
        return parallelizable
    
    def _is_parallelizable_loop(self, loop_info):
        """Enhanced check for loop parallelizability"""
        loop = loop_info['loop']
        
        # Check if it's a for loop with range
        if not isinstance(loop, ast.For):
            return False
        
        # Check if it has nested loops
        if len(loop_info['nested_loops']) == 0:
            return False
        
        # Check if the loop body contains only simple operations
        if self._has_complex_operations(loop):
            return False
        
        # Check if all nested loops are also simple
        for nested_loop in loop_info['nested_loops']:
            if self._has_complex_operations(nested_loop):
                return False
        
        return True
    
    def _has_complex_operations(self, loop):
        """Check if loop contains operations that prevent parallelization"""
        for stmt in loop.body:
            # Check for accumulation operations
            if isinstance(stmt, ast.AugAssign):
                return True
            
            # Check for function calls
            if isinstance(stmt, ast.Expr) and isinstance(stmt.value, ast.Call):
                return True
            
            # Check for conditionals
            if isinstance(stmt, (ast.If, ast.While, ast.Try)):
                return True
            
            # Check for assignments to shared variables (but allow array assignments)
            if isinstance(stmt, ast.Assign):
                for target in stmt.targets:
                    if isinstance(target, ast.Name):
                        # Simple variable assignment might be OK
                        pass
                    elif isinstance(target, ast.Subscript):
                        # Array assignment - check if it's independent
                        if not self._is_independent_array_access(target):
                            return True
                    else:
                        return True
        
        return False
    
    def _is_independent_array_access(self, target):
        """Check if array access is independent (can be parallelized)"""
        # For now, assume all array accesses with loop variables are independent
        # This is a simplified check - in practice, you'd need more sophisticated analysis
        if isinstance(target, ast.Subscript):
            if isinstance(target.value, ast.Name):
                # Simple array access like result[i]
                if isinstance(target.slice, ast.Index):
                    if isinstance(target.slice.value, ast.Name):
                        # This is result[i] where i is likely a loop variable
                        return True
            elif isinstance(target.value, ast.Subscript):
                # Chained access like result[i][j]
                return self._is_independent_array_access(target.value)
        
        return True
    
    def getLoopStructure(self, loop_info):
        """Get the structure of a nested loop for visualization"""
        structure = {
            'type': self.classifyNestedLoop(loop_info),
            'depth': loop_info['depth'],
            'iteration_count': loop_info['iteration_count'],
            'nested_count': len(loop_info['nested_loops']),
            'dependencies': len(loop_info['dependencies']),
            'code': getstr(loop_info['loop'])
        }
        return structure


if __name__ == '__main__':
    import argparse
    from pypar.basics.utils import slurp
    
    parser = argparse.ArgumentParser()
    parser.add_argument('pythonfile', help='The python file to be analyzed')
    args = parser.parse_args()
    root = ast.parse(slurp(args.pythonfile))
    
    nle = NestedLoopExtractor(root)
    
    print("Found nested loops:")
    for i, loop_info in enumerate(nle.nested_loops):
        print(f"\n--- Loop {i+1} ---")
        structure = nle.getLoopStructure(loop_info)
        print(f"Type: {structure['type']}")
        print(f"Depth: {structure['depth']}")
        print(f"Iteration count: {structure['iteration_count']}")
        print(f"Nested loops: {structure['nested_count']}")
        print(f"Dependencies: {structure['dependencies']}")
        print("Code:")
        print(structure['code'])
    
    parallelizable = nle.getParallelizableNestedLoops()
    print(f"\nParallelizable nested loops: {len(parallelizable)}")
    for i, loop_info in enumerate(parallelizable):
        print(f"\n--- Parallelizable Loop {i+1} ---")
        structure = nle.getLoopStructure(loop_info)
        print(f"Type: {structure['type']}")
        print(f"Code:")
        print(structure['code']) 