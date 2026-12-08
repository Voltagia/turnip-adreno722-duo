#!/usr/bin/env python3
# Voltagia/turnip-adreno722-duo: a diagnostic, not a fix.
"""Log, per render pass, how its draws use LRZ and the depth test.

Every TU_DUO_LRZLOG seconds (default 10; 0 turns it off) the driver prints, for
about 60 ms of recorded render passes with 4 draws or more, one line each to
stderr. Peanuts Native writes a game's stderr to its log, so the lines show up
there as "[dm] [tu-lrz] ...":

  pass 1280x720 sysmem, 412 draws: LRZ on 0; off: EQUAL test 380, shader 0,
  ALWAYS/NOT_EQUAL 0, direction 0, no depth test 32, invalid 0, other 0,
  unset 0; depth test early 380, early+late 0, late 32, unset 0

- LRZ on / off: whether LRZ (the coarse early depth rejection) was on for each
  draw, and if not, the first reason tu6_calculate_lrz_state met: the draw's
  depth compare is EQUAL (or NEVER), the fragment shader writes depth or has
  side effects, ALWAYS/NOT_EQUAL, a compare direction change, no depth test or
  attachment, LRZ already invalid for the pass, or another case.
- depth test early / early+late / late: the z mode the draw ran with
  (tu6_build_depth_plane_z_mode). Early means hidden pixels are rejected
  before the fragment shader runs, late means after it.
- sysmem / gmem: how the pass was rendered.
- "invalidated: <why>" and "writes off: <why>" when Turnip disabled LRZ for
  the rest of the pass.

Run from the Mesa source root, after the other patches. Every edit applies or
the build fails: this variant is useless without its log.
"""
import sys

NAME = "99-duo-lrz-log.py"
MARKER = "TU_DUO_LRZLOG"
H = "src/freedreno/vulkan/tu_cmd_buffer.h"
LRZ = "src/freedreno/vulkan/tu_lrz.cc"
CB = "src/freedreno/vulkan/tu_cmd_buffer.cc"

WHY_ENUM = (
    '/* Voltagia/turnip-adreno722-duo, TU_DUO_LRZLOG: why LRZ is off for a draw (first reason met). */\n'
    'enum tu_duo_lrz_why {\n'
    '   TU_DUO_LRZ_UNSET = 0,\n'
    '   TU_DUO_LRZ_ON,\n'
    '   TU_DUO_LRZ_EQUAL,\n'
    '   TU_DUO_LRZ_FS,\n'
    '   TU_DUO_LRZ_ALWAYS,\n'
    '   TU_DUO_LRZ_DIR,\n'
    '   TU_DUO_LRZ_NODEPTH,\n'
    '   TU_DUO_LRZ_INVALID,\n'
    '   TU_DUO_LRZ_OTHER,\n'
    '   TU_DUO_LRZ_COUNT,\n'
    '};\n'
    '\n'
)

