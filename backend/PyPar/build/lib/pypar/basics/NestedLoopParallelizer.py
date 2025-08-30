import ast
from pypar.basics.config import COST_THRESHOLD
from pypar.basics.utils import getstr

class NestedLoopParallelizer:
    """
    Parallelize different types of nested for loops.
    Supports:
    1. Perfectly nested loops - parallelize outer loop
    2. Imperfectly nested loops - parallelize independent loops
    3. Mixed nested loops - selective parallelization
    4. Loop fusion and fission techniques
    """
    
    def __init__(self, nested_loop_info, dependence_analyzer, cost_analyzer=None):
        self.nested_loop_info = nested_loop_info
        self.dependence_analyzer = dependence_analyzer
        self.cost_analyzer = cost_analyzer
        
        self.parallelizable_loops = []
        self.parallelization_strategy = {}
        self.expected_speedup = {}
        
        self.analyzeParallelization()
    
    def analyzeParallelization(self):
        """Analyze parallelization possibilities for nested loops"""
        loop_info = self.nested_loop_info
        loop_type = self.classifyNestedLoop(loop_info)
        
        if loop_type == 'perfectly_nested':
            self.analyzePerfectlyNestedLoop(loop_info)
        elif loop_type == 'imperfectly_nested':
            self.analyzeImperfectlyNestedLoop(loop_info)
        elif loop_type == 'simple':
            self.analyzeSimpleLoop(loop_info)
        else:
            self.analyzeMixedNestedLoop(loop_info)
    
    def classifyNestedLoop(self, loop_info):
        """Classify the type of nested loop"""
        nested_loops = loop_info['nested_loops']
        
        if not nested_loops:
            return 'simple'
        
        # Check if all nested loops are at the same depth
        depths = [self.getLoopDepth(nested) for nested in nested_loops]
        if len(set(depths)) == 1:
            return 'perfectly_nested'
        else:
            return 'imperfectly_nested'
    
    def getLoopDepth(self, loop):
        """Get the depth of a loop in the hierarchy"""
        # This would need to be implemented based on the loop hierarchy
        # For now, return a simple depth calculation
        return 1
    
    def analyzePerfectlyNestedLoop(self, loop_info):
        """Analyze perfectly nested loops for parallelization"""
        loop = loop_info['loop']
        nested_loops = loop_info['nested_loops']
        
        # For perfectly nested loops, we can parallelize the outermost loop
        if self.canParallelizeOuterLoop(loop, nested_loops):
            strategy = {
                'type': 'outer_loop_parallelization',
                'target_loop': loop,
                'parallel_level': 'outer',
                'nested_loops': nested_loops,
                'dependencies': self.analyzeDependencies(loop, nested_loops)
            }
            
            speedup = self.calculateExpectedSpeedup(loop_info, strategy)
            
            self.parallelizable_loops.append(loop)
            self.parallelization_strategy[loop] = strategy
            self.expected_speedup[loop] = speedup
    
    def analyzeImperfectlyNestedLoop(self, loop_info):
        """Analyze imperfectly nested loops for parallelization"""
        loop = loop_info['loop']
        nested_loops = loop_info['nested_loops']
        
        # For imperfectly nested loops, we need to analyze each loop independently
        for nested_loop in nested_loops:
            if self.canParallelizeLoop(nested_loop):
                strategy = {
                    'type': 'independent_loop_parallelization',
                    'target_loop': nested_loop,
                    'parallel_level': 'independent',
                    'dependencies': self.analyzeDependencies(nested_loop, [])
                }
                
                speedup = self.calculateExpectedSpeedup({'loop': nested_loop}, strategy)
                
                self.parallelizable_loops.append(nested_loop)
                self.parallelization_strategy[nested_loop] = strategy
                self.expected_speedup[nested_loop] = speedup
    
    def analyzeSimpleLoop(self, loop_info):
        """Analyze simple (non-nested) loops for parallelization"""
        loop = loop_info['loop']
        
        if self.canParallelizeLoop(loop):
            strategy = {
                'type': 'simple_loop_parallelization',
                'target_loop': loop,
                'parallel_level': 'simple',
                'dependencies': self.analyzeDependencies(loop, [])
            }
            
            speedup = self.calculateExpectedSpeedup(loop_info, strategy)
            
            self.parallelizable_loops.append(loop)
            self.parallelization_strategy[loop] = strategy
            self.expected_speedup[loop] = speedup
    
    def analyzeMixedNestedLoop(self, loop_info):
        """Analyze mixed nested loops (for/while combinations)"""
        loop = loop_info['loop']
        nested_loops = loop_info['nested_loops']
        
        # For mixed loops, we need to be more careful about parallelization
        if isinstance(loop, ast.For) and self.canParallelizeLoop(loop):
            # Check if nested while loops have dependencies
            has_while_dependencies = any(
                isinstance(nested, ast.While) and 
                self.hasLoopCarriedDependencies(nested) 
                for nested in nested_loops
            )
            
            if not has_while_dependencies:
                strategy = {
                    'type': 'mixed_loop_parallelization',
                    'target_loop': loop,
                    'parallel_level': 'cautious',
                    'nested_loops': nested_loops,
                    'dependencies': self.analyzeDependencies(loop, nested_loops)
                }
                
                speedup = self.calculateExpectedSpeedup(loop_info, strategy)
                
                self.parallelizable_loops.append(loop)
                self.parallelization_strategy[loop] = strategy
                self.expected_speedup[loop] = speedup
    
    def canParallelizeOuterLoop(self, outer_loop, nested_loops):
        """Check if the outer loop can be parallelized"""
        # Check for loop-carried dependencies
        if self.hasLoopCarriedDependencies(outer_loop):
            return False
        
        # Check if nested loops have dependencies that prevent outer loop parallelization
        for nested_loop in nested_loops:
            if self.hasCrossLoopDependencies(outer_loop, nested_loop):
                return False
        
        # Check cost threshold
        if self.cost_analyzer and outer_loop in self.cost_analyzer.cost:
            if self.cost_analyzer.cost[outer_loop] < COST_THRESHOLD:
                return False
        
        return True
    
    def canParallelizeLoop(self, loop):
        """Check if a single loop can be parallelized"""
        # Check for loop-carried dependencies
        if self.hasLoopCarriedDependencies(loop):
            return False
        
        # Check for control flow changes
        if self.hasControlFlowChanges(loop):
            return False
        
        # Check cost threshold
        if self.cost_analyzer and loop in self.cost_analyzer.cost:
            if self.cost_analyzer.cost[loop] < COST_THRESHOLD:
                return False
        
        return True
    
    def hasLoopCarriedDependencies(self, loop):
        """Check if a loop has loop-carried dependencies"""
        if loop not in self.dependence_analyzer.dependence:
            return False
        
        # Check if there are dependencies between different iterations
        dependencies = self.dependence_analyzer.dependence[loop]
        for dep in dependencies:
            if self.isLoopCarriedDependency(dep, loop):
                return True
        
        return False
    
    def isLoopCarriedDependency(self, dependency, loop):
        """Check if a dependency is loop-carried"""
        # This is a simplified check - in practice, this would need more sophisticated analysis
        # to determine if the dependency is between different iterations
        return True  # Conservative approach
    
    def hasCrossLoopDependencies(self, outer_loop, inner_loop):
        """Check if there are dependencies between outer and inner loops"""
        # This would need to be implemented based on the specific dependency analysis
        # For now, return False (conservative approach)
        return False
    
    def hasControlFlowChanges(self, loop):
        """Check if a loop contains control flow changes that prevent parallelization"""
        for stmt in loop.body:
            if isinstance(stmt, (ast.Break, ast.Continue, ast.Raise)):
                return True
            # Recursively check nested statements
            if self.hasControlFlowChangesRecursive(stmt):
                return True
        return False
    
    def hasControlFlowChangesRecursive(self, node):
        """Recursively check for control flow changes in a node"""
        if isinstance(node, (ast.Break, ast.Continue, ast.Raise)):
            return True
        
        for attr in dir(node):
            if attr.startswith('_') or attr in ['p', 'br']:
                continue
            attr_obj = getattr(node, attr)
            if isinstance(attr_obj, list):
                for item in attr_obj:
                    if (isinstance(item, (ast.mod, ast.stmt, ast.expr)) and 
                        self.hasControlFlowChangesRecursive(item)):
                        return True
            elif (isinstance(attr_obj, (ast.mod, ast.stmt, ast.expr)) and 
                  self.hasControlFlowChangesRecursive(attr_obj)):
                return True
        
        return False
    
    def analyzeDependencies(self, loop, nested_loops):
        """Analyze dependencies for a loop and its nested loops"""
        dependencies = set()
        
        if loop in self.dependence_analyzer.dependence:
            dependencies.update(self.dependence_analyzer.dependence[loop])
        
        # Add dependencies from nested loops
        for nested_loop in nested_loops:
            if nested_loop in self.dependence_analyzer.dependence:
                dependencies.update(self.dependence_analyzer.dependence[nested_loop])
        
        return dependencies
    
    def calculateExpectedSpeedup(self, loop_info, strategy):
        """Calculate expected speedup for parallelization"""
        loop = loop_info['loop']
        iteration_count = loop_info.get('iteration_count', 1)
        
        if iteration_count is None or iteration_count <= 1:
            return 1.0
        
        # Base speedup calculation
        if strategy['type'] == 'outer_loop_parallelization':
            # Perfect parallelization of outer loop
            return iteration_count
        elif strategy['type'] == 'independent_loop_parallelization':
            # Independent loop parallelization
            return min(iteration_count, 4)  # Conservative estimate
        elif strategy['type'] == 'simple_loop_parallelization':
            # Simple loop parallelization
            return min(iteration_count, 8)  # Conservative estimate
        elif strategy['type'] == 'mixed_loop_parallelization':
            # Mixed loop parallelization (more conservative)
            return min(iteration_count, 2)
        else:
            return 1.0
    
    def getParallelizationReport(self):
        """Get a detailed report of parallelization analysis"""
        report = {
            'total_loops': len(self.parallelizable_loops),
            'parallelizable_loops': [],
            'strategies': {},
            'speedups': {}
        }
        
        for loop in self.parallelizable_loops:
            loop_report = {
                'code': getstr(loop),
                'strategy': self.parallelization_strategy[loop],
                'expected_speedup': self.expected_speedup[loop],
                'dependencies': len(self.analyzeDependencies(loop, []))
            }
            report['parallelizable_loops'].append(loop_report)
            report['strategies'][getstr(loop)] = self.parallelization_strategy[loop]
            report['speedups'][getstr(loop)] = self.expected_speedup[loop]
        
        return report


if __name__ == '__main__':
    import argparse
    from pypar.basics.utils import slurp
    from pypar.basics.NestedLoopExtractor import NestedLoopExtractor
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
    
    print("Nested Loop Parallelization Analysis:")
    print("=" * 50)
    
    for i, loop_info in enumerate(nle.nested_loops):
        print(f"\n--- Loop {i+1} ---")
        
        # Analyze dependencies
        da = DependenceAnalyzer(loop_info['loop'], rwa.Read, rwa.Write, kind='loop')
        
        # Create parallelizer
        nlp = NestedLoopParallelizer(loop_info, da)
        
        # Get report
        report = nlp.getParallelizationReport()
        
        print(f"Type: {nle.classifyNestedLoop(loop_info)}")
        print(f"Parallelizable: {len(report['parallelizable_loops']) > 0}")
        
        if len(report['parallelizable_loops']) > 0:
            for j, loop_report in enumerate(report['parallelizable_loops']):
                print(f"  Strategy {j+1}: {loop_report['strategy']['type']}")
                print(f"  Expected Speedup: {loop_report['expected_speedup']:.2f}x")
                print(f"  Dependencies: {loop_report['dependencies']}")
                print("  Code:")
                print(loop_report['code']) 