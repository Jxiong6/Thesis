# import matplotlib
# matplotlib.use('Agg')

# from flask import Flask, request, jsonify
# from flask_cors import CORS
# import nbformat
# import tempfile
# import os
# import re
# import sys
# import importlib.util
# import uuid
# import traceback
# import inspect
# import numpy as np
# import subprocess

# # 添加 PyPar 模块路径
# sys.path.insert(0, os.path.join(os.path.dirname(__file__), "PyPar"))
# from pypar.utils.DynamicParallelizer import DynamicParallelizer
# from generate_cython_openmp_files import generate_pyx_and_setup

# app = Flask(__name__)
# CORS(app)

# @app.route("/analyze-upload", methods=["POST"])
# def analyze_uploaded_ipynb():
#     file = request.files.get("file")
#     if not file or not file.filename.endswith(".ipynb"):
#         return jsonify({"error": "请上传 .ipynb 文件"}), 400

#     with tempfile.NamedTemporaryFile(delete=False, suffix=".ipynb") as tmp:
#         file.save(tmp.name)
#         notebook_path = tmp.name

#     try:
#         results = analyze_notebook_by_module_import(notebook_path)
#         return jsonify(results)
#     except Exception as e:
#         traceback.print_exc()
#         return jsonify({"error": f"分析失败：{str(e)}"}), 500
#     finally:
#         os.unlink(notebook_path)

# def analyze_notebook_by_module_import(notebook_path):
#     nb = nbformat.read(notebook_path, as_version=4)

#     cell_map = {}
#     cell_code_map = {}
#     cell_func_map = {}
#     ordered_cell_ids = []

#     for i, cell in enumerate(nb.cells):
#         cell_id = f"Cell_{i}"
#         if cell.cell_type != "code":
#             continue
#         ordered_cell_ids.append(cell_id)
#         cell_code = cell.source.strip()
#         cell_code_map[cell_id] = cell_code
#         found_func = False
#         for line in cell_code.splitlines():
#             match = re.match(r"def\s+(\w+)\s*\(", line)
#             if match:
#                 func_name = match.group(1)
#                 cell_map[func_name] = i
#                 cell_func_map[cell_id] = func_name
#                 found_func = True
#         if not found_func:
#             cell_func_map[cell_id] = None

#     full_module_code = "\n\n".join([f"# {cid}\n{cell_code_map[cid]}" for cid in ordered_cell_ids])
#     unique_name = f"notebook_module_{uuid.uuid4().hex[:8]}"
#     module_path = os.path.join(tempfile.gettempdir(), unique_name + ".py")
#     with open(module_path, "w", encoding="utf-8") as f:
#         f.write(full_module_code)

#     try:
#         spec = importlib.util.spec_from_file_location(unique_name, module_path)
#         module = importlib.util.module_from_spec(spec)
#         sys.modules[unique_name] = module
#         spec.loader.exec_module(module)
#     except Exception as e:
#         traceback.print_exc()
#         raise RuntimeError(f"模块执行失败：{e}")
#     finally:
#         if unique_name in sys.modules:
#             del sys.modules[unique_name]

#     results = []
#     parallel_code_blocks = []
#     non_parallel_code_blocks = []
#     handled_cells = set()

#     for name in dir(module):
#         obj = getattr(module, name)
#         if callable(obj) and hasattr(obj, "__code__") and not name.startswith("__"):
#             cell_idx = cell_map.get(name, "?")
#             cell_id = f"Cell_{cell_idx}"
#             func_result = {
#                 "function": name,
#                 "cell_index": cell_idx,
#                 "parallelizable": False,
#                 "details": []
#             }
#             try:
#                 try:
#                     signature = inspect.signature(obj)
#                     param_count = len(signature.parameters)

#                     if param_count == 0:
#                         code_to_run = f"{name}()"
#                     elif param_count == 1:
#                         code_to_run = f"{name}(np.array([1, 2, 3, 4, 5], dtype=np.float64))"
#                     elif param_count == 2:
#                         code_to_run = f"{name}(np.ones((4, 4), dtype=np.float64), np.ones((4, 4), dtype=np.float64))"
#                     else:
#                         raise RuntimeError(f"❌ 函数 {name} 参数过多，暂不支持自动构造调用")
#                 except Exception as e:
#                     print(f"❌ 签名分析失败: {e}")
#                     code_to_run = f"{name}()"

#                 parallelizer = DynamicParallelizer(
#                     code=code_to_run,
#                     glbs={**module.__dict__, "np": np},
#                     lcls={**module.__dict__, "np": np}
#                 )

#                 if not parallelizer.parallelizables:
#                     results.append(func_result)
#                     non_parallel_code_blocks.append(f"# {cell_id}\n{cell_code_map[cell_id]}\n")
#                     handled_cells.add(cell_id)
#                     continue

#                 func_result["parallelizable"] = True
#                 for idx, (score, node, _) in enumerate(parallelizer.parallelizables):
#                     try:
#                         score_val = float(score)
#                     except:
#                         score_val = str(score)
#                     func_result["details"].append({
#                         "index": idx,
#                         "score": score_val,
#                         "code": str(node).strip()
#                     })

#                 parallel_code_blocks.append(f"# {cell_id}\n{cell_code_map[cell_id]}\n")
#                 handled_cells.add(cell_id)

