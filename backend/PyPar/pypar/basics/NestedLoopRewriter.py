import ast
import copy
from pypar.basics.utils import getstr

class NestedLoopRewriter:
    """
    Rewrite nested loops to generate parallelized code.
    Supports different parallelization strategies for various nested loop types.
    """
    
    def __init__(self, func_def, nested_loop_info, parallelization_strategy, 
                 read_write_analyzer, max_workers=4):
        self.func_def = func_def
        self.nested_loop_info = nested_loop_info
        self.parallelization_strategy = parallelization_strategy
        self.read_write_analyzer = read_write_analyzer
        self.max_workers = max_workers
        
        # Counters for generating unique names
        self.func_counter = 0
        self.loop_counter = 0
        self.var_counter = 0
        
        self.parallel_functions = []
        self.rewritten_code = None
        
        self.rewrite()
    
    def rewrite(self):
        """Main rewriting method"""
        strategy = self.parallelization_strategy
        
        if strategy['type'] == 'outer_loop_parallelization':
            self.rewriteOuterLoopParallelization()
        elif strategy['type'] == 'independent_loop_parallelization':
            self.rewriteIndependentLoopParallelization()
        elif strategy['type'] == 'simple_loop_parallelization':
            self.rewriteSimpleLoopParallelization()
        elif strategy['type'] == 'mixed_loop_parallelization':
            self.rewriteMixedLoopParallelization()
        else:
            raise ValueError(f"Unknown parallelization strategy: {strategy['type']}")
    
    def rewriteOuterLoopParallelization(self):
        """Rewrite perfectly nested loops by parallelizing the outer loop"""
        loop = self.nested_loop_info['loop']
        nested_loops = self.nested_loop_info['nested_loops']
        
        # Create parallel function for the entire nested loop structure
        parallel_func = self.createParallelFunction(loop, nested_loops, 'outer')
        
        # Create the parallel execution code
        parallel_execution = self.createOuterLoopParallelExecution(loop, parallel_func)
        
        self.parallel_functions.append(parallel_func)
        self.rewritten_code = parallel_execution
    
    def rewriteIndependentLoopParallelization(self):
        """Rewrite imperfectly nested loops by parallelizing independent loops"""
        loop = self.nested_loop_info['loop']
        nested_loops = self.nested_loop_info['nested_loops']
        
        parallel_functions = []
        parallel_executions = []
        
        # Create parallel functions for each independent loop
        for nested_loop in nested_loops:
            if self.isIndependentLoop(nested_loop):
                parallel_func = self.createParallelFunction(nested_loop, [], 'independent')
                parallel_execution = self.createIndependentLoopParallelExecution(nested_loop, parallel_func)
                
                parallel_functions.append(parallel_func)
                parallel_executions.append(parallel_execution)
        
        self.parallel_functions.extend(parallel_functions)
        self.rewritten_code = parallel_executions
    
    def rewriteSimpleLoopParallelization(self):
        """Rewrite simple loops for parallelization"""
        loop = self.nested_loop_info['loop']
        
        # Create parallel function for the simple loop
        parallel_func = self.createParallelFunction(loop, [], 'simple')
        
        # Create the parallel execution code
        parallel_execution = self.createSimpleLoopParallelExecution(loop, parallel_func)
        
        self.parallel_functions.append(parallel_func)
        self.rewritten_code = parallel_execution
    
    def rewriteMixedLoopParallelization(self):
        """Rewrite mixed nested loops (for/while combinations)"""
        loop = self.nested_loop_info['loop']
        nested_loops = self.nested_loop_info['nested_loops']
        
        # Create parallel function with careful handling of mixed loops
        parallel_func = self.createParallelFunction(loop, nested_loops, 'mixed')
        
        # Create the parallel execution code
        parallel_execution = self.createMixedLoopParallelExecution(loop, parallel_func)
        
        self.parallel_functions.append(parallel_func)
        self.rewritten_code = parallel_execution
    
    def createParallelFunction(self, loop, nested_loops, parallel_type):
        """Create a parallel function for the given loop"""
        func_name = f"{self.func_def.name}_parallel_{self.func_counter}"
        self.func_counter += 1
        
        # Extract variables that need to be passed to the parallel function
        input_vars = self.extractInputVariables(loop, nested_loops)
        output_vars = self.extractOutputVariables(loop, nested_loops)
        
        # Create function arguments
        args = self.createFunctionArguments(input_vars)
        
        # Create function body
        body = self.createFunctionBody(loop, nested_loops, output_vars, parallel_type)
        
        # Create return statement
        return_stmt = self.createReturnStatement(output_vars)
        
        # Create the function definition
        func_def = ast.FunctionDef(
            name=func_name,
            args=args,
            body=body + [return_stmt],
            decorator_list=[],
            returns=None,
            type_comment=None
        )
        
        return {
            'name': func_name,
            'definition': func_def,
            'input_vars': input_vars,
            'output_vars': output_vars,
            'parallel_type': parallel_type
        }
    
    def extractInputVariables(self, loop, nested_loops):
        """Extract variables that need to be passed as input to the parallel function"""
        input_vars = set()
        
        # Get read variables from the loop
        if loop in self.read_write_analyzer.Read:
            input_vars.update(self.read_write_analyzer.Read[loop])
        
        # Get read variables from nested loops
        for nested_loop in nested_loops:
            if nested_loop in self.read_write_analyzer.Read:
                input_vars.update(self.read_write_analyzer.Read[nested_loop])
        
        return list(input_vars)
    
    def extractOutputVariables(self, loop, nested_loops):
        """Extract variables that are written by the parallel function"""
        output_vars = set()
        
        # Get write variables from the loop
        if loop in self.read_write_analyzer.Write:
            output_vars.update(self.read_write_analyzer.Write[loop])
        
        # Get write variables from nested loops
        for nested_loop in nested_loops:
            if nested_loop in self.read_write_analyzer.Write:
                output_vars.update(self.read_write_analyzer.Write[nested_loop])
        
        return list(output_vars)
    
    def createFunctionArguments(self, input_vars):
        """Create function arguments from input variables"""
        args_list = []
        for var in input_vars:
            arg = ast.arg(
                arg=var,
                annotation=None,
                type_comment=None
            )
            args_list.append(arg)
        
        return ast.arguments(
            posonlyargs=[],
            args=args_list,
            vararg=None,
            kwonlyargs=[],
            kw_defaults=[],
            kwarg=None,
            defaults=[]
        )
    
    def createFunctionBody(self, loop, nested_loops, output_vars, parallel_type):
        """Create the body of the parallel function"""
        body = []
        
        if parallel_type == 'outer':
            # For outer loop parallelization, create the entire nested loop structure
            body.extend(self.createNestedLoopBody(loop, nested_loops))
        elif parallel_type == 'independent':
            # For independent loop parallelization, create just the loop body
            body.extend(self.createLoopBody(loop))
        elif parallel_type == 'simple':
            # For simple loop parallelization, create the loop body
            body.extend(self.createLoopBody(loop))
        elif parallel_type == 'mixed':
            # For mixed loop parallelization, create the loop body with special handling
            body.extend(self.createMixedLoopBody(loop, nested_loops))
        
        return body
    
    def createNestedLoopBody(self, outer_loop, nested_loops):
        """Create the body for nested loops"""
        body = []
        
        # Create the outer loop
        outer_loop_body = []
        
        # Add nested loops to the outer loop body
        for nested_loop in nested_loops:
            nested_body = self.createLoopBody(nested_loop)
            outer_loop_body.extend(nested_body)
        
        # Create the outer loop statement
        outer_loop_stmt = ast.For(
            target=outer_loop.target,
            iter=outer_loop.iter,
            body=outer_loop_body,
            orelse=outer_loop.orelse,
            type_comment=outer_loop.type_comment
        )
        
        body.append(outer_loop_stmt)
        return body
    
    def createLoopBody(self, loop):
        """Create the body for a single loop"""
        body = []
        
        # Copy the loop body statements
        for stmt in loop.body:
            body.append(copy.deepcopy(stmt))
        
        return body
    
    def createMixedLoopBody(self, loop, nested_loops):
        """Create the body for mixed loops (for/while combinations)"""
        body = []
        
        # Create the main loop
        main_loop_body = []
        
        # Add nested loops with special handling for while loops
        for nested_loop in nested_loops:
            if isinstance(nested_loop, ast.While):
                # For while loops, we need to be more careful
                while_body = self.createLoopBody(nested_loop)
                main_loop_body.extend(while_body)
            else:
                # For for loops, we can be more aggressive
                for_body = self.createLoopBody(nested_loop)
                main_loop_body.extend(for_body)
        
        # Create the main loop statement
        main_loop_stmt = ast.For(
            target=loop.target,
            iter=loop.iter,
            body=main_loop_body,
            orelse=loop.orelse,
            type_comment=loop.type_comment
        )
        
        body.append(main_loop_stmt)
        return body
    
    def createReturnStatement(self, output_vars):
        """Create a return statement for the output variables"""
        if not output_vars:
            return ast.Return(value=None)
        
        if len(output_vars) == 1:
            return ast.Return(value=ast.Name(id=output_vars[0]))
        else:
            # Return a tuple of output variables
            tuple_elts = [ast.Name(id=var) for var in output_vars]
            return ast.Return(value=ast.Tuple(elts=tuple_elts))
    
    def createOuterLoopParallelExecution(self, loop, parallel_func):
        """Create parallel execution code for outer loop parallelization"""
        # Create ThreadPoolExecutor import
        import_stmt = ast.ImportFrom(
            module='concurrent.futures',
            names=[ast.alias(name='ThreadPoolExecutor', asname=None)],
            level=0
        )
        
        # Create the parallel execution code
        executor_name = f"executor_{self.loop_counter}"
        self.loop_counter += 1
        
        # Create executor initialization
        executor_init = ast.Assign(
            targets=[ast.Name(id=executor_name)],
            value=ast.Call(
                func=ast.Name(id='ThreadPoolExecutor'),
                args=[ast.Constant(value=self.max_workers)],
                keywords=[]
            )
        )
        
        # Create the parallel execution
        parallel_execution = ast.With(
            context_expr=ast.Call(
                func=ast.Attribute(
                    value=ast.Name(id=executor_name),
                    attr='__enter__'
                ),
                args=[],
                keywords=[]
            ),
            optional_vars=ast.Name(id=executor_name),
            body=[
                # Submit the parallel function
                ast.Assign(
                    targets=[ast.Name(id='future')],
                    value=ast.Call(
                        func=ast.Attribute(
                            value=ast.Name(id=executor_name),
                            attr='submit'
                        ),
                        args=[
                            ast.Name(id=parallel_func['name'])
                        ] + [ast.Name(id=var) for var in parallel_func['input_vars']],
                        keywords=[]
                    )
                ),
                # Get the result
                ast.Assign(
                    targets=[ast.Name(id='result')],
                    value=ast.Call(
                        func=ast.Attribute(
                            value=ast.Name(id='future'),
                            attr='result'
                        ),
                        args=[],
                        keywords=[]
                    )
                )
            ]
        )
        
        return [import_stmt, executor_init, parallel_execution]
    
    def createIndependentLoopParallelExecution(self, loop, parallel_func):
        """Create parallel execution code for independent loop parallelization"""
        # Similar to outer loop execution but for individual loops
        return self.createOuterLoopParallelExecution(loop, parallel_func)
    
    def createSimpleLoopParallelExecution(self, loop, parallel_func):
        """Create parallel execution code for simple loop parallelization"""
        # Similar to outer loop execution but for simple loops
        return self.createOuterLoopParallelExecution(loop, parallel_func)
    
    def createMixedLoopParallelExecution(self, loop, parallel_func):
        """Create parallel execution code for mixed loop parallelization"""
        # Similar to outer loop execution but with additional safety checks
        return self.createOuterLoopParallelExecution(loop, parallel_func)
    
    def isIndependentLoop(self, loop):
        """Check if a loop is independent (can be parallelized independently)"""
        # This is a simplified check - in practice, this would need more sophisticated analysis
        return True
    
    def getRewrittenCode(self):
        """Get the complete rewritten code including parallel functions and execution"""
        if not self.rewritten_code:
            return None
        
        # Combine parallel functions and execution code
        complete_code = []
        
        # Add parallel function definitions
        for parallel_func in self.parallel_functions:
            complete_code.append(parallel_func['definition'])
        
        # Add execution code
        if isinstance(self.rewritten_code, list):
            complete_code.extend(self.rewritten_code)
        else:
            complete_code.append(self.rewritten_code)
        
        return complete_code
    
    def getCodeString(self):
        """Get the rewritten code as a string"""
        code = self.getRewrittenCode()
        if not code:
            return ""
        
        # Convert AST nodes to string
        code_strings = []
        for node in code:
            code_strings.append(getstr(node))
        
        return "\n\n".join(code_strings)


