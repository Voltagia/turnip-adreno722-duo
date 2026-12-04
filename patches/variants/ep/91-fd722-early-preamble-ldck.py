#!/usr/bin/env python3
"""Test: early preamble back on for a7xx_gen1 (A722) with QCTDD11168486.

69-fd722-no-early-preamble.py turned the early preamble off because it made
semi-transparent UI flicker (Super Mario). Upstream c6032750c90 found a
Qualcomm bug that fits: when ldc.k writes in an early preamble reach c256
or beyond, the next draw with a smaller constlen gets corrupted VS consts.
Upstream sets QCTDD11168486 only on a7xx_gen2 (A740). This turns it on for
a7xx_gen1 and sets has_early_preamble back to True, to see whether the
flicker stays away with the workaround.

Run from the Mesa source root, after 90-upstream-ep-ldc-k-sync.patch.
"""
import re
import sys

NAME = "91-fd722-early-preamble-ldck.py"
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
if not re.search(r'^[ \t]*QCTDD11168486[ \t]*=', new, re.M):
    new += "        # Turnip Duo test: guard the early preamble, see upstream c6032750c90.\n"
    new += "        QCTDD11168486 = True,\n"

text = text[:m.start(1)] + new + text[m.end(1):]
compile(text, PATH, "exec")
with open(PATH, "w", encoding="utf-8") as f:
    f.write(text)
print(f"{NAME}: a7xx_gen1 has_early_preamble = True, QCTDD11168486 = True")
