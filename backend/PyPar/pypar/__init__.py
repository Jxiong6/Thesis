from .utils.DynamicParallelizer import DynamicParallelizer
from .utils.StaticParallelizer import StaticParallelizer
from .utils.Rewriter import rewrite
from .utils.print_utils import print_parallelizables, print_rewrite
from .basics.LoopParallelizationDetector import LoopParallelizationDetector, analyze_file, analyze_source

# Export the new integrated loop analysis methods
def analyze_loop_parallelization(file_path, function_name=None):
    """Analyze loop parallelization for a file using integrated DynamicParallelizer"""
    # Create a minimal parallelizer instance for analysis
    parallelizer = DynamicParallelizer(code="pass", glbs={}, lcls={})
    return parallelizer.analyze_loop_parallelization(file_path, function_name)

def analyze_file_functions(file_path):
    """Analyze all functions in a file for loop parallelization"""
    parallelizer = DynamicParallelizer(code="pass", glbs={}, lcls={})
    return parallelizer.analyze_file_functions(file_path)

def analyze_specific_function(file_path, function_name):
    """Analyze a specific function in a file for loop parallelization"""
    parallelizer = DynamicParallelizer(code="pass", glbs={}, lcls={})
    return parallelizer.analyze_specific_function(file_path, function_name)