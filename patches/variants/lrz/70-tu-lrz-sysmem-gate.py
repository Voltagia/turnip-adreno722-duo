#!/usr/bin/env python3
"""-lrz variant, part 1: tu_lrz_z_sysmem(), the gate used by 71 and 72.

v5.1's LRZ patches (02-tu-lrz-reuse-dont-care-in-sysmem, 31-tu-z-lrz-rescue)
only ran with TU_DEBUG=sysmem. Since v7, this fork renders in sysmem through
tu_autotune's PREFER_SYSMEM default (36-tu-z-sysmem-only.py) instead, so that
check is never true. tu_lrz_z_sysmem() is true when render passes are expected
to render in sysmem:

  - TU_DEBUG=sysmem, or the active autotune algorithm is PREFER_SYSMEM
    (the default here; debug.mesa.tu_autotune_algo=bandwidth turns it off),
  - not TU_DEBUG=gmem,
  - and the current pass does not use a fragment density map or MSRTSS,
    which autotune always sends to GMEM.

A pass whose pipelines turn on SINGLE_PRIM_MODE (feedback loops) also goes to
GMEM, but that is only known after recording; such passes are rare.

Adds tu_autotune::prefers_sysmem() because the algorithm enum is private to
tu_autotune.cc. Run from the Mesa source root. All edits are applied or none.
"""
import sys

NAME = "70-tu-lrz-sysmem-gate.py"
AT_H = "src/freedreno/vulkan/tu_autotune.h"
AT_CC = "src/freedreno/vulkan/tu_autotune.cc"
LRZ_H = "src/freedreno/vulkan/tu_lrz.h"
LRZ_CC = "src/freedreno/vulkan/tu_lrz.cc"

EDITS = [
    (AT_H,
     "   render_mode get_optimal_mode(struct tu_cmd_buffer *cmd_buffer, rp_ctx_t *rp_ctx, rp_key_opt key_opt);\n",
     "   render_mode get_optimal_mode(struct tu_cmd_buffer *cmd_buffer, rp_ctx_t *rp_ctx, rp_key_opt key_opt);\n"
     "\n"
     "   /* Duo fork: true when the active algorithm is PREFER_SYSMEM. */\n"
     "   bool prefers_sysmem() const;\n"),
    (AT_CC,
     "bool\ntu_autotune::supports_preempt_latency_tracking() const\n",
     "bool\ntu_autotune::prefers_sysmem() const\n"
     "{\n"
     "   return active_config.load().is_enabled(algorithm::PREFER_SYSMEM);\n"
     "}\n"
     "\n"
     "bool\ntu_autotune::supports_preempt_latency_tracking() const\n"),
]

LRZ_H_DECL = "\nbool\ntu_lrz_z_sysmem(struct tu_cmd_buffer *cmd);\n"

LRZ_CC_FN = '''
/* Duo fork (-lrz variant): see patches/variants/lrz/70-tu-lrz-sysmem-gate.py. */
bool
tu_lrz_z_sysmem(struct tu_cmd_buffer *cmd)
{
   if (TU_DEBUG(GMEM))
      return false;
   if (!TU_DEBUG(SYSMEM) &&
       !(cmd->device->autotune && cmd->device->autotune->prefers_sysmem()))
      return false;
   const struct tu_render_pass *pass = cmd->state.pass;
   if (pass && (pass->has_fdm || pass->has_msrtss))
      return false;
   return true;
}
'''


def main():
    files = {}
    for path, old, new in EDITS:
        s = files.get(path) or open(path, encoding="utf-8").read()
        if "prefers_sysmem" in s and path in (AT_H, AT_CC):
            print(f"{NAME}: already applied")
            return
        if s.count(old) != 1:
            sys.exit(f"{NAME}: anchor not found once in {path}")
        files[path] = s.replace(old, new)

    h = open(LRZ_H, encoding="utf-8").read()
    anchor = "\n#endif /* TU_LRZ_H */"
    if h.count(anchor) != 1:
        sys.exit(f"{NAME}: include guard end not found in {LRZ_H}")
    files[LRZ_H] = h.replace(anchor, LRZ_H_DECL + anchor)

    c = open(LRZ_CC, encoding="utf-8").read()
    # Declared in tu_lrz.h, so it can go at the end, after every include.
    files[LRZ_CC] = c.rstrip("\n") + "\n" + LRZ_CC_FN

    for path, s in files.items():
        open(path, "w", encoding="utf-8").write(s)
    print(f"{NAME}: applied")


if __name__ == "__main__":
    main()