#             except Exception as e:
#                 func_result["error"] = f"分析错误: {str(e)}"
#                 traceback.print_exc()
#                 non_parallel_code_blocks.append(f"# {cell_id}\n{cell_code_map[cell_id]}\n")
#                 handled_cells.add(cell_id)

#             results.append(func_result)

#     for cid in ordered_cell_ids:
#         if cid not in handled_cells:
#             non_parallel_code_blocks.append(f"# {cid}\n{cell_code_map[cid]}\n")

#     os.unlink(module_path)
#     return {
#         "results": results,
#         "parallel_full_code": parallel_code_blocks,
#         "non_parallel_full_code": non_parallel_code_blocks
#     }

# @app.route("/download-code", methods=["POST"])
# def download_code():
#     data = request.json
#     code_type = data.get("code_type")
#     code_blocks = data.get("code_blocks")

#     if not code_blocks or code_type not in ["parallel", "non_parallel"]:
#         return jsonify({"error": "无效的请求参数"}), 400

#     try:
#         def extract_cell_number(code_block):
#             match = re.search(r"#\s*Cell_(\d+)", code_block)
#             return int(match.group(1)) if match else float('inf')

#         sorted_code_blocks = sorted(code_blocks, key=extract_cell_number)

#         nb = nbformat.v4.new_notebook()
#         nb.cells = [nbformat.v4.new_code_cell(code) for code in sorted_code_blocks]

#         temp_path = os.path.join(tempfile.gettempdir(), f"{code_type}_{uuid.uuid4().hex[:8]}.ipynb")
#         with open(temp_path, "w", encoding="utf-8") as f:
#             nbformat.write(nb, f)

#         with open(temp_path, "rb") as f:
#             content = f.read()

#         os.unlink(temp_path)

#         return (
#             content,
#             200,
#             {
#                 "Content-Type": "application/octet-stream",
#                 "Content-Disposition": f"attachment; filename={code_type}_code.ipynb"
#             },
#         )
#     except Exception as e:
#         traceback.print_exc()
#         return jsonify({"error": f"生成下载失败: {str(e)}"}), 500

# @app.route("/cythonize-container", methods=["POST"])
# def cythonize_and_containerize():
#     try:
#         data = request.json
#         code = data.get("code")
#         func_name = data.get("func_name", "accelerated_func")
#         if not code:
#             return jsonify({"error": "缺少代码参数"}), 400

#         build_dir = os.path.join(tempfile.gettempdir(), f"cython_docker_{uuid.uuid4().hex[:8]}")
#         os.makedirs(build_dir, exist_ok=True)

#         generate_pyx_and_setup(code, module_name=func_name, output_dir=build_dir)

#         call_line = f"result = {func_name}(np.array([1, 2, 3, 4, 5], dtype=np.float64))"

#         with open(os.path.join(build_dir, "main.py"), "w", encoding="utf-8") as f:
#             f.write(f"""
# import numpy as np
# from {func_name} import {func_name}

# if __name__ == "__main__":
#     print("🚀 执行加速函数 `{func_name}`...")
#     try:
#         {call_line}
#         print("✅ 运行成功，结果如下：")
#         print(result)
#     except Exception as e:
#         print("❌ 执行失败：", str(e))
# """)

#         with open(os.path.join(build_dir, "Dockerfile"), "w", encoding="utf-8") as f:
#             f.write(f"""
# FROM python:3.10-slim

# WORKDIR /app

# RUN apt-get update && \\
#     apt-get install -y gcc g++ libopenblas-dev && \\
#     pip install cython numpy

# COPY . .

# RUN python setup.py build_ext --inplace

# CMD ["python", "main.py"]
# """)

#         image_tag = f"cythonized_{uuid.uuid4().hex[:6]}"
#         subprocess.run(["docker", "build", "-t", image_tag, "."], cwd=build_dir, check=True)

#         return jsonify({
#             "status": "ok",
#             "message": f"镜像已构建 ✅，镜像名: {image_tag}\n使用命令运行：docker run {image_tag}"
#         })

#     except subprocess.CalledProcessError as e:
#         return jsonify({"error": f"Docker 构建失败：{e}"}), 500
#     except Exception as e:
#         traceback.print_exc()
#         return jsonify({"error": f"容器构建失败: {str(e)}"}), 500

# if __name__ == "__main__":
#     app.run(debug=True)



# import matplotlib
# matplotlib.use('Agg')

# from flask import Flask, request, jsonify
# from flask_cors import CORS
# import nbformat
# import tempfile
# import os
# import re
# import sys
# import importlib.util
# import uuid
# import traceback
# import inspect
# import numpy as np
# import subprocess

# # 添加 PyPar 模块路径
# sys.path.insert(0, os.path.join(os.path.dirname(__file__), "PyPar"))
# from pypar.utils.DynamicParallelizer import DynamicParallelizer
# from generate_cython_openmp_files import generate_pyx_and_setup

# app = Flask(__name__)
# CORS(app)

# @app.route("/analyze-upload", methods=["POST"])
# def analyze_uploaded_ipynb():
#     file = request.files.get("file")
#     if not file or not file.filename.endswith(".ipynb"):
#         return jsonify({"error": "请上传 .ipynb 文件"}), 400

#     with tempfile.NamedTemporaryFile(delete=False, suffix=".ipynb") as tmp:
#         file.save(tmp.name)
#         notebook_path = tmp.name

#     try:
#         results = analyze_notebook_by_module_import(notebook_path)
#         return jsonify(results)
#     except Exception as e:
#         traceback.print_exc()
#         return jsonify({"error": f"分析失败：{str(e)}"}), 500
#     finally:
#         os.unlink(notebook_path)