# (path, old, new): old must occur exactly once. For the last group, exactly one of the alternatives must.
EDITS = [
    (H, 'struct tu_render_pass_state\n{\n', WHY_ENUM + 'struct tu_render_pass_state\n{\n'),
    (H, '   uint32_t lrz_write_disabled_at_draw;\n',
        '   uint32_t lrz_write_disabled_at_draw;\n'
        '\n'
        '   /* TU_DUO_LRZLOG: per draw counts for this pass; the current reason and z mode (+1, 0 = not computed yet) */\n'
        '   uint32_t duo_lrz_draws;\n'
        '   uint32_t duo_lrz_why_n[TU_DUO_LRZ_COUNT];\n'
        '   uint32_t duo_zmode_n[5];\n'
        '   uint8_t duo_lrz_why;\n'
        '   uint8_t duo_zmode_cur;\n'),

    (LRZ, '#include "tu_cmd_buffer.h"\n',
          '#include "tu_cmd_buffer.h"\n'
          '\n'
          '/* TU_DUO_LRZLOG: keep the first reason met for this draw state. */\n'
          'static inline void\n'
          'tu_duo_lrz_why(struct tu_cmd_buffer *cmd, enum tu_duo_lrz_why why)\n'
          '{\n'
          '   if (cmd->state.rp.duo_lrz_why == TU_DUO_LRZ_OTHER || cmd->state.rp.duo_lrz_why == TU_DUO_LRZ_UNSET)\n'
          '      cmd->state.rp.duo_lrz_why = why;\n'
          '}\n'),
    (LRZ, '   struct __GRAS_LRZ_CNTL gras_lrz_cntl = { 0 };\n',
          '   struct __GRAS_LRZ_CNTL gras_lrz_cntl = { 0 };\n'
          '   cmd->state.rp.duo_lrz_why = TU_DUO_LRZ_OTHER;\n'),
    (LRZ, '   if (!cmd->state.lrz.valid) {\n      return gras_lrz_cntl;\n   }\n',
          '   if (!cmd->state.lrz.valid) {\n      tu_duo_lrz_why(cmd, TU_DUO_LRZ_INVALID);\n      return gras_lrz_cntl;\n   }\n'),
    (LRZ, '   if (a == VK_ATTACHMENT_UNUSED || !z_test_enable || !cmd->device->use_lrz)\n      return gras_lrz_cntl;\n',
          '   if (a == VK_ATTACHMENT_UNUSED || !z_test_enable || !cmd->device->use_lrz) {\n'
          '      tu_duo_lrz_why(cmd, TU_DUO_LRZ_NODEPTH);\n'
          '      return gras_lrz_cntl;\n'
          '   }\n'),
    (LRZ, '   if (disable_lrz_due_to_fs) {\n',
          '   if (disable_lrz_due_to_fs)\n      tu_duo_lrz_why(cmd, TU_DUO_LRZ_FS);\n   if (disable_lrz_due_to_fs) {\n'),
    (LRZ, '   case VK_COMPARE_OP_ALWAYS:\n   case VK_COMPARE_OP_NOT_EQUAL:\n',
          '   case VK_COMPARE_OP_ALWAYS:\n   case VK_COMPARE_OP_NOT_EQUAL:\n      tu_duo_lrz_why(cmd, TU_DUO_LRZ_ALWAYS);\n'),
    (LRZ, '   case VK_COMPARE_OP_EQUAL:\n   case VK_COMPARE_OP_NEVER:\n',
          '   case VK_COMPARE_OP_EQUAL:\n   case VK_COMPARE_OP_NEVER:\n      tu_duo_lrz_why(cmd, TU_DUO_LRZ_EQUAL);\n'),
    (LRZ, '       cmd->state.lrz.prev_direction != lrz_direction) {\n',
          '       cmd->state.lrz.prev_direction != lrz_direction) {\n      tu_duo_lrz_why(cmd, TU_DUO_LRZ_DIR);\n'),
    (LRZ, '   cmd->state.lrz.enabled = cmd->state.lrz.valid && gras_lrz_cntl.enable;\n',
          '   cmd->state.lrz.enabled = cmd->state.lrz.valid && gras_lrz_cntl.enable;\n'
          '   if (cmd->state.lrz.enabled)\n'
          '      cmd->state.rp.duo_lrz_why = TU_DUO_LRZ_ON;\n'
          '   else if (!cmd->state.lrz.valid)\n'
          '      tu_duo_lrz_why(cmd, TU_DUO_LRZ_INVALID);\n'),

    (CB, '#include "tu_cmd_buffer.h"\n',
         '#include "tu_cmd_buffer.h"\n'
         '\n'
         '#include <atomic>\n'
         '#include <stdio.h>\n'
         '#include "util/os_time.h"\n'
         '#include "util/u_debug.h"\n'),
    (CB, '   tu_cs_emit_regs(cs, GRAS_SU_DEPTH_PLANE_CNTL(CHIP, .z_mode = zmode));\n',
         '   cmd->state.rp.duo_zmode_cur = (uint8_t) MIN2((unsigned) zmode + 1, 4u);   /* TU_DUO_LRZLOG */\n'
         '   tu_cs_emit_regs(cs, GRAS_SU_DEPTH_PLANE_CNTL(CHIP, .z_mode = zmode));\n'),
    (CB, '   cmd->state.dirty &= TU_CMD_DIRTY_COMPUTE_DESC_SETS;\n   BITSET_ZERO(cmd->vk.dynamic_graphics_state.dirty);\n   return VK_SUCCESS;\n}\n',
         '   /* TU_DUO_LRZLOG: this draw, with the LRZ and z mode state it was recorded with */\n'
         '   rp->duo_lrz_draws++;\n'
         '   rp->duo_lrz_why_n[MIN2(rp->duo_lrz_why, TU_DUO_LRZ_COUNT - 1)]++;\n'
         '   rp->duo_zmode_n[MIN2(rp->duo_zmode_cur, 4)]++;\n'
         '\n'
         '   cmd->state.dirty &= TU_CMD_DIRTY_COMPUTE_DESC_SETS;\n   BITSET_ZERO(cmd->vk.dynamic_graphics_state.dirty);\n   return VK_SUCCESS;\n}\n'),
    (CB, 'template <chip CHIP>\nvoid\ntu_cmd_render(struct tu_cmd_buffer *cmd_buffer,\n',
         'DEBUG_GET_ONCE_NUM_OPTION(tu_duo_lrzlog, "TU_DUO_LRZLOG", 10)\n'
         '\n'
         'static std::atomic<int64_t> tu_duo_lrzlog_window_end{0};\n'
         'static std::atomic<int64_t> tu_duo_lrzlog_next{0};\n'
         '\n'
         '/* TU_DUO_LRZLOG (seconds, default 10, 0 off): every that many seconds, about 60 ms of render passes with 4 draws\n'
         ' * or more, one stderr line each (Peanuts Native puts a game\'s stderr in its log).\n'
         ' */\n'
         'static void\n'
         'tu_duo_lrz_log(struct tu_cmd_buffer *cmd, bool sysmem)\n'
         '{\n'
         '   const struct tu_render_pass_state *rp = &cmd->state.rp;\n'
         '   const int64_t every = debug_get_option_tu_duo_lrzlog();\n'
         '   if (every <= 0 || rp->duo_lrz_draws < 4)\n'
         '      return;\n'
         '   const int64_t now = os_time_get_nano();\n'
         '   if (now >= tu_duo_lrzlog_window_end.load(std::memory_order_relaxed)) {\n'
         '      int64_t next = tu_duo_lrzlog_next.load(std::memory_order_relaxed);\n'
         '      if (now < next || !tu_duo_lrzlog_next.compare_exchange_strong(next, now + every * 1000000000ll))\n'
         '         return;\n'
         '      tu_duo_lrzlog_window_end.store(now + 60000000ll, std::memory_order_relaxed);\n'
         '      fprintf(stderr, "[dm] [tu-lrz] sample (every %lld s, TU_DUO_LRZLOG): render passes recorded in the next 60 ms\\n",\n'
         '              (long long) every);\n'
         '   }\n'
         '   const VkExtent2D ext = cmd->state.render_areas[0].extent;\n'
         '   const uint32_t *w = rp->duo_lrz_why_n, *z = rp->duo_zmode_n;\n'
         '   fprintf(stderr,\n'
         '           "[dm] [tu-lrz] pass %ux%u %s, %u draws: LRZ on %u; off: EQUAL test %u, shader %u, ALWAYS/NOT_EQUAL %u, "\n'
         '           "direction %u, no depth test %u, invalid %u, other %u, unset %u; depth test early %u, early+late %u, "\n'
         '           "late %u, unset %u%s%s%s%s\\n",\n'
         '           ext.width, ext.height, sysmem ? "sysmem" : "gmem", rp->duo_lrz_draws, w[TU_DUO_LRZ_ON],\n'
         '           w[TU_DUO_LRZ_EQUAL], w[TU_DUO_LRZ_FS], w[TU_DUO_LRZ_ALWAYS], w[TU_DUO_LRZ_DIR], w[TU_DUO_LRZ_NODEPTH],\n'
         '           w[TU_DUO_LRZ_INVALID], w[TU_DUO_LRZ_OTHER], w[TU_DUO_LRZ_UNSET], z[A6XX_EARLY_Z + 1],\n'
         '           z[A6XX_EARLY_Z_LATE_Z + 1], z[A6XX_LATE_Z + 1], z[0],\n'
         '           rp->lrz_disable_reason ? "; invalidated: " : "", rp->lrz_disable_reason ? rp->lrz_disable_reason : "",\n'
         '           rp->lrz_write_disable_reason ? "; writes off: " : "",\n'
         '           rp->lrz_write_disable_reason ? rp->lrz_write_disable_reason : "");\n'
         '   fflush(stderr);\n'
         '}\n'
         '\n'
         'template <chip CHIP>\nvoid\ntu_cmd_render(struct tu_cmd_buffer *cmd_buffer,\n'),
]

