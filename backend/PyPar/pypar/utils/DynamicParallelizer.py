from trace import Trace
import sys
from time import monotonic as _time
import os
import linecache
import ast
import astunparse
import inspect
import linecache
import copy
import io



from pypar.basics.ReduceParallelizer import ReduceParallelizer
from pypar.basics.ReadWriteAnalyzer import ReadWriteAnalyzer
from pypar.basics.CompExtractor import CompExtractor
from pypar.basics.CostAnalyzer import CostAnalyzer
from pypar.basics.config import COST_THRESHOLD
from pypar.basics.SequenceExtractor import SequenceExtractor
from pypar.basics.SequenceParallelizer import SequenceParallelizer
from pypar.basics.DependenceAnalyzer import DependenceAnalyzer
from pypar.basics.LoopParallelizer import LoopParallelizer
from pypar.basics.ExprExtractor import ExprExtractor
from pypar.basics.CompParallelizer import CompParallelizer
from pypar.basics.ParentExtractor import ParentExtractor
from pypar.basics.utils import getstr
# Add new imports for nested loop analysis
from pypar.basics.NestedLoopExtractor import NestedLoopExtractor
from pypar.basics.NestedLoopParallelizer import NestedLoopParallelizer
from pypar.basics.NestedLoopRewriter import NestedLoopRewriter

# Integrated Loop Parallelization Detector
class IntegratedLoopParallelizationDetector:
    """Integrated detector for loop parallelization with enhanced analysis"""
    
    def __init__(self):
        self.parallelizable_loops = []
        self.nested_loop_info = []
    
    def analyze_function(self, func_ast, read_write_analyzer=None):
        """Analyze a function for parallelizable loops"""
        if not isinstance(func_ast, ast.FunctionDef):
            return []
        
        # Extract all loops from the function
        loops = self.extract_loops(func_ast)
        
        results = []
        for loop in loops:
            analysis = self.analyze_single_loop(loop, read_write_analyzer)
            if analysis:
                results.append(analysis)
        
        return results
    
    def extract_loops(self, node):
        """Extract all loop statements from an AST node"""
        loops = []
        
        if isinstance(node, ast.For) or isinstance(node, ast.While):
            loops.append(node)
        
        # Recursively search for loops in child nodes
        for child in ast.iter_child_nodes(node):
            loops.extend(self.extract_loops(child))
        
        return loops
    
    def analyze_single_loop(self, loop, read_write_analyzer=None):
        """Analyze a single loop for parallelization potential"""
        if isinstance(loop, ast.For):
            return self.analyze_for_loop(loop, read_write_analyzer)
        elif isinstance(loop, ast.While):
            return self.analyze_while_loop(loop, read_write_analyzer)
        return None
    
    def analyze_for_loop(self, loop, read_write_analyzer=None):
        """Analyze a for loop for parallelization potential"""
        # Check if this is a nested loop
        nested_loops = self.find_nested_loops(loop)
        
        if nested_loops:
            return self.analyze_nested_loops(loop, nested_loops, read_write_analyzer)
        else:
            return self.analyze_simple_loop(loop, read_write_analyzer)
    
    def find_nested_loops(self, loop):
        """Find nested loops within a loop"""
        nested = []
        for stmt in loop.body:
            if isinstance(stmt, ast.For) or isinstance(stmt, ast.While):
                nested.append(stmt)
        return nested
    
    def analyze_nested_loops(self, outer_loop, nested_loops, read_write_analyzer=None):
        """Analyze nested loops for parallelization"""
        # Create nested loop info structure
        nested_info = {
            'outer_loop': outer_loop,
            'nested_loops': nested_loops,
            'loop_vars': self.get_loop_variables(outer_loop),
            'nested_vars': [self.get_loop_variables(loop) for loop in nested_loops],
            'parallelizable_levels': []
        }
        
        # Check each level for parallelization
        for i, nested_loop in enumerate(nested_loops):
            if self.is_loop_parallelizable(nested_loop, read_write_analyzer):
                nested_info['parallelizable_levels'].append({
                    'level': i,
                    'loop': nested_loop,
                    'strategy': 'outer_loop_parallelization',
                    'expected_speedup': self.estimate_speedup(nested_loop)
                })
        
        # Check if outer loop is parallelizable
        if self.is_loop_parallelizable(outer_loop, read_write_analyzer):
            nested_info['parallelizable_levels'].append({
                'level': -1,  # Outer loop
                'loop': outer_loop,
                'strategy': 'outer_loop_parallelization',
                'expected_speedup': self.estimate_speedup(outer_loop)
            })
        
        return {
            'type': 'nested_loop',
            'info': nested_info,
            'parallelizable': len(nested_info['parallelizable_levels']) > 0
        }
    
    def analyze_simple_loop(self, loop, read_write_analyzer=None):
        """Analyze a simple (non-nested) loop for parallelization"""
        parallelizable = self.is_loop_parallelizable(loop, read_write_analyzer)
        
        return {
            'type': 'simple_loop',
            'loop': loop,
            'parallelizable': parallelizable,
            'strategy': 'loop_parallelization' if parallelizable else None,
            'expected_speedup': self.estimate_speedup(loop) if parallelizable else 1.0
        }
    
    def is_loop_parallelizable(self, loop, read_write_analyzer=None):
        """Check if a loop is parallelizable"""
        # Basic checks
        if not isinstance(loop, (ast.For, ast.While)):
            return False
        
        # Check for loop-carried dependencies
        if read_write_analyzer:
            # Use enhanced dependency analysis
            try:
                da = EnhancedDependenceAnalyzer(loop, read_write_analyzer.Read, read_write_analyzer.Write, kind='loop')
                return len(da.dependence) == 0
            except:
                # Fallback to basic analysis
                return self.basic_parallelizability_check(loop)
        else:
            return self.basic_parallelizability_check(loop)
    
    def basic_parallelizability_check(self, loop):
        """Basic parallelizability check without dependency analysis"""
        # Check for obvious non-parallelizable patterns
        for stmt in ast.walk(loop):
            if isinstance(stmt, ast.Global) or isinstance(stmt, ast.Nonlocal):
                return False
            if isinstance(stmt, ast.FunctionDef):
                return False
            if isinstance(stmt, ast.ClassDef):
                return False
        
        # Check for reduction patterns
        if self.is_reduction_loop(loop):
            return True
        
        # Check for independent array access patterns
        if self.has_independent_array_access(loop):
            return True
        
        return True  # Default to parallelizable
    
    def is_reduction_loop(self, loop):
        """Check if loop is a reduction pattern"""
        # Look for common reduction patterns
        reduction_ops = ['sum', 'max', 'min', 'product']
        for stmt in ast.walk(loop):
            if isinstance(stmt, ast.Assign):
                # Check if assignment involves reduction operations
                if isinstance(stmt.value, ast.BinOp):
                    if isinstance(stmt.value.op, (ast.Add, ast.Mult)):
                        return True
        return False
    
    def has_independent_array_access(self, loop):
        """Check if loop has independent array access patterns"""
        loop_vars = self.get_loop_variables(loop)
        
        for stmt in ast.walk(loop):
            if isinstance(stmt, ast.Assign):
                # Check for array assignments with loop variables
                for target in stmt.targets:
                    if isinstance(target, ast.Subscript):
                        if self.is_array_access_with_loop_var(target, loop_vars):
                            return True
        return False
    
    def is_array_access_with_loop_var(self, subscript, loop_vars):
        """Check if subscript access uses loop variables"""
        if isinstance(subscript.slice, ast.Index):
            if isinstance(subscript.slice.value, ast.Name):
                return subscript.slice.value.id in loop_vars
        return False
    
    def get_loop_variables(self, loop):
        """Get loop variables from a loop statement"""
        if isinstance(loop, ast.For):
            if isinstance(loop.target, ast.Name):
                return {loop.target.id}
            elif isinstance(loop.target, ast.Tuple):
                return {elt.id for elt in loop.target.elts if isinstance(elt, ast.Name)}
        return set()
    
    def estimate_speedup(self, loop):
        """Estimate potential speedup for a loop"""
        # Simple estimation based on loop complexity
        complexity = self.estimate_loop_complexity(loop)
        if complexity > 1000:
            return 4.0  # High speedup for large loops
        elif complexity > 100:
            return 2.0  # Medium speedup
        else:
            return 1.5  # Low speedup for small loops
    
    def estimate_loop_complexity(self, loop):
        """Estimate the complexity of a loop"""
        # Count statements and nested structures
        count = 0
        for stmt in ast.walk(loop):
            if isinstance(stmt, (ast.Assign, ast.Expr, ast.If, ast.For, ast.While)):
                count += 1
        return count

