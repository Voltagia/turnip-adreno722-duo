#!/usr/bin/env python3
"""Render passes that attach one image twice render in system memory. On by default.

Breath of the Wild's G-buffer passes attach the albedo and another buffer twice each (colour
slots 1 = 2, 3 = 4, write mask 0 on the duplicates; found by Peanuts Native). Eden passes both
slots to Vulkan as two attachments with the same image view. In system memory that is harmless:
both point at the same memory and the duplicates write nothing. In tile memory (GMEM, -auto and
-mixed) each attachment gets its own GMEM area: both are loaded, the draws write one, and at the
end of the pass both are stored, so the unwritten copy stored last overwrites what the pass drew.
On the Duo the albedo was lost now and then (Link black, walls flat grey) whenever the autotuner
picked GMEM for such a pass.

Here, at vkCmdBeginRenderPass2, a pass whose user attachments include two views of the same image
at the same mip level and first layer is forced to system memory, as the standard package does
for every pass. TU_DUO_ALIAS_SYSMEM=0 (read at device creation) turns it off.

Run from the Mesa source root.
"""
import sys

NAME = "76-fd722-aliased-attachments-sysmem.py"
ENV = "TU_DUO_ALIAS_SYSMEM"


def edit(path, old, new, count=1):
    with open(path, encoding="utf-8") as f:
        text = f.read()
    if new in text:
        return
    n = text.count(old)
    if n != count:
        sys.exit(f"{NAME}: {path}: expected {count} match(es), found {n}:\n{old}")
    with open(path, "w", encoding="utf-8", newline="\n") as f:
        f.write(text.replace(old, new))


VK = "src/freedreno/vulkan/"

edit(VK + "tu_device.h",
     "   bool use_lrz;\n",
     "   bool use_lrz;\n"
     "   /* Turnip Duo (76): passes attaching one image twice render in sysmem. */\n"
     "   bool duo_alias_sysmem;\n")

edit(VK + "tu_device.cc",
     "   device->use_lrz = !TU_DEBUG_START(NOLRZ);\n",
     "   device->use_lrz = !TU_DEBUG_START(NOLRZ);\n"
     f"   device->duo_alias_sysmem = debug_get_bool_option(\"{ENV}\", true);\n")

edit(VK + "tu_cmd_buffer.cc",
     "   for (unsigned i = 0; i < pass->user_attachment_count; i++) {\n"
     "      cmd->state.attachments[i] = pAttachmentInfo ?\n"
     "         tu_image_view_from_handle(pAttachmentInfo->pAttachments[i]) :\n"
     "         cmd->state.framebuffer->attachments[i];\n"
     "   }\n",
     "   for (unsigned i = 0; i < pass->user_attachment_count; i++) {\n"
     "      cmd->state.attachments[i] = pAttachmentInfo ?\n"
     "         tu_image_view_from_handle(pAttachmentInfo->pAttachments[i]) :\n"
     "         cmd->state.framebuffer->attachments[i];\n"
     "   }\n"
     "\n"
     "   /* Turnip Duo (76): one image attached twice gets two GMEM areas, and the copy the pass\n"
     "    * did not write is stored over the one it did, so such a pass renders in sysmem.\n"
     "    */\n"
     "   if (cmd->device->duo_alias_sysmem && !cmd->state.rp.disable_gmem) {\n"
     "      for (unsigned i = 0; i < pass->user_attachment_count; i++) {\n"
     "         const struct tu_image_view *a = cmd->state.attachments[i];\n"
     "         if (!a)\n"
     "            continue;\n"
     "         for (unsigned j = i + 1; j < pass->user_attachment_count; j++) {\n"
     "            const struct tu_image_view *b = cmd->state.attachments[j];\n"
     "            if (b && b->image == a->image &&\n"
     "                b->vk.base_mip_level == a->vk.base_mip_level &&\n"
     "                b->vk.base_array_layer == a->vk.base_array_layer) {\n"
     "               cmd->state.rp.disable_gmem = true;\n"
     "               cmd->state.rp.force_render_mode_reason =\n"
     "                  \"one image attached twice (Turnip Duo 76)\";\n"
     "               break;\n"
     "            }\n"
     "         }\n"
     "         if (cmd->state.rp.disable_gmem)\n"
     "            break;\n"
     "      }\n"
     "   }\n")

print(f"{NAME}: {ENV} (default on)")