# def analyze_notebook_by_module_import(notebook_path):
#     import random

#     nb = nbformat.read(notebook_path, as_version=4)

#     cell_code_map = {}
#     ordered_cell_ids = []

#     for i, cell in enumerate(nb.cells):
#         if cell.cell_type != "code":
#             continue
#         cell_id = f"Cell_{i}"
#         ordered_cell_ids.append(cell_id)
#         cell_code_map[cell_id] = cell.source.strip()

#     # 合并代码生成模块
#     full_module_code = "\n\n".join([f"# {cid}\n{cell_code_map[cid]}" for cid in ordered_cell_ids])
#     unique_name = f"notebook_module_{uuid.uuid4().hex[:8]}"
#     module_path = os.path.join(tempfile.gettempdir(), unique_name + ".py")
#     with open(module_path, "w", encoding="utf-8") as f:
#         f.write(full_module_code)

#     try:
#         spec = importlib.util.spec_from_file_location(unique_name, module_path)
#         module = importlib.util.module_from_spec(spec)
#         sys.modules[unique_name] = module
#         spec.loader.exec_module(module)
#     except Exception as e:
#         traceback.print_exc()
#         raise RuntimeError(f"模块执行失败：{e}")
#     finally:
#         if unique_name in sys.modules:
#             del sys.modules[unique_name]

#     results = []
#     parallel_code_blocks = []
#     non_parallel_code_blocks = []
#     handled_cells = set()

#     functions = [name for name in dir(module) if callable(getattr(module, name)) and not name.startswith("__")]
#     priority_keywords = ['loop', 'parallel', 'test', 'nested']
#     functions_sorted = sorted(functions, key=lambda x: any(k in x.lower() for k in priority_keywords), reverse=True)

#     for name in functions_sorted:
#         func_result = {
#             "function": name,
#             "parallelizable": False,
#             "details": [],
#             "loop_count": 0,
#             "comp_count": 0,
#             "total_parallelizable": 0,
#             "cell_index": "?",
#             "code": ""  # 添加 code 字段
#         }
#         try:
#             obj = getattr(module, name)
#             sig = inspect.signature(obj)
#             params = list(sig.parameters.items())
#             test_args = []

#             for param_name, param in params:
#                 if param_name in ['data', 'array', 'list', 'items']:
#                     test_args.append(np.array([1, 2, 3, 4, 5]))
#                 elif param_name in ['matrix', 'image', 'img']:
#                     test_args.append(np.random.rand(50, 50))
#                 elif param_name in ['n', 'count', 'size']:
#                     test_args.append(50)
#                 elif param.default != inspect.Parameter.empty:
#                     test_args.append(param.default)
#                 else:
#                     test_args.append(1.0)

#             arg_str = ", ".join([repr(arg) for arg in test_args])
#             code_to_run = f"{name}({arg_str})"

#             parallelizer = DynamicParallelizer(
#                 code=code_to_run,
#                 glbs={**module.__dict__, "np": np},
#                 lcls={**module.__dict__, "np": np}
#             )

#             total = len(parallelizer.parallelizables)
#             loop_count = 0
#             comp_count = 0
#             details = []

#             for idx, (score, nodes, _) in enumerate(parallelizer.parallelizables):
#                 node_type = nodes[0] if nodes else "Unknown"
#                 if node_type in ['Loop', 'NestedLoop', 'While']:
#                     loop_count += 1
#                 elif node_type == 'Comp':
#                     comp_count += 1
#                 details.append({
#                     "index": idx,
#                     "score": float(score) if isinstance(score, (float, int)) else str(score),
#                     "type": node_type
#                 })

#             func_result.update({
#                 "parallelizable": total > 0,
#                 "loop_count": loop_count,
#                 "comp_count": comp_count,
#                 "total_parallelizable": total,
#                 "details": details,
#             })

#             # 尝试绑定函数到某个 cell
#             for cid in ordered_cell_ids:
#                 if name in cell_code_map[cid]:
#                     cell_index = int(cid.split("_")[1])
#                     func_result["cell_index"] = cell_index
#                     func_result["code"] = cell_code_map[cid]
#                     if total > 0:
#                         parallel_code_blocks.append(f"# {cid}\n{cell_code_map[cid]}\n")
#                     else:
#                         non_parallel_code_blocks.append(f"# {cid}\n{cell_code_map[cid]}\n")
#                     handled_cells.add(cid)
#                     break

#         except Exception as e:
#             func_result["error"] = str(e)
#             traceback.print_exc()

#         results.append(func_result)

#     for cid in ordered_cell_ids:
#         if cid not in handled_cells:
#             non_parallel_code_blocks.append(f"# {cid}\n{cell_code_map[cid]}\n")

#     os.unlink(module_path)

#     return {
#         "results": results,
#         "parallel_full_code": parallel_code_blocks,
#         "non_parallel_full_code": non_parallel_code_blocks
#     }


# @app.route("/download-code", methods=["POST"])
# def download_code():
#     data = request.json
#     code_type = data.get("code_type")
#     code_blocks = data.get("code_blocks")

#     if not code_blocks or code_type not in ["parallel", "non_parallel"]:
#         return jsonify({"error": "无效的请求参数"}), 400

#     try:
#         def extract_cell_number(code_block):
#             match = re.search(r"#\s*Cell_(\d+)", code_block)
#             return int(match.group(1)) if match else float('inf')

