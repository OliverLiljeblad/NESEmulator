# setup.py for building NES Emulator with Cython
from setuptools import setup, Extension
from Cython.Build import cythonize
import numpy

extensions = [
    Extension(
        "NESEmulator.cpu_opt",
        ["NESEmulator/cpu.py"],
        include_dirs=[numpy.get_include()],
        define_macros=[("NPY_NO_DEPRECATED_API", "NPY_1_7_API_VERSION")],
    ),
    Extension(
        "NESEmulator.ppu_opt",
        ["NESEmulator/ppu.py"],
        include_dirs=[numpy.get_include()],
        define_macros=[("NPY_NO_DEPRECATED_API", "NPY_1_7_API_VERSION")],
    ),
]

setup(
    name="NESEmulator-Cython",
    packages=[],  # We're only building extensions, not installing packages
    ext_modules=cythonize(
        extensions,
        compiler_directives={
            'language_level': 3,
            'boundscheck': False,
            'wraparound': False,
            'cdivision': True,
            'initializedcheck': False,
            'nonecheck': False,
        },
        annotate=False,  # Set to True to generate HTML showing optimization opportunities
    ),
)
