# import os
# import re
# from textwrap import dedent, indent

# def extract_full_loop_structure(lines):
#     loop_pattern = re.compile(r"(\s*)for\s+(\w+)\s+in\s+range\((.+?)\):")
#     result_lines = []
#     var_stack = []
#     rename_map = {}
#     indent_stack = []
#     range_exprs = []
#     i = 0

#     while i < len(lines):
#         line = lines[i]
#         match = loop_pattern.match(line)
#         if match:
#             indent_level = match.group(1)
#             var = match.group(2)
#             loop_range = match.group(3)
#             new_var = ["i", "j", "k", "l", "m", "n"][len(var_stack)]
#             rename_map[var] = new_var
#             var_stack.append(var)
#             range_exprs.append(loop_range.strip())
#             indent_stack.append(len(indent_level))
#             result_lines.append(f"{indent_level}for {new_var} in range({loop_range}):")
#             i += 1
#             continue

#         if indent_stack:
#             current_indent = len(line) - len(line.lstrip())
#             if current_indent > indent_stack[-1] or line.strip() == "":
#                 for orig, renamed in rename_map.items():
#                     line = re.sub(rf"\b{orig}\b", renamed, line)
#                 result_lines.append(line)
#             else:
#                 break
#         else:
#             i += 1
#         i += 1

#     outer_var = var_stack[0] if var_stack else None
#     outer_range = range_exprs[0] if range_exprs else None
#     body = dedent("\n".join(result_lines)).replace("N", "n")
#     return outer_var, outer_range, body, rename_map[outer_var] if outer_var else None, list(rename_map.values()), range_exprs

# def clean_and_fix_loop_body(lines):
#     outer_var, outer_range, body, cython_outer_var, cython_var_names, range_exprs = extract_full_loop_structure(lines)
#     body_lines = body.splitlines()

#     new_body_lines = []
#     for line in body_lines:
#         line = re.sub(r"(\w+(?:\s*[\+\-\*/]\s*\w+)*)\s*\*\*\s*0\.5", r"sqrt(\1)", line)
#         new_body_lines.append(line)
#     body_lines = new_body_lines

#     requires_reduction = any(re.search(r"\b(result|total)\s*\+=", line) for line in body_lines)
#     uses_sqrt_sum = any(re.search(r"return\s+(result|total)\s*\*\*\s*0\.5", line) for line in lines)

#     loop_body_lines = [line for line in body_lines if not line.strip().startswith("for ")]

#     dims = len(cython_var_names) if cython_var_names else 0
#     min_indent = min(len(line) - len(line.lstrip()) for line in loop_body_lines if line.strip()) if loop_body_lines else 0
#     normalized_lines = [line[min_indent:] for line in loop_body_lines]

#     if requires_reduction:
#         normalized_lines = [re.sub(r"\b(result|total)\s*\+=", "local_sums[tid] +=", line) for line in normalized_lines]

#     if dims > 1:
#         loop_product = " * ".join(range_exprs)
#         flat_body = f"for idx in prange({loop_product}, schedule=\"static\"):\n"

#         for d in range(dims):
#             div_parts = range_exprs[d+1:] if d+1 < dims else []
#             div_expr = " * ".join(div_parts) if div_parts else "1"
#             var = cython_var_names[d]
#             if div_expr == "1":
#                 flat_body += f"    {var} = idx % {range_exprs[d]}\n"
#             else:
#                 flat_body += f"    {var} = (idx // ({div_expr})) % {range_exprs[d]}\n"

#         for line in normalized_lines:
#             flat_body += f"    {line}\n"
#         body = flat_body
#     elif dims == 1:
#         var = cython_var_names[0]
#         body = f"for {var} in prange({range_exprs[0]}, schedule=\"static\"):\n"
#         for line in normalized_lines:
#             body += f"    {line}\n"
#     else:
#         body = "\n".join(lines)

#     return body.strip(), outer_range, cython_outer_var, cython_var_names, requires_reduction, uses_sqrt_sum

# def detect_list_comprehension(py_func_code):
#     matches = re.findall(r"(\w+)\s*=\s*\[(.+)\s+for\s+(\w+)\s+in\s+(\w+)\]", py_func_code)
#     if not matches:
#         matches = re.findall(r"return\s*\[(.+)\s+for\s+(\w+)\s+in\s+(\w+)\]", py_func_code)
#         if not matches:
#             return None
#         expr, loop_var, in_list = matches[0]
#         out_var = "out"
#     else:
#         out_var, expr, loop_var, in_list = matches[0]
#     loop_body = f"{out_var}[i] = {expr.replace(loop_var, f'{in_list}[i]')}"
#     return {
#         "loop_body": loop_body,
#         "out_var": out_var,
#         "in_list": in_list,
#         "is_return": 'return' in py_func_code and out_var == 'out'
#     }

# def convert_python_to_cython_omp(py_func_code: str, func_name: str = "compute") -> str:
#     header = """# cython: boundscheck=False, wraparound=False
# from cython.parallel import prange, parallel, threadid
# from libc.math cimport sqrt
# import numpy as np
# cimport numpy as np
# """

#     lines = py_func_code.strip().splitlines()
#     code = "\n".join(lines)

#     arr_match = re.search(
#         r"^\s*(\w+)\s*=\s*np\.zeros\(\(\s*(\w+)\s*,\s*\2\s*\)\s*(?:,\s*dtype\s*=\s*np\.float64\s*)?\)",
#         code, re.MULTILINE
#     )
#     if arr_match:
#         arr_var, size_var = arr_match.groups()