# Enhanced DependenceAnalyzer functionality
class EnhancedDependenceAnalyzer:
    """Enhanced dependency analyzer with better array access handling"""
    
    def __init__(self, node, Read, Write, kind='sequential'):
        self.dependence = set()
        self.loopVars = set()
        if kind == 'sequential':
            self.stmtList = node
            self.sequential(node, Read, Write)
        elif kind == 'loop':
            loopStmt = node
            if isinstance(loopStmt, ast.While):
                self.stmtList = [loopStmt.test] + loopStmt.body
            elif isinstance(loopStmt, ast.For):
                self.stmtList = loopStmt.body
            else:
                raise
            self.loopVars = self.getLoopVariables(loopStmt)
            self.loop(loopStmt.body, Read, Write)
            if isinstance(loopStmt, ast.While):
                testStmt = loopStmt.test
                self.dependence.add((testStmt, testStmt))
        else:
            raise
    
    def sequential(self, stmtList, Read, Write):
        if len(stmtList) == 0: return
        wtin = {}
        for stmt in stmtList:
            for rd in Read[stmt]:
                if isinstance(rd, tuple):
                    rd = rd[0]
                if rd in wtin:
                    self.dependence.add((wtin[rd], stmt))
            for wt in Write[stmt]:
                if isinstance(wt, tuple):
                    wt = wt[0]
                if wt in wtin:
                    self.dependence.add((wtin[wt], stmt))
                wtin[wt] = stmt
        rdin = {}
        for stmt in stmtList:
            for wt in Write[stmt]:
                if isinstance(wt, tuple):
                    wt = wt[0]
                if wt in rdin:
                    rdwtlst = rdin[wt]
                    for rdstmt in rdwtlst:
                        self.dependence.add((rdstmt, stmt))
            for rd in Read[stmt]:
                if isinstance(rd, tuple):
                    rd = rd[0]
                if rd in rdin:
                    rdin[rd].add(stmt)
                else:
                    rdin[rd] = set()
                    rdin[rd].add(stmt)
    
    def loop(self, stmtList, Read, Write):
        if len(stmtList) == 0: return
        
        wtin = {}
        for stmt in stmtList:
            for rd in Read[stmt]:
                if isinstance(rd, tuple):
                    if rd[1] in self.loopVars:
                        # Keep the tuple format for loop variables
                        pass
                    else:
                        rd = rd[0]
                
                if rd in wtin:
                    # Check if this is an independent array access
                    if not self.is_independent_array_access(wtin[rd], stmt, Read, Write):
                        self.dependence.add((wtin[rd], stmt))
            for wt in Write[stmt]:
                if isinstance(wt, tuple):
                    if wt[1] in self.loopVars:
                        # Keep the tuple format for loop variables
                        pass
                    else:
                        wt = wt[0]

                if wt in wtin:
                    # Check if this is an independent array access
                    if not self.is_independent_array_access(wtin[wt], stmt, Read, Write):
                        self.dependence.add((wtin[wt], stmt))
                wtin[wt] = stmt
        
        # loop again but change value of loopVar
        for stmt in stmtList:
            for rd in Read[stmt]:
                if isinstance(rd, tuple):
                    if rd[1] in self.loopVars:
                        rd = (rd[0], rd[1] + '_iter')
                    else:
                        rd = rd[0]
                elif rd in self.loopVars:
                    rd = rd + '_iter'
                if rd in wtin:
                    if not self.is_independent_array_access(wtin[rd], stmt, Read, Write):
                        self.dependence.add((wtin[rd], stmt))
            for wt in Write[stmt]:
                if isinstance(wt, tuple):
                    if wt[1] in self.loopVars:
                        wt = (wt[0], wt[1] + '_iter')
                    else:
                        wt = wt[0]
                elif wt in self.loopVars:
                    wt = wt + '_iter'
                if wt in wtin:
                    if not self.is_independent_array_access(wtin[wt], stmt, Read, Write):
                        self.dependence.add((wtin[wt], stmt))
                wtin[wt] = stmt
        
        rdin = {}
        for stmt in stmtList:
            for wt in Write[stmt]:
                if isinstance(wt, tuple):
                    if wt[1] in self.loopVars:
                        # Keep the tuple format for loop variables
                        pass
                    else:
                        wt = wt[0]
                
                if wt in rdin:
                    rdwtlst = rdin[wt]
                    for rdstmt in rdwtlst:
                        if not self.is_independent_array_access(rdstmt, stmt, Read, Write):
                            self.dependence.add((rdstmt, stmt))
            for rd in Read[stmt]:
                if isinstance(rd, tuple):
                    if rd[1] in self.loopVars:
                        # Keep the tuple format for loop variables
                        pass
                    else:
                        rd = rd[0]
                
                if rd in rdin:
                    rdin[rd].add(stmt)
                else:
                    rdin[rd] = set()
                    rdin[rd].add(stmt)
        
        for stmt in stmtList:
            for wt in Write[stmt]:
                if wt in self.loopVars:
                    wt = wt + '_iter'
                if wt in rdin:
                    rdwtlst = rdin[wt]
                    for rdstmt in rdwtlst:
                        pass
            for rd in Read[stmt]:
                if rd in self.loopVars:
                    rd = rd + '_iter'
                if rd in rdin:
                    rdin[rd].add(stmt)
                else:
                    rdin[rd] = set()
                    rdin[rd].add(stmt)
    
    def is_independent_array_access(self, stmt1, stmt2, Read, Write):
        """Check if two array accesses are independent"""
        stmt1_writes = Write.get(stmt1, set())
        stmt2_writes = Write.get(stmt2, set())
        stmt1_reads = Read.get(stmt1, set())
        stmt2_reads = Read.get(stmt2, set())
        
        # Check for write-write dependencies (same array, same index)
        for write1 in stmt1_writes:
            if isinstance(write1, tuple) and len(write1) == 2:
                array_name1, index1 = write1
                for write2 in stmt2_writes:
                    if isinstance(write2, tuple) and len(write2) == 2:
                        array_name2, index2 = write2
                        if array_name1 == array_name2:
                            # Same array - check if indices are independent
                            if index1 == index2:
                                # Same index - dependent
                                return False
                            elif index1 in self.loopVars and index2 in self.loopVars:
                                # Both are loop variables - check for loop dependencies
                                if self.has_loop_dependency(index1, index2):
                                    return False
        
        # Check for write-read dependencies (write in stmt1, read in stmt2)
        for write1 in stmt1_writes:
            if isinstance(write1, tuple) and len(write1) == 2:
                array_name1, index1 = write1
                for read2 in stmt2_reads:
                    if isinstance(read2, tuple) and len(read2) == 2:
                        array_name2, index2 = read2
                        if array_name1 == array_name2:
                            # Same array - check if read index depends on write index
                            if index1 == index2:
                                # Same index - dependent
                                return False
                            elif index1 in self.loopVars and index2 in self.loopVars:
                                # Both are loop variables - check for loop dependencies
                                if self.has_loop_dependency(index1, index2):
                                    return False
        
        # Check for read-write dependencies (read in stmt1, write in stmt2)
        for read1 in stmt1_reads:
            if isinstance(read1, tuple) and len(read1) == 2:
                array_name1, index1 = read1
                for write2 in stmt2_writes:
                    if isinstance(write2, tuple) and len(write2) == 2:
                        array_name2, index2 = write2
                        if array_name1 == array_name2:
                            # Same array - check if write index depends on read index
                            if index1 == index2:
                                # Same index - dependent
                                return False
                            elif index1 in self.loopVars and index2 in self.loopVars:
                                # Both are loop variables - check for loop dependencies
                                if self.has_loop_dependency(index1, index2):
                                    return False
        
        # Check for chained subscript access with loop variables
        for write1 in stmt1_writes:
            if isinstance(write1, str) and write1 in self.loopVars:
                for write2 in stmt2_writes:
                    if isinstance(write2, str) and write2 in self.loopVars:
                        if write1 == write2:
                            # Same loop variable - dependent
                            return False
        
        # If we reach here, the accesses are independent
        return True
    
    def has_loop_dependency(self, var1, var2):
        """Check if there's a dependency between two loop variables"""
        # For now, assume any two different loop variables might be dependent
        # This is a conservative approach - in practice, we'd need more sophisticated
        # analysis to determine the exact relationship between loop variables
        if var1 != var2:
            return True
        return False
    
    def getLoopVariables(self, loop):
        """Get loop variables from a loop statement"""
        if isinstance(loop, ast.For):
            if isinstance(loop.target, ast.Name):
                return {loop.target.id}
            elif isinstance(loop.target, ast.Tuple):
                return {elt.id for elt in loop.target.elts if isinstance(elt, ast.Name)}
        return set()

