def print_parallelizables(parallelizer):
    # print parallelizables
    for dumpStr, pklLst, func in parallelizer.parallelizables:
        print('=' * 50)
        print(func)
        print(dumpStr)
        #print(pklLst)

def print_rewrite(parallelizer, idx):
    # rewrite target function into parallelized version
    from pypar import rewrite
    from pypar.basics.utils import getstr

    try:
        if idx >= len(parallelizer.parallelizables):
            print(f"Error: Index {idx} is out of range. Only {len(parallelizer.parallelizables)} parallelization opportunities found.")
            return
        
        dumpStr, pklLst, func = parallelizer.parallelizables[idx]
        
        if pklLst is None:
            print("Error: No parallelization data available for rewriting.")
            return
        
        assistantFuncDefs, funcDef = rewrite(pklLst, framework='ray')
        
        if assistantFuncDefs is None or funcDef is None:
            print("Error: Rewrite function returned None. This may be due to unsupported parallelization type.")
            return
        
        print("=" * 50)
        print("PARALLELIZED CODE:")
        print("=" * 50)
        
        for aFuncDef in assistantFuncDefs:
            if aFuncDef is not None:
                print(getstr(aFuncDef))
                print("-" * 30)
        
        if funcDef is not None:
            print("ORIGINAL FUNCTION:")
            print(getstr(funcDef))
        
    except Exception as e:
        print(f"Error in print_rewrite: {e}")
        print("This may be due to enhanced parallelization features not being fully supported by the rewrite system.")
        print("The parallelization analysis was successful, but code generation failed.")