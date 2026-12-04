#!/usr/bin/env python3
"""Undo the speculation marks of upstream e14b425cb70 on Turnip.

Upstream e14b425cb70 ("tu: Correctly set speculatability", 2026-08-26) marks
Vulkan texture ops, image loads, UBO/SSBO loads and bindless descriptors as
speculatable. With it, the semi-transparent guide box at the start of Super
Mario 3D World + Bowser's Fury flickers in Eden on the Adreno 722. Bisected
on the device with plain upstream builds: 267c46e4351 (the commit before) is
fine, e14b425cb70 flickers; faux123's 26.3-devel build and the Qualcomm
driver are fine. Turning off only the texture/image part did not help.

Tested on the Duo (shader caches off): UBO/SSBO speculation alone (2) or
descriptor speculation alone (4) is fine; both together (6) flicker, as does
upstream (7). Default 2 keeps UBO/SSBO speculation (UBO-to-const promotion).

TU_Z_SPECULATE is a bit mask of the parts to keep (default 2):
  1  texture ops and image loads
  2  UBO/SSBO loads
  4  bindless descriptor prefetch
7 restores upstream behaviour.

Run from the Mesa source root.
"""
import sys

NAME = "68-tu-no-tex-speculate.py"
PATH = "src/freedreno/vulkan/tu_shader.cc"

with open(PATH, encoding="utf-8") as f:
    text = f.read()

if "tu_z_speculate" in text:
    print(f"{NAME}: already applied")
    sys.exit(0)

edits = [
    # textures
    ("{\n   tex->can_speculate = true;\n",
     "{\n   /* Turnip Duo (68): TU_Z_SPECULATE bit 1. */\n"
     "   tex->can_speculate = tu_z_speculate(1);\n"),
    # images
    ("        instr->intrinsic == nir_intrinsic_image_deref_samples) &&\n"
     "       descriptor_valid) {\n",
     "        instr->intrinsic == nir_intrinsic_image_deref_samples) &&\n"
     "       descriptor_valid && tu_z_speculate(1)) {\n"),
    # image/texture descriptors
    ("   return bindless_resource_ir3(b, set, desc_offset, can_speculate_descriptor);\n}\n",
     "   return bindless_resource_ir3(b, set, desc_offset,\n"
     "                                can_speculate_descriptor && tu_z_speculate(4));\n}\n"),
    # UBO/SSBO loads and their descriptors
    ("   default:\n      return false;\n   }\n\n"
     "   if ((intrin->intrinsic == nir_intrinsic_load_ubo ||\n",
     "   default:\n      return false;\n   }\n\n"
     "   /* Turnip Duo (68): TU_Z_SPECULATE bits 2 and 4. */\n"
     "   can_speculate = can_speculate && tu_z_speculate(2);\n"
     "   can_speculate_descriptor = can_speculate_descriptor && tu_z_speculate(4);\n\n"
     "   if ((intrin->intrinsic == nir_intrinsic_load_ubo ||\n"),
]

for old, new in edits:
    if text.count(old) != 1:
        sys.exit(f"{NAME}: anchor not found once in {PATH}:\n{old}")
    text = text.replace(old, new)

helper = (
    "\n/* Turnip Duo (68-tu-no-tex-speculate.py): the speculation marks from\n"
    " * upstream e14b425cb70 make semi-transparent UI flicker on the A722 in Eden.\n"
    " * TU_Z_SPECULATE: 1 textures/images, 2 UBO/SSBO loads, 4 descriptors. */\n"
    "static bool\ntu_z_speculate(unsigned bit)\n{\n"
    "   static int v = -1;\n"
    "   if (v < 0)\n"
    "      v = (int) debug_get_num_option(\"TU_Z_SPECULATE\", 2);\n"
    "   return (v & bit) != 0;\n}\n"
)
anchor = "static nir_def *\nbindless_resource_ir3("
if text.count(anchor) != 1:
    sys.exit(f"{NAME}: helper anchor not found")
text = text.replace(anchor, helper + "\n" + anchor)
if '#include "util/u_debug.h"' not in text:
    text = text.replace('#include "tu_shader.h"', '#include "tu_shader.h"\n#include "util/u_debug.h"', 1)

with open(PATH, "w", encoding="utf-8", newline="\n") as f:
    f.write(text)
print(f"{NAME}: applied")