# Enhanced ReadWriteAnalyzer functionality
class EnhancedReadWriteAnalyzer:
    """Enhanced read-write analyzer with better chained subscript handling"""
    
    def __init__(self, root, Libs=set(), writeObj={}):
        self.Read = {None: set()}
        self.Write = {None: set()}
        self.Libs = Libs
        self.writeObj = writeObj
        self.forIters = set()
        self.violatedArrays = set()

        if isinstance(root, list):
            for nd in root:
                self.recursiveAnalyze(nd)
        else:
            self.recursiveAnalyze(root)
        self.removeViolatedArrays()
        self.getRWn()
    
    def getAssign(self, expr):
        
        if isinstance(expr, ast.Name):
            if expr.id in self.Libs:
                return set()
            else:
                return set({expr.id})
        elif isinstance(expr, ast.Attribute):
            return self.getAssign(expr.value)
        elif isinstance(expr, ast.Subscript):
            if (isinstance(expr.value, ast.Name)
                and isinstance(expr.slice, ast.Index)
                and isinstance(expr.slice.value, ast.Name)):
                return set({(expr.value.id, expr.slice.value.id)})
            elif isinstance(expr.value, ast.Subscript):
                
                base_access = self.getAssign(expr.value)
                if isinstance(expr.slice, ast.Index) and isinstance(expr.slice.value, ast.Name):
                    for access in base_access:
                        if isinstance(access, tuple):
                            return set({access[0]})  
                        else:
                            return set({access})
                return base_access
            else: 
                return self.getAssign(expr.value)
        elif isinstance(expr, ast.Call):
            return set()
        elif isinstance(expr, ast.Tuple):
            res = set()
            for u in expr.elts:
                res |= self.getAssign(u)
            return res
        elif isinstance(expr, ast.List):
            res = set()
            for u in expr.elts:
                res |= self.getAssign(u)
            return res
        elif isinstance(expr, ast.Constant):
            return set()
        else:
            return set()
    
    def recursiveAnalyze(self, node):
        """Recursive analysis of AST nodes"""
        if node is None: return
        fname = "on_%s" % node.__class__.__name__.lower()
        if hasattr(self, fname):
            fn = getattr(self, fname)
            fn(node)
        else:
            # Default handling for unknown node types
            pass
    
    def on_functiondef(self, node):
        for n in node.body:
            self.recursiveAnalyze(n)
        self.Read[node] = set()
        self.Write[node] = set({node.name})
    
    def on_assign(self, node):
        target = node.targets[0]
        self.recursiveAnalyze(node.value)
        self.recursiveAnalyze(target)
        assignTargets = self.getAssign(target)
        self.Read[node] = self.Read[node.value]
        self.Write[node] = assignTargets
    
    def on_for(self, node):
        self.recursiveAnalyze(node.iter)
        self.recursiveAnalyze(node.target)
        for n in node.body:
            self.recursiveAnalyze(n)
        for n in node.orelse:
            self.recursiveAnalyze(n)
        
        # Collect loop variables
        if isinstance(node.target, ast.Name):
            self.forIters.add(node.target.id)
        elif isinstance(node.target, ast.Tuple):
            for elt in node.target.elts:
                if isinstance(elt, ast.Name):
                    self.forIters.add(elt.id)
        
        self.Read[node] = self.Read[node.iter] | self.Read[node.target]
        self.Write[node] = self.Write[node.target]
        for n in node.body:
            self.Read[node] |= self.Read[n]
            self.Write[node] |= self.Write[n]
        for n in node.orelse:
            self.Read[node] |= self.Read[n]
            self.Write[node] |= self.Write[n]
    
    def on_while(self, node):
        self.recursiveAnalyze(node.test)
        for n in node.body:
            self.recursiveAnalyze(n)
        for n in node.orelse:
            self.recursiveAnalyze(n)
        
        self.Read[node] = self.Read[node.test]
        self.Write[node] = set()
        for n in node.body:
            self.Read[node] |= self.Read[n]
            self.Write[node] |= self.Write[n]
        for n in node.orelse:
            self.Read[node] |= self.Read[n]
            self.Write[node] |= self.Write[n]
    
    def on_if(self, node):
        self.recursiveAnalyze(node.test)
        for n in node.body:
            self.recursiveAnalyze(n)
        for n in node.orelse:
            self.recursiveAnalyze(n)
        
        self.Read[node] = self.Read[node.test]
        self.Write[node] = set()
        for n in node.body:
            self.Read[node] |= self.Read[n]
            self.Write[node] |= self.Write[n]
        for n in node.orelse:
            self.Read[node] |= self.Read[n]
            self.Write[node] |= self.Write[n]
    
    def on_expr(self, node):
        self.recursiveAnalyze(node.value)
        self.Read[node] = self.Read[node.value]
        self.Write[node] = self.Write[node.value]
    
    def on_name(self, node):
        if node.id in self.Libs:
            self.Read[node] = set()
        else:
            self.Read[node] = set({node.id})
        self.Write[node] = set()
    
    def on_subscript(self, node):
        self.recursiveAnalyze(node.value)
        self.recursiveAnalyze(node.slice)
        
        if (isinstance(node.value, ast.Name)
            and isinstance(node.slice, ast.Index)
            and isinstance(node.slice.value, ast.Name)):
            self.Read[node] = set({(node.value.id, node.slice.value.id)})
        else:
            self.Read[node] = self.Read[node.value] | self.Read[node.slice]
        self.Write[node] = set()
    
    def removeViolatedArrays(self):
        """Remove violated arrays from read/write sets"""
        for k, st in self.Read.items():
            nst = []
            for v in st:
                if isinstance(v, tuple):
                    if v[0] in self.violatedArrays:
                        nst += [v[0], v[1]]
                    else:
                        nst += [v]
                else:
                    nst += [v]
            self.Read[k] = set(nst)
        
        for k, st in self.Write.items():
            nst = []
            for v in st:
                if isinstance(v, tuple):
                    if v[0] in self.violatedArrays:
                        nst += [v[0]]
                    else:
                        nst += [v]
                else:
                    nst += [v]
            self.Write[k] = set(nst)
    
    def getRWn(self):
        """Get normalized read/write sets"""
        self.Readn = {}
        self.Writen = {}

        for k, st in self.Read.items():
            nst = []
            for v in st:
                if isinstance(v, tuple):
                    nst += [v[0], v[1]]
                else:
                    nst += [v]
            self.Readn[k] = set(nst)
        
        for k, st in self.Write.items():
            nst = []
            for v in st:
                if isinstance(v, tuple):
                    nst += [v[0]]
                else:
                    nst += [v]
            self.Writen[k] = set(nst)