#         sorted_code_blocks = sorted(code_blocks, key=extract_cell_number)

#         nb = nbformat.v4.new_notebook()
#         nb.cells = [nbformat.v4.new_code_cell(code) for code in sorted_code_blocks]

#         temp_path = os.path.join(tempfile.gettempdir(), f"{code_type}_{uuid.uuid4().hex[:8]}.ipynb")
#         with open(temp_path, "w", encoding="utf-8") as f:
#             nbformat.write(nb, f)

#         with open(temp_path, "rb") as f:
#             content = f.read()

#         os.unlink(temp_path)

#         return (
#             content,
#             200,
#             {
#                 "Content-Type": "application/octet-stream",
#                 "Content-Disposition": f"attachment; filename={code_type}_code.ipynb"
#             },
#         )
#     except Exception as e:
#         traceback.print_exc()
#         return jsonify({"error": f"生成下载失败: {str(e)}"}), 500

# @app.route("/cythonize-container", methods=["POST"])
# def cythonize_and_containerize():
#     try:
#         data = request.json
#         code = data.get("code")
#         func_name = data.get("func_name", "accelerated_func")
#         if not code:
#             return jsonify({"error": "缺少代码参数"}), 400

#         build_dir = os.path.join(tempfile.gettempdir(), f"cython_docker_{uuid.uuid4().hex[:8]}")
#         os.makedirs(build_dir, exist_ok=True)

#         generate_pyx_and_setup(code, module_name=func_name, output_dir=build_dir)

#         # 生成支持命令行参数的 main.py
#         with open(os.path.join(build_dir, "main.py"), "w", encoding="utf-8") as f:
#             f.write(f"""
# import sys
# import numpy as np
# from {func_name} import {func_name}
# import json

# def parse_arg(arg):
#     try:
#         return json.loads(arg)
#     except Exception:
#         return arg

# if __name__ == "__main__":
#     args = sys.argv[1:]
#     parsed_args = [parse_arg(arg) for arg in args]

#     print(f"🚀 执行加速函数 `{func_name}`，参数: {{parsed_args}}")
#     try:
#         if len(parsed_args) == 1:
#             arg = parsed_args[0]
#             if isinstance(arg, list):
#                 arg = np.array(arg, dtype=np.float64)
#             result = {func_name}(arg)
#         else:
#             result = {func_name}(*parsed_args)
#         print("✅ 运行成功，结果如下：")
#         print(result)
#     except Exception as e:
#         print("❌ 执行失败：", str(e))
# """)

#         # 生成支持传参的 Dockerfile
#         with open(os.path.join(build_dir, "Dockerfile"), "w", encoding="utf-8") as f:
#             f.write(f"""
# FROM python:3.10-slim

# WORKDIR /app

# RUN apt-get update && \\
#     apt-get install -y gcc g++ libopenblas-dev && \\
#     pip install cython numpy

# COPY . .

# RUN python setup.py build_ext --inplace

# ENTRYPOINT ["python", "main.py"]
# CMD []
# """)

#         image_tag = f"cythonized_{uuid.uuid4().hex[:6]}"
#         subprocess.run(["docker", "build", "-t", image_tag, "."], cwd=build_dir, check=True)

#         return jsonify({
#             "status": "ok",
#             "message": f"镜像已构建 ✅，镜像名: {image_tag}\n使用命令运行：docker run --rm {image_tag} "
#         })

#     except subprocess.CalledProcessError as e:
#         return jsonify({"error": f"Docker 构建失败：{e}"}), 500
#     except Exception as e:
#         traceback.print_exc()
#         return jsonify({"error": f"容器构建失败: {str(e)}"}), 500


# if __name__ == "__main__":
#     app.run(debug=True)

#除了下载setup文件的button
# import os
# import sys
# import importlib.util
# import inspect
# import ast
# import numpy as np
# import uuid
# import nbformat
# import tempfile
# import traceback
# import subprocess
# import re

# import matplotlib
# matplotlib.use('Agg')
# from flask import Flask, request, jsonify
# from flask_cors import CORS

# # 添加 PyPar 模块路径
# sys.path.insert(0, os.path.join(os.path.dirname(__file__), "PyPar"))
# from pypar.utils.DynamicParallelizer import DynamicParallelizer
# from generate_cython_openmp_files import generate_pyx_and_setup

# app = Flask(__name__)
# CORS(app)


# def detect_matrix_params(func):
#     """
#     静态分析 func 源码，找出所有被当作“矩阵/数组”用的参数名：
#       - X.shape
#       - X[...] 下标访问
#     返回一个 set，包含这些参数名。
#     """
#     try:
#         src = inspect.getsource(func)
#         tree = ast.parse(src)
#     except (OSError, TypeError, IOError):
#         return set()
#     mats = set()
#     class Visitor(ast.NodeVisitor):
#         def visit_Attribute(self, node):
#             if isinstance(node.value, ast.Name) and node.attr == 'shape':
#                 mats.add(node.value.id)
#             self.generic_visit(node)
#         def visit_Subscript(self, node):
#             if isinstance(node.value, ast.Name):
#                 mats.add(node.value.id)
#             self.generic_visit(node)
#     Visitor().visit(tree)
#     return mats


