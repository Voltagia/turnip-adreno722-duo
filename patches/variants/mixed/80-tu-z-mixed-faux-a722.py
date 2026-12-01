#!/usr/bin/env python3
"""-mixed variant: faux123's per-pass GMEM/sysmem rules for the Adreno 722.

Read from faux123's turnip v1.2.10 libvulkan_freedreno.so (Mesa 26.3.0-devel
dd45fd0baa): the four "A722 ..." reason strings, the code that sets them, and
its constants. Their source is not public; this re-implements that logic on
74920caa:

  * The autotune algorithm goes back to upstream's default (BANDWIDTH). The
    standard build's 36-tu-z-sysmem-only.py makes it PREFER_SYSMEM.
  * A pass that uses a fragment density map renders in sysmem
    ("A722 fragment density map in sysmem").
  * When autotune itself picked GMEM (no forced reason set), the pass goes back
    to sysmem if
      - it needs 25 or more GMEM tiles ................... "A722 bin cap"
      - vertices x tiles is over 16,000,000 .............. "A722 vertices x bins"
      - no attachment is loaded and none is multisampled
        or resolved ...................................... "A722 no-load pass"
  * Vertices are counted per pass: vertexCount/indexCount x instanceCount of
    direct draws. Indirect draws cannot be counted on the CPU and add nothing.

Only on the Adreno 722: chip_id 0x43020100 in the low 32 bits (Mesa also
lists 0xffff43020100, any upper 16 bits). TU_Z_MIXED=0 turns the A722 rules
off (autotune stays BANDWIDTH); TU_Z_MIXED_TILES (default 25, sysmem at >= this)
and TU_Z_MIXED_VXB (vertices x tiles, default 16000000) tune them. On Android
each also works as a property: adb shell setprop debug.mesa.tu.z.mixed.tiles 20
(Mesa lowercases the name and turns '_' into '.').

Run from the Mesa source root. All edits are applied or none.
"""
import re
import sys

NAME = "80-tu-z-mixed-faux-a722.py"
AT = "src/freedreno/vulkan/tu_autotune.cc"
CBH = "src/freedreno/vulkan/tu_cmd_buffer.h"
CB = "src/freedreno/vulkan/tu_cmd_buffer.cc"

HELPERS = r'''
/* Duo fork (-mixed variant): faux123's A722 rules, see
 * patches/variants/mixed/80-tu-z-mixed-faux-a722.py. Option names are short
 * enough for Android properties (debug.mesa.tu.z.mixed..., 31 chars max).
 */
DEBUG_GET_ONCE_BOOL_OPTION(tu_z_mixed, "TU_Z_MIXED", true)
DEBUG_GET_ONCE_NUM_OPTION(tu_z_mixed_tiles, "TU_Z_MIXED_TILES", 25)
DEBUG_GET_ONCE_NUM_OPTION(tu_z_mixed_vxb, "TU_Z_MIXED_VXB", 16000000)

static bool
tu_z_mixed_a722(const struct tu_cmd_buffer *cmd)
{
   /* Mesa lists the A722 as 0x43020100 and 0xffff43020100 (any upper 16 bits),
    * so compare the low 32 bits only.
    */
   return debug_get_option_tu_z_mixed() &&
          (cmd->device->physical_device->dev_id.chip_id & 0xffffffffull) == 0x43020100;
}

static const char *
tu_z_mixed_veto(struct tu_cmd_buffer *cmd)
{
   const uint64_t max_tiles = (uint64_t) debug_get_option_tu_z_mixed_tiles();
   const uint64_t max_vxb = (uint64_t) debug_get_option_tu_z_mixed_vxb();

   const struct tu_render_pass *pass = cmd->state.pass;
   const struct tu_vsc_config *vsc = tu_vsc_config(cmd, cmd->state.tiling);
   uint64_t tiles = (uint64_t) vsc->tile_count.width * vsc->tile_count.height;

   if (tiles >= max_tiles)
      return "A722 bin cap";
   if (tiles && cmd->state.rp.duo_vertex_count * tiles > max_vxb)
      return "A722 vertices x bins";

   bool keep = false;
   for (uint32_t i = 0; i < pass->attachment_count; i++) {
      const struct tu_render_pass_attachment *att = &pass->attachments[i];
      if (att->load || att->load_stencil || att->will_be_resolved || att->samples > 1) {
         keep = true;
         break;
      }
   }
   if (!keep)
      return "A722 no-load pass";
   return NULL;
}
'''

FILTER_OLD = '''   tu_autotune::render_mode optimal_mode =
      cmd->device->autotune->get_optimal_mode(cmd, rp_ctx, rp_key);

   return optimal_mode == tu_autotune::render_mode::SYSMEM;
}
'''
FILTER_NEW = '''   if (tu_z_mixed_a722(cmd) && cmd->state.pass->has_fdm) {
      cmd->state.rp.force_render_mode_reason = "A722 fragment density map in sysmem";
      return true;
   }

   tu_autotune::render_mode optimal_mode =
      cmd->device->autotune->get_optimal_mode(cmd, rp_ctx, rp_key);

   /* Duo fork (-mixed): veto autotune's own GMEM picks, not forced ones. */
   if (optimal_mode == tu_autotune::render_mode::GMEM &&
       !cmd->state.rp.force_render_mode_reason && tu_z_mixed_a722(cmd)) {
      const char *veto = tu_z_mixed_veto(cmd);
      if (veto) {
         cmd->state.rp.force_render_mode_reason = veto;
         return true;
      }
   }

   return optimal_mode == tu_autotune::render_mode::SYSMEM;
}
'''

