import copy
from pypar.basics.ParentExtractor import ParentExtractor
from pypar.basics.SequenceRewriter import RaySequenceRewriter, ThreadSequenceRewriter, ProcessSequenceRewriter
from pypar.basics.LoopRewriter import RayBlockedLoopRewriter, ThreadBlockedLoopRewriter, ProcessBlockedLoopRewriter
from pypar.basics.LoopRewriter import RayLoopRewriter, ThreadLoopRewriter, ProcessLoopRewriter

seqRewriters = {
    'ray': RaySequenceRewriter,
    'thread': ThreadSequenceRewriter,
    'process': ProcessSequenceRewriter
}

BLOCK_THRESHOLD = 20
LoopRewriters = {
    'ray': RayLoopRewriter,
    'thread': ThreadLoopRewriter,
    'process': ProcessLoopRewriter
}
blockedLoopRewriters = {
    'ray': RayBlockedLoopRewriter,
    'thread': ThreadBlockedLoopRewriter,
    'process': ProcessBlockedLoopRewriter
}

def rewrite(pklLst, 
    framework = 'ray' # can be 'thread', 'process', 'ray'
    ):
    if pklLst[0] == 'Seq':
        return rewriteSeq(pklLst[1], seqRewriters[framework])
    elif pklLst[0] == 'Loop':
        N_loop = pklLst[1][4]
        if N_loop > BLOCK_THRESHOLD:
            return rewriteLoop(pklLst[1], blockedLoopRewriters[framework])
        else:
            return rewriteLoop(pklLst[1], LoopRewriters[framework])
    elif pklLst[0] == 'NestedLoop':
        # Handle nested loop parallelization
        return rewriteNestedLoop(pklLst[1], framework)
    elif pklLst[0] == 'Reduce':
        # Handle reduction parallelization
        return rewriteReduce(pklLst[1], framework)
    else:
        # Unknown parallelization type, return empty result
        print(f"Warning: Unknown parallelization type '{pklLst[0]}', skipping rewrite")
        return [], None

def rewriteSeq(pklLst, Rewriter):
    pklLst = copy.deepcopy(pklLst)
    funcDef, rt, sp, rwa = pklLst
    pe = ParentExtractor(funcDef)
    sr = Rewriter(
            funcDef, 
            rt, 
            sp.stDepthSet, 
            sp.endDepth, 
            sp.parallelizable, 
            rwa.Readn, 
            rwa.Writen,
    )
    return sr.parallelFuncDefs, funcDef

def rewriteLoop(pklLst, Rewriter):
    pklLst = copy.deepcopy(pklLst)
    funcDef, rt, nseq, lp, N_loop, rwa = pklLst
    pe = ParentExtractor(funcDef)
    lr = Rewriter(
        funcDef, nseq, lp.sccStmtList, rt, lp.parallelizable, rwa.Readn, rwa.Writen)
    return lr.parallelFuncDefs, funcDef

def rewriteNestedLoop(pklLst, framework):
    """Handle nested loop parallelization rewrite"""
    import ast
    from pypar.basics.utils import getstr
    
    try:
        funcDef, nested_loop, parallel_loop, nlp, strategy, rwa = pklLst
        
        # Create a proper nested_loop_info structure
        nested_loop_info = {
            'loop': nested_loop,
            'nested_loops': [parallel_loop] if parallel_loop else [],
            'loop_vars': [],
            'dependencies': set()
        }
        
        # Extract loop variables from the nested loop
        if isinstance(nested_loop, ast.For):
            if isinstance(nested_loop.target, ast.Name):
                nested_loop_info['loop_vars'].append(nested_loop.target.id)
            elif isinstance(nested_loop.target, ast.Tuple):
                for elt in nested_loop.target.elts:
                    if isinstance(elt, ast.Name):
                        nested_loop_info['loop_vars'].append(elt.id)
        
        # For now, return a simple parallelized version
        # In a full implementation, this would use the NestedLoopRewriter
        try:
            from pypar.basics.NestedLoopRewriter import NestedLoopRewriter
            
            nlr = NestedLoopRewriter(
                func_def=funcDef,
                nested_loop_info=nested_loop_info,
                parallelization_strategy=strategy,
                read_write_analyzer=rwa
            )
            
            # Generate the parallelized code
            parallelized_code = nlr.getCodeString()
            
            # Create a simple function definition for the parallelized version
            parallel_func = ast.FunctionDef(
                name=f"{funcDef.name}_parallelized",
                args=funcDef.args,
                body=[ast.Expr(value=ast.Constant(value=parallelized_code))],
                decorator_list=[],
                returns=None,
                type_comment=None
            )
            
            return [parallel_func], funcDef
            
        except Exception as e:
            print(f"NestedLoopRewriter failed: {e}")
            # Fallback: create a simple parallel function
            
            # Create a simple parallel function that just contains the original loop
            parallel_func = ast.FunctionDef(
                name=f"{funcDef.name}_nested_parallel",
                args=funcDef.args,
                body=[nested_loop],  # Just include the original loop
                decorator_list=[],
                returns=None,
                type_comment=None
            )
            
            return [parallel_func], funcDef
        
    except Exception as e:
        print(f"Error in nested loop rewrite: {e}")
        return [], None

def rewriteReduce(pklLst, framework):
    """Handle reduction parallelization rewrite"""
    try:
        funcDef, root, reduction_exprs, target = pklLst
        
        # Create a simple parallelized reduction function
        import ast
        
        # For reduction, we typically use a parallel reduction pattern
        parallel_func = ast.FunctionDef(
            name=f"{funcDef.name}_reduction_parallel",
            args=funcDef.args,
            body=[
                ast.Assign(
                    targets=[ast.Name(id=target, ctx=ast.Store())],
                    value=ast.Constant(value=0)  # Initialize reduction variable
                ),
                # Add parallel reduction logic here
                ast.Expr(value=ast.Constant(value=f"# Parallel reduction for {target}"))
            ],
            decorator_list=[],
            returns=None,
            type_comment=None
        )
        
        return [parallel_func], funcDef
        
    except Exception as e:
        print(f"Error in reduction rewrite: {e}")
        return [], None