#         assign_pattern = re.search(
#             rf"{arr_var}\s*\[\s*i\s*\]\s*\[\s*j\s*\]\s*=\s*(.+)", code
#         )
#         assign_expr = assign_pattern.group(1).strip() if assign_pattern else "i + j"

#         return header + f"""
# def {func_name}(int {size_var}, int num_threads=4):
#     cdef int idx, i, j
#     cdef np.ndarray[np.double_t, ndim=2] {arr_var} = np.zeros(({size_var}, {size_var}), dtype=np.float64)

#     with nogil, parallel(num_threads=num_threads):
#         for idx in prange({size_var}*{size_var}, schedule="static"):
#             i = (idx // {size_var}) % {size_var}
#             j = idx % {size_var}
#             {arr_var}[i, j] = {assign_expr}

#     return {arr_var}
# """

#     list_comp = detect_list_comprehension(py_func_code)
#     if list_comp:
#         loop_body = indent(list_comp["loop_body"], " " * 12)
#         out_var = list_comp["out_var"]
#         in_list = list_comp["in_list"]
#         return_stmt = f"return {out_var}" if not list_comp["is_return"] else "return out"
#         return header + f"""
# def {func_name}(np.ndarray[np.double_t, ndim=1] {in_list}, int num_threads=4):
#     cdef int i
#     cdef np.ndarray[np.double_t, ndim=1] {out_var} = np.zeros({in_list}.shape[0], dtype=np.float64)

#     with nogil, parallel(num_threads=num_threads):
#         for i in prange({in_list}.shape[0], schedule="static"):
# {loop_body}

#     {return_stmt}
# """

#     if ("A[" in code and "B[" in code) or "@" in code:
#         return header + f"""
# def {func_name}(np.ndarray[np.double_t, ndim=2] A, np.ndarray[np.double_t, ndim=2] B, int num_threads=4):
#     cdef int N = A.shape[0]
#     cdef int i, j, k
#     cdef np.ndarray[np.double_t, ndim=2] C = np.zeros((N, N), dtype=np.float64)

#     with nogil, parallel(num_threads=num_threads):
#         for i in prange(N, schedule="static"):
#             for j in range(N):
#                 for k in range(N):
#                     C[i, j] += A[i, k] * B[k, j]

#     return C
# """

#     loop_body, _, _, cython_var_names, requires_reduction, uses_sqrt_sum = clean_and_fix_loop_body(lines)
#     all_loop_vars = ", ".join(cython_var_names + ["idx", "tid"] if requires_reduction else ["idx"])
#     float_decls = "x"
#     if "temp" in loop_body:
#         float_decls += ", temp"

#     if requires_reduction:
#         return_expr = "sqrt(np.sum(local_sums))" if uses_sqrt_sum else "np.sum(local_sums)"
#         indented_loop_body = indent(loop_body, " " * 8)
#         return header + f"""
# def {func_name}(int n, int num_threads=4):
#     cdef int {all_loop_vars}
#     cdef double {float_decls}
#     cdef np.ndarray[np.double_t, ndim=1] local_sums = np.zeros(num_threads, dtype=np.float64)

#     with nogil, parallel(num_threads=num_threads):
#         tid = threadid()
# {indented_loop_body}

#     return {return_expr}
# """
#     else:
#         indented_loop_body = indent(loop_body, " " * 4)
#         return header + f"""
# def {func_name}(int n, int num_threads=4):
#     cdef int {all_loop_vars}
#     cdef double {float_decls}
# {indented_loop_body}
#     return 0.0
# """

# def generate_pyx_and_setup(py_func_code: str, module_name="compute", output_dir="generated"):
#     os.makedirs(output_dir, exist_ok=True)
#     pyx_code = convert_python_to_cython_omp(py_func_code, func_name=module_name)
#     pyx_path = os.path.join(output_dir, f"{module_name}.pyx")
#     with open(pyx_path, "w", encoding="utf-8") as f:
#         f.write(pyx_code)

#     setup_code = f"""
# from setuptools import setup
# from setuptools.extension import Extension
# from Cython.Build import cythonize
# import numpy as np
# import sys

# compile_args = ["/openmp"] if sys.platform == "win32" else ["-O3", "-fopenmp"]
# link_args = ["/openmp"] if sys.platform == "win32" else ["-fopenmp"]

# ext_modules = [
#     Extension(
#         name="{module_name}",
#         sources=["{module_name}.pyx"],
#         include_dirs=[np.get_include()],
#         extra_compile_args=compile_args,
#         extra_link_args=link_args,
#         language="c"
#     )
# ]

# setup(
#     name="{module_name}",
#     ext_modules=cythonize(ext_modules, language_level=3),
# )
# """
#     setup_path = os.path.join(output_dir, "setup.py")
#     with open(setup_path, "w", encoding="utf-8") as f:
#         f.write(setup_code)

#     print(f"✅ 生成完成: {pyx_path}")
#     print(f"✅ 生成完成: {setup_path}")

# import os
# import re
# from textwrap import dedent, indent

# def extract_full_loop_structure(lines):
#     loop_pattern = re.compile(r"(\s*)for\s+(\w+)\s+in\s+range\((.+?)\):")
#     result_lines = []
#     var_stack = []
#     rename_map = {}
#     indent_stack = []
#     range_exprs = []
#     i = 0

