# import os
# import sys
# import importlib.util
# import inspect
# import numpy as np

# def analyze_loop_parallelization(file_path, function_name=None):
#     """
#     Analyze loop parallelization using PyPar's DynamicParallelizer following usage.py pattern.
#     """
#     if not os.path.exists(file_path):
#         print(f"File {file_path} does not exist")
#         return None
    
#     # Import the module properly
#     spec = importlib.util.spec_from_file_location("module", file_path)
#     module = importlib.util.module_from_spec(spec)
#     spec.loader.exec_module(module)
    
#     # Get the function to analyze
#     if function_name:
#         if hasattr(module, function_name):
#             target_function = getattr(module, function_name)
#             code = f'{function_name}()'
#         else:
#             print(f"Function {function_name} not found in {file_path}")
#             return None
#     else:
#         # Find the first function in the module
#         functions = [name for name in dir(module) if callable(getattr(module, name)) and not name.startswith('_')]
#         if functions:
#             function_name = functions[0]
#             target_function = getattr(module, function_name)
#             code = f'{function_name}()'
#         else:
#             print(f"No functions found in {file_path}")
#             return None
    
#     # Create globals and locals for the parallelizer
#     glbs = globals().copy()
#     glbs.update(module.__dict__)
#     glbs[function_name] = target_function
    
#     lcls = locals().copy()
#     lcls[function_name] = target_function
    
#     from pypar import DynamicParallelizer
    
#     # discover parallelisms        
#     parallelizer = DynamicParallelizer(
#         code=code, 
#         glbs=glbs,
#         lcls=lcls)

#     # print the parallelism report
#     from pypar import print_parallelizables
#     print_parallelizables(parallelizer)
    
#     # Add loop count output
#     print_loop_count(parallelizer, function_name)
    
#     return parallelizer

# def analyze_function_simple(module, function_name):
#     """Analyze a specific function using the simple pattern from usage.py"""
#     if hasattr(module, function_name):
#         target_function = getattr(module, function_name)
#     else:
#         print(f"Function {function_name} not found in module")
#         return None
    
#     code = f'{function_name}()'
    
#     # Create globals and locals for the parallelizer
#     glbs = globals().copy()
#     glbs.update(module.__dict__)
#     glbs[function_name] = target_function
    
#     lcls = locals().copy()
#     lcls[function_name] = target_function
    
#     from pypar import DynamicParallelizer
    
#     # discover parallelisms        
#     parallelizer = DynamicParallelizer(
#         code=code, 
#         glbs=glbs,
#         lcls=lcls)

#     # print the parallelism report
#     from pypar import print_parallelizables
#     print_parallelizables(parallelizer)
    
#     # Add loop count output
#     print_loop_count(parallelizer, function_name)
    
#     return parallelizer

# def analyze_specific_function(file_path, function_name):
#     """Analyze a specific function in the file"""
#     return analyze_loop_parallelization(file_path, function_name)

# def analyze_all_functions(file_path):
#     """Analyze all functions in the file"""
#     return analyze_loop_parallelization(file_path)

# def print_loop_count(parallelizer, function_name):
#     """Print the count of parallelizable loops and constructs"""
#     loop_count = 0
#     comp_count = 0
#     total_parallelizable = len(parallelizer.parallelizables)
    
#     for report_str, pickle_lst, func in parallelizer.parallelizables:
#         if pickle_lst and len(pickle_lst) > 0:
#             parallelization_type = pickle_lst[0]
#             if parallelization_type in ['Loop', 'NestedLoop', 'While']:
#                 loop_count += 1
#             elif parallelization_type == 'Comp':
#                 comp_count += 1
    
#     print(f"\n Function '{function_name}' has {total_parallelizable} parallelizable constructs")

# def main():
#     """Main function to run the analysis following usage.py pattern"""
#     file_path = "test/Ex_11.py"
    
#     if not os.path.exists(file_path):
#         print(f"File {file_path} does not exist")
#         return
    