COUNT = {
    # function signature tail -> (anchor inside body, count expression)
    "tu_CmdDraw(": ("   tu6_emit_vs_params(cmd, 0, firstVertex, firstInstance);\n",
                    "   cmd->state.rp.duo_vertex_count += (uint64_t) vertexCount * MAX2(instanceCount, 1);\n"),
    "tu_CmdDrawIndexed(": ("   tu6_emit_vs_params(cmd, 0, vertexOffset, firstInstance);\n",
                           "   cmd->state.rp.duo_vertex_count += (uint64_t) indexCount * MAX2(instanceCount, 1);\n"),
}
MULTI = {
    "tu_CmdDrawMultiEXT(": ("pVertexInfo", "vertexCount", "VkMultiDrawInfoEXT"),
    "tu_CmdDrawMultiIndexedEXT(": ("pIndexInfo", "indexCount", "VkMultiDrawIndexedInfoEXT"),
}


def func_span(s, sig):
    i = s.index("\n" + sig) + 1
    j = s.index("\n}\n", i) + 3
    return i, j


def main():
    at = open(AT, encoding="utf-8").read()
    cbh = open(CBH, encoding="utf-8").read()
    cb = open(CB, encoding="utf-8").read()
    if "duo_vertex_count" in cbh:
        print(f"{NAME}: already applied")
        return

    # 1. autotune default back to upstream
    old = "   DEFAULT = PREFER_SYSMEM, /* Default algorithm for Adreno 722 1 MiB GMEM. */"
    if at.count(old) != 1:
        sys.exit(f"{NAME}: PREFER_SYSMEM default (from 36) not found in {AT}")
    at = at.replace(old, "   DEFAULT = BANDWIDTH, /* -mixed: upstream default, A722 rules in tu_cmd_buffer.cc */")

    # 2. per-pass vertex count field + merge
    a = "   uint32_t drawcall_count;\n"
    if cbh.count(a) != 1:
        sys.exit(f"{NAME}: drawcall_count not found once in {CBH}")
    cbh = cbh.replace(a, a + "   /* Duo fork (-mixed): direct-draw vertices x instances in this pass. */\n"
                          "   uint64_t duo_vertex_count;\n")
    a = "   dst->drawcall_count += src->drawcall_count;\n"
    if cb.count(a) != 1:
        sys.exit(f"{NAME}: drawcall_count merge not found once in {CB}")
    cb = cb.replace(a, a + "   dst->duo_vertex_count += src->duo_vertex_count;\n")

    # 3. counting in the draw entry points
    for sig, (anchor, add) in COUNT.items():
        i, j = func_span(cb, sig)
        body = cb[i:j]
        if body.count(anchor) != 1:
            sys.exit(f"{NAME}: anchor not found in {sig}")
        cb = cb[:i] + body.replace(anchor, add + anchor) + cb[j:]
    for sig, (arr, field, typ) in MULTI.items():
        i, j = func_span(cb, sig)
        body = cb[i:j]
        anchor = "   if (!drawCount)\n      return;\n"
        if body.count(anchor) != 1:
            sys.exit(f"{NAME}: drawCount check not found in {sig}")
        add = (anchor +
               "\n   for (uint32_t d = 0; d < drawCount; d++) {\n"
               f"      const {typ} *di = (const {typ} *)((const uint8_t *) {arr} + (size_t) d * stride);\n"
               f"      cmd->state.rp.duo_vertex_count += (uint64_t) di->{field} * MAX2(instanceCount, 1);\n"
               "   }\n")
        cb = cb[:i] + body.replace(anchor, add) + cb[j:]

    # 4. rules around the autotune call in use_sysmem_rendering()
    if cb.count(FILTER_OLD) != 1:
        sys.exit(f"{NAME}: get_optimal_mode call not found once in {CB}")
    cb = cb.replace(FILTER_OLD, FILTER_NEW)
    m = re.search(r"\ntemplate <chip CHIP>\nstatic bool\nuse_sysmem_rendering\(|\nstatic bool\nuse_sysmem_rendering\(", cb)
    if not m:
        sys.exit(f"{NAME}: use_sysmem_rendering() not found in {CB}")
    cb = cb[:m.start()] + "\n#include \"util/u_debug.h\"\n" + HELPERS + cb[m.start():]

    open(AT, "w", encoding="utf-8").write(at)
    open(CBH, "w", encoding="utf-8").write(cbh)
    open(CB, "w", encoding="utf-8").write(cb)
    print(f"{NAME}: applied (autotune BANDWIDTH, A722 vetoes: tiles>=25, verts x tiles>16M, no-load)")


if __name__ == "__main__":
    main()