#     while i < len(lines):
#         line = lines[i]
#         match = loop_pattern.match(line)
#         if match:
#             indent_level = match.group(1)
#             var = match.group(2)
#             loop_range = match.group(3)
#             new_var = ["i", "j", "k", "l", "m", "n"][len(var_stack)]
#             rename_map[var] = new_var
#             var_stack.append(var)
#             range_exprs.append(loop_range.strip())
#             indent_stack.append(len(indent_level))
#             result_lines.append(f"{indent_level}for {new_var} in range({loop_range}):")
#             i += 1
#             continue

#         if indent_stack:
#             current_indent = len(line) - len(line.lstrip())
#             if current_indent > indent_stack[-1] or line.strip() == "":
#                 for orig, renamed in rename_map.items():
#                     line = re.sub(rf"\b{orig}\b", renamed, line)
#                 result_lines.append(line)
#             else:
#                 break
#         else:
#             i += 1
#         i += 1

#     outer_var = var_stack[0] if var_stack else None
#     outer_range = range_exprs[0] if range_exprs else None
#     body = dedent("\n".join(result_lines)).replace("N", "n")
#     return outer_var, outer_range, body, rename_map[outer_var] if outer_var else None, list(rename_map.values()), range_exprs

# def clean_and_fix_loop_body(lines):
#     outer_var, outer_range, body, cython_outer_var, cython_var_names, range_exprs = extract_full_loop_structure(lines)
#     body_lines = body.splitlines()

#     # 自动将 sqrt 替换为 C 库函数
#     new_body_lines = []
#     for line in body_lines:
#         line = re.sub(r"np\.sqrt\((.+?)\)", r"sqrt(\1)", line)
#         line = re.sub(r"numpy\.sqrt\((.+?)\)", r"sqrt(\1)", line)
#         line = re.sub(r"math\.sqrt\((.+?)\)", r"sqrt(\1)", line)
#         new_body_lines.append(line)
#     body_lines = new_body_lines

#     requires_reduction = any(re.search(r"\b(result|total)\s*\+=", line) for line in body_lines)
#     uses_sqrt_sum = any(re.search(r"return\s+(result|total)\s*\*\*\s*0\.5", line) for line in lines)

#     loop_body_lines = [line for line in body_lines if not line.strip().startswith("for ")]

#     dims = len(cython_var_names) if cython_var_names else 0
#     min_indent = min(len(line) - len(line.lstrip()) for line in loop_body_lines if line.strip()) if loop_body_lines else 0
#     normalized_lines = [line[min_indent:] for line in loop_body_lines]

#     if requires_reduction:
#         normalized_lines = [re.sub(r"\b(result|total)\s*\+=", "local_sums[tid] +=", line) for line in normalized_lines]

#     if dims > 1:
#         loop_product = " * ".join(range_exprs)
#         flat_body = f"for idx in prange({loop_product}, schedule=\"static\"):\n"

#         for d in range(dims):
#             div_parts = range_exprs[d+1:] if d+1 < dims else []
#             div_expr = " * ".join(div_parts) if div_parts else "1"
#             var = cython_var_names[d]
#             if div_expr == "1":
#                 flat_body += f"    {var} = idx % {range_exprs[d]}\n"
#             else:
#                 flat_body += f"    {var} = (idx // ({div_expr})) % {range_exprs[d]}\n"

#         for line in normalized_lines:
#             flat_body += f"    {line}\n"
#         body = flat_body
#     elif dims == 1:
#         var = cython_var_names[0]
#         body = f"for {var} in prange({range_exprs[0]}, schedule=\"static\"):\n"
#         for line in normalized_lines:
#             body += f"    {line}\n"
#     else:
#         body = "\n".join(lines)

#     return body.strip(), outer_range, cython_outer_var, cython_var_names, requires_reduction, uses_sqrt_sum

# def detect_list_comprehension(py_func_code):
#     matches = re.findall(r"(\w+)\s*=\s*\[(.+)\s+for\s+(\w+)\s+in\s+(\w+)\]", py_func_code)
#     if not matches:
#         matches = re.findall(r"return\s*\[(.+)\s+for\s+(\w+)\s+in\s+(\w+)\]", py_func_code)
#         if not matches:
#             return None
#         expr, loop_var, in_list = matches[0]
#         out_var = "out"
#     else:
#         out_var, expr, loop_var, in_list = matches[0]
#     loop_body = f"{out_var}[i] = {expr.replace(loop_var, f'{in_list}[i]')}"
#     return {
#         "loop_body": loop_body,
#         "out_var": out_var,
#         "in_list": in_list,
#         "is_return": 'return' in py_func_code and out_var == 'out'
#     }

# def detect_for_ifelse_assign(py_func_code):
#     lines = py_func_code.strip().splitlines()
#     for idx, line in enumerate(lines):
#         m_for = re.match(r"\s*for\s+(\w+)\s+in\s+range\((\w+)\):", line)
#         if m_for:
#             loop_var, n_var = m_for.groups()
#             if idx+1 < len(lines) and lines[idx+1].strip().startswith("if"):
#                 m_if = re.match(r"\s*if\s+(.+):", lines[idx+1])
#                 cond_expr = m_if.group(1) if m_if else None
#                 then_line = lines[idx+2].strip() if idx+2 < len(lines) else ""
#                 m_else = re.match(r"\s*else:", lines[idx+3]) if idx+3 < len(lines) else None
#                 else_line = lines[idx+4].strip() if (m_else and idx+4 < len(lines)) else None
#                 m_then = re.match(r"(\w+)\[(\w+)\]\s*=\s*(.+)", then_line)
#                 m_else2 = re.match(r"(\w+)\[(\w+)\]\s*=\s*(.+)", else_line) if else_line else None
#                 if m_if and m_then and m_else2:
#                     out_var1, idx1, then_expr = m_then.groups()
#                     out_var2, idx2, else_expr = m_else2.groups()
#                     if out_var1 == out_var2 and idx1 == idx2 == loop_var:
#                         cond_arg_match = re.fullmatch(r"cond\[" + loop_var + r"\]", cond_expr.replace(" ", ""))
#                         return {
#                             "loop_var": loop_var,
#                             "n_var": n_var,
#                             "cond_expr": cond_expr,
#                             "out_var": out_var1,
#                             "then_expr": then_expr,
#                             "else_expr": else_expr,
#                             "use_cond_arg": bool(cond_arg_match),
#                         }
#     return None