# def generate_test_args(func):
#     """
#     根据 func 的签名 + AST 分析，自动为每个参数生成测试数据：
#       * AST 里被当矩阵用的，给 np.random.rand(64,64)
#       * 名字里包含常见数组/矩阵关键词，也给随机矩阵
#       * 包含 n/size/count 等，给整数
#       * 有默认值的，用默认
#       * 其余兜底给浮点
#     返回一个按签名顺序的 args 列表。
#     """
#     sig = inspect.signature(func)
#     params = list(sig.parameters.items())
#     matrix_params = detect_matrix_params(func)

#     args = []
#     for name, param in params:
#         key = name.lower()
#         if name in matrix_params:
#             args.append(np.random.rand(64, 64))
#         elif any(k in key for k in ['matrix', 'mat', 'img', 'tensor', 'array', 'data', 'weights', 'kernel']):
#             args.append(np.random.rand(64, 64))
#         elif any(k in key for k in ['n', 'size', 'count', 'length', 'num']):
#             args.append(100)
#         else:
#             if param.default is not inspect.Parameter.empty:
#                 args.append(param.default)
#             else:
#                 args.append(1.0)
#     return args


# def analyze_notebook_by_module_import(notebook_path):
#     # 读取 notebook
#     nb = nbformat.read(notebook_path, as_version=4)
#     cell_code_map = {}
#     ordered_cell_ids = []
#     for i, cell in enumerate(nb.cells):
#         if cell.cell_type != 'code':
#             continue
#         cid = f'Cell_{i}'
#         ordered_cell_ids.append(cid)
#         cell_code_map[cid] = cell.source

#     # 写入临时 module 文件
#     module_name = f"notebook_module_{uuid.uuid4().hex[:8]}"
#     module_path = os.path.join(tempfile.gettempdir(), module_name + ".py")
#     with open(module_path, 'w', encoding='utf-8') as f:
#         for cid in ordered_cell_ids:
#             f.write(f"# {cid}\n{cell_code_map[cid]}\n\n")

#     try:
#         spec = importlib.util.spec_from_file_location(module_name, module_path)
#         module = importlib.util.module_from_spec(spec)
#         sys.modules[module_name] = module
#         spec.loader.exec_module(module)
#     except Exception as e:
#         traceback.print_exc()
#         raise RuntimeError(f"模块执行失败：{e}")
#     finally:
#         sys.modules.pop(module_name, None)

#     results = []
#     parallel_code_blocks = []
#     non_parallel_code_blocks = []
#     handled = set()

#     # 收集所有函数
#     functions = [n for n in dir(module)
#                  if callable(getattr(module, n)) and not n.startswith('_')]
#     priority = ['loop', 'parallel', 'test', 'nested']
#     functions_sorted = sorted(functions,
#                               key=lambda x: any(k in x.lower() for k in priority),
#                               reverse=True)

#     for name in functions_sorted:
#         func = getattr(module, name)

#         # 生成测试参数
#         test_args = generate_test_args(func)
#         # 构造 arg0,arg1...
#         glbs = {**module.__dict__, 'np': np}
#         lcls = {}
#         arg_vars = [f'arg{i}' for i in range(len(test_args))]
#         for var, val in zip(arg_vars, test_args):
#             glbs[var] = val
#             lcls[var] = val

#         code_to_run = f"{name}({', '.join(arg_vars)})"

#         try:
#             parallelizer = DynamicParallelizer(
#                 code=code_to_run,
#                 glbs=glbs,
#                 lcls=lcls
#             )
#             total = len(parallelizer.parallelizables)
#             loop_count = sum(1 for _, nodes, _ in parallelizer.parallelizables
#                              if nodes and nodes[0] in ['Loop', 'NestedLoop', 'While'])
#             comp_count = sum(1 for _, nodes, _ in parallelizer.parallelizables
#                              if nodes and nodes[0] == 'Comp')
#             details = []
#             for idx, (score, nodes, _) in enumerate(parallelizer.parallelizables):
#                 details.append({
#                     'index': idx,
#                     'score': float(score) if isinstance(score, (int, float)) else str(score),
#                     'type': nodes[0] if nodes else 'Unknown'
#                 })
#             result = {
#                 'function': name,
#                 'parallelizable': total > 0,
#                 'total_parallelizable': total,
#                 'loop_count': loop_count,
#                 'comp_count': comp_count,
#                 'details': details,
#                 'cell_index': '?',
#                 'code': ''
#             }
#         except Exception as e:
#             traceback.print_exc()
#             result = {'function': name, 'error': str(e)}

#         # 关联 cell
#         for cid in ordered_cell_ids:
#             if name in cell_code_map[cid]:
#                 idx = int(cid.split('_')[1])
#                 result['cell_index'] = idx
#                 result['code'] = cell_code_map[cid]
#                 if result.get('parallelizable'):
#                     parallel_code_blocks.append(f"# {cid}\n{cell_code_map[cid]}\n")
#                 else:
#                     non_parallel_code_blocks.append(f"# {cid}\n{cell_code_map[cid]}\n")
#                 handled.add(cid)
#                 break

#         results.append(result)

#     # 未处理 cell
#     for cid in ordered_cell_ids:
#         if cid not in handled:
#             non_parallel_code_blocks.append(f"# {cid}\n{cell_code_map[cid]}\n")

#     os.unlink(module_path)
#     return {
#         'results': results,
#         'parallel_full_code': parallel_code_blocks,
#         'non_parallel_full_code': non_parallel_code_blocks
#     }


