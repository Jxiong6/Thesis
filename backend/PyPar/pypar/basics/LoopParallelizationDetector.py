import ast
import os
import sys
from typing import List, Dict, Any, Tuple

class LoopParallelizationDetector:
    """
    A comprehensive loop parallelization detector that integrates PyPar's existing modules
    with enhanced detection capabilities.
    """
    
    def __init__(self, source_code: str = None, file_path: str = None):
        """
        Initialize the detector with source code or file path.
        
        Args:
            source_code: Python source code as string
            file_path: Path to Python file
        """
        if source_code:
            self.source_code = source_code
        elif file_path:
            with open(file_path, 'r', encoding='utf-8') as f:
                self.source_code = f.read()
        else:
            raise ValueError("Either source_code or file_path must be provided")
        
        self.ast_tree = ast.parse(self.source_code)
        self._setup_analyzers()
    
    def _setup_analyzers(self):
        """Setup PyPar analyzers"""
        try:
            from .ReadWriteAnalyzer import ReadWriteAnalyzer
            from .DependenceAnalyzer import DependenceAnalyzer
            from .NestedLoopExtractor import NestedLoopExtractor
            from .utils import getstr
            
            self.rw_analyzer = ReadWriteAnalyzer(self.ast_tree)
            self.nested_extractor = NestedLoopExtractor(self.ast_tree)
            self.getstr = getstr
            
        except ImportError as e:
            print(f"Warning: PyPar modules not available: {e}")
            self.rw_analyzer = None
            self.nested_extractor = None
            self.getstr = None
    
    def analyze_file(self, function_name: str = None) -> Dict[str, Any]:
        """
        Analyze a Python file for loop parallelization opportunities.
        
        Args:
            function_name: Specific function to analyze (None for all functions)
            
        Returns:
            Dictionary containing analysis results
        """
        results = {
            'file_path': getattr(self, 'file_path', 'source_code'),
            'functions': [],
            'summary': {}
        }
        
        # Find function definitions
        functions = []
        for node in ast.walk(self.ast_tree):
            if isinstance(node, ast.FunctionDef):
                if function_name is None or node.name == function_name:
                    functions.append(node)
        
        if not functions:
            results['summary']['error'] = f"No functions found"
            return results
        
        results['summary']['total_functions'] = len(functions)
        
        for func in functions:
            func_result = self.analyze_function(func)
            results['functions'].append(func_result)
        
        return results
    
    def analyze_function(self, func_node: ast.FunctionDef) -> Dict[str, Any]:
        """
        Analyze a single function for loop parallelization opportunities.
        
        Args:
            func_node: AST node of the function
            
        Returns:
            Dictionary containing function analysis results
        """
        result = {
            'name': func_node.name,
            'loops': [],
            'nested_loops': [],
            'parallelizable_loops': [],
            'analysis_methods': {}
        }
        
        # Method 1: PyPar-based analysis
        if self.nested_extractor:
            result['analysis_methods']['pypar'] = self._pypar_analysis(func_node)
        
        # Method 2: Direct AST analysis
        result['analysis_methods']['direct'] = self._direct_analysis(func_node)
        
        # Method 3: Manual verification
        result['analysis_methods']['manual'] = self._manual_analysis(func_node)
        
        # Combine results
        result['loops'] = self._get_all_loops(func_node)
        result['nested_loops'] = self._get_nested_loops(func_node)
        result['parallelizable_loops'] = self._get_parallelizable_loops(func_node)
        
        return result
    
    def _pypar_analysis(self, func_node: ast.FunctionDef) -> Dict[str, Any]:
        """PyPar-based analysis using existing modules"""
        try:
            result = {
                'nested_loops_found': len(self.nested_extractor.nested_loops),
                'parallelizable_loops': [],
                'dependencies': []
            }
            
            # Analyze each nested loop
            for i, loop_info in enumerate(self.nested_extractor.nested_loops):
                loop = loop_info['loop']
                loop_result = {
                    'index': i,
                    'type': loop_info['type'],
                    'depth': loop_info['depth'],
                    'iteration_count': loop_info['iteration_count'],
                    'nested_count': len(loop_info['nested_loops'])
                }
                
                # Dependence analysis
                try:
                    from .DependenceAnalyzer import DependenceAnalyzer
                    dep_analyzer = DependenceAnalyzer(loop, self.rw_analyzer.Read, self.rw_analyzer.Write, kind='loop')
                    dependencies = len(dep_analyzer.dependence)
                    loop_result['dependencies'] = dependencies
                    loop_result['parallelizable'] = dependencies == 0
                    
                    if dependencies > 0:
                        loop_result['dependency_details'] = [
                            f"{self.getstr(dep[0])[:50]} -> {self.getstr(dep[1])[:50]}"
                            for dep in list(dep_analyzer.dependence)[:3]
                        ]
                    
                except Exception as e:
                    loop_result['dependence_error'] = str(e)
                    loop_result['parallelizable'] = False
                
                result['dependencies'].append(loop_result)
                
                if loop_result.get('parallelizable', False):
                    result['parallelizable_loops'].append(loop_result)
            
            return result
            
        except Exception as e:
            return {'error': str(e)}
    
    def _direct_analysis(self, func_node: ast.FunctionDef) -> Dict[str, Any]:
        """Direct AST analysis for parallelization detection"""
        loops = []
        for node in ast.walk(func_node):
            if isinstance(node, (ast.For, ast.While)):
                loops.append(node)
        
        result = {
            'total_loops': len(loops),
            'parallelizable_loops': [],
            'non_parallelizable_loops': []
        }
        
        for i, loop in enumerate(loops):
            loop_type = "for" if isinstance(loop, ast.For) else "while"
            nesting_level = self._get_nesting_level(loop, loops)
            
            loop_info = {
                'index': i,
                'type': loop_type,
                'nesting_level': nesting_level,
                'line_number': getattr(loop, 'lineno', 'unknown')
            }
            
            if self._can_parallelize_loop(loop):
                loop_info['parallelizable'] = True
                loop_info['reason'] = "Independent array access with loop variables"
                result['parallelizable_loops'].append(loop_info)
            else:
                loop_info['parallelizable'] = False
                loop_info['reason'] = "Contains complex operations or dependencies"
                result['non_parallelizable_loops'].append(loop_info)
        
        return result
    
    def _manual_analysis(self, func_node: ast.FunctionDef) -> Dict[str, Any]:
        """Manual analysis to verify loop independence"""
        loops = []
        for node in ast.walk(func_node):
            if isinstance(node, (ast.For, ast.While)):
                loops.append(node)
        
        result = {
            'total_loops': len(loops),
            'loop_details': []
        }
        
        for i, loop in enumerate(loops):
            loop_type = "for" if isinstance(loop, ast.For) else "while"
            
            loop_info = {
                'index': i,
                'type': loop_type,
                'has_accumulation': False,
                'has_function_calls': False,
                'has_conditionals': False
            }
            
            # Check for problematic operations
            for stmt in loop.body:
                if isinstance(stmt, ast.AugAssign):
                    loop_info['has_accumulation'] = True
                elif isinstance(stmt, ast.Expr) and isinstance(stmt.value, ast.Call):
                    loop_info['has_function_calls'] = True
                elif isinstance(stmt, (ast.If, ast.While, ast.Try)):
                    loop_info['has_conditionals'] = True
            
            loop_info['parallelizable'] = not (
                loop_info['has_accumulation'] or 
                loop_info['has_function_calls'] or 
                loop_info['has_conditionals']
            )
            
            result['loop_details'].append(loop_info)
        
        return result
    
    def _get_all_loops(self, func_node: ast.FunctionDef) -> List[Dict[str, Any]]:
        """Get all loops in the function"""
        loops = []
        for node in ast.walk(func_node):
            if isinstance(node, (ast.For, ast.While)):
                loop_type = "for" if isinstance(node, ast.For) else "while"
                loops.append({
                    'type': loop_type,
                    'line': getattr(node, 'lineno', 'unknown'),
                    'parallelizable': self._can_parallelize_loop(node)
                })
        return loops
    
    def _get_nested_loops(self, func_node: ast.FunctionDef) -> List[Dict[str, Any]]:
        """Get nested loops in the function"""
        if not self.nested_extractor:
            return []
        
        nested_loops = []
        for i, loop_info in enumerate(self.nested_extractor.nested_loops):
            nested_loops.append({
                'index': i,
                'type': loop_info['type'],
                'depth': loop_info['depth'],
                'iteration_count': loop_info['iteration_count'],
                'nested_count': len(loop_info['nested_loops'])
            })
        return nested_loops
    
    def _get_parallelizable_loops(self, func_node: ast.FunctionDef) -> List[Dict[str, Any]]:
        """Get parallelizable loops"""
        parallelizable = []
        
        # Check PyPar results
        if self.nested_extractor:
            pypar_loops = self.nested_extractor.getParallelizableNestedLoops()
            for loop_info in pypar_loops:
                structure = self.nested_extractor.getLoopStructure(loop_info)
                parallelizable.append({
                    'method': 'pypar',
                    'type': structure['type'],
                    'depth': structure['depth']
                })
        
        # Check direct analysis results
        loops = []
        for node in ast.walk(func_node):
            if isinstance(node, (ast.For, ast.While)):
                loops.append(node)
        
        for loop in loops:
            if self._can_parallelize_loop(loop):
                loop_type = "for" if isinstance(loop, ast.For) else "while"
                parallelizable.append({
                    'method': 'direct',
                    'type': loop_type,
                    'line': getattr(loop, 'lineno', 'unknown')
                })
        
        return parallelizable
    
    def _get_nesting_level(self, loop: ast.AST, all_loops: List[ast.AST]) -> int:
        """Get the nesting level of a loop"""
        level = 0
        current = loop
        while hasattr(current, 'parent'):
            current = current.parent
            if current in all_loops:
                level += 1
        return level
    
    def _can_parallelize_loop(self, loop: ast.AST) -> bool:
        """Check if a loop can be parallelized"""
        if not isinstance(loop, ast.For):
            return False
        
        # Check if it's a range-based loop
        if not self._is_range_based_loop(loop):
            return False
        
        # Check if loop body contains only simple operations
        for stmt in loop.body:
            if isinstance(stmt, ast.AugAssign):
                return False  # Accumulation operations
            elif isinstance(stmt, ast.Expr) and isinstance(stmt.value, ast.Call):
                return False  # Function calls
            elif isinstance(stmt, (ast.If, ast.While, ast.Try)):
                return False  # Complex control flow
            elif isinstance(stmt, ast.Assign):
                # Check assignments
                for target in stmt.targets:
                    if isinstance(target, ast.Name):
                        # Simple variable assignment - might be OK
                        pass
                    elif isinstance(target, ast.Subscript):
                        # Array assignment - check if it's independent
                        if not self._is_independent_array_access(target):
                            return False
                    else:
                        return False
        
        return True
    
    def _is_range_based_loop(self, loop: ast.For) -> bool:
        """Check if loop is based on range()"""
        if isinstance(loop.iter, ast.Call):
            if isinstance(loop.iter.func, ast.Name):
                return loop.iter.func.id == 'range'
        return False
    
    def _is_independent_array_access(self, target: ast.AST) -> bool:
        """Check if array access is independent"""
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
    
    def print_analysis(self, results: Dict[str, Any]):
        """Print analysis results in a formatted way"""
        print(f"Loop Parallelization Analysis Results")
        print(f"{'='*50}")
        print(f"File: {results['file_path']}")
        print(f"Functions analyzed: {results['summary'].get('total_functions', 0)}")
        print()
        
        for func_result in results['functions']:
            print(f"Function: {func_result['name']}")
            print(f"{'-'*30}")
            
            # PyPar analysis results
            if 'pypar' in func_result['analysis_methods']:
                pypar = func_result['analysis_methods']['pypar']
                if 'error' not in pypar:
                    print(f"PyPar Analysis:")
                    print(f"  Nested loops found: {pypar['nested_loops_found']}")
                    print(f"  Parallelizable loops: {len(pypar['parallelizable_loops'])}")
                    
                    for dep in pypar['dependencies']:
                        status = "Parallelizable" if dep.get('parallelizable', False) else "Not parallelizable"
                        print(f"  Loop {dep['index']+1}: {status} (dependencies: {dep.get('dependencies', 0)})")
                else:
                    print(f"PyPar Analysis Error: {pypar['error']}")
            
            # Direct analysis results
            if 'direct' in func_result['analysis_methods']:
                direct = func_result['analysis_methods']['direct']
                print(f"Direct Analysis:")
                print(f"  Total loops: {direct['total_loops']}")
                print(f"  Parallelizable: {len(direct['parallelizable_loops'])}")
                print(f"  Non-parallelizable: {len(direct['non_parallelizable_loops'])}")
            
            # Manual analysis results
            if 'manual' in func_result['analysis_methods']:
                manual = func_result['analysis_methods']['manual']
                print(f"Manual Analysis:")
                print(f"  Total loops: {manual['total_loops']}")
                for detail in manual['loop_details']:
                    status = "Parallelizable" if detail['parallelizable'] else "Not parallelizable"
                    print(f"  Loop {detail['index']+1} ({detail['type']}): {status}")
            
            print(f"Summary: {len(func_result['parallelizable_loops'])} parallelizable loops found")
            print()


def analyze_file(file_path: str, function_name: str = None) -> Dict[str, Any]:
    """
    Convenience function to analyze a file for loop parallelization.
    
    Args:
        file_path: Path to Python file
        function_name: Specific function to analyze (None for all functions)
        
    Returns:
        Analysis results dictionary
    """
    detector = LoopParallelizationDetector(file_path=file_path)
    return detector.analyze_file(function_name)


def analyze_source(source_code: str, function_name: str = None) -> Dict[str, Any]:
    """
    Convenience function to analyze source code for loop parallelization.
    
    Args:
        source_code: Python source code as string
        function_name: Specific function to analyze (None for all functions)
        
    Returns:
        Analysis results dictionary
    """
    detector = LoopParallelizationDetector(source_code=source_code)
    return detector.analyze_file(function_name) 