#     # Import the module properly
#     spec = importlib.util.spec_from_file_location("module", file_path)
#     module = importlib.util.module_from_spec(spec)
#     spec.loader.exec_module(module)
    
#     # Find the function to analyze - 优先选择包含循环的函数
#     functions = [name for name in dir(module) if callable(getattr(module, name)) and not name.startswith('_')]
#     if functions:
#         # 优先选择包含"loop"、"parallel"、"test"等关键词的函数
#         priority_keywords = ['loop', 'parallel', 'test', 'nested']
#         function_name = None
        
#         # 首先查找包含优先关键词的函数
#         for func_name in functions:
#             if any(keyword in func_name.lower() for keyword in priority_keywords):
#                 function_name = func_name
#                 break
        
#         # 如果没有找到优先函数，选择第一个函数
#         if function_name is None:
#             function_name = functions[0]
        
#         print(f"Selected function: {function_name}")
#         target_function = getattr(module, function_name)
        
#         # Create test data for the function based on its signature
#         np.random.seed(1)
        
#         # Get function signature
#         sig = inspect.signature(target_function)
#         params = list(sig.parameters.keys())
        
#         # Create appropriate test arguments based on parameter names
#         test_args = []
#         for param_name in params:
#             if param_name in ['data', 'array', 'list', 'items']:
#                 test_args.append([1, 2, 3, 4, 5])  # List for data parameters
#             elif param_name in ['n', 'size', 'length', 'count']:
#                 test_args.append(50)  # Larger size to ensure enough execution time
#             elif param_name in ['image', 'img', 'matrix']:
#                 test_args.append(np.random.uniform(size=(50, 50), low=0.0, high=1.0))
#             else:
#                 test_args.append(50)  # Default to larger integer
        
#         # Create code string with appropriate arguments
#         if test_args:
#             args_str = ", ".join([str(arg) for arg in test_args])
#             code = f'{function_name}({args_str})'
#         else:
#             code = f'{function_name}()'
        
#         print(f"Executing code: {code}")
        
#         # Create globals and locals for the parallelizer
#         glbs = globals().copy()
#         glbs.update(module.__dict__)
#         glbs[function_name] = target_function
        
#         lcls = locals().copy()
#         lcls[function_name] = target_function
        
#         try:
#             from pypar import DynamicParallelizer
            
#             # discover parallelisms        
#             parallelizer = DynamicParallelizer(
#                 code=code, 
#                 glbs=glbs,
#                 lcls=lcls)

#             # print the parallelism report
#             from pypar import print_parallelizables
#             print_parallelizables(parallelizer)
            
#             # Add loop count output
#             print_loop_count(parallelizer, function_name)
            
#         except AttributeError as e:
#             if "'DynamicParallelizer' object has no attribute 'essentialFuncs'" in str(e):
#                 print("⚠️  Analysis skipped due to insufficient execution time or no loops detected")
#             else:
#                 print(f"  Error during analysis: {e}")
#         except Exception as e:
#             print(f"  Unexpected error: {e}")
#     else:
#         print(f"No functions found in {file_path}")

# if __name__ == "__main__":
#     main() 

# import os
# import importlib.util
# import inspect
# import numpy as np

# def print_loop_count(parallelizer, function_name):
#     """Print the count of parallelizable loops and constructs"""
#     loop_count = 0
#     comp_count = 0
#     total_parallelizable = len(parallelizer.parallelizables)

#     for report_str, pickle_lst, func in parallelizer.parallelizables:
#         if pickle_lst and len(pickle_lst) > 0:
#             parallelization_type = pickle_lst[0]
#             if parallelization_type in ['Loop', 'NestedLoop', 'While']:
#                 loop_count += 1
#             elif parallelization_type == 'Comp':
#                 comp_count += 1

#     print(f"\nFunction '{function_name}' has {total_parallelizable} parallelizable constructs")