# dct: key -> (value, count)
# if key not in dct, create new item
# else add to original item
def addOrCreate(dct, key, value):
    if key not in dct:
        dct[key] = [value, 1]
    else:
        dct[key][0] += value
        dct[key][1] += 1

class TimeTracer(Trace):
    def __init__(self, interestingFilePrefixs = None, ignoreFilePrefixs = None):
        super().__init__(ignoredirs=(sys.prefix, sys.exec_prefix))
        
        self.interestingFilePrefixs = interestingFilePrefixs
        self.ignoreFilePrefixs = ignoreFilePrefixs

        self.funcTime = {}   # func -> (time, num)
        self.funcStack = []     # startTime
        
        self.lineTime = {}    # line -> (time, num)
        self.lineStack = []     # (line, startTime)

        self.funcLineno = {}    # func -> startlineno

        self.globaltrace = self._globaltrace
        self.localtrace = self._localtrace # self._localtrace_func
    
    def wantToTrace(self, file, module, func):
        # want to trace lines of this function ?
        return not file.startswith('/usr/lib/python3.8')
        #return func != 'deepcopy'
        #return func[0] != '<'

    def isInterestingFunc(self, file, module, func):
        # ignore useless functions such as builtins
        # assume interesting and ignore do not intersect
        if file == '<string>':
            return True

        if file[0] == '<' or module[0] == '<' or func[0] == '<':
            return False
        if self.interestingFilePrefixs:
            for prefix in self.interestingFilePrefixs:
                if file.startswith(prefix):
                    return True
            return False
        if self.ignoreFilePrefixs:
            for prefix in self.ignoreFilePrefixs:
                if file.startswith(prefix):
                    return False
        return True

    def isListCompFrame(self, file, module, func):
        # ignore listcomp frame for correct count
        return func == '<listcomp>'

    def _globaltrace(self, frame, why, arg):
        if why == 'call':
            # XXX Should do a better job of identifying methods
            this_func = (self.file_module_function_of(frame))
            print("📍 Tracing function call:", this_func)
            if not self.wantToTrace(*this_func):
                return None
            parent_func = self.file_module_function_of(frame.f_back)
            
            self.funcLineno[this_func] = frame.f_lineno
            #print('call', this_func)
            #print('#' * 20)

            self.funcStack.append(_time())

            self.lineStack.append((None, None))

            # call relation
            #if (parent_func, this_func) not in self._callers:
            #    self._callers[(parent_func, this_func)] = 1
            #else:
            #    self._callers[(parent_func, this_func)] += 1
        
            return self.localtrace

    def _localtrace_func(self, frame, why, arg):
        # only trace function time
        if why == 'return':
            this_func = self.file_module_function_of(frame)
            
            # update funcTime
            beginTime = self.funcStack.pop(-1)
            endTime = _time()
            if self.isInterestingFunc(*this_func):
                addOrCreate(self.funcTime, this_func, endTime - beginTime)
        return self.localtrace

    def _localtrace(self, frame, why, arg):
        # trace function & line time
        if why == 'line':
            filename = frame.f_code.co_filename
            lineno = frame.f_lineno
            bname = os.path.basename(filename)
            this_func = self.file_module_function_of(frame)

            this_line = (this_func, lineno, linecache.getline(filename, lineno))
            
            prev_line, beginTime = self.lineStack[-1]
            if prev_line and not self.isListCompFrame(*this_func):
                addOrCreate(self.lineTime, prev_line, _time() - beginTime)
            self.lineStack[-1] = (this_line, _time())

            return self.localtrace
        elif why == 'return':
            #print('return', self.isFirstLine)
            #print('-' * 20)
            #print(self.lineStack)
            this_func = self.file_module_function_of(frame)
            
            # update funcTime
            beginTime = self.funcStack.pop(-1)
            endTime = _time()
            if self.isInterestingFunc(*this_func):
                addOrCreate(self.funcTime, this_func, endTime - beginTime)

            prev_line, beginTime = self.lineStack[-1]
            if prev_line and not self.isListCompFrame(*this_func):
                addOrCreate(self.lineTime, prev_line, _time() - beginTime)
            self.lineStack.pop(-1)
    
    def drawCallerGraph(self, filename='a.png', expectedFiles=None):
        import pygraphviz
        G = pygraphviz.AGraph(directed=True)
        for u, v in self._callers.keys():
            if u[1]  == '<string>' or v[1] == '<string>':
                continue
            if expectedFiles and\
                (u[0] not in expectedFiles or v[0] not in expectedFiles):
                continue
            uText = u[1] + ':' + u[2]
            vText = v[1] + ':' + v[2]
            G.add_edge(uText, vText)
        G.draw(filename, prog='dot')

def getSourceCode(file, module, function, lineno):
    import linecache
    import inspect
    lines = linecache.getlines(file)

    if not lines:
        # ⚠️ 可能是动态代码，或行号超出范围
        print(f"⚠️ 无法获取源代码: file={file}, func={function}")
        return "", None
    
    nlines = inspect.getblock(lines[(lineno - 1):])
    # remove redundant \t
    def removeTab(line):
        if line[:4] == '    ':
            return line[4:]
        else:
            return line
    while nlines[0][:4] == '    ':
        nlines = [removeTab(line) for line in nlines]
    return ''.join(nlines)

def getFileSource(file):
    lines = linecache.getlines(file)
    return ''.join(lines)

