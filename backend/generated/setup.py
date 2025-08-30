from setuptools import setup
from setuptools.extension import Extension
from Cython.Build import cythonize
import numpy as np
import sys

compile_args = ["/openmp"] if sys.platform == "win32" else ["-O3", "-fopenmp"]
link_args = ["/openmp"] if sys.platform == "win32" else ["-fopenmp"]

ext_modules = [
    Extension(
        name="cython_func",
        sources=["cython_func.pyx"],
        include_dirs=[np.get_include()],
        extra_compile_args=compile_args,
        extra_link_args=link_args,
        language="c"
    )
]

setup(
    name="cython_func",
    ext_modules=cythonize(ext_modules, language_level=3),
)