# @app.route('/analyze-upload', methods=['POST'])
# def analyze_uploaded_ipynb():
#     file = request.files.get('file')
#     if not file or not file.filename.endswith('.ipynb'):
#         return jsonify({'error': '请上传 .ipynb 文件'}), 400
#     with tempfile.NamedTemporaryFile(delete=False, suffix='.ipynb') as tmp:
#         file.save(tmp.name)
#         path = tmp.name
#     try:
#         res = analyze_notebook_by_module_import(path)
#         return jsonify(res)
#     except Exception as e:
#         traceback.print_exc()
#         return jsonify({'error': f"分析失败：{e}"}), 500
#     finally:
#         os.unlink(path)


# @app.route('/download-code', methods=['POST'])
# def download_code():
#     data = request.json
#     code_type = data.get('code_type')
#     code_blocks = data.get('code_blocks')
#     if not code_blocks or code_type not in ['parallel', 'non_parallel']:
#         return jsonify({'error': '无效的请求参数'}), 400
#     try:
#         def extract_cell_number(block):
#             m = re.search(r"#\s*Cell_(\d+)", block)
#             return int(m.group(1)) if m else float('inf')
#         sorted_blocks = sorted(code_blocks, key=extract_cell_number)
#         nb = nbformat.v4.new_notebook()
#         nb.cells = [nbformat.v4.new_code_cell(code) for code in sorted_blocks]
#         tmp_path = os.path.join(tempfile.gettempdir(), f"{code_type}_{uuid.uuid4().hex[:8]}.ipynb")
#         with open(tmp_path, 'w', encoding='utf-8') as f:
#             nbformat.write(nb, f)
#         with open(tmp_path, 'rb') as f:
#             content = f.read()
#         os.unlink(tmp_path)
#         return (content, 200, {
#             'Content-Type': 'application/octet-stream',
#             'Content-Disposition': f'attachment; filename={code_type}_code.ipynb'
#         })
#     except Exception as e:
#         traceback.print_exc()
#         return jsonify({'error': f"生成下载失败：{e}"}), 500


# @app.route('/cythonize-container', methods=['POST'])
# def cythonize_and_containerize():
#     try:
#         data = request.json
#         code = data.get('code')
#         func_name = data.get('func_name', 'accelerated_func')
#         if not code:
#             return jsonify({'error': '缺少代码参数'}), 400

#         build_dir = os.path.join(tempfile.gettempdir(), f"cython_docker_{uuid.uuid4().hex[:8]}")
#         os.makedirs(build_dir, exist_ok=True)

#         generate_pyx_and_setup(code, module_name=func_name, output_dir=build_dir)

#         # 生成 main.py（支持多个列表参数自动转换为 np.array）
#         with open(os.path.join(build_dir, 'main.py'), 'w', encoding='utf-8') as f:
#             f.write(f"""\
# import sys
# import numpy as np
# from {func_name} import {func_name}
# import json

# def parse_arg(arg):
#     try:
#         return json.loads(arg)
#     except:
#         return arg

# if __name__ == '__main__':
#     raw = [parse_arg(a) for a in sys.argv[1:]]
#     # 对遇到的 list 类型参数统一转换成 numpy array
#     args = [np.array(x, dtype=np.float64) if isinstance(x, list) else x for x in raw]
#     print(f"🚀 执行 {func_name}，参数: {{args}}")
#     try:
#         result = {func_name}(*args)
#         print("✅ 结果:", result)
#     except Exception as e:
#         print("❌ 失败:", e)
# """)

#         # 生成 Dockerfile
#         with open(os.path.join(build_dir, 'Dockerfile'), 'w', encoding='utf-8') as f:
#             f.write(f"""\
# FROM python:3.10-slim
# WORKDIR /app

# # 安装编译依赖：Python 头文件、编译器和 BLAS
# RUN apt-get update && \
#     apt-get install -y gcc g++ libopenblas-dev python3-dev && \
#     pip install cython numpy

# COPY . .

# # 编译 Cython 扩展
# RUN python setup.py build_ext --inplace

# ENTRYPOINT ["python","main.py"]
# CMD []

# """)

#         image_tag = f"cythonized_{uuid.uuid4().hex[:6]}"
#         subprocess.run(["docker","build","-t",image_tag,"."], cwd=build_dir, check=True)

#         return jsonify({'status': 'ok', 'message': f"Image built, Image name: {image_tag}"})
#     except subprocess.CalledProcessError as e:
#         return jsonify({'error': f"Docker Build failed.: {e}"}), 500
#     except Exception as e:
#         traceback.print_exc()
#         return jsonify({'error': f"Build failed.: {e}"}), 500


# if __name__ == '__main__':
#     app.run(debug=True)

import os
import sys
import importlib.util
import inspect
import ast
import numpy as np
import uuid
import nbformat
import tempfile
import traceback
import subprocess
import re

import matplotlib
matplotlib.use('Agg')
from flask import Flask, request, jsonify, send_file
from flask_cors import CORS

# 添加 PyPar 模块路径
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "PyPar"))
from pypar.utils.DynamicParallelizer import DynamicParallelizer
from generate_cython_openmp_files import generate_pyx_and_setup

import zipfile
import io

app = Flask(__name__)
CORS(app)