# def detect_multi_output_assign(py_func_code):
#     lines = py_func_code.strip().splitlines()
#     for idx, line in enumerate(lines):
#         m_for = re.match(r"\s*for\s+(\w+)\s+in\s+range\((\w+)\):", line)
#         if m_for:
#             loop_var, n_var = m_for.groups()
#             assign_lines = []
#             block_idx = idx + 1
#             while block_idx < len(lines):
#                 blk_line = lines[block_idx]
#                 if re.match(r"\s*$", blk_line):
#                     break
#                 m_assign = re.match(rf"\s*(\w+)\[\s*{loop_var}\s*\]\s*=\s*(.+)", blk_line)
#                 if m_assign:
#                     out_var, expr = m_assign.groups()
#                     assign_lines.append((out_var, expr.strip()))
#                 else:
#                     break
#                 block_idx += 1
#             if len(assign_lines) >= 2:
#                 return {
#                     "loop_var": loop_var,
#                     "n_var": n_var,
#                     "assigns": assign_lines,
#                 }
#     return None

# def convert_python_to_cython_omp(py_func_code: str, func_name: str = "compute") -> str:
#     header = """# cython: boundscheck=False, wraparound=False
# from cython.parallel import prange, parallel, threadid
# from libc.math cimport sqrt
# import numpy as np
# cimport numpy as np
# """

#     lines = py_func_code.strip().splitlines()
#     code = "\n".join(lines)

#     # 1. 矩阵 fill
#     arr_match = re.search(
#         r"^\s*(\w+)\s*=\s*np\.zeros\(\(\s*(\w+)\s*,\s*\2\s*\)\s*(?:,\s*dtype\s*=\s*np\.float64\s*)?\)",
#         code, re.MULTILINE
#     )
#     if arr_match:
#         arr_var, size_var = arr_match.groups()
#         assign_pattern = re.search(
#             rf"{arr_var}\s*\[\s*i\s*\]\s*\[\s*j\s*\]\s*=\s*(.+)", code
#         )
#         assign_expr = assign_pattern.group(1).strip() if assign_pattern else "i + j"

#         return header + f"""
# def {func_name}(int {size_var}, int num_threads=4):
#     cdef int idx, i, j
#     cdef np.ndarray[np.double_t, ndim=2] {arr_var} = np.zeros(({size_var}, {size_var}), dtype=np.float64)

#     with nogil, parallel(num_threads=num_threads):
#         for idx in prange({size_var}*{size_var}, schedule="static"):
#             i = (idx // {size_var}) % {size_var}
#             j = idx % {size_var}
#             {arr_var}[i, j] = {assign_expr}

#     return {arr_var}
# """

#     # 2. 列表推导式
#     list_comp = detect_list_comprehension(py_func_code)
#     if list_comp:
#         loop_body = indent(list_comp["loop_body"], " " * 12)
#         out_var = list_comp["out_var"]
#         in_list = list_comp["in_list"]
#         return_stmt = f"return {out_var}" if not list_comp["is_return"] else "return out"
#         return header + f"""
# def {func_name}(np.ndarray[np.double_t, ndim=1] {in_list}, int num_threads=4):
#     cdef int i
#     cdef np.ndarray[np.double_t, ndim=1] {out_var} = np.zeros({in_list}.shape[0], dtype=np.float64)

#     with nogil, parallel(num_threads=num_threads):
#         for i in prange({in_list}.shape[0], schedule="static"):
# {loop_body}

#     {return_stmt}
# """

#     # 2.5 多输出数组赋值（自动推断参数名）
#     multi_out = detect_multi_output_assign(py_func_code)
#     if multi_out:
#         loop_var = multi_out["loop_var"]
#         n_var = multi_out["n_var"]
#         assigns = multi_out["assigns"]
#         out_vars = [x[0] for x in assigns]

#         # 自动推断所有 input 参数名
#         input_names = set()
#         for out_var, expr in assigns:
#             for m in re.finditer(r'(\w+)\s*\[\s*%s\s*\]' % loop_var, expr):
#                 arr_name = m.group(1)
#                 if arr_name not in out_vars:
#                     input_names.add(arr_name)
#         input_names = sorted(input_names)
#         input_params = ", ".join(f"np.ndarray[np.double_t, ndim=1] {name}" for name in input_names)

#         decls = "\n    ".join(
#             [f'cdef np.ndarray[np.double_t, ndim=1] {name} = np.zeros({n_var}, dtype=np.float64)' for name in out_vars]
#         )
#         assign_lines = "\n            ".join([f"{out_var}[i] = {expr.replace(loop_var, 'i')}" for out_var, expr in assigns])
#         ret_vars = ", ".join(out_vars)
#         return header + f"""
# def {func_name}({input_params}, int {n_var}, int num_threads=4):
#     cdef int i
#     {decls}

