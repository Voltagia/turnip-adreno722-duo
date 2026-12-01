#!/usr/bin/env python3
"""-mixed variant: one cache flush + WFI for all render-pass-start sysmem clears.

Upstream clears each attachment at the start of a sysmem pass with a 2D blit
and then, per attachment, cleans CCU color (and depth) and waits for the GPU to
go idle (WFI). A pass that clears a color and a depth attachment therefore
stalls the GPU twice before its first draw. faux123's v1.2.8 notes say the Duo
"sends the clears at the start of a pass as one group".

This keeps every clear as it is and emits the same flush events once, after the
last clear of the subpass, followed by a single WFI:
  CCU_CLEAN_COLOR, then CCU_CLEAN_DEPTH + CCU_INVALIDATE_DEPTH if a depth or
  stencil attachment was cleared, CCU_INVALIDATE_COLOR if a color one was.
The clears write different attachments and nothing reads them in between, so
the flushes only have to be done before the first draw.

tu_clear_sysmem_attachment() is only called from tu_emit_subpass_begin_sysmem().
TU_Z_BATCH_CLEARS=0 restores the per-attachment flushes.

Run from the Mesa source root. All edits are applied or none.
"""
import sys

NAME = "81-tu-z-batch-pass-start-clears.py"
CLEAR = "src/freedreno/vulkan/tu_clear_blit.cc"
CB = "src/freedreno/vulkan/tu_cmd_buffer.cc"

HELPER = '''
/* Duo fork (-mixed): see 81-tu-z-batch-pass-start-clears.py. */
static bool
tu_z_batch_clears(void)
{
   static int v = -1;
   if (v < 0)
      v = debug_get_bool_option("TU_Z_BATCH_CLEARS", true);
   return v;
}
'''

CLEAR_OLD = '''   if (vk_format_is_depth_or_stencil(attachment->format)) {
      tu_emit_event_write<CHIP>(cmd, cs, FD_CCU_CLEAN_COLOR);
      tu_emit_event_write<CHIP>(cmd, cs, FD_CCU_CLEAN_DEPTH);
      tu_emit_event_write<CHIP>(cmd, cs, FD_CCU_INVALIDATE_DEPTH);
   } else {
      tu_emit_event_write<CHIP>(cmd, cs, FD_CCU_CLEAN_COLOR);
      tu_emit_event_write<CHIP>(cmd, cs, FD_CCU_INVALIDATE_COLOR);
   }

   tu_cs_emit_wfi(cs);
}
TU_GENX(tu_clear_sysmem_attachment);
'''
CLEAR_NEW = '''   /* Duo fork (-mixed): the caller flushes once for all pass-start clears. */
   if (tu_z_batch_clears())
      return;

   if (vk_format_is_depth_or_stencil(attachment->format)) {
      tu_emit_event_write<CHIP>(cmd, cs, FD_CCU_CLEAN_COLOR);
      tu_emit_event_write<CHIP>(cmd, cs, FD_CCU_CLEAN_DEPTH);
      tu_emit_event_write<CHIP>(cmd, cs, FD_CCU_INVALIDATE_DEPTH);
   } else {
      tu_emit_event_write<CHIP>(cmd, cs, FD_CCU_CLEAN_COLOR);
      tu_emit_event_write<CHIP>(cmd, cs, FD_CCU_INVALIDATE_COLOR);
   }

   tu_cs_emit_wfi(cs);
}
TU_GENX(tu_clear_sysmem_attachment);
'''

LOOP_OLD = '''   for (uint32_t i = 0; i < cmd->state.pass->attachment_count; ++i) {
      struct tu_render_pass_attachment *att = &cmd->state.pass->attachments[i];
      if (att->clear_mask && att->first_subpass_idx == subpass_idx)
         tu_clear_sysmem_attachment<CHIP>(cmd, cs, i);
   }
'''
LOOP_NEW = '''   bool cleared_color = false, cleared_ds = false;
   for (uint32_t i = 0; i < cmd->state.pass->attachment_count; ++i) {
      struct tu_render_pass_attachment *att = &cmd->state.pass->attachments[i];
      if (att->clear_mask && att->first_subpass_idx == subpass_idx) {
         tu_clear_sysmem_attachment<CHIP>(cmd, cs, i);
         if (vk_format_is_depth_or_stencil(att->format))
            cleared_ds = true;
         else
            cleared_color = true;
      }
   }

   /* Duo fork (-mixed): one flush + WFI for all of the clears above. */
   if (tu_z_batch_clears() && (cleared_color || cleared_ds)) {
      tu_emit_event_write<CHIP>(cmd, cs, FD_CCU_CLEAN_COLOR);
      if (cleared_ds) {
         tu_emit_event_write<CHIP>(cmd, cs, FD_CCU_CLEAN_DEPTH);
         tu_emit_event_write<CHIP>(cmd, cs, FD_CCU_INVALIDATE_DEPTH);
      }
      if (cleared_color)
         tu_emit_event_write<CHIP>(cmd, cs, FD_CCU_INVALIDATE_COLOR);
      tu_cs_emit_wfi(cs);
   }
'''

FN_ANCHOR = "/* Emits sysmem clears that are first used in this subpass. */\n"


def main():
    c = open(CLEAR, encoding="utf-8").read()
    b = open(CB, encoding="utf-8").read()
    if "tu_z_batch_clears" in c:
        print(f"{NAME}: already applied")
        return
    for path, s, a in ((CLEAR, c, CLEAR_OLD), (CB, b, LOOP_OLD), (CB, b, FN_ANCHOR)):
        if s.count(a) != 1:
            sys.exit(f"{NAME}: anchor not found once in {path}: {a.strip().splitlines()[0]}")
    c = c.replace(CLEAR_OLD, CLEAR_NEW)
    i = c.index("template <chip CHIP>\nvoid\ntu_clear_sysmem_attachment(")
    c = c[:i] + '#include "util/u_debug.h"\n' + HELPER + "\n" + c[i:]
    b = b.replace(LOOP_OLD, LOOP_NEW)
    b = b.replace(FN_ANCHOR, '#include "util/u_debug.h"\n' + HELPER + "\n" + FN_ANCHOR)
    open(CLEAR, "w", encoding="utf-8").write(c)
    open(CB, "w", encoding="utf-8").write(b)
    print(f"{NAME}: applied (TU_Z_BATCH_CLEARS default on)")


if __name__ == "__main__":
    main()
