# import os
# from textwrap import indent, dedent

# def clean_and_fix_loop_body(lines):
#     """Extract and normalize for-loop body"""
#     inside_loop = False
#     loop_lines = []
#     for line in lines:
#         if "for i in range" in line:
#             inside_loop = True
#             continue
#         if inside_loop:
#             if line.strip().startswith("return"):
#                 continue  # Remove misplaced return
#             if line.strip() == "":
#                 continue  # Skip blank
#             if line.startswith(" ") or line.startswith("\t"):
#                 loop_lines.append(line)
#             else:
#                 break  # End of loop body

#     # 清除多余缩进
#     loop_body = dedent("\n".join(loop_lines))

#     # 替换变量
#     loop_body = loop_body.replace("PI +=", "local_sums[tid] +=")
#     loop_body = loop_body.replace("pi +=", "local_sums[tid] +=")
#     loop_body = loop_body.replace("* w", "")  # 移除重复乘 w
#     loop_body = loop_body.replace("/ n", "")  # 避免多除 n
#     loop_body = loop_body.replace("total +=", "local_sums[tid] +=")
#     loop_body = loop_body.replace("** 2", "* (i * 0.001)")  # 或做进一步展开


#     # 替换 x = (i + 0.5) * w → x = (i + 0.5) / n
#     loop_body = loop_body.replace("(i + 0.5) * w", "(i + 0.5) / n")

#     return indent(loop_body.strip(), " " * 12)

# import re
# from textwrap import dedent, indent

# def clean_and_fix_loop_body(lines):
#     """提取 for-loop 并转为 Cython 中的可用结构"""
#     inside_loop = False
#     loop_lines = []
#     for line in lines:
#         if re.match(r"\s*for\s+\w+\s+in\s+range", line):
#             inside_loop = True
#             continue
#         if inside_loop:
#             if line.strip().startswith("return"):
#                 continue
#             if line.strip() == "":
#                 continue
#             if line.startswith(" ") or line.startswith("\t"):
#                 loop_lines.append(line)
#             else:
#                 break

#     loop_body = dedent("\n".join(loop_lines))

#     # ✅ 统一所有形如 `XXX += ...` 为 local_sums[tid] += ...
#     # loop_body = re.sub(r"\b(?:pi|PI|total)\s*\+=", "local_sums[tid] +=", loop_body)
#     loop_body = re.sub(r"\b(?:pi|PI|total|s)\s*\+=", "local_sums[tid] +=", loop_body)
#     loop_body = re.sub(r"\bidx\b", "i", loop_body)

#     # ✅ 替换 π 特有结构
#     loop_body = loop_body.replace("(i + 0.5) * w", "(i + 0.5) / n")

#     # ✅ 智能替换 (expr)**2 为 temp*temp（保留通用性）
#     match = re.search(r"\(([^)]+)\)\s*\*\*\s*2", loop_body)
#     if match:
#         expr = match.group(1)
#         loop_body = loop_body.replace(f"({expr}) ** 2", "temp * temp")
#         loop_body = f"temp = {expr}\n" + loop_body
    
#     loop_body = re.sub(r"\(\s*(i \+ 1)\s*\)\s*\*\*\s*0.5", r"sqrt(\1.0)", loop_body)

#     return indent(loop_body.strip(), " " * 12)
    
import re
import os
from textwrap import dedent, indent

def clean_and_fix_loop_body(lines):
    """通用提取 for-loop 并转为 Cython 中的结构"""
    inside_loop = False
    loop_lines = []
    loop_var = "i"  # 默认

    for line in lines:
        if re.match(r"\s*for\s+(\w+)\s+in\s+range", line):
            inside_loop = True
            loop_var = re.findall(r"\s*for\s+(\w+)\s+in\s+range", line)[0]
            continue
        if inside_loop:
            if line.strip().startswith("return") or line.strip() == "":
                continue
            if line.startswith(" ") or line.startswith("\t"):
                loop_lines.append(line)
            else:
                break

    loop_body = dedent("\n".join(loop_lines))

    # 🔁 替换 loop 变量为统一变量 i
    loop_body = re.sub(rf"\b{loop_var}\b", "i", loop_body)

    # 🧠 自动识别用于累加的变量（如 s, total, pi）
    match_acc = re.search(r"\b(\w+)\s*\+=", loop_body)
    acc_var = match_acc.group(1) if match_acc else None
    if acc_var:
        loop_body = re.sub(rf"\b{acc_var}\s*\+=", "local_sums[tid] +=", loop_body)

    # ✅ 替换 (expr) ** 2 → temp * temp
    match_pow2 = re.search(r"\(([^()]+)\)\s*\*\*\s*2", loop_body)
    if match_pow2:
        expr = match_pow2.group(1)
        loop_body = loop_body.replace(f"({expr}) ** 2", "temp * temp")
        loop_body = f"temp = {expr}\n" + loop_body

    # ✅ 替换 (expr) ** 0.5 → sqrt(expr)
    loop_body = re.sub(r"\(\s*([^)]+?)\s*\)\s*\*\*\s*0\.5", r"sqrt(\1)", loop_body)

    print("🔎 生成的循环体：")
    print(loop_body)
    return indent(loop_body.strip(), " " * 8)


def convert_python_to_cython_omp(py_func_code: str, func_name: str = "compute_pi") -> str:
    header = """\
# cython: boundscheck=False, wraparound=False
from cython.parallel import prange, threadid, parallel
from libc.math cimport sqrt
import numpy as np
cimport numpy as np
"""

    lines = py_func_code.strip().splitlines()
    loop_body = clean_and_fix_loop_body(lines)
    if not loop_body.strip():
        loop_body = "        pass"


    # # ✅ 自动检测是否有 val = ... 并注入类型声明
    # extra_vars = ""
    # if re.search(r"\bval\s*=", loop_body):
    #     extra_vars += ", val"
    # if re.search(r"\btemp\s*=", loop_body) and "temp" not in extra_vars:
    #     extra_vars += ", temp"
    # ✅ 自动收集所有形如 `xxx = ...` 的变量
    declared_vars = re.findall(r"\b(\w+)\s*=", loop_body)

    declared_vars = set(declared_vars) - {"i", "tid", "x"}

    extra_vars = ", ".join(sorted(declared_vars))
    extra_vars = f", {extra_vars}" if extra_vars else ""


    cython_func_template = f"""\
def {{func_name}}(int n):
    cdef int num_threads = 4
    cdef np.ndarray[np.double_t, ndim=1] local_sums = np.zeros(num_threads, dtype=np.float64)

    cdef int i, tid
    cdef double x{extra_vars}

    with nogil, parallel(num_threads=num_threads):
        tid = threadid()
        for i in prange(n, schedule="static"):
{{loop_body}}

    return local_sums.sum() ** 0.5
"""

    return header + "\n" + cython_func_template.format(
        func_name=func_name,
        loop_body=loop_body
    )


def generate_pyx_and_setup(py_func_code: str, module_name="compute_pi", output_dir="generated"):
    os.makedirs(output_dir, exist_ok=True)

    pyx_code = convert_python_to_cython_omp(py_func_code, func_name=module_name)
    pyx_path = os.path.join(output_dir, f"{module_name}.pyx")
    with open(pyx_path, "w", encoding="utf-8") as f:
        f.write(pyx_code)

    setup_code = f"""\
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

    print(f"✅ 已生成: {pyx_path}")
    print(f"✅ 已生成: {setup_path}")
