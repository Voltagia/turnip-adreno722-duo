#!/usr/bin/env python3
"""FivePocket ocean test: ir3 keeps mediump math in fp32 (IR3_SHADER_DEBUG=nofp16 always on)."""
import sys
NAME = "90-ir3-nofp16.py"
PATH = "src/freedreno/ir3/ir3_compiler.c"
OLD = "   ir3_shader_debug = debug_get_option_ir3_shader_debug();\n"
NEW = "   ir3_shader_debug = debug_get_option_ir3_shader_debug() | IR3_DBG_NOFP16;\n"
s = open(PATH, encoding="utf-8").read()
if s.count(OLD) != 1:
    sys.exit(f"{NAME}: IR3_SHADER_DEBUG line not found")
open(PATH, "w", encoding="utf-8").write(s.replace(OLD, NEW))
print(f"{NAME}: IR3_SHADER_DEBUG always includes nofp16")
