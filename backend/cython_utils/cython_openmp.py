from IPython.core.magic import Magics, magics_class, cell_magic, line_magic
from Cython.Build import cythonize
from setuptools import Extension
import tempfile
import os
import sys
import numpy as np
import importlib.util
import shutil

@magics_class
class CythonOpenMPMagics(Magics):

    @cell_magic
    def cython_openmp(self, line, cell):
        import uuid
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

        from backend.cython_utils.generate_cython_openmp_files import convert_python_to_cython_omp

        # 生成 pyx 内容
        # ✨ 生成 pyx 内容
        pyx_code = convert_python_to_cython_omp(cell, func_name=func_name)

        # 👉 打印出来看看到底生成了啥
        print("📄 生成的 Cython 并行代码如下：\n")
        print(pyx_code)

        with open(pyx_path, "w", encoding="utf-8") as f:
            f.write(pyx_code)

        # 生成 setup.py
        setup_code = f"""
from setuptools import setup
from setuptools.extension import Extension
import numpy as np
from Cython.Build import cythonize

ext_modules = [
    Extension(
        name="{module_name}",
        sources=["{module_name}.pyx"],
        include_dirs=[np.get_include()],
        extra_compile_args=["/openmp"],
        extra_link_args=["/openmp"],
        language="c"
    )
]

setup(
    name="{module_name}",
    ext_modules=cythonize(ext_modules, language_level=3)
)
"""
        with open(setup_path, "w", encoding="utf-8") as f:
            f.write(setup_code)

        # 编译模块
        prev_cwd = os.getcwd()
        os.chdir(temp_dir)
        try:
            print("🔧 编译中...")
            ret = os.system(f"{sys.executable} setup.py build_ext --inplace")
            if ret != 0:
                print("❌ 编译失败！可能是 Cython 语法问题、OpenMP 参数错误或类型未推断。")
        finally:
            os.chdir(prev_cwd)

        # 导入模块
        built_files = [f for f in os.listdir(temp_dir) if f.endswith(".pyd") or f.endswith(".so")]
        assert built_files, "No compiled module found!"
        compiled_path = os.path.join(temp_dir, built_files[0])

        spec = importlib.util.spec_from_file_location(module_name, compiled_path)
        mod = importlib.util.module_from_spec(spec)
        sys.modules[module_name] = mod
        spec.loader.exec_module(mod)

        # 将函数注入到用户 namespace
        ipy = get_ipython()
        ipy.push({func_name: getattr(mod, func_name)})

        print(f"✅ 函数 `{func_name}` 已并行加速并可直接使用！")

def load_ipython_extension(ipython):
    ipython.register_magics(CythonOpenMPMagics)


