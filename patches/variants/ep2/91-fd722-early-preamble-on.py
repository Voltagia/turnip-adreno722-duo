#!/usr/bin/env python3
"""Test: early preamble back on for a7xx_gen1 (A722).

69-fd722-no-early-preamble.py turned it off for the semi-transparent UI
flicker (Super Mario). 90-*.patch adds the two guards from Mesa MR 45752
(no early preamble when the preamble has branches, a7xx gen1: draws of the
same pipeline back to back corrupted VS output on the A725) and MR 47042
(no early preamble for VS/tess/GS with constlen > 256). This turns the
early preamble back on to see whether the guards are enough.

Run from the Mesa source root, after 90-*.patch.
"""
import re
import sys

NAME = "91-fd722-early-preamble-on.py"
PATH = "src/freedreno/common/freedreno_devices.py"

with open(PATH, encoding="utf-8") as f:
    text = f.read()

m = re.search(r'^a7xx_gen1 = GPUProps\(\n((?:[ \t]+.*\n|\n)*?)^[ \t]*\)', text, re.M)
if not m:
    sys.exit(f"{NAME}: a7xx_gen1 GPUProps block not found")
body = m.group(1)
new, n = re.subn(r'^([ \t]*has_early_preamble[ \t]*=[ \t]*)False', r'\g<1>True', body, count=1, flags=re.M)
if n != 1:
    sys.exit(f"{NAME}: has_early_preamble = False not found in a7xx_gen1 (69 missing?)")
if "early_preamble_branch_quirk = True" not in new:
    sys.exit(f"{NAME}: early_preamble_branch_quirk missing (90-*.patch not applied?)")
text = text[:m.start(1)] + new + text[m.end(1):]
compile(text, PATH, "exec")
with open(PATH, "w", encoding="utf-8") as f:
    f.write(text)
print(f"{NAME}: a7xx_gen1 has_early_preamble = True")
