#!/usr/bin/env python3
"""Test: generic (BLIT_EVENT_CLEAR) clears on a7xx_gen1 (A722).

Upstream only sets has_generic_clear on a7xx_gen3 (A750). Mesa MR 47041
("tu: Enable generic clear on all A7XX", Danylo Piliaiev, unmerged when this
was written) moves it to every A7XX. Without it, vkCmdClearAttachments and
pass-start clears are drawn as 3D quads. QCTDD12766770 (r8g8 fast-clear
alignment, a GPU fault after a generic image clear followed by a GMEM pass)
is only set on gen3 too; it is turned on here with the generic clear.

Run from the Mesa source root.
"""
import re
import sys

NAME = "91-fd722-generic-clear.py"
PATH = "src/freedreno/common/freedreno_devices.py"

with open(PATH, encoding="utf-8") as f:
    text = f.read()

m = re.search(r'^a7xx_gen1 = GPUProps\(\n((?:[ \t]+.*\n|\n)*?)^[ \t]*\)', text, re.M)
if not m:
    sys.exit(f"{NAME}: a7xx_gen1 GPUProps block not found")
body = m.group(1)
if "has_generic_clear" in body:
    print(f"{NAME}: already applied")
    sys.exit(0)
body += "        # Turnip Duo (91, test): generic clears, see Mesa MR 47041.\n"
body += "        has_generic_clear = True,\n"
body += "        QCTDD12766770 = True,\n"
text = text[:m.start(1)] + body + text[m.end(1):]
compile(text, PATH, "exec")
with open(PATH, "w", encoding="utf-8", newline="\n") as f:
    f.write(text)
print(f"{NAME}: a7xx_gen1 has_generic_clear = True, QCTDD12766770 = True")
