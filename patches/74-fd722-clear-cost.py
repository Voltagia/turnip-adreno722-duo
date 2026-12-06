#!/usr/bin/env python3
"""Autotune: count generic (fast) clears as free in the SYSMEM estimate. Off by default.

tu_render_pass_bandwidth_config() charges one pixel write (att->cpp) per
pixel for every attachment cleared at pass start when the pass would render
to memory (SYSMEM). With generic clears (patch 71, a7xx_gen1
has_generic_clear) a clear of a UBWC image is a fast clear that writes the
flag buffer, not the pixels, so the estimate makes SYSMEM look more
expensive than it is and the autotuner picks GMEM more often than needed.
faux123 v1.2.8 made the same change for the Duo.

TU_AUTOTUNE_GENERIC_CLEAR_COST=1 drops that charge for attachments whose
format can be UBWC-compressed. It is read when the logical device is
created, so an app can change it per game by setting it before
vkCreateDevice (Eden Duo: "하드웨어 클리어 비용 반영", per game).
Unset or 0: unchanged.

Run from the Mesa source root.
"""
import sys

NAME = "74-fd722-clear-cost.py"
ENV = "TU_AUTOTUNE_GENERIC_CLEAR_COST"


def edit(path, old, new, count=1):
    with open(path, encoding="utf-8") as f:
        text = f.read()
    if new in text:
        return False
    n = text.count(old)
    if n != count:
        sys.exit(f"{NAME}: {path}: expected {count} match(es), found {n}:\n{old}")
    text = text.replace(old, new)
    with open(path, "w", encoding="utf-8", newline="\n") as f:
        f.write(text)
    return True


VK = "src/freedreno/vulkan/"

edit(VK + "tu_device.h",
     "   bool use_lrz;\n",
     "   bool use_lrz;\n"
     "   /* Turnip Duo (74): generic clears of UBWC attachments are free in the SYSMEM estimate. */\n"
     "   bool free_generic_clear_cost;\n")

edit(VK + "tu_device.cc",
     "   device->use_lrz = !TU_DEBUG_START(NOLRZ);\n",
     "   device->use_lrz = !TU_DEBUG_START(NOLRZ);\n"
     "   device->free_generic_clear_cost =\n"
     "      physical_device->info->props.has_generic_clear &&\n"
     f"      debug_get_bool_option(\"{ENV}\", false);\n"
     "   if (device->free_generic_clear_cost)\n"
     f"      mesa_logi(\"{ENV}: generic clears of UBWC attachments are free in the SYSMEM estimate\");\n")

edit(VK + "tu_pass.cc",
     "tu_render_pass_bandwidth_config(struct tu_render_pass *pass)\n"
     "{\n",
     "tu_render_pass_bandwidth_config(struct tu_device *device, struct tu_render_pass *pass)\n"
     "{\n")

edit(VK + "tu_pass.cc",
     "      /* approximate tu_clear_sysmem_attachment */\n"
     "      if (att->clear_mask)\n"
     "         pass->sysmem_bandwidth_per_pixel += att->cpp;\n",
     "      /* approximate tu_clear_sysmem_attachment */\n"
     "      if (att->clear_mask &&\n"
     "          !(device->free_generic_clear_cost &&\n"
     "            ubwc_possible(NULL, att->format, VK_IMAGE_TYPE_2D, 0, 0, 0,\n"
     "                          device->physical_device->info, att->samples, 1,\n"
     "                          device->use_z24uint_s8uint)))\n"
     "         pass->sysmem_bandwidth_per_pixel += att->cpp;\n")

edit(VK + "tu_pass.cc",
     "   tu_render_pass_bandwidth_config(pass);\n",
     "   tu_render_pass_bandwidth_config(device, pass);\n",
     count=2)

print(f"{NAME}: {ENV} (default off)")
