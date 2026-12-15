#!/usr/bin/env python3
"""FD722 (Retroid Pocket Duo, chip_id 0x43020100): own raw_magic_regs table, no UBWC flag hint, QCTDD11168486 quirk.

Surgical edit of the FD722 add_gpus block in src/freedreno/common/freedreno_devices.py:
  1. adds a722_raw_magic_regs (37 entries) right before that block;
  2. in that block only, raw_magic_regs = a730_raw_magic_regs becomes a722_raw_magic_regs;
  3. in that block only, [a7xx_base, a7xx_gen1] becomes
     [a7xx_base, a7xx_gen1, GPUProps(enable_tp_ubwc_flag_hint = False, QCTDD11168486 = True)].

Provenance (audit C10 / P0-3):
  The 37 register entries in a722_raw_magic_regs and enable_tp_ubwc_flag_hint = False
  were inherited from the upstream fork base (sherft2607/turnip-adreno722-duo); no
  Qualcomm proprietary blob register dump is archived in this repository. Notable
  differences vs upstream a720/a730 tables: TPL1_DBG_ECO_CNTL1 = 0x00000700 (bit 18
  TP_UBWC_FLAG_HINT clear, consistent with enable_tp_ubwc_flag_hint = False),
  SP_CHICKEN_BITS = 0x00000400, SP_CHICKEN_BITS_2 = 0x00000010, and
  RB_CCU_DBG_ECO_CNTL = 0x00080000. QCTDD11168486 inserts a (sy)nop at the end of
  early preambles that write high draw constants (c256+) via ldc.k; A722 inherits
  has_early_preamble = True from a7xx_base.

Nothing else in the block is touched: num_ccu, tile_align_*, cs_shared_mem_size,
and gmem_size stay as upstream has them and are verified by 57-fd722-duo.py.

Strict: if the FD722 block or either anchor is not found exactly once, prints an
error and exits 1. Already applied: prints so and exits 0 without changing anything.

Run from the Mesa source root.
"""
import sys

NAME = "56-fd722-blob.py"
DEVICES = "src/freedreno/common/freedreno_devices.py"

CHIP_ANCHOR = "GPUId(chip_id=0x43020100"
OLD_REGS = "raw_magic_regs = a730_raw_magic_regs,"
NEW_REGS = "raw_magic_regs = a722_raw_magic_regs,"
OLD_PROPS = "[a7xx_base, a7xx_gen1],"
NEW_PROPS = "[a7xx_base, a7xx_gen1, GPUProps(enable_tp_ubwc_flag_hint = False, QCTDD11168486 = True)],"
TABLE_HEAD = "a722_raw_magic_regs = [\n"