# def generate_test_args(params):
#     """根据参数名生成测试数据"""
#     test_args = []
#     for pname in params:
#         pname = pname.lower()
#         if any(k in pname for k in ['data', 'array', 'list', 'items', 'vec', 'values']):
#             test_args.append([1, 2, 3, 4, 5])
#         elif any(k in pname for k in ['n', 'size', 'length', 'count']):
#             test_args.append(100)  # 足够大，确保函数运行时间
#         elif any(k in pname for k in ['image', 'img', 'matrix', 'mat', 'tensor']) or pname in ['a', 'b', 'x', 'y']:
#             test_args.append(np.random.rand(64, 64))  # 模拟矩阵
#         else:
#             test_args.append(50)
#     return test_args

# def analyze_loop_parallelization(file_path, function_name=None):
#     """
#     封装函数：分析指定文件与函数的可并行性
#     """
#     if not os.path.exists(file_path):
#         print(f"❌ File not found: {file_path}")
#         return None

#     # 加载模块
#     spec = importlib.util.spec_from_file_location("module", file_path)
#     module = importlib.util.module_from_spec(spec)
#     spec.loader.exec_module(module)

#     # 查找函数
#     functions = [f for f in dir(module) if callable(getattr(module, f)) and not f.startswith("_")]
#     if not functions:
#         print(f"❌ No functions found in {file_path}")
#         return None

#     if function_name is None:
#         priority_keywords = ['loop', 'parallel', 'test', 'nested']
#         function_name = next((fn for fn in functions if any(k in fn.lower() for k in priority_keywords)), functions[0])

#     print(f"\n📌 Analyzing function: {function_name}")
#     target_function = getattr(module, function_name)

#     sig = inspect.signature(target_function)
#     param_names = list(sig.parameters.keys())

#     # 构造测试参数
#     np.random.seed(1)
#     test_args = generate_test_args(param_names)

#     # 设置作用域
#     glbs = globals().copy()
#     glbs.update(module.__dict__)
#     glbs[function_name] = target_function

#     lcls = locals().copy()
#     lcls[function_name] = target_function

#     arg_vars = [f'arg{i}' for i in range(len(test_args))]
#     for name, val in zip(arg_vars, test_args):
#         glbs[name] = val
#         lcls[name] = val

#     code = f"{function_name}({', '.join(arg_vars)})" if test_args else f"{function_name}()"
#     print(f"▶️ Executing: {code}")

#     print("🔍 Function arguments:")
#     for name in arg_vars:
#         val = glbs[name]
#         print(f"   {name} = {repr(val)[:100]}")  # 限制太长的输出


#     try:
#         from pypar import DynamicParallelizer, print_parallelizables
#         parallelizer = DynamicParallelizer(code=code, glbs=glbs, lcls=lcls)
#         print_parallelizables(parallelizer)
#         print_loop_count(parallelizer, function_name)
#         return parallelizer

#     except Exception as e:
#         print(f"❌ Error analyzing {function_name}: {e}")
#         return None

# def main():
#     """命令行入口：分析某个 .py 文件中一个函数"""
#     file_path = "test/Ex_11.py"
#     analyze_loop_parallelization(file_path)

# if __name__ == "__main__":
#     main()


import os
import importlib.util
import inspect
import ast
import numpy as np

def print_loop_count(parallelizer, function_name):
    """Print the count of parallelizable loops and constructs"""
    loop_count = 0
    comp_count = 0
    total_parallelizable = len(parallelizer.parallelizables)

    for report_str, pickle_lst, func in parallelizer.parallelizables:
        if pickle_lst and len(pickle_lst) > 0:
            parallelization_type = pickle_lst[0]
            if parallelization_type in ['Loop', 'NestedLoop', 'While']:
                loop_count += 1
            elif parallelization_type == 'Comp':
                comp_count += 1

    print(f"\nFunction '{function_name}' has {total_parallelizable} parallelizable constructs")


