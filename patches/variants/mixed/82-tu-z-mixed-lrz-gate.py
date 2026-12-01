#!/usr/bin/env python3
"""-mixed variant: opt-in LRZ patches (83, 84), gated on certain-sysmem passes.

83 (reuse LRZ for DONT_CARE depth) and 84 (keep LRZ through a full in-pass
depth clear) are v5.1's 02 and 31. They are only safe when the pass renders in
sysmem, and in -mixed the GMEM/sysmem choice is made after the pass is
recorded, while LRZ is set up at its start. tu_lrz_z_sysmem() is therefore
true only for passes that -mixed can never send to GMEM:

  - TU_Z_MIXED_LRZ=1 (default off; property debug.mesa.tu.z.mixed.lrz),
  - not TU_DEBUG=gmem; TU_DEBUG=sysmem always counts,
  - the A722 rules of 80 are active (TU_Z_MIXED on, chip 0x43020100),
  - autotune is not set to force GMEM (prefer_gmem, big_gmem,
    preempt_optimize),
  - no fragment density map, no MSRTSS,
  - and no attachment is loaded, multisampled or resolved: 80 sends such a
    pass to sysmem whenever autotune picks GMEM.

Still possible: a pipeline with a feedback loop (SINGLE_PRIM_MODE) bound later
in the pass forces GMEM. That is rare, and the reason this stays opt-in.

Run from the Mesa source root. All edits are applied or none.
"""
import sys

NAME = "82-tu-z-mixed-lrz-gate.py"
AT_H = "src/freedreno/vulkan/tu_autotune.h"
AT_CC = "src/freedreno/vulkan/tu_autotune.cc"
LRZ_H = "src/freedreno/vulkan/tu_lrz.h"
LRZ_CC = "src/freedreno/vulkan/tu_lrz.cc"

H_ANCHOR = "   render_mode get_optimal_mode(struct tu_cmd_buffer *cmd_buffer, rp_ctx_t *rp_ctx, rp_key_opt key_opt);\n"
H_ADD = ("\n   /* Duo fork (-mixed): true if the active config can force GMEM before the\n"
         "    * A722 rules see the pass (prefer_gmem, big_gmem, preempt_optimize).\n"
         "    */\n"
         "   bool duo_may_force_gmem() const;\n")

CC_ANCHOR = "bool\ntu_autotune::supports_preempt_latency_tracking() const\n"
CC_ADD = ("bool\ntu_autotune::duo_may_force_gmem() const\n"
          "{\n"
          "   const auto config = active_config.load();\n"
          "   return config.is_enabled(algorithm::PREFER_GMEM) ||\n"
          "          config.test(mod_flag::BIG_GMEM) ||\n"
          "          config.test(mod_flag::PREEMPT_OPTIMIZE);\n"
          "}\n\n")

LRZ_H_DECL = "\nbool\ntu_lrz_z_sysmem(struct tu_cmd_buffer *cmd);\n"

LRZ_CC_FN = r'''
#include "util/u_debug.h"

/* Duo fork (-mixed): see patches/variants/mixed/82-tu-z-mixed-lrz-gate.py. */
DEBUG_GET_ONCE_BOOL_OPTION(tu_z_mixed_lrz, "TU_Z_MIXED_LRZ", false)
DEBUG_GET_ONCE_BOOL_OPTION(tu_z_mixed_lrz_rules, "TU_Z_MIXED", true)

bool
tu_lrz_z_sysmem(struct tu_cmd_buffer *cmd)
{
   if (!debug_get_option_tu_z_mixed_lrz() || TU_DEBUG(GMEM))
      return false;
   if (TU_DEBUG(SYSMEM))
      return true;
   if (!debug_get_option_tu_z_mixed_lrz_rules() ||
       (cmd->device->physical_device->dev_id.chip_id & 0xffffffffull) != 0x43020100)
      return false;
   if (!cmd->device->autotune || cmd->device->autotune->duo_may_force_gmem())
      return false;

   const struct tu_render_pass *pass = cmd->state.pass;
   if (!pass || pass->has_fdm || pass->has_msrtss)
      return false;
   for (uint32_t i = 0; i < pass->attachment_count; i++) {
      const struct tu_render_pass_attachment *att = &pass->attachments[i];
      if (att->load || att->load_stencil || att->will_be_resolved || att->samples > 1)
         return false;
   }
   return true;
}
'''


def main():
    ah = open(AT_H, encoding="utf-8").read()
    ac = open(AT_CC, encoding="utf-8").read()
    lh = open(LRZ_H, encoding="utf-8").read()
    lc = open(LRZ_CC, encoding="utf-8").read()
    if "duo_may_force_gmem" in ah:
        print(f"{NAME}: already applied")
        return
    for path, s, a in ((AT_H, ah, H_ANCHOR), (AT_CC, ac, CC_ANCHOR),
                       (LRZ_H, lh, "\n#endif /* TU_LRZ_H */")):
        if s.count(a) != 1:
            sys.exit(f"{NAME}: anchor not found once in {path}")
    ah = ah.replace(H_ANCHOR, H_ANCHOR + H_ADD)
    ac = ac.replace(CC_ANCHOR, CC_ADD + CC_ANCHOR)
    lh = lh.replace("\n#endif /* TU_LRZ_H */", LRZ_H_DECL + "\n#endif /* TU_LRZ_H */")
    lc = lc.rstrip("\n") + "\n" + LRZ_CC_FN
    open(AT_H, "w", encoding="utf-8").write(ah)
    open(AT_CC, "w", encoding="utf-8").write(ac)
    open(LRZ_H, "w", encoding="utf-8").write(lh)
    open(LRZ_CC, "w", encoding="utf-8").write(lc)
    print(f"{NAME}: applied (TU_Z_MIXED_LRZ default off)")


if __name__ == "__main__":
    main()
