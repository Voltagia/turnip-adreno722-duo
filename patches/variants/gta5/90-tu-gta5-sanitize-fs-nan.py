#!/usr/bin/env python3
"""gta5 variant (-mixed for FivePocket / GTA V): sanitize NaN/Inf on fragment
shader float color outputs.

GTA V's HDR bloom / eye-adaptation (looking outside from an interior) and water
reflection/refraction passes propagate a single NaN/Inf pixel across an entire
downsampled bloom tile, producing solid black square tiles.

Replaces non-finite (NaN / +Inf / -Inf) components of float16/float32 fragment
color outputs with 0.0 using NIR ops with nir_fp_preserve_inf | nir_fp_preserve_nan:
  finite = nir_fisfinite(b, val)
  clean  = nir_bcsel(b, finite, val, 0.0)

Env TU_Z_FS_NAN (default true) turns it on/off.
Run from the Mesa source root after the -mixed patches. A missing anchor fails
the build.
"""
import sys

NAME = "90-tu-gta5-sanitize-fs-nan.py"
PATH = "src/freedreno/vulkan/tu_shader.cc"

HELPER = '''DEBUG_GET_ONCE_BOOL_OPTION(tu_z_fs_nan, "TU_Z_FS_NAN", true)

static bool
tu_gta5_sanitize_fs_nan(nir_builder *b, nir_intrinsic_instr *intr, void *data)
{
   if (intr->intrinsic != nir_intrinsic_store_output)
      return false;

   nir_io_semantics sem = nir_intrinsic_io_semantics(intr);
   if (sem.location != FRAG_RESULT_COLOR &&
       (sem.location < FRAG_RESULT_DATA0 || sem.location > FRAG_RESULT_DATA7))
      return false;

   nir_alu_type src_type = nir_intrinsic_src_type(intr);
   if (nir_alu_type_get_base_type(src_type) != nir_type_float)
      return false;

   nir_def *val = intr->src[0].ssa;
   if (val->bit_size != 16 && val->bit_size != 32)
      return false;

   b->cursor = nir_before_instr(&intr->instr);
   unsigned old_fp_ctrl = b->fp_math_ctrl;
   b->fp_math_ctrl = nir_fp_preserve_inf | nir_fp_preserve_nan;
   nir_def *zero = nir_imm_zero(b, val->num_components, val->bit_size);
   nir_def *finite = nir_fisfinite(b, val);
   nir_def *clean = nir_bcsel(b, finite, val, zero);
   b->fp_math_ctrl = old_fp_ctrl;

   nir_src_rewrite(&intr->src[0], clean);
   return true;
}

'''

ANCHOR_FN = (
    'static bool\n'
    'lower_alpha_to_coverage(nir_shader *shader)\n'
)

ANCHOR_CALL = (
    '   if (key->emulate_alpha_to_coverage)\n'
    '      lower_alpha_to_coverage(nir);\n'
)

NEW_CALL = (
    '   if (key->emulate_alpha_to_coverage)\n'
    '      lower_alpha_to_coverage(nir);\n'
    '\n'
    '   if (nir->info.stage == MESA_SHADER_FRAGMENT && debug_get_option_tu_z_fs_nan())\n'
    '      NIR_PASS(_, nir, nir_shader_intrinsics_pass, tu_gta5_sanitize_fs_nan,\n'
    '               nir_metadata_control_flow, NULL);\n'
)


def main():
    try:
        s = open(PATH, encoding="utf-8").read()
    except OSError as e:
        sys.exit(f"{NAME}: cannot read {PATH}: {e}")

    if "tu_gta5_sanitize_fs_nan" in s:
        print(f"{NAME}: already applied")
        return 0

    for anchor in (ANCHOR_FN, ANCHOR_CALL):
        count = s.count(anchor)
        if count != 1:
            sys.exit(f"{NAME}: anchor matched {count}x (want 1) in {PATH}: {anchor.splitlines()[0]!r}")

    s = s.replace(ANCHOR_FN, HELPER + ANCHOR_FN, 1)
    s = s.replace(ANCHOR_CALL, NEW_CALL, 1)

    with open(PATH, "w", encoding="utf-8", newline="\n") as f:
        f.write(s)

    print(f"{NAME}: applied (TU_Z_FS_NAN default on)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
