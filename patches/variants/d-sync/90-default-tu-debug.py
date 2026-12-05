#!/usr/bin/env python3
"""FivePocket water/mirror test: always add TU_DEBUG flags "syncdraw,flushall" (on top of any TU_DEBUG)."""
import sys
NAME = "90-default-tu-debug.py (d-sync)"
PATH = "src/freedreno/vulkan/tu_util.cc"
OLD = 'tu_env.start_debug = tu_env.debug = parse_debug_string(os_get_option("TU_DEBUG"), tu_debug_options);'
NEW = ('tu_env.start_debug = tu_env.debug = parse_debug_string(os_get_option("TU_DEBUG"), tu_debug_options) |\n'
       '      parse_debug_string("syncdraw,flushall", tu_debug_options);')
s = open(PATH, encoding="utf-8").read()
if s.count(OLD) != 1:
    sys.exit(f"{NAME}: TU_DEBUG parse line not found")
open(PATH, "w", encoding="utf-8").write(s.replace(OLD, NEW))
print(f"{NAME}: TU_DEBUG always includes syncdraw,flushall")
