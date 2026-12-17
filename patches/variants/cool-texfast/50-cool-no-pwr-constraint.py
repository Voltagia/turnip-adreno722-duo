"""cool: no GPU clock or memory-bus forcing, for every app (Voltagia's cool builds).

Patch 33 pins the GPU core clock to its top level (KGSL PWR_MAX) for every app
except Peanuts Native, and the L3/memory bus to its top level for every app,
Peanuts Native included, unless TU_NO_PWR_CONSTRAINT=1. The cool builds never
force either: the kernel governor and Peanuts Native's own clock floor decide.
This makes TU_NO_PWR_CONSTRAINT default to true; TU_NO_PWR_CONSTRAINT=0 gives
patch 33's behaviour back.

Run from the Mesa source root, after patch 33.
"""
import sys

PATH = "src/freedreno/vulkan/tu_knl_kgsl.cc"
OLD = 'debug_get_bool_option("TU_NO_PWR_CONSTRAINT", false)'
NEW = 'debug_get_bool_option("TU_NO_PWR_CONSTRAINT", true)'

src = open(PATH, encoding="utf-8").read()
if NEW in src:
    print("50-cool-no-pwr-constraint: already applied")
    sys.exit(0)
if src.count(OLD) != 1:
    sys.exit("50-cool-no-pwr-constraint: patch 33's TU_NO_PWR_CONSTRAINT line not found once in " + PATH)
open(PATH, "w", encoding="utf-8").write(src.replace(OLD, NEW))
print("50-cool-no-pwr-constraint: TU_NO_PWR_CONSTRAINT defaults to true")
