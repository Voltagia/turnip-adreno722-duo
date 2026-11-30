#!/usr/bin/env python3
"""-mixed variant: choose GMEM or sysmem pass by pass on the Adreno 722.

The standard build sends almost every render pass to sysmem (36: autotune
default PREFER_SYSMEM). faux123's Turnip builds (v1.2.3, measured on the
Retroid Pocket Duo) pick per pass instead, and describe the rule as: passes
that load nothing, passes that need many tiles and passes with heavy geometry
are faster straight to memory; passes that load the previous picture are
faster in GMEM. Their code is not public; this is a fresh implementation of
that rule, inside tu_autotune::get_optimal_mode(), after the upstream checks
that force GMEM (feedback loops, FDM, MSRTSS):

  1. no attachment is loaded (LOAD_OP_LOAD) ..................... sysmem
  2. more than TU_Z_MIXED_MAX_TILES GMEM tiles (default 12) ...... sysmem
  3. more than TU_Z_MIXED_MAX_DRAWS draws (default 400) or
     tessellation .................................................. sysmem
  4. otherwise (loads the previous contents, few tiles, light) .... GMEM

Only active while the autotune algorithm is PREFER_SYSMEM (this fork's
default). TU_Z_MIXED=0 goes back to plain PREFER_SYSMEM; TU_DEBUG=sysmem,
TU_DEBUG=gmem and debug.mesa.tu_autotune_algo keep working as before.
The thresholds are guesses to be tuned on the device.

Run from the Mesa source root.
"""
import sys

NAME = "80-tu-z-mixed-sysmem-gmem.py"
PATH = "src/freedreno/vulkan/tu_autotune.cc"

ANCHOR = "   constexpr render_mode default_mode = render_mode::SYSMEM;\n"

RULE = r'''
   /* Duo fork (-mixed variant, 80-tu-z-mixed-sysmem-gmem.py): per-pass
    * GMEM/sysmem choice for the Adreno 722 while PREFER_SYSMEM is active.
    */
   if (config.is_enabled(algorithm::PREFER_SYSMEM) && tu_z_mixed_enabled()) {
      bool loads = false;
      for (uint32_t i = 0; i < pass->attachment_count; i++) {
         const struct tu_render_pass_attachment *att = &pass->attachments[i];
         if (att->load || att->load_stencil) {
            loads = true;
            break;
         }
      }

      const struct tu_tiling_config *tiling = cmd_state->tiling;
      uint32_t tiles = tiling ? tiling->vsc.tile_count.width * tiling->vsc.tile_count.height : UINT32_MAX;

      if (!loads)
         return forced("Duo mixed: loads nothing", render_mode::SYSMEM);
      if (tiles > tu_z_mixed_max_tiles())
         return forced("Duo mixed: many tiles", render_mode::SYSMEM);
      if (rp_state->has_tess || rp_state->drawcall_count > tu_z_mixed_max_draws())
         return forced("Duo mixed: heavy geometry", render_mode::SYSMEM);
      return forced("Duo mixed: loads previous contents", render_mode::GMEM);
   }
'''

HELPERS_ANCHOR = '#include "tu_cmd_buffer.h"\n'

HELPERS = r'''
#include "util/u_debug.h"

/* Duo fork (-mixed variant): see 80-tu-z-mixed-sysmem-gmem.py. */
static bool
tu_z_mixed_enabled(void)
{
   static int v = -1;
   if (v < 0)
      v = debug_get_bool_option("TU_Z_MIXED", true);
   return v;
}

static uint32_t
tu_z_mixed_max_tiles(void)
{
   static int64_t v = -1;
   if (v < 0)
      v = debug_get_num_option("TU_Z_MIXED_MAX_TILES", 12);
   return (uint32_t) v;
}

static uint32_t
tu_z_mixed_max_draws(void)
{
   static int64_t v = -1;
   if (v < 0)
      v = debug_get_num_option("TU_Z_MIXED_MAX_DRAWS", 400);
   return (uint32_t) v;
}
'''


def main():
    s = open(PATH, encoding="utf-8").read()
    if "tu_z_mixed_enabled" in s:
        print(f"{NAME}: already applied")
        return
    for a in (ANCHOR, HELPERS_ANCHOR):
        if s.count(a) != 1:
            sys.exit(f"{NAME}: anchor not found once in {PATH}: {a.strip()}")
    s = s.replace(HELPERS_ANCHOR, HELPERS_ANCHOR + HELPERS, 1)
    s = s.replace(ANCHOR, ANCHOR + RULE, 1)
    open(PATH, "w", encoding="utf-8").write(s)
    print(f"{NAME}: applied (TU_Z_MIXED default on, max tiles 12, max draws 400)")


if __name__ == "__main__":
    main()
