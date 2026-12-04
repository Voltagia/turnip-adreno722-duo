#!/usr/bin/env python3
"""Turn off the early preamble on the Adreno 722 (a7xx_gen1).

With the early preamble, the semi-transparent guide box at the start of Super
Mario 3D World + Bowser's Fury flickers in Eden on the Duo. Upstream
e14b425cb70 ("tu: Correctly set speculatability") exposed it: once both UBO
loads and descriptors are speculatable, whole preambles become speculatable
and run as early preambles. IR3_SHADER_DEBUG=noearlypreamble fixed it on the
device. Upstream already works around an early-preamble hardware bug on
a7xx_gen2 (QCTDD11168486, c6032750c90); DroidDeck and Banners-Turnip turn the
early preamble off on a7xx_gen1 as well.

Only has_early_preamble is changed; scalar predicates stay on.

Run from the Mesa source root.
"""
import re
import sys

NAME = "69-fd722-no-early-preamble.py"
PATH = "src/freedreno/common/freedreno_devices.py"

with open(PATH, encoding="utf-8") as f:
    text = f.read()

m = re.search(r'^a7xx_gen1 = GPUProps\(\n((?:[ \t]+.*\n|\n)*?)^[ \t]*\)', text, re.M)
if not m:
    sys.exit(f"{NAME}: a7xx_gen1 GPUProps block not found in {PATH}")

body = m.group(1)
if re.search(r'^[ \t]*has_early_preamble[ \t]*=[ \t]*False', body, re.M):
    print(f"{NAME}: already applied")
    sys.exit(0)

entry = re.compile(r'^([ \t]*has_early_preamble[ \t]*=[ \t]*)\w+', re.M)
if entry.search(body):
    body = entry.sub(r'\g<1>False', body, count=1)
else:
    body += "        # Turnip Duo (69): early preamble flickers semi-transparent UI on the A722.\n"
    body += "        has_early_preamble = False,\n"

text = text[:m.start(1)] + body + text[m.end(1):]
compile(text, PATH, "exec")
with open(PATH, "w", encoding="utf-8", newline="\n") as f:
    f.write(text)
print(f"{NAME}: a7xx_gen1 has_early_preamble = False")