def detect_matrix_params(func):
    try:
        src = inspect.getsource(func)
        tree = ast.parse(src)
    except (OSError, TypeError, IOError):
        return set()
    mats = set()
    class Visitor(ast.NodeVisitor):
        def visit_Attribute(self, node):
            if isinstance(node.value, ast.Name) and node.attr == 'shape':
                mats.add(node.value.id)
            self.generic_visit(node)
        def visit_Subscript(self, node):
            if isinstance(node.value, ast.Name):
                mats.add(node.value.id)
            self.generic_visit(node)
    Visitor().visit(tree)
    return mats


def generate_test_args(func):
    sig = inspect.signature(func)
    params = list(sig.parameters.items())
    matrix_params = detect_matrix_params(func)

    args = []
    for name, param in params:
        key = name.lower()
        if name in matrix_params:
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


def analyze_notebook_by_module_import(notebook_path):
    nb = nbformat.read(notebook_path, as_version=4)
    cell_code_map = {}
    ordered_cell_ids = []
    for i, cell in enumerate(nb.cells):
        if cell.cell_type != 'code':
            continue
        cid = f'Cell_{i}'
        ordered_cell_ids.append(cid)
        cell_code_map[cid] = cell.source

    module_name = f"notebook_module_{uuid.uuid4().hex[:8]}"
    module_path = os.path.join(tempfile.gettempdir(), module_name + ".py")
    with open(module_path, 'w', encoding='utf-8') as f:
        for cid in ordered_cell_ids:
            f.write(f"# {cid}\n{cell_code_map[cid]}\n\n")

    try:
        spec = importlib.util.spec_from_file_location(module_name, module_path)
        module = importlib.util.module_from_spec(spec)
        sys.modules[module_name] = module
        spec.loader.exec_module(module)
    except Exception as e:
        traceback.print_exc()
        raise RuntimeError(f"模块执行失败：{e}")
    finally:
        sys.modules.pop(module_name, None)

    results = []
    parallel_code_blocks = []
    non_parallel_code_blocks = []
    handled = set()

    functions = [n for n in dir(module)
                 if callable(getattr(module, n)) and not n.startswith('_')]
    priority = ['loop', 'parallel', 'test', 'nested']
    functions_sorted = sorted(functions,
                              key=lambda x: any(k in x.lower() for k in priority),
                              reverse=True)

    for name in functions_sorted:
        func = getattr(module, name)
        test_args = generate_test_args(func)
        glbs = {**module.__dict__, 'np': np}
        lcls = {}
        arg_vars = [f'arg{i}' for i in range(len(test_args))]
        for var, val in zip(arg_vars, test_args):
            glbs[var] = val
            lcls[var] = val

        code_to_run = f"{name}({', '.join(arg_vars)})"

        try:
            parallelizer = DynamicParallelizer(
                code=code_to_run,
                glbs=glbs,
                lcls=lcls
            )
            total = len(parallelizer.parallelizables)
            loop_count = sum(1 for _, nodes, _ in parallelizer.parallelizables
                             if nodes and nodes[0] in ['Loop', 'NestedLoop', 'While'])
            comp_count = sum(1 for _, nodes, _ in parallelizer.parallelizables
                             if nodes and nodes[0] == 'Comp')
            details = []
            for idx, (score, nodes, _) in enumerate(parallelizer.parallelizables):
                details.append({
                    'index': idx,
                    'score': float(score) if isinstance(score, (int, float)) else str(score),
                    'type': nodes[0] if nodes else 'Unknown'
                })
            result = {
                'function': name,
                'parallelizable': total > 0,
                'total_parallelizable': total,
                'loop_count': loop_count,
                'comp_count': comp_count,
                'details': details,
                'cell_index': '?',
                'code': ''
            }
        except Exception as e:
            traceback.print_exc()
            result = {'function': name, 'error': str(e)}

        for cid in ordered_cell_ids:
            if name in cell_code_map[cid]:
                idx = int(cid.split('_')[1])
                result['cell_index'] = idx
                result['code'] = cell_code_map[cid]
                if result.get('parallelizable'):
                    parallel_code_blocks.append(f"# {cid}\n{cell_code_map[cid]}\n")
                else:
                    non_parallel_code_blocks.append(f"# {cid}\n{cell_code_map[cid]}\n")
                handled.add(cid)
                break

        results.append(result)

    for cid in ordered_cell_ids:
        if cid not in handled:
            non_parallel_code_blocks.append(f"# {cid}\n{cell_code_map[cid]}\n")

    os.unlink(module_path)
    return {
        'results': results,
        'parallel_full_code': parallel_code_blocks,
        'non_parallel_full_code': non_parallel_code_blocks
    }


@app.route('/analyze-upload', methods=['POST'])
def analyze_uploaded_ipynb():
    file = request.files.get('file')
    if not file or not file.filename.endswith('.ipynb'):
        return jsonify({'error': 'please upload .ipynb file'}), 400
    with tempfile.NamedTemporaryFile(delete=False, suffix='.ipynb') as tmp:
        file.save(tmp.name)
        path = tmp.name
    try:
        res = analyze_notebook_by_module_import(path)
        return jsonify(res)
    except Exception as e:
        traceback.print_exc()
        return jsonify({'error': f"analysis failed: {e}"}), 500
    finally:
        os.unlink(path)