MAGIC_TABLE = TABLE_HEAD + """\
        [A6XXRegs.REG_A6XX_UCHE_CACHE_WAYS, 0x00040004],
        [A6XXRegs.REG_A6XX_TPL1_DBG_ECO_CNTL, 0x03000000],
        [A6XXRegs.REG_A6XX_TPL1_DBG_ECO_CNTL1, 0x00000700],

        [A6XXRegs.REG_A6XX_SP_CHICKEN_BITS, 0x00000400],
        [A6XXRegs.REG_A7XX_SP_CHICKEN_BITS_1, 0x01400400],
        [A6XXRegs.REG_A7XX_SP_CHICKEN_BITS_2, 0x00000010],
        [A6XXRegs.REG_A7XX_SP_CHICKEN_BITS_3, 0x00000000],

        [A6XXRegs.REG_A7XX_UCHE_UNKNOWN_0E10, 0x00000000],
        [A6XXRegs.REG_A7XX_UCHE_UNKNOWN_0E11, 0x00000000],
        [A6XXRegs.REG_A7XX_SP_HLSQ_DBG_ECO_CNTL, 0x00000000],
        [A6XXRegs.REG_A6XX_SP_DBG_ECO_CNTL, 0x11000000],

        [A6XXRegs.REG_A6XX_PC_MODE_CNTL, 0x00001f1f],
        [A6XXRegs.REG_A6XX_PC_DBG_ECO_CNTL, 0x20100000],
        [A6XXRegs.REG_A7XX_PC_UNKNOWN_9E24, 0x01fc7f00],

        [A6XXRegs.REG_A7XX_VFD_DBG_ECO_CNTL, 0x00000000],
        [A6XXRegs.REG_A7XX_SP_ISDB_CNTL, 0x00000000],
        [A6XXRegs.REG_A7XX_SP_UNKNOWN_AE6A, 0x00000000],
        [A6XXRegs.REG_A7XX_SP_HLSQ_TIMEOUT_THRESHOLD_DP, 0x00000080],
        [A6XXRegs.REG_A7XX_SP_HLSQ_DBG_ECO_CNTL_1, 0x00000000],
        [A6XXRegs.REG_A7XX_SP_HLSQ_MODE_CNTL, 0x00000000],

        [A6XXRegs.REG_A7XX_SP_UNKNOWN_AB01, 0x00000000],
        [A6XXRegs.REG_A7XX_SP_UNKNOWN_AB22, 0x00000000],
        [A6XXRegs.REG_A7XX_SP_UNKNOWN_B310, 0x00000000],

        [A6XXRegs.REG_A7XX_SP_UNKNOWN_0CE2,   0x00000000],
        [A6XXRegs.REG_A7XX_SP_UNKNOWN_0CE2+1, 0x00000000],
        [A6XXRegs.REG_A7XX_SP_UNKNOWN_0CE4,   0x00000000],
        [A6XXRegs.REG_A7XX_SP_UNKNOWN_0CE4+1, 0x00000000],
        [A6XXRegs.REG_A7XX_SP_UNKNOWN_0CE6,   0x00000000],
        [A6XXRegs.REG_A7XX_SP_UNKNOWN_0CE6+1, 0x00000000],

        [A6XXRegs.REG_A7XX_GRAS_ROTATION_CNTL, 0x00000000],
        [A6XXRegs.REG_A6XX_GRAS_DBG_ECO_CNTL,  0x00000800],

        [A6XXRegs.REG_A7XX_RB_UNKNOWN_8E79, 0x00000000],
        [A6XXRegs.REG_A7XX_RB_LRZ_CNTL2, 0x00000000],
        [A6XXRegs.REG_A7XX_RB_CCU_DBG_ECO_CNTL, 0x00080000],
        [A6XXRegs.REG_A6XX_VPC_DBG_ECO_CNTL, 0x02000000],
        [A6XXRegs.REG_A6XX_UCHE_UNKNOWN_0E12, 0x03200000],
        [A6XXRegs.REG_A6XX_RB_DBG_ECO_CNTL,   0x00000000],
]

"""


def fail(msg):
    print(f"{NAME}: ERROR {msg}")
    return 1


def main():
    try:
        with open(DEVICES, encoding="utf-8", newline="") as f:
            s = f.read()
    except OSError as e:
        return fail(f"cannot read {DEVICES}: {e}")

    if s.count(CHIP_ANCHOR) != 1:
        return fail(f"FD722 chip_id 0x43020100 found {s.count(CHIP_ANCHOR)} times, expected 1")
    idx = s.index(CHIP_ANCHOR)
    start = s.rfind("add_gpus([", 0, idx)
    end = s.find("\n    ))", idx)
    if start == -1 or end == -1:
        return fail("cannot delimit the FD722 add_gpus block")
    end += len("\n    ))")
    if "add_gpus(" in s[start + 1:idx]:
        return fail("another add_gpus( sits between the block start and the FD722 chip_id")
    block = s[start:end]

    has_table = s.count(TABLE_HEAD)
    done_regs = block.count(NEW_REGS)
    done_props = block.count(NEW_PROPS)
    if has_table == 1 and done_regs == 1 and done_props == 1:
        print(f"{NAME}: already applied")
        return 0
    if has_table or done_regs or done_props:
        return fail(f"partially applied (table={has_table}, regs={done_regs}, props={done_props})")

    for anchor in (OLD_REGS, OLD_PROPS):
        n = block.count(anchor)
        if n != 1:
            return fail(f"anchor {anchor!r} found {n} times in the FD722 block, expected 1")

    new_block = block.replace(OLD_REGS, NEW_REGS, 1).replace(OLD_PROPS, NEW_PROPS, 1)
    s = s[:start] + MAGIC_TABLE + new_block + s[end:]

    with open(DEVICES, "w", encoding="utf-8", newline="") as f:
        f.write(s)
    print(f"{NAME}: applied (a722_raw_magic_regs, enable_tp_ubwc_flag_hint = False, QCTDD11168486 = True)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