#     with nogil, parallel(num_threads=num_threads):
#         for i in prange({n_var}, schedule="static"):
#             {assign_lines}

#     return {ret_vars}
# """

#     # 3. for+if/else 赋值
#     ifelse_pattern = detect_for_ifelse_assign(py_func_code)
#     if ifelse_pattern:
#         loop_var = ifelse_pattern["loop_var"]
#         n_var = ifelse_pattern["n_var"]
#         out_var = ifelse_pattern["out_var"]
#         cond_expr = ifelse_pattern["cond_expr"].replace(loop_var, "i")
#         then_expr = ifelse_pattern["then_expr"].replace(loop_var, "i")
#         else_expr = ifelse_pattern["else_expr"].replace(loop_var, "i")
#         then_expr = re.sub(r"np\.sqrt\((.+?)\)", r"sqrt(\1)", then_expr)
#         then_expr = re.sub(r"numpy\.sqrt\((.+?)\)", r"sqrt(\1)", then_expr)
#         then_expr = re.sub(r"math\.sqrt\((.+?)\)", r"sqrt(\1)", then_expr)
#         else_expr = re.sub(r"np\.sqrt\((.+?)\)", r"sqrt(\1)", else_expr)
#         else_expr = re.sub(r"numpy\.sqrt\((.+?)\)", r"sqrt(\1)", else_expr)
#         else_expr = re.sub(r"math\.sqrt\((.+?)\)", r"sqrt(\1)", else_expr)
#         if ifelse_pattern.get("use_cond_arg", False):
#             cython_args = f"np.ndarray[np.double_t, ndim=1] a, np.ndarray[np.int32_t, ndim=1] cond, int n, int num_threads=4"
#             cython_if = f"if cond[i]:"
#         else:
#             cython_args = f"np.ndarray[np.double_t, ndim=1] a, int n, int num_threads=4"
#             cython_if = f"if {cond_expr}:"
#         return header + f'''
# def {func_name}({cython_args}):
#     cdef int i
#     cdef np.ndarray[np.double_t, ndim=1] {out_var} = np.zeros(n, dtype=np.float64)
#     with nogil, parallel(num_threads=num_threads):
#         for i in prange(n, schedule="static"):
#             {cython_if}
#                 {out_var}[i] = {then_expr}
#             else:
#                 {out_var}[i] = {else_expr}
#     return {out_var}
# '''

#     # 4. 矩阵乘法
#     if ("A[" in code and "B[" in code) or "@" in code:
#         return header + f"""
# def {func_name}(np.ndarray[np.double_t, ndim=2] A, np.ndarray[np.double_t, ndim=2] B, int num_threads=4):
#     cdef int N = A.shape[0]
#     cdef int i, j, k
#     cdef np.ndarray[np.double_t, ndim=2] C = np.zeros((N, N), dtype=np.float64)

#     with nogil, parallel(num_threads=num_threads):
#         for i in prange(N, schedule="static"):
#             for j in range(N):
#                 for k in range(N):
#                     C[i, j] += A[i, k] * B[k, j]

#     return C
# """

#     # 5. 通用 for-loop
#     loop_body, _, _, cython_var_names, requires_reduction, uses_sqrt_sum = clean_and_fix_loop_body(lines)
#     all_loop_vars = ", ".join(cython_var_names + ["idx", "tid"] if requires_reduction else ["idx"])
#     float_decls = "x"
#     if "temp" in loop_body:
#         float_decls += ", temp"

#     if requires_reduction:
#         return_expr = "sqrt(np.sum(local_sums))" if uses_sqrt_sum else "np.sum(local_sums)"
#         indented_loop_body = indent(loop_body, " " * 8)
#         return header + f"""
# def {func_name}(int n, int num_threads=4):
#     cdef int {all_loop_vars}
#     cdef double {float_decls}
#     cdef np.ndarray[np.double_t, ndim=1] local_sums = np.zeros(num_threads, dtype=np.float64)

#     with nogil, parallel(num_threads=num_threads):
#         tid = threadid()
# {indented_loop_body}

#     return {return_expr}
# """
#     else:
#         indented_loop_body = indent(loop_body, " " * 4)
#         return header + f"""
# def {func_name}(int n, int num_threads=4):
#     cdef int {all_loop_vars}
#     cdef double {float_decls}
# {indented_loop_body}
#     return 0.0
# """

# def generate_pyx_and_setup(py_func_code: str, module_name="compute", output_dir="generated"):
#     os.makedirs(output_dir, exist_ok=True)
#     pyx_code = convert_python_to_cython_omp(py_func_code, func_name=module_name)
#     pyx_path = os.path.join(output_dir, f"{module_name}.pyx")
#     with open(pyx_path, "w", encoding="utf-8") as f:
#         f.write(pyx_code)

#     setup_code = f"""
# from setuptools import setup
# from setuptools.extension import Extension
# from Cython.Build import cythonize
# import numpy as np
# import sys

# compile_args = ["/openmp"] if sys.platform == "win32" else ["-O3", "-fopenmp"]
# link_args = ["/openmp"] if sys.platform == "win32" else ["-fopenmp"]

# ext_modules = [
#     Extension(
#         name="{module_name}",
#         sources=["{module_name}.pyx"],
#         include_dirs=[np.get_include()],
#         extra_compile_args=compile_args,
#         extra_link_args=link_args,
#         language="c"
#     )
# ]

# setup(
#     name="{module_name}",
#     ext_modules=cythonize(ext_modules, language_level=3),
# )
# """
#     setup_path = os.path.join(output_dir, "setup.py")
#     with open(setup_path, "w", encoding="utf-8") as f:
#         f.write(setup_code)