@app.route('/download-code', methods=['POST'])
def download_code():
    data = request.json
    code_type = data.get('code_type')
    code_blocks = data.get('code_blocks')
    if not code_blocks or code_type not in ['parallel', 'non_parallel']:
        return jsonify({'error': '无效的请求参数'}), 400
    try:
        def extract_cell_number(block):
            m = re.search(r"#\s*Cell_(\d+)", block)
            return int(m.group(1)) if m else float('inf')
        sorted_blocks = sorted(code_blocks, key=extract_cell_number)
        nb = nbformat.v4.new_notebook()
        nb.cells = [nbformat.v4.new_code_cell(code) for code in sorted_blocks]
        tmp_path = os.path.join(tempfile.gettempdir(), f"{code_type}_{uuid.uuid4().hex[:8]}.ipynb")
        with open(tmp_path, 'w', encoding='utf-8') as f:
            nbformat.write(nb, f)
        with open(tmp_path, 'rb') as f:
            content = f.read()
        os.unlink(tmp_path)
        return (content, 200, {
            'Content-Type': 'application/octet-stream',
            'Content-Disposition': f'attachment; filename={code_type}_code.ipynb'
        })
    except Exception as e:
        traceback.print_exc()
        return jsonify({'error': f"生成下载失败：{e}"}), 500


@app.route('/cythonize-container', methods=['POST'])
def cythonize_and_containerize():
    try:
        data = request.json
        code = data.get('code')
        func_name = data.get('func_name', 'accelerated_func')
        if not code:
            return jsonify({'error': '缺少代码参数'}), 400

        build_dir = os.path.join(tempfile.gettempdir(), f"cython_docker_{uuid.uuid4().hex[:8]}")
        os.makedirs(build_dir, exist_ok=True)

        generate_pyx_and_setup(code, module_name=func_name, output_dir=build_dir)

        with open(os.path.join(build_dir, 'main.py'), 'w', encoding='utf-8') as f:
            f.write(f"""import sys
import numpy as np
from {func_name} import {func_name}
import json

def parse_arg(arg):
    try:
        return json.loads(arg)
    except:
        return arg

if __name__ == '__main__':
    raw = [parse_arg(a) for a in sys.argv[1:]]
    args = [np.array(x, dtype=np.float64) if isinstance(x, list) else x for x in raw]
    print(f"🚀 执行 {func_name}，参数: {{args}}")
    try:
        result = {func_name}(*args)
        print("✅ 结果:", result)
    except Exception as e:
        print("❌ 失败:", e)
""")

        with open(os.path.join(build_dir, 'Dockerfile'), 'w', encoding='utf-8') as f:
            f.write(f"""FROM python:3.10-slim
WORKDIR /app
RUN apt-get update && \\
    apt-get install -y gcc g++ libopenblas-dev python3-dev && \\
    pip install cython numpy
COPY . .
RUN python setup.py build_ext --inplace
ENTRYPOINT ["python","main.py"]
CMD []
""")

        image_tag = f"cythonized_{uuid.uuid4().hex[:6]}"
        subprocess.run(["docker", "build", "-t", image_tag, "."], cwd=build_dir, check=True)

        return jsonify({'status': 'ok', 'message': f"Image built, Image name: {image_tag}"})
    except subprocess.CalledProcessError as e:
        return jsonify({'error': f"Docker Build failed.: {e}"}), 500
    except Exception as e:
        traceback.print_exc()
        return jsonify({'error': f"Build failed.: {e}"}), 500

@app.route('/cythonize-download', methods=['POST'])
def cythonize_download():
    try:
        data = request.json
        code = data.get('code')
        func_name = data.get('func_name', 'accelerated_func')
        if not code:
            return jsonify({'error': '缺少代码参数'}), 400

        build_dir = os.path.join(tempfile.gettempdir(), f"cython_zip_{uuid.uuid4().hex[:8]}")
        os.makedirs(build_dir, exist_ok=True)

        generate_pyx_and_setup(code, module_name=func_name, output_dir=build_dir)

        with open(os.path.join(build_dir, 'main.py'), 'w', encoding='utf-8') as f:
            f.write(f"""import sys
import numpy as np
from {func_name} import {func_name}
import json

def parse_arg(arg):
    try: return json.loads(arg)
    except: return arg

if __name__ == '__main__':
    raw = [parse_arg(a) for a in sys.argv[1:]]
    args = [np.array(x, dtype=np.float64) if isinstance(x, list) else x for x in raw]
    print(f"🚀 执行 {func_name}，参数: {{args}}")
    try:
        result = {func_name}(*args)
        print("✅ 结果:", result)
    except Exception as e:
        print("❌ 失败:", e)
""")
        with open(os.path.join(build_dir, 'Dockerfile'), 'w', encoding='utf-8') as f:
            f.write(f"""FROM python:3.10-slim
WORKDIR /app
RUN apt-get update && \\
    apt-get install -y gcc g++ libopenblas-dev python3-dev && \\
    pip install cython numpy
COPY . .
RUN python setup.py build_ext --inplace
ENTRYPOINT ["python","main.py"]
CMD []
""")
        zip_bytes = io.BytesIO()
        with zipfile.ZipFile(zip_bytes, 'w') as zf:
            for fn in ['main.py', 'setup.py', f"{func_name}.pyx", "Dockerfile"]:
                path = os.path.join(build_dir, fn)
                if os.path.exists(path):
                    zf.write(path, arcname=fn)
        zip_bytes.seek(0)
        return send_file(
            zip_bytes,
            mimetype='application/zip',
            as_attachment=True,
            download_name=f'{func_name}_cython_src.zip'
        )
    except Exception as e:
        traceback.print_exc()
        return jsonify({'error': f"生成源码包失败: {e}"}), 500

if __name__ == '__main__':
    app.run(debug=True)