# The render dispatch: as the auto variant's patch leaves it, or as upstream has it.
DISPATCH = [
    ('   if (sysmem)\n      tu_cmd_render_sysmem<CHIP>(cmd_buffer, rp_ctx);\n',
     '   tu_duo_lrz_log(cmd_buffer, sysmem);   /* TU_DUO_LRZLOG */\n'
     '   if (sysmem)\n      tu_cmd_render_sysmem<CHIP>(cmd_buffer, rp_ctx);\n'),
    ('   if (use_sysmem_rendering(cmd_buffer, &rp_ctx, rp_key))\n      tu_cmd_render_sysmem<CHIP>(cmd_buffer, rp_ctx);\n',
     '   bool duo_sysmem = use_sysmem_rendering(cmd_buffer, &rp_ctx, rp_key);\n'
     '   tu_duo_lrz_log(cmd_buffer, duo_sysmem);   /* TU_DUO_LRZLOG */\n'
     '   if (duo_sysmem)\n      tu_cmd_render_sysmem<CHIP>(cmd_buffer, rp_ctx);\n'),
]


def fail(msg):
    print(f"{NAME}: ERROR {msg}")
    return 1


def main():
    files = {}
    for path in (H, LRZ, CB):
        try:
            files[path] = open(path, encoding="utf-8").read()
        except OSError as e:
            return fail(f"cannot read {path}: {e}")
    if any(MARKER in s for s in files.values()):
        print(f"{NAME}: already applied")
        return 0
    for path, old, new in EDITS:
        n = files[path].count(old)
        if n != 1:
            return fail(f"anchor matched {n}x (want 1) in {path}: {old[:60]!r}")
        files[path] = files[path].replace(old, new)
    hits = [(o, n) for o, n in DISPATCH if files[CB].count(o) == 1]
    if len(hits) != 1:
        return fail(f"render dispatch: {len(hits)} of the known forms matched (want 1)")
    files[CB] = files[CB].replace(hits[0][0], hits[0][1])
    for path, s in files.items():
        with open(path, "w", encoding="utf-8", newline="\n") as f:
            f.write(s)
    print(f"{NAME}: applied (TU_DUO_LRZLOG, default every 10 s)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