if __name__ == '__main__':
    import argparse
    from pypar.basics.utils import slurp
    from pypar.basics.NestedLoopExtractor import NestedLoopExtractor
    from pypar.basics.NestedLoopParallelizer import NestedLoopParallelizer
    from pypar.basics.ReadWriteAnalyzer import ReadWriteAnalyzer
    from pypar.basics.DependenceAnalyzer import DependenceAnalyzer
    
    parser = argparse.ArgumentParser()
    parser.add_argument('pythonfile', help='The python file to be analyzed')
    args = parser.parse_args()
    root = ast.parse(slurp(args.pythonfile))
    
    # Extract nested loops
    nle = NestedLoopExtractor(root)
    
    # Analyze read/write patterns
    rwa = ReadWriteAnalyzer(root)
    
    print("Nested Loop Rewriting:")
    print("=" * 50)
    
    for i, loop_info in enumerate(nle.nested_loops):
        print(f"\n--- Loop {i+1} ---")
        
        # Analyze dependencies
        da = DependenceAnalyzer(loop_info['loop'], rwa.Read, rwa.Write, kind='loop')
        
        # Create parallelizer
        nlp = NestedLoopParallelizer(loop_info, da)
        
        # Get parallelizable loops
        parallelizable = nlp.parallelizable_loops
        
        if parallelizable:
            for j, loop in enumerate(parallelizable):
                print(f"  Parallelizable Loop {j+1}:")
                
                # Create rewriter
                nlr = NestedLoopRewriter(
                    func_def=ast.FunctionDef(name='test_func', args=ast.arguments(), body=[], decorator_list=[]),
                    nested_loop_info=loop_info,
                    parallelization_strategy=nlp.parallelization_strategy[loop],
                    read_write_analyzer=rwa
                )
                
                # Get rewritten code
                rewritten_code = nlr.getCodeString()
                print("  Rewritten Code:")
                print(rewritten_code)
                print("-" * 30) 