#     print(f"✅ 生成完成: {pyx_path}")
#     print(f"✅ 生成完成: {setup_path}")

import os
import re
from textwrap import dedent, indent

def extract_full_loop_structure(lines):
    loop_pattern = re.compile(r"(\s*)for\s+(\w+)\s+in\s+range\((.+?)\):")
    result_lines = []
    var_stack = []
    rename_map = {}
    indent_stack = []
    range_exprs = []
    i = 0

    while i < len(lines):
        line = lines[i]
        match = loop_pattern.match(line)
        if match:
            indent_level = match.group(1)
            var = match.group(2)
            loop_range = match.group(3)
            new_var = ["i", "j", "k", "l", "m", "n"][len(var_stack)]
            rename_map[var] = new_var
            var_stack.append(var)
            range_exprs.append(loop_range.strip())
            indent_stack.append(len(indent_level))
            result_lines.append(f"{indent_level}for {new_var} in range({loop_range}):")
            i += 1
            continue

        if indent_stack:
            current_indent = len(line) - len(line.lstrip())
            if current_indent > indent_stack[-1] or line.strip() == "":
                for orig, renamed in rename_map.items():
                    line = re.sub(rf"\b{orig}\b", renamed, line)
                result_lines.append(line)
            else:
                break
        else:
            i += 1
        i += 1

    outer_var = var_stack[0] if var_stack else None
    outer_range = range_exprs[0] if range_exprs else None
    body = dedent("\n".join(result_lines)).replace("N", "n")
    return outer_var, outer_range, body, rename_map[outer_var] if outer_var else None, list(rename_map.values()), range_exprs

def clean_and_fix_loop_body(lines):
    outer_var, outer_range, body, cython_outer_var, cython_var_names, range_exprs = extract_full_loop_structure(lines)
    body_lines = body.splitlines()

    
    new_body_lines = []
    for line in body_lines:
        line = re.sub(r"np\.sqrt\((.+?)\)", r"sqrt(\1)", line)
        line = re.sub(r"numpy\.sqrt\((.+?)\)", r"sqrt(\1)", line)
        line = re.sub(r"math\.sqrt\((.+?)\)", r"sqrt(\1)", line)
        new_body_lines.append(line)
    body_lines = new_body_lines

    requires_reduction = any(re.search(r"\b(result|total)\s*\+=", line) for line in body_lines)
    uses_sqrt_sum = any(re.search(r"return\s+(result|total)\s*\*\*\s*0\.5", line) for line in lines)

    loop_body_lines = [line for line in body_lines if not line.strip().startswith("for ")]

    dims = len(cython_var_names) if cython_var_names else 0
    min_indent = min(len(line) - len(line.lstrip()) for line in loop_body_lines if line.strip()) if loop_body_lines else 0
    normalized_lines = [line[min_indent:] for line in loop_body_lines]

    if requires_reduction:
        normalized_lines = [re.sub(r"\b(result|total)\s*\+=", "local_sums[tid] +=", line) for line in normalized_lines]

    if dims > 1:
        loop_product = " * ".join(range_exprs)
        flat_body = f"for idx in prange({loop_product}, schedule=\"static\"):\n"

        for d in range(dims):
            div_parts = range_exprs[d+1:] if d+1 < dims else []
            div_expr = " * ".join(div_parts) if div_parts else "1"
            var = cython_var_names[d]
            if div_expr == "1":
                flat_body += f"    {var} = idx % {range_exprs[d]}\n"
            else:
                flat_body += f"    {var} = (idx // ({div_expr})) % {range_exprs[d]}\n"

        for line in normalized_lines:
            flat_body += f"    {line}\n"
        body = flat_body
    elif dims == 1:
        var = cython_var_names[0]
        body = f"for {var} in prange({range_exprs[0]}, schedule=\"static\"):\n"
        for line in normalized_lines:
            body += f"    {line}\n"
    else:
        body = "\n".join(lines)

    return body.strip(), outer_range, cython_outer_var, cython_var_names, requires_reduction, uses_sqrt_sum

def detect_list_comprehension(py_func_code):
    matches = re.findall(r"(\w+)\s*=\s*\[(.+)\s+for\s+(\w+)\s+in\s+(\w+)\]", py_func_code)
    if not matches:
        matches = re.findall(r"return\s*\[(.+)\s+for\s+(\w+)\s+in\s+(\w+)\]", py_func_code)
        if not matches:
            return None
        expr, loop_var, in_list = matches[0]
        out_var = "out"
    else:
        out_var, expr, loop_var, in_list = matches[0]
    loop_body = f"{out_var}[i] = {expr.replace(loop_var, f'{in_list}[i]')}"
    return {
        "loop_body": loop_body,
        "out_var": out_var,
        "in_list": in_list,
        "is_return": 'return' in py_func_code and out_var == 'out'
    }

