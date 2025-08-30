from IPython.core.magic import Magics, magics_class, cell_magic
from Cython.Build import cythonize
from setuptools import Extension
import tempfile
import os
import sys
import numpy as np
import importlib.util
import shutil
import subprocess

@magics_class
class CythonOpenMPMagics(Magics):

    @cell_magic
    def cython_openmp(self, line, cell):
        import uuid

        # 解析函数名
        func_name = "cython_func"
        if "-n" in line:
            parts = line.split()
            if "-n" in parts:
                idx = parts.index("-n")
                if idx + 1 < len(parts):
                    func_name = parts[idx + 1]

        module_name = f"{func_name}_{uuid.uuid4().hex[:8]}"
        temp_dir = tempfile.mkdtemp()

        pyx_path = os.path.join(temp_dir, f"{module_name}.pyx")
        setup_path = os.path.join(temp_dir, "setup.py")

        # ✅ 动态加载 generate_cython_openmp_files.py 中的转换函数
        generate_path = os.path.join(os.getcwd(), "generate_cython_openmp_files.py")
        spec = importlib.util.spec_from_file_location("generate_cython_openmp_files", generate_path)
        gen_module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(gen_module)
        convert_python_to_cython_omp = gen_module.convert_python_to_cython_omp

        # ⏬ 生成 .pyx 内容
        pyx_code = convert_python_to_cython_omp(cell, func_name=func_name)

        print("\n📄 生成的 Cython 并行代码如下：\n")
        print(pyx_code)

        with open(pyx_path, "w", encoding="utf-8") as f:
            f.write(pyx_code)

        # ⏬ 写 setup.py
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
        with open(setup_path, "w", encoding="utf-8") as f:
            f.write(setup_code)

        # ⏬ 编译 Cython 模块
        prev_cwd = os.getcwd()
        os.chdir(temp_dir)
        try:
            print("🔧 正在编译...")
            result = subprocess.run(
                [sys.executable, "setup.py", "build_ext", "--inplace"],
                capture_output=True,
                text=True
            )
            print("⚠️ 编译输出:")
            print(result.stdout)
            print("⚠️ 编译错误:")
            print(result.stderr)

            if result.returncode != 0:
                print("❌ 编译失败，请检查上方错误日志。")
                return
        finally:
            os.chdir(prev_cwd)

        # ⏬ 加载 .so 或 .pyd 模块
        built_files = [f for f in os.listdir(temp_dir) if f.endswith(".pyd") or f.endswith(".so")]
        if not built_files:
            print("❌ 未找到编译生成的模块。")
            return

        compiled_path = os.path.join(temp_dir, built_files[0])
        spec = importlib.util.spec_from_file_location(module_name, compiled_path)
        mod = importlib.util.module_from_spec(spec)
        sys.modules[module_name] = mod
        spec.loader.exec_module(mod)

        # ⏬ 注入函数
        ipy = get_ipython()
        ipy.push({func_name: getattr(mod, func_name)})

        print(f"✅ 函数 `{func_name}` 已并行加速并可直接使用！")
        print(f"📌 用法示例: result = {func_name}(1000000)")

# 注册魔法
def load_ipython_extension(ipython):
    ipython.register_magics(CythonOpenMPMagics)