def detect_matrix_params(func):
    """
    静态分析 func 源码，找出所有被当作“矩阵/数组”用的参数名：
     - X.shape
     - X[...] 下标访问
    返回一个 set，包含这些参数名。
    """
    try:
        src = inspect.getsource(func)
    except (OSError, TypeError):
        return set()

    tree = ast.parse(src)
    mats = set()

    class V(ast.NodeVisitor):
        def visit_Attribute(self, node):
            # 捕获 X.shape
            if isinstance(node.value, ast.Name) and node.attr == "shape":
                mats.add(node.value.id)
            self.generic_visit(node)

        def visit_Subscript(self, node):
            # 捕获 X[...] 或 X[i,j]
            if isinstance(node.value, ast.Name):
                mats.add(node.value.id)
            self.generic_visit(node)

    V().visit(tree)
    return mats


def generate_test_args(func):
    """
    根据 func 的签名 + AST 分析，自动为每个参数生成测试数据：
      * AST 里被当矩阵用的，给 np.random.rand(64,64)
      * 名字里包含常见数组/矩阵关键词，也给随机矩阵
      * 包含 n/size/count 等，给整数
      * 有默认值的，用默认
      * 其余兜底给浮点
    返回一个 **按签名顺序** 的 args 列表。
    """
    sig = inspect.signature(func)
    params = list(sig.parameters.items())
    matrix_params = detect_matrix_params(func)

    args = []
    for name, param in params:
        key = name.lower()
        if name in matrix_params:
            # 源码里被下标或 .shape，用矩阵
            args.append(np.random.rand(64, 64))
        elif any(k in key for k in ['matrix', 'mat', 'img', 'tensor', 'array', 'data', 'weights', 'kernel']):
            args.append(np.random.rand(64, 64))
        elif any(k in key for k in ['n', 'size', 'count', 'length', 'num']):
            args.append(100)
        else:
            if param.default is not inspect.Parameter.empty:
                args.append(param.default)
            else:
                args.append(1.0)
    return args


def analyze_loop_parallelization(file_path, function_name=None):
    """
    封装函数：分析指定文件与函数的可并行性，
    并自动生成更准确的测试参数。
    """
    if not os.path.exists(file_path):
        print(f"❌ File not found: {file_path}")
        return None

    # 加载模块
    spec = importlib.util.spec_from_file_location("module", file_path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)

    # 查找所有公开函数
    functions = [f for f in dir(module)
                 if callable(getattr(module, f)) and not f.startswith("_")]
    if not functions:
        print(f"❌ No functions found in {file_path}")
        return None

    # 如果没指定，按关键词优先选一个
    if function_name is None:
        priority = ['loop', 'parallel', 'test', 'nested']
        function_name = next((fn for fn in functions
                              if any(k in fn.lower() for k in priority)),
                             functions[0])

    print(f"\n📌 Analyzing function: {function_name}")
    target = getattr(module, function_name)

    # 生成测试参数
    np.random.seed(1)
    test_args = generate_test_args(target)
    param_names = list(inspect.signature(target).parameters.keys())

    # 准备命名空间
    glbs = globals().copy()
    glbs.update(module.__dict__)
    glbs[function_name] = target

    lcls = locals().copy()
    lcls[function_name] = target

    # 将 test_args 注入为 arg0, arg1, …
    arg_vars = [f'arg{i}' for i in range(len(test_args))]
    for var, val in zip(arg_vars, test_args):
        glbs[var] = val
        lcls[var] = val

    code = f"{function_name}({', '.join(arg_vars)})"
    print(f"▶️ Executing: {code}")
    print("🔍 Function arguments:")
    for var in arg_vars:
        v = glbs[var]
        # 只显示前 100 字符
        print(f"   {var} = {repr(v)[:100]}")

    try:
        from pypar import DynamicParallelizer, print_parallelizables
        parallelizer = DynamicParallelizer(code=code, glbs=glbs, lcls=lcls)
        print_parallelizables(parallelizer)
        print_loop_count(parallelizer, function_name)
        return parallelizer

    except Exception as e:
        print(f"❌ Error analyzing {function_name}: {e}")
        return None


def main():
    """命令行入口：分析某个 .py 文件中一个函数"""
    file_path = "test/Ex_12.py"
    analyze_loop_parallelization(file_path)


if __name__ == "__main__":
    main()