def detect_for_ifelse_assign(py_func_code):
    lines = py_func_code.strip().splitlines()
    for idx, line in enumerate(lines):
        m_for = re.match(r"\s*for\s+(\w+)\s+in\s+range\((\w+)\):", line)
        if m_for:
            loop_var, n_var = m_for.groups()
            if idx+1 < len(lines) and lines[idx+1].strip().startswith("if"):
                m_if = re.match(r"\s*if\s+(.+):", lines[idx+1])
                cond_expr = m_if.group(1) if m_if else None
                then_line = lines[idx+2].strip() if idx+2 < len(lines) else ""
                m_else = re.match(r"\s*else:", lines[idx+3]) if idx+3 < len(lines) else None
                else_line = lines[idx+4].strip() if (m_else and idx+4 < len(lines)) else None
                m_then = re.match(r"(\w+)\[(\w+)\]\s*=\s*(.+)", then_line)
                m_else2 = re.match(r"(\w+)\[(\w+)\]\s*=\s*(.+)", else_line) if else_line else None
                if m_if and m_then and m_else2:
                    out_var1, idx1, then_expr = m_then.groups()
                    out_var2, idx2, else_expr = m_else2.groups()
                    if out_var1 == out_var2 and idx1 == idx2 == loop_var:
                        cond_arg_match = re.fullmatch(r"cond\[" + loop_var + r"\]", cond_expr.replace(" ", ""))
                        return {
                            "loop_var": loop_var,
                            "n_var": n_var,
                            "cond_expr": cond_expr,
                            "out_var": out_var1,
                            "then_expr": then_expr,
                            "else_expr": else_expr,
                            "use_cond_arg": bool(cond_arg_match),
                        }
    return None

def detect_multi_output_assign(py_func_code):
    lines = py_func_code.strip().splitlines()
    for idx, line in enumerate(lines):
        m_for = re.match(r"\s*for\s+(\w+)\s+in\s+range\((\w+)\):", line)
        if m_for:
            loop_var, n_var = m_for.groups()
            assign_lines = []
            block_idx = idx + 1
            while block_idx < len(lines):
                blk_line = lines[block_idx]
                if re.match(r"\s*$", blk_line):
                    break
                m_assign = re.match(rf"\s*(\w+)\[\s*{loop_var}\s*\]\s*=\s*(.+)", blk_line)
                if m_assign:
                    out_var, expr = m_assign.groups()
                    assign_lines.append((out_var, expr.strip()))
                else:
                    break
                block_idx += 1
            if len(assign_lines) >= 2:
                return {
                    "loop_var": loop_var,
                    "n_var": n_var,
                    "assigns": assign_lines,
                }
    return None