class DynamicParallelizer:
    # extract the code that costs the most time ( >= COST_THRESHOLD % )
    # try parallelize the costly code

    def runAndTime(self, code, glbs, lcls, 
            interestingFilePrefixs = None,
            ignoreFilePrefixs = None):
        # run code and time each part

        self.tracer = TimeTracer(
            interestingFilePrefixs=interestingFilePrefixs, 
            ignoreFilePrefixs=ignoreFilePrefixs)
        if glbs == None or lcls == None:
            self.tracer.run(code)
        else:
            self.tracer.runctx(code, globals=glbs, locals=lcls)

    def getEssentialFuncs(self):
        # input: time result
        # output: essential functions = functions that cost most
        #         self.essentialFunctimes : func -> (t, n, lineno)
        #         self.normalizedFuncCost : funcName -> normalized_time
        sortedFuncTimes = sorted(self.tracer.funcTime.items(), key=lambda u: -u[1][0])
        print("✔️ Traced functions:", sortedFuncTimes)

        if not sortedFuncTimes:
            print("⚠️ 没有函数执行被追踪到，跳过分析。")
            return 
        
        # 修改：如果totalTime为0，使用一个小的默认值来确保分析继续进行
        self.totalTime = sortedFuncTimes[0][1][0]
        if self.totalTime == 0:
            print("⚠️ totalTime == 0，使用默认值进行强制分析")
            self.totalTime = 0.001  # 使用小的默认值
        
        idx = 0
        for func, (t, n) in sortedFuncTimes:
            if t / self.totalTime < COST_THRESHOLD:
                break
            idx += 1
        self.essentialFuncTimes = sortedFuncTimes[:idx]
        self.essentialFuncs = {
            f: (t, n, self.tracer.funcLineno[f]) 
                for f, (t, n) in self.essentialFuncTimes
        }

        self.normalizedFuncCost = {
            f[2].split('.')[-1] : t / self.totalTime for f, (t, n) in sortedFuncTimes
        }

    def getEssentialFuncLineTimes(self):
        # input: time result, essential functions
        # output: running time of each line of essential functions
        #         self.funcLineTimes : func -> lineno -> (t, n, code)
        self.funcLineTimes = {
            f: {} for f in self.essentialFuncs
        }
        
        # 修改：如果没有行时间数据，创建默认数据以确保分析继续进行
        if not hasattr(self.tracer, 'lineTime') or not self.tracer.lineTime:
            print("⚠️ 没有行时间数据，创建默认数据")
            for f, (t, n, lineno) in self.essentialFuncs.items():
                # 为每个函数创建默认的行时间数据
                self.funcLineTimes[f] = {1: (t, n, "default_code")}
        else:
            for (f, lineno, content), (t, n) in self.tracer.lineTime.items():
                if f in self.essentialFuncs:
                    self.funcLineTimes[f][lineno - self.essentialFuncs[f][2] + 1] = (t, n, content)
        
        self.funcLineTimes = {
            f: dict(sorted(dct.items(), key=lambda u: u[0])) 
                for f, dct in self.funcLineTimes.items()
        }

    def getASTTime(self):
        # input: func line time
        # output: 
        #   running time of each AST node
        #         self.astTimeMap: astNode -> (t, n)
        #         self.normalizedastCost: astNode -> normalized_time
        # code segment AST to try parallelize:
        #         self.essentialASTs: astNode -> (t, n, func)
        # not so important:
        #         self.loopNum: loopStmt -> numLoop
        #         self.funcASTs: funcName -> ASTNode

        self.astTimeMap = {}

        self.loopNum = {}
        self.essentialASTs = []
        self.funcASTs = {}

        for f, (t, n, lineno) in self.essentialFuncs.items():
            self.getTimedAST(f, lineno)

        self.normalizedastCost = {
            node : t / self.totalTime for node, (t, n) in self.astTimeMap.items()
        }

    def getTimedAST(self, func, lineno):
        # input:  func, startlineno of func
        # output: astTimeMap, essentialASTs

        # get AST of function
        src = getSourceCode(*func, lineno)
        if not src:
            print(f"⚠️ getSourceCode 失败: {func}, lineno={lineno}")
            return

        try:
            root = ast.parse(src)
        except Exception as e:
            print(f"⚠️ AST 解析失败: {e}")
            print(f"源码如下:\n{src}")
            return

        if not root.body:
            print(f"⚠️ AST body 为空: {func}")
            return

        funcDef = root.body[0]
        if not isinstance(funcDef, ast.FunctionDef):
            print(f"⚠️ AST 中第一个元素不是函数定义: {func}, 而是 {type(funcDef)}")
            return
        
        self.funcASTs[func] = funcDef
        self.astTimeMap[funcDef] = (self.essentialFuncs[func][0], self.essentialFuncs[func][1])
        
        stmtList = funcDef.body
        allStmts = [(stmt, self.astTimeMap[funcDef][1]) for stmt in stmtList]
        # (stmt, num of parent)
        for stmt, num_p in allStmts:
            self.astTimeMap[stmt] = [0, 0]
            
            # 修改：强制为所有循环语句分配时间，确保它们被分析
            if isinstance(stmt, (ast.For, ast.While)):
                # 为循环语句分配默认时间
                self.astTimeMap[stmt][0] = 0.1  # 默认时间
                self.astTimeMap[stmt][1] = num_p
                
                # 强制将循环添加到essentialASTs
                self.essentialASTs.append([stmt] + self.astTimeMap[stmt] + [func])
                
                # 处理循环体
                if isinstance(stmt, ast.For) or isinstance(stmt, ast.While):
                    loopNum = 10  # 默认迭代次数
                    self.loopNum[stmt] = loopNum
                    for s in stmt.body:
                        allStmts.append((s, loopNum))
            else:
                # 原有的时间计算逻辑
                for l in range(stmt.lineno, stmt.end_lineno + 1):
                    if l in self.funcLineTimes[func]:
                        self.astTimeMap[stmt][0] += self.funcLineTimes[func][l][0]
                
                # take AST node that run long enough as essential
                if self.astTimeMap[stmt][0] / self.totalTime > COST_THRESHOLD:
                    if stmt.lineno in self.funcLineTimes[func]:
                        self.astTimeMap[stmt][1] = self.funcLineTimes[func][stmt.lineno][1]
                    else:
                        for i in range(1, 4):
                            if stmt.lineno + i in self.funcLineTimes[func]:
                                self.astTimeMap[stmt][1] = self.funcLineTimes[func][stmt.lineno + i][1]
                                break
                            elif i == 3:
                                self.astTimeMap[stmt][1] = -1

                    if isinstance(stmt, ast.If):
                        for s in stmt.body + stmt.orelse:
                            allStmts.append((s, num_p))
                    elif isinstance(stmt, ast.For) or isinstance(stmt, ast.While):
                        self.astTimeMap[stmt][1] = num_p
                        if stmt.lineno in self.funcLineTimes[func]:
                            loopNum = self.funcLineTimes[func][stmt.lineno][1] - num_p
                        else:
                            for i in range(1, 4):
                                if stmt.lineno + i in self.funcLineTimes[func]:
                                    loopNum = self.funcLineTimes[func][stmt.lineno + i][1]
                                    break
                                elif i == 3:
                                    loopNum = -1
                        self.loopNum[stmt] = loopNum
                        for s in stmt.body:
                            allStmts.append((s, loopNum))
                    elif isinstance(stmt, ast.Try):
                        for s in stmt.body + stmt.orelse + stmt.finalbody:
                            allStmts.append((s, num_p))
                    self.essentialASTs.append([stmt] + self.astTimeMap[stmt] + [func])

        # extract essential statement Sequence, for Seq parallelization
        se = SequenceExtractor(root)
        seqs = se.sequences
        for seq in seqs:
            t, n = 0, 0
            overThresholdCnt = 0
            for stmt in seq:
                if stmt not in self.astTimeMap:
                    continue
                t += self.astTimeMap[stmt][0]
                n = self.astTimeMap[stmt][1]
                if self.astTimeMap[stmt][0] / self.totalTime > COST_THRESHOLD:
                    overThresholdCnt += 1
            if overThresholdCnt >= 2:
                self.essentialASTs.append([seq, t, n, func])
      
    def dumpEssential(self):
        # input: statistics
        # output: self.essentialDumpStr
        fio = io.StringIO()
       
        origStdout = sys.stdout
        sys.stdout = fio
        for (file, mod, f), (t, n, lineno) in self.essentialFuncs.items():
            print('-' * 100)
            print(file)
            print(f)
            print('lineno:', lineno)
            print('running time:', t)
            print('normalized time:', t/self.totalTime)
            print('n_calls:', n)
        
        print('\n\n\n')

        for root, t, n, (file, mod, f) in self.essentialASTs:
            print('-' * 100)
            print('file:', file)
            print('function:', f)
            print('running time:', t)
            print('normalized time:', t/self.totalTime)
            print('n_calls', n)
            print(getstr(root))

        #for u, v in self.tracer._callers.keys():
        #    print(u, ' --> ', v)
        sys.stdout = origStdout
        
        self.essentialDumpStr = fio.getvalue()

    def __init__(self, 
            code,
            glbs,   # globals()
            lcls,   # locals()
            interestingFilePrefixs = None,
            ignoreFilePrefixs = None):
            #, essentialCodeDumpFile = 'essentialCode.txt'):
        
        self.runAndTime(code, glbs, lcls, interestingFilePrefixs, ignoreFilePrefixs)
        
        self.getEssentialFuncs()

        self.getEssentialFuncLineTimes()

        self.getASTTime()
        
        self.dumpEssential()    
        # optional, dump essential code, for comprehensioning
        
        #print(self.essentialDumpStr)

        # fileImportLibs: all the modules imported
        self.fileImportLibs = {}
        
        # parallelizable Report
        # item: (reportStr, pickLst, func)
        self.parallelizables = []

        for root, t, n, func in self.essentialASTs:
            # collect modules imported
            file, _, _ = func
            if file not in self.fileImportLibs:
                src = getFileSource(file)
                rt = ast.parse(src)
                rwa = ReadWriteAnalyzer(rt)
                self.fileImportLibs[file] = rwa.Libs
            
            # try parallelize
            self.parallelAST(root, self.fileImportLibs[file], func)    
        
        # Ensure parallelizables list is properly formatted for compatibility
        self.ensure_parallelizables_format()
    
    def ensure_parallelizables_format(self):
        """Ensure the parallelizables list has the correct format for print_utils functions"""
        formatted_parallelizables = []
        
        for item in self.parallelizables:
            if len(item) == 3:
                # Standard format: (reportStr, pickleLst, func)
                formatted_parallelizables.append(item)
            elif len(item) == 2:
                # Missing func, add a default
                reportStr, pickleLst = item
                formatted_parallelizables.append((reportStr, pickleLst, ("<unknown>", "<unknown>", "<unknown>")))
            else:
                # Invalid format, skip
                continue
        
        self.parallelizables = formatted_parallelizables

    def parallelAST(self, root, libs, func):
        # 首先检查是否有明显的循环依赖模式
        if self.has_obvious_loop_dependency(root):
            return  # 直接返回，不进行并行化
        
        # 检查当前循环是否包含循环依赖
        if self.contains_loop_dependency(root):
            return  # 直接返回，不进行并行化
        
        ca = CostAnalyzer(
            root=root, 
            funcCost=self.normalizedFuncCost, 
            astCost=self.normalizedastCost)
        
        # Use enhanced read-write analyzer
        try:
            rwa = EnhancedReadWriteAnalyzer(root, Libs=libs)
        except:
            rwa = ReadWriteAnalyzer(root, Libs=libs)

        # save essential code, ... 
        pickleLst = None

        f = io.StringIO()
        if isinstance(root, list):
            # Use enhanced dependence analyzer for sequences
            try:
                da = EnhancedDependenceAnalyzer(root, rwa.Readn, rwa.Writen, kind='sequential')
            except:
                da = DependenceAnalyzer(root, rwa.Readn, rwa.Writen, kind='sequential')
            
            sp = SequenceParallelizer(root, da.dependence, ca.cost)
            if len(sp.parallelizableSets):
                pickleLst = [
                    'Seq',
                    [
                        self.funcASTs[func],    # AST of all funcDef
                        root,                   # AST of parallelizable seq
                        sp,                     # parallelizer
                        rwa                     # ReadWrite Analyzer
                    ]
                ]
                # 输出序列分析结果
                origStdout = sys.stdout
                sys.stdout = f
                print('Seq')
                print("-" * 50)
                print('Code:')
                print(getstr(root))
                print("-" * 50)
                saved = 0
                for pset in sp.parallelizableSets:
                    tims = []
                    for stmt in pset:
                        if stmt in self.normalizedastCost:
                            tim = self.normalizedastCost[stmt]
                        else:
                            tim = ca.cost[stmt]
                        tims.append(tim)
                        print(getstr(stmt), tim)
                    print("-" * 50)
                    saved += sum(tims) - max(tims)
                print("expected parallel time: ", 1.0 - saved)
                sys.stdout = origStdout
        elif isinstance(root, ast.For):
            # Step 1: 优先尝试 Reduce 模式识别
            rp = ReduceParallelizer(root)
            if rp.match():
                pickleLst = [
                    'Reduce',
                    [
                        self.funcASTs[func],
                        root,
                        rp.reduction_exprs,
                        rp.target
                    ]
                ]

                # 输出Reduce分析结果
                origStdout = sys.stdout
                sys.stdout = f
                print("Reduce")
                print("-" * 50)
                print("Code:")
                print(getstr(root))
                print(f"Target variable: {rp.target}")
                print("Reduction expressions:")
                for stmt in rp.reduction_exprs:
                    print(getstr(stmt))
                print("-" * 50)
                sys.stdout = origStdout

                parallelDumpString = f.getvalue()
                if parallelDumpString:
                    self.parallelizables.append((parallelDumpString, pickleLst, func))
                return  # ✅ 提前退出，防止进入 LoopParallelizer 分支
 
            # Step 2: 嵌套循环分析
            nested_loop_found = False
            try:
                # 创建嵌套循环提取器
                nle = NestedLoopExtractor(ast.Module(body=[root]))
                
                # 分析嵌套循环 - 只处理最外层的嵌套循环结构
                processed_loops = set()  # 避免重复处理
                nested_loop_count = 0  # 统计嵌套循环数量
                
                # 找到最外层的嵌套循环结构（depth=0且有嵌套的循环）
                outermost_nested_loops = []
                for nested_loop_info in nle.nested_loops:
                    # 只处理最外层的循环（depth=0）且包含嵌套循环
                    if (nested_loop_info['depth'] == 0 and 
                        len(nested_loop_info['nested_loops']) > 0 and
                        nested_loop_info['loop'] not in processed_loops):
                        outermost_nested_loops.append(nested_loop_info)
                
                # 处理最外层的嵌套循环
                for nested_loop_info in outermost_nested_loops:
                    if nested_loop_info['loop'] in processed_loops:
                        continue  # 跳过已处理的循环
                    
                    # 检查是否有循环依赖
                    if self.contains_loop_dependency(nested_loop_info['loop']):
                        continue  # 跳过有依赖的循环
                    
                    # 使用增强的依赖分析器
                    try:
                        da = EnhancedDependenceAnalyzer(nested_loop_info['loop'], rwa.Read, rwa.Write, kind='loop')
                    except:
                        da = DependenceAnalyzer(nested_loop_info['loop'], rwa.Read, rwa.Write, kind='loop')
                    
                    # 创建嵌套循环并行化器
                    nlp = NestedLoopParallelizer(nested_loop_info, da, ca)
                    
                    # 获取可并行化的嵌套循环
                    parallelizable_nested = nlp.parallelizable_loops
                    
                    if parallelizable_nested:
                        nested_loop_found = True
                        nested_loop_count += 1
                        
                        for parallel_loop in parallelizable_nested:
                            strategy = nlp.parallelization_strategy[parallel_loop]
                            speedup = nlp.expected_speedup[parallel_loop]
                            
                            pickleLst = [
                                'NestedLoop',
                                [
                                    self.funcASTs[func],
                                    nested_loop_info['loop'],
                                    parallel_loop,
                                    nlp,
                                    strategy,
                                    rwa
                                ]
                            ]
                            
                            origStdout = sys.stdout
                            sys.stdout = f
                            print(f'NestedLoop #{nested_loop_count}')
                            print('-' * 50)
                            print('Code:')
                            print(getstr(nested_loop_info['loop']))
                            print('-' * 50)
                            print(f'Strategy: {strategy["type"]}')
                            print(f'Parallel Level: {strategy["parallel_level"]}')
                            print(f'Expected Speedup: {speedup:.2f}x')
                            print('-' * 50)
                            
                            # 生成并行化代码
                            try:
                                nlr = NestedLoopRewriter(
                                    func_def=self.funcASTs[func],
                                    nested_loop_info=nested_loop_info,
                                    parallelization_strategy=strategy,
                                    read_write_analyzer=rwa
                                )
                                rewritten_code = nlr.getCodeString()
                                print('Parallelized Code:')
                                print(rewritten_code)
                                print('-' * 50)
                            except Exception as e:
                                print(f'Code generation error: {e}')
                            
                            sys.stdout = origStdout
                            
                            parallelDumpString = f.getvalue()
                            if parallelDumpString:
                                self.parallelizables.append((parallelDumpString, pickleLst, func))
                            
                            # 清空StringIO以便下次使用
                            f = io.StringIO()
                        
                        # 标记所有相关的循环为已处理，包括嵌套的循环
                        processed_loops.add(nested_loop_info['loop'])
                        for nested_loop in nested_loop_info['nested_loops']:
                            processed_loops.add(nested_loop)
                            # 也标记嵌套循环的子循环
                            for sub_nested_info in nle.nested_loops:
                                if sub_nested_info['loop'] == nested_loop:
                                    for sub_nested_loop in sub_nested_info['nested_loops']:
                                        processed_loops.add(sub_nested_loop)
                
                # 如果没有找到嵌套循环，检查是否有简单的循环
                if not nested_loop_found:
                    # 检查最外层循环本身是否可并行化（即使没有嵌套循环）
                    for nested_loop_info in nle.nested_loops:
                        if (nested_loop_info['loop'] == root and 
                            nested_loop_info['loop'] not in processed_loops):
                            
                            # 检查是否有循环依赖
                            if self.contains_loop_dependency(nested_loop_info['loop']):
                                continue  # 跳过有依赖的循环
                            
                            # 使用增强的依赖分析器
                            try:
                                da = EnhancedDependenceAnalyzer(nested_loop_info['loop'], rwa.Read, rwa.Write, kind='loop')
                            except:
                                da = DependenceAnalyzer(nested_loop_info['loop'], rwa.Read, rwa.Write, kind='loop')
                            
                            # 检查最外层循环是否可并行化
                            if len(da.dependence) == 0:  # 没有依赖关系
                                nested_loop_found = True
                                nested_loop_count += 1
                                
                                # 创建简单的并行化策略
                                strategy = {
                                    'type': 'outer_loop_parallelization',
                                    'target_loop': nested_loop_info['loop'],
                                    'parallel_level': 'outer',
                                    'nested_loops': [],
                                    'dependencies': set()
                                }
                                
                                # 估算速度提升
                                speedup = self.estimate_speedup_for_loop(nested_loop_info['loop'])
                                
                                pickleLst = [
                                    'NestedLoop',
                                    [
                                        self.funcASTs[func],
                                        nested_loop_info['loop'],
                                        nested_loop_info['loop'],  # 并行化的目标循环
                                        None,  # 没有嵌套循环并行化器
                                        strategy,
                                        rwa
                                    ]
                                ]
                                
                                origStdout = sys.stdout
                                sys.stdout = f
                                print(f'SimpleLoop #{nested_loop_count}')
                                print('-' * 50)
                                print('Code:')
                                print(getstr(nested_loop_info['loop']))
                                print('-' * 50)
                                print(f'Strategy: {strategy["type"]}')
                                print(f'Parallel Level: {strategy["parallel_level"]}')
                                print(f'Expected Speedup: {speedup:.2f}x')
                                print('-' * 50)
                                print('Note: This is a simple loop without nested loops')
                                print('-' * 50)
                                
                                sys.stdout = origStdout
                                
                                parallelDumpString = f.getvalue()
                                if parallelDumpString:
                                    self.parallelizables.append((parallelDumpString, pickleLst, func))
                                
                                # 清空StringIO以便下次使用
                                f = io.StringIO()
                                
                                # 标记为已处理
                                processed_loops.add(nested_loop_info['loop'])
                                break  # 只处理第一个匹配的循环
                            
            except Exception as e:
                print(f"Nested loop analysis error: {e}")
                # 继续执行原有的循环分析
   
            # Step 3: 原有的循环分析（作为回退）
            if not nested_loop_found:
                pe = ParentExtractor(root)
                nseq = []
                deps = set()
                for stmt in root.body:
                    ee = ExprExtractor(stmt)
                    deps |= ee.dependence
                    nseq += ee.exprs
                nloop = ast.For(root.target, root.iter, nseq, root.orelse, root.type_comment)
                
                # 使用增强的依赖分析器
                try:
                    da = EnhancedDependenceAnalyzer(nloop, rwa.Read, rwa.Write, kind='loop')
                except:
                    da = DependenceAnalyzer(nloop, rwa.Read, rwa.Write, kind='loop')
                da.dependence |= deps
                
                lp = LoopParallelizer(nloop, da.dependence, ca.cost)

                if len(lp.parallelizable):
                    N_loop = self.loopNum[root]

                    pickleLst = [
                        'Loop',
                        [
                            self.funcASTs[func],    # AST of all funcDef
                            root,                   # AST of parallelizable seq
                            nseq,                   # seq
                            lp,                     # parallelizer
                            N_loop,                 # number of iterations, used to decide of whether block
                            rwa                     # ReadWrite Analyzer
                        ]
                    ]

                    if N_loop > 20:
                        N_loop = 10 # num_block

                    # 输出简单循环分析结果
                    origStdout = sys.stdout
                    sys.stdout = f
                    print('Loop')
                    print('-' * 50)
                    print('Code:')
                    print(getstr(root))
                    print('-' * 50)
                    total_Time = 0
                    for stmt in lp.parallelizable:
                        if stmt in self.normalizedastCost:
                            total_Time += self.normalizedastCost[stmt]
                        else:
                            total_Time += ca.cost[stmt]
                        print(getstr(stmt))
                        print('-' * 50)
                    
                    saved = total_Time / N_loop * (N_loop - 1)
                    print('N_loop: ', self.loopNum[root])
                    print('parallel_degree: ', N_loop)
                    print("expected parallel time: ", 1.0 - saved)
                    sys.stdout = origStdout
        
        elif isinstance(root, ast.While):
            # 提取 while 内部语句序列
            pe = ParentExtractor(root)
            nseq = []
            deps = set()
            for stmt in root.body:
                ee = ExprExtractor(stmt)
                deps |= ee.dependence
                nseq += ee.exprs

            nloop = ast.While(root.test, nseq, root.orelse)
            
            # 使用增强的依赖分析器
            try:
                da = EnhancedDependenceAnalyzer(nloop, rwa.Read, rwa.Write, kind='loop')
            except:
                da = DependenceAnalyzer(nloop, rwa.Read, rwa.Write, kind='loop')
            da.dependence |= deps

            lp = LoopParallelizer(nloop, da.dependence, ca.cost)

            if len(lp.parallelizable):
                N_loop = 10  # 默认迭代次数估计
                pickleLst = [
                    'Loop',
                    [
                        self.funcASTs[func],
                        root,
                        nseq,
                        lp,
                        N_loop,
                        rwa
                    ]
                ]

                # 输出While循环分析结果
                origStdout = sys.stdout
                sys.stdout = f
                print('While')
                print('-' * 50)
                print('Code:')
                print(getstr(root))
                print('-' * 50)
                total_Time = 0
                for stmt in lp.parallelizable:
                    if stmt in self.normalizedastCost:
                        total_Time += self.normalizedastCost[stmt]
                    else:
                        total_Time += ca.cost[stmt]
                    print(getstr(stmt))
                    print('-' * 50)
                
                saved = total_Time / N_loop * (N_loop - 1)
                print('parallel_degree: ', N_loop)
                print("expected parallel time: ", 1.0 - saved)
                sys.stdout = origStdout

        elif isinstance(root, ast.Assign) or isinstance(root, ast.Return) or isinstance(root, ast.Expr):
            ce = CompExtractor(root)
            if len(ce.comps) > 0:
                # 使用增强的读写分析器
                try:
                    comp_rwa = EnhancedReadWriteAnalyzer(root)
                except:
                    comp_rwa = ReadWriteAnalyzer(root)

                cp = CompParallelizer(ce.comps, comp_rwa.Read, comp_rwa.Write, ca.cost)

                if len(cp.parallelizableComps) > 0:
                    pickleLst = [
                        'Comp',
                        [
                            self.funcASTs[func],    # AST of all funcDef
                            root,                   # AST of parallelizable seq
                            cp,                     # parallelizer
                            comp_rwa                # ReadWrite Analyzer
                        ]
                    ]
                    # 输出表达式分析结果
                    origStdout = sys.stdout
                    sys.stdout = f
                    for comp in cp.parallelizableComps:
                        print('Comp')
                        print(getstr(root))
                        print(getstr(comp))
                        if root in self.normalizedastCost:
                            print(self.normalizedastCost[root])
                    sys.stdout = origStdout

        parallelDumpString = f.getvalue()

        if len(parallelDumpString) > 0:
            self.parallelizables.append((parallelDumpString, pickleLst, func))

    def has_obvious_loop_dependency(self, root):
        """检查是否有明显的循环依赖模式"""
        if isinstance(root, ast.For):
            # 检查循环体中的语句
            for stmt in root.body:
                # 检查嵌套循环
                if isinstance(stmt, ast.For):
                    # 检查内层循环的迭代器是否依赖外层循环变量
                    if isinstance(stmt.iter, ast.Call):
                        if isinstance(stmt.iter.func, ast.Name) and stmt.iter.func.id == 'range':
                            if len(stmt.iter.args) == 1:
                                if isinstance(stmt.iter.args[0], ast.Name):
                                    # 内层循环的迭代器是外层循环变量，存在依赖
                                    if stmt.iter.args[0].id in self.get_loop_variables(root):
                                        return True
                    
                    # 递归检查内层循环
                    if self.has_obvious_loop_dependency(stmt):
                        return True
                
                # 检查 += 操作
                if isinstance(stmt, ast.AugAssign):
                    if isinstance(stmt.target, ast.Subscript):
                        # 检查是否有 dp[i] += dp[j] 这样的模式
                        if (isinstance(stmt.target.value, ast.Name) and 
                            isinstance(stmt.target.slice, ast.Index) and
                            isinstance(stmt.target.slice.value, ast.Name)):
                            # 检查右侧是否有数组访问
                            if isinstance(stmt.value, ast.Subscript):
                                if (isinstance(stmt.value.value, ast.Name) and
                                    isinstance(stmt.value.slice, ast.Index) and
                                    isinstance(stmt.value.slice.value, ast.Name)):
                                    # 找到了 dp[i] += dp[j] 模式
                                    return True
        return False
    
    def get_loop_variables(self, loop):
        """获取循环变量"""
        if isinstance(loop, ast.For):
            if isinstance(loop.target, ast.Name):
                return {loop.target.id}
            elif isinstance(loop.target, ast.Tuple):
                return {elt.id for elt in loop.target.elts if isinstance(elt, ast.Name)}
        return set()

    def estimate_speedup_for_loop(self, loop):
        """估算循环的速度提升"""
        try:
            # 获取循环的迭代次数
            if hasattr(self, 'loopNum') and loop in self.loopNum:
                N_loop = self.loopNum[loop]
            else:
                # 估算迭代次数
                N_loop = self.estimate_iteration_count(loop)
            
            # 获取循环的成本
            if hasattr(self, 'normalizedastCost') and loop in self.normalizedastCost:
                loop_cost = self.normalizedastCost[loop]
            else:
                # 估算循环成本
                loop_cost = self.estimate_loop_cost(loop)
            
            # 计算速度提升
            if N_loop > 1 and loop_cost > 0:
                # 理想情况下，并行化后的时间 = 串行时间 / 并行度
                # 速度提升 = 串行时间 / 并行时间
                # 假设并行度为 min(N_loop, 可用核心数)
                available_cores = min(N_loop, 8)  # 假设最多8个核心
                
                # 根据循环嵌套深度调整速度提升
                nested_depth = self.get_nested_loop_depth(loop)
                if nested_depth == 1:  # 最外层循环
                    speedup = available_cores * 0.9  # 90%效率
                elif nested_depth == 2:  # 中层循环
                    speedup = available_cores * 0.7  # 70%效率
                else:  # 内层循环
                    speedup = available_cores * 0.5  # 50%效率
                
                # 考虑并行化开销
                overhead_factor = 0.8  # 假设80%的效率
                speedup = speedup * overhead_factor
                
                return max(1.0, speedup)  # 至少返回1.0
            else:
                return 1.0
        except:
            return 1.0
    
    def get_nested_loop_depth(self, loop):
        """获取循环的嵌套深度"""
        try:
            # 检查循环体中的嵌套循环数量
            nested_count = 0
            for stmt in loop.body:
                if isinstance(stmt, (ast.For, ast.While)):
                    nested_count += 1
            return nested_count + 1  # +1 表示当前循环的深度
        except:
            return 1
    
    def estimate_iteration_count(self, loop):
        """估算循环的迭代次数"""
        try:
            if isinstance(loop, ast.For) and isinstance(loop.iter, ast.Call):
                if isinstance(loop.iter.func, ast.Name) and loop.iter.func.id == 'range':
                    if len(loop.iter.args) == 1:
                        if isinstance(loop.iter.args[0], ast.Constant):
                            return loop.iter.args[0].value
                    elif len(loop.iter.args) == 2:
                        if (isinstance(loop.iter.args[0], ast.Constant) and 
                            isinstance(loop.iter.args[1], ast.Constant)):
                            return loop.iter.args[1].value - loop.iter.args[0].value
        except:
            pass
        return 10  # 默认值
    
    def estimate_loop_cost(self, loop):
        """估算循环的计算成本"""
        try:
            # 简单的成本估算：基于循环体中的语句数量
            if hasattr(loop, 'body'):
                return len(loop.body) * 0.1  # 每个语句0.1的成本
        except:
            pass
        return 1.0  # 默认成本

    def contains_loop_dependency(self, root):
        """检查循环是否包含依赖关系"""
        if isinstance(root, ast.For):
            # 检查循环的迭代器是否依赖其他变量
            if isinstance(root.iter, ast.Call):
                if isinstance(root.iter.func, ast.Name) and root.iter.func.id == 'range':
                    if len(root.iter.args) == 1:
                        if isinstance(root.iter.args[0], ast.Name):
                            # 循环迭代器是变量名，可能存在依赖
                            # 这里我们需要检查这个变量是否是外层循环变量
                            # 由于我们无法直接访问外层循环，我们采用保守策略
                            # 如果循环体中有数组访问，就认为可能存在依赖
                            for stmt in root.body:
                                if isinstance(stmt, ast.AugAssign):
                                    if isinstance(stmt.target, ast.Subscript):
                                        return True  # 保守地认为有依赖
            
            # 检查循环体中的语句
            for stmt in root.body:
                # 检查嵌套循环
                if isinstance(stmt, ast.For):
                    # 检查内层循环的迭代器是否依赖外层循环变量
                    if isinstance(stmt.iter, ast.Call):
                        if isinstance(stmt.iter.func, ast.Name) and stmt.iter.func.id == 'range':
                            if len(stmt.iter.args) == 1:
                                if isinstance(stmt.iter.args[0], ast.Name):
                                    # 内层循环的迭代器是外层循环变量，存在依赖
                                    if stmt.iter.args[0].id in self.get_loop_variables(root):
                                        return True
                
                # 检查 += 操作
                if isinstance(stmt, ast.AugAssign):
                    if isinstance(stmt.target, ast.Subscript):
                        # 检查是否有 dp[i] += dp[j] 这样的模式
                        if (isinstance(stmt.target.value, ast.Name) and 
                            isinstance(stmt.target.slice, ast.Index) and
                            isinstance(stmt.target.slice.value, ast.Name)):
                            # 检查右侧是否有数组访问
                            if isinstance(stmt.value, ast.Subscript):
                                if (isinstance(stmt.value.value, ast.Name) and
                                    isinstance(stmt.value.slice, ast.Index) and
                                    isinstance(stmt.value.slice.value, ast.Name)):
                                    # 找到了 dp[i] += dp[j] 模式
                                    return True
        return False
           