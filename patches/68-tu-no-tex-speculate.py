#!/usr/bin/env python3
"""Do not mark Vulkan texture and image loads as speculatable.

Upstream e14b425cb70 ("tu: Correctly set speculatability", 2026-08-26) sets
tex->can_speculate = true on every Vulkan texture op in lower_tex() (vtn
leaves it false for Vulkan) and adds ACCESS_CAN_SPECULATE to image loads.
With it, the semi-transparent guide box at the start of Super Mario 3D World
+ Bowser's Fury flickers in Eden on the Adreno 722. Bisected on the device
with plain upstream builds: 267c46e4351 (the commit before) is fine,
e14b425cb70 flickers; faux123's 26.3-devel build and the Qualcomm driver are
fine.

This keeps the descriptor and UBO/SSBO parts of the commit (ir3 relies on
them for UBO-to-const promotion) and only turns texture/image speculation
back off. TU_Z_TEX_SPECULATE=1 restores upstream behaviour.

Run from the Mesa source root.
"""
import sys

NAME = "68-tu-no-tex-speculate.py"
PATH = "src/freedreno/vulkan/tu_shader.cc"

with open(PATH, encoding="utf-8") as f:
    text = f.read()

if "tu_z_tex_speculate" in text:
    print(f"{NAME}: already applied")
    sys.exit(0)

edits = [
    (
        "static bool\nlower_tex(nir_builder *b, nir_tex_instr *tex, struct tu_device *dev,\n"
        "          struct tu_shader *shader, const struct tu_pipeline_layout *layout,\n"
        "          uint32_t read_only_input_attachments, bool dynamic_renderpass)\n"
        "{\n   tex->can_speculate = true;\n",
        "static bool\nlower_tex(nir_builder *b, nir_tex_instr *tex, struct tu_device *dev,\n"
        "          struct tu_shader *shader, const struct tu_pipeline_layout *layout,\n"
        "          uint32_t read_only_input_attachments, bool dynamic_renderpass)\n"
        "{\n   /* Turnip Duo (68-tu-no-tex-speculate.py): off unless TU_Z_TEX_SPECULATE=1. */\n"
        "   tex->can_speculate = tu_z_tex_speculate();\n",
    ),
    (
        "        instr->intrinsic == nir_intrinsic_image_deref_samples) &&\n"
        "       descriptor_valid) {\n",
        "        instr->intrinsic == nir_intrinsic_image_deref_samples) &&\n"
        "       descriptor_valid && tu_z_tex_speculate()) {\n",
    ),
]

for old, new in edits:
    if text.count(old) != 1:
        sys.exit(f"{NAME}: anchor not found once in {PATH}:\n{old}")
    text = text.replace(old, new)

helper = (
    "\n/* Turnip Duo (68-tu-no-tex-speculate.py): texture/image speculation from\n"
    " * upstream e14b425cb70 makes semi-transparent UI flicker on the A722 in Eden. */\n"
    "static bool\ntu_z_tex_speculate(void)\n{\n"
    "   static int v = -1;\n"
    "   if (v < 0)\n"
    "      v = debug_get_bool_option(\"TU_Z_TEX_SPECULATE\", false);\n"
    "   return v;\n}\n"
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