def convert_python_to_cython_omp(py_func_code: str, func_name: str = "compute") -> str:
    header = """# cython: boundscheck=False, wraparound=False
from cython.parallel import prange, parallel, threadid
from libc.math cimport sqrt
import numpy as np
cimport numpy as np
"""

    lines = py_func_code.strip().splitlines()
    code = "\n".join(lines)

    # 1. 矩阵 fill
    arr_match = re.search(
        r"^\s*(\w+)\s*=\s*np\.zeros\(\(\s*(\w+)\s*,\s*\2\s*\)\s*(?:,\s*dtype\s*=\s*np\.float64\s*)?\)",
        code, re.MULTILINE
    )
    if arr_match:
        arr_var, size_var = arr_match.groups()
        assign_pattern = re.search(
            rf"{arr_var}\s*\[\s*i\s*\]\s*\[\s*j\s*\]\s*=\s*(.+)", code
        )
        assign_expr = assign_pattern.group(1).strip() if assign_pattern else "i + j"

        return header + f"""
def {func_name}(int {size_var}, int num_threads=4):
    cdef int idx, i, j
    cdef np.ndarray[np.double_t, ndim=2] {arr_var} = np.zeros(({size_var}, {size_var}), dtype=np.float64)

    with nogil, parallel(num_threads=num_threads):
        for idx in prange({size_var}*{size_var}, schedule="static"):
            i = (idx // {size_var}) % {size_var}
            j = idx % {size_var}
            {arr_var}[i, j] = {assign_expr}

    return {arr_var}
"""

    # 2. 列表推导式
    list_comp = detect_list_comprehension(py_func_code)
    if list_comp:
        loop_body = indent(list_comp["loop_body"], " " * 12)
        out_var = list_comp["out_var"]
        in_list = list_comp["in_list"]
        return_stmt = f"return {out_var}" if not list_comp["is_return"] else "return out"
        return header + f"""
def {func_name}(np.ndarray[np.double_t, ndim=1] {in_list}, int num_threads=4):
    cdef int i
    cdef np.ndarray[np.double_t, ndim=1] {out_var} = np.zeros({in_list}.shape[0], dtype=np.float64)

    with nogil, parallel(num_threads=num_threads):
        for i in prange({in_list}.shape[0], schedule="static"):
{loop_body}

    {return_stmt}
"""

    # 2.5 多输出数组赋值（自动推断参数名）
    multi_out = detect_multi_output_assign(py_func_code)
    if multi_out:
        loop_var = multi_out["loop_var"]
        n_var = multi_out["n_var"]
        assigns = multi_out["assigns"]
        out_vars = [x[0] for x in assigns]

        # 自动推断所有 input 参数名
        input_names = set()
        for out_var, expr in assigns:
            for m in re.finditer(r'(\w+)\s*\[\s*%s\s*\]' % loop_var, expr):
                arr_name = m.group(1)
                if arr_name not in out_vars:
                    input_names.add(arr_name)
        input_names = sorted(input_names)
        input_params = ", ".join(f"np.ndarray[np.double_t, ndim=1] {name}" for name in input_names)

        decls = "\n    ".join(
            [f'cdef np.ndarray[np.double_t, ndim=1] {name} = np.zeros({n_var}, dtype=np.float64)' for name in out_vars]
        )
        assign_lines = "\n            ".join([f"{out_var}[i] = {expr.replace(loop_var, 'i')}" for out_var, expr in assigns])
        ret_vars = ", ".join(out_vars)
        return header + f"""
def {func_name}({input_params}, int {n_var}, int num_threads=4):
    cdef int i
    {decls}

    with nogil, parallel(num_threads=num_threads):
        for i in prange({n_var}, schedule="static"):
            {assign_lines}

    return {ret_vars}
"""

    # 3. for+if/else 赋值
    ifelse_pattern = detect_for_ifelse_assign(py_func_code)
    if ifelse_pattern:
        loop_var = ifelse_pattern["loop_var"]
        n_var = ifelse_pattern["n_var"]
        out_var = ifelse_pattern["out_var"]
        cond_expr = ifelse_pattern["cond_expr"].replace(loop_var, "i")
        then_expr = ifelse_pattern["then_expr"].replace(loop_var, "i")
        else_expr = ifelse_pattern["else_expr"].replace(loop_var, "i")
        then_expr = re.sub(r"np\.sqrt\((.+?)\)", r"sqrt(\1)", then_expr)
        then_expr = re.sub(r"numpy\.sqrt\((.+?)\)", r"sqrt(\1)", then_expr)
        then_expr = re.sub(r"math\.sqrt\((.+?)\)", r"sqrt(\1)", then_expr)
        else_expr = re.sub(r"np\.sqrt\((.+?)\)", r"sqrt(\1)", else_expr)
        else_expr = re.sub(r"numpy\.sqrt\((.+?)\)", r"sqrt(\1)", else_expr)
        else_expr = re.sub(r"math\.sqrt\((.+?)\)", r"sqrt(\1)", else_expr)
        if ifelse_pattern.get("use_cond_arg", False):
            cython_args = f"np.ndarray[np.double_t, ndim=1] a, np.ndarray[np.int32_t, ndim=1] cond, int n, int num_threads=4"
            cython_if = f"if cond[i]:"
        else:
            cython_args = f"np.ndarray[np.double_t, ndim=1] a, int n, int num_threads=4"
            cython_if = f"if {cond_expr}:"
        return header + f'''
def {func_name}({cython_args}):
    cdef int i
    cdef np.ndarray[np.double_t, ndim=1] {out_var} = np.zeros(n, dtype=np.float64)
    with nogil, parallel(num_threads=num_threads):
        for i in prange(n, schedule="static"):
            {cython_if}
                {out_var}[i] = {then_expr}
            else:
                {out_var}[i] = {else_expr}
    return {out_var}
'''

    # 4. 矩阵乘法
    if ("A[" in code and "B[" in code) or "@" in code:
        return header + f"""
def {func_name}(np.ndarray[np.double_t, ndim=2] A, np.ndarray[np.double_t, ndim=2] B, int num_threads=4):
    cdef int N = A.shape[0]
    cdef int i, j, k
    cdef np.ndarray[np.double_t, ndim=2] C = np.zeros((N, N), dtype=np.float64)

    with nogil, parallel(num_threads=num_threads):
        for i in prange(N, schedule="static"):
            for j in range(N):
                for k in range(N):
                    C[i, j] += A[i, k] * B[k, j]

    return C
"""

    # 5. 通用 for-loop
    loop_body, _, _, cython_var_names, requires_reduction, uses_sqrt_sum = clean_and_fix_loop_body(lines)
    all_loop_vars = ", ".join(cython_var_names + ["idx", "tid"] if requires_reduction else ["idx"])
    float_decls = "x"
    if "temp" in loop_body:
        float_decls += ", temp"

    if requires_reduction:
        return_expr = "sqrt(np.sum(local_sums))" if uses_sqrt_sum else "np.sum(local_sums)"
        indented_loop_body = indent(loop_body, " " * 8)
        return header + f"""
def {func_name}(int n, int num_threads=4):
    cdef int {all_loop_vars}
    cdef double {float_decls}
    cdef np.ndarray[np.double_t, ndim=1] local_sums = np.zeros(num_threads, dtype=np.float64)

    with nogil, parallel(num_threads=num_threads):
        tid = threadid()
{indented_loop_body}

    return {return_expr}
"""
    else:
        indented_loop_body = indent(loop_body, " " * 4)
        return header + f"""
def {func_name}(int n, int num_threads=4):
    cdef int {all_loop_vars}
    cdef double {float_decls}
{indented_loop_body}
    return 0.0
"""

def generate_pyx_and_setup(py_func_code: str, module_name="compute", output_dir="generated"):
    os.makedirs(output_dir, exist_ok=True)
    pyx_code = convert_python_to_cython_omp(py_func_code, func_name=module_name)
    pyx_path = os.path.join(output_dir, f"{module_name}.pyx")
    with open(pyx_path, "w", encoding="utf-8") as f:
        f.write(pyx_code)

    setup_code = f"""
from setuptools import setup
from setuptools.extension import Extension
from Cython.Build import cythonize
import numpy as np
import sys

compile_args = ["/openmp"] if sys.platform == "win32" else ["-O3", "-fopenmp"]
link_args = ["/openmp"] if sys.platform == "win32" else ["-fopenmp"]

ext_modules = [
    Extension(
        name="{module_name}",
        sources=["{module_name}.pyx"],
        include_dirs=[np.get_include()],
        extra_compile_args=compile_args,
        extra_link_args=link_args,
        language="c"
    )
]

setup(
    name="{module_name}",
    ext_modules=cythonize(ext_modules, language_level=3),
)
"""
    setup_path = os.path.join(output_dir, "setup.py")
    with open(setup_path, "w", encoding="utf-8") as f:
        f.write(setup_code)

    print(f"✅ 生成完成: {pyx_path}")
    print(f"✅ 生成完成: {setup_path}")