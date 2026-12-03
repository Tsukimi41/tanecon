#!/usr/bin/env python3
"""Run the actual sketch against host I/O mocks. Requires Python 3 and g++."""
from pathlib import Path
import subprocess,tempfile
p=Path(__file__).resolve().parent
with tempfile.TemporaryDirectory(prefix='bbm_rev4_') as folder:
    binary=Path(folder)/'test_control'
    subprocess.run(['g++','-std=c++17','-Wall','-Wextra','-Werror',
                    '-DARDUINO_ARCH_RP2040','-I',str(p),str(p/'test_control.cpp'),
                    '-o',str(binary)],check=True)
    subprocess.run([str(binary)],check=True)
