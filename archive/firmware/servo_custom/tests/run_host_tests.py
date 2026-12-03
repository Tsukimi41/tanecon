#!/usr/bin/env python3
"""Requires Python 3 and g++; tests the unchanged sketch with simulated I/O."""
from pathlib import Path
import subprocess
import tempfile

test_dir = Path(__file__).resolve().parent
with tempfile.TemporaryDirectory(prefix="bbm_custom_test_") as folder:
    for mode in (1, 0):
        name = "fs90r" if mode else "fs90"
        binary = Path(folder) / name
        subprocess.run([
            "g++", "-std=c++17", "-Wall", "-Wextra", "-Werror",
            "-DARDUINO_ARCH_RP2040", f"-DBBM_SERVO_CONTINUOUS={mode}",
            "-I", str(test_dir), str(test_dir / "test_control.cpp"),
            "-o", str(binary),
        ], check=True)
        subprocess.run([str(binary)], check=True)
