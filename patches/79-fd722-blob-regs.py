#!/usr/bin/env python3
"""79 (v7.44): the Adreno 722 takes Qualcomm's A722 values for the 11
registers of 56-fd722-blob.py that v7.19 had put back to the A730 table.
With 67's UCHE_CACHE_WAYS, the A722 now runs all 12 blob values:
  - REG_A6XX_TPL1_DBG_ECO_CNTL = 0x03000000 (A730 table: 0x01000000)
  - REG_A6XX_TPL1_DBG_ECO_CNTL1 = 0x00000700 (A730 table: 0x00040724)
  - REG_A6XX_SP_CHICKEN_BITS = 0x00000400 (A730 table: 0x00001400)
  - REG_A7XX_SP_CHICKEN_BITS_1 = 0x01400400 (A730 table: 0x00402400)
  - REG_A7XX_SP_CHICKEN_BITS_2 = 0x00000010 (A730 table: 0x00000000)
  - REG_A7XX_SP_HLSQ_DBG_ECO_CNTL = 0x00000000 (A730 table: 0x00008000)
  - REG_A6XX_SP_DBG_ECO_CNTL = 0x11000000 (A730 table: 0x10000000)
  - REG_A6XX_PC_DBG_ECO_CNTL = 0x20100000 (A730 table: 0x20080000)
  - REG_A7XX_PC_UNKNOWN_9E24 = 0x01fc7f00 (A730 table: 0x21fc7f00)
  - REG_A7XX_UCHE_UNKNOWN_0E11 = 0x00000000 (A730 table: 0x00000040)
  - REG_A7XX_RB_CCU_DBG_ECO_CNTL = 0x00080000 (A730 table: 0x02080000)

v7.19 went back to the A730 table because the whole blob table made the
semi-transparent UI boxes of Super Mario 3D World + Bowser's Fury opaque
(and was suspected for the GTA V water in FivePocket). Tested on the Retroid
Pocket Duo with the v7.43 tree (2026-12-08): each group alone (-test-tp-eco,
-test-tp-eco1, -test-sp, -test-pc, -test-rb) and all 11 together
(-test-all) left both games right, so the fault no longer happens here.

On the Adreno 722 only: it edits a722_raw_magic_regs_uche, the A722's own
table from 67. Run from the Mesa source root after 56 and 67.
"""
import sys

NAME = "79-fd722-blob-regs.py"
DEVICES = "src/freedreno/common/freedreno_devices.py"
ANCHOR = "                            for reg, val in a730_raw_magic_regs]\n"
ADD = (
    "# Turnip Duo 79-fd722-blob-regs.py (v7.44): Qualcomm's A722 values for the 11 other registers of 56 (UCHE_CACHE_WAYS is 67's).\n"
    "_duo_a722_blob_regs = {\n"
    "    A6XXRegs.REG_A6XX_TPL1_DBG_ECO_CNTL: 0x03000000,\n"
    "    A6XXRegs.REG_A6XX_TPL1_DBG_ECO_CNTL1: 0x00000700,\n"
    "    A6XXRegs.REG_A6XX_SP_CHICKEN_BITS: 0x00000400,\n"
    "    A6XXRegs.REG_A7XX_SP_CHICKEN_BITS_1: 0x01400400,\n"
    "    A6XXRegs.REG_A7XX_SP_CHICKEN_BITS_2: 0x00000010,\n"
    "    A6XXRegs.REG_A7XX_SP_HLSQ_DBG_ECO_CNTL: 0x00000000,\n"
    "    A6XXRegs.REG_A6XX_SP_DBG_ECO_CNTL: 0x11000000,\n"
    "    A6XXRegs.REG_A6XX_PC_DBG_ECO_CNTL: 0x20100000,\n"
    "    A6XXRegs.REG_A7XX_PC_UNKNOWN_9E24: 0x01fc7f00,\n"
    "    A6XXRegs.REG_A7XX_UCHE_UNKNOWN_0E11: 0x00000000,\n"
    "    A6XXRegs.REG_A7XX_RB_CCU_DBG_ECO_CNTL: 0x00080000,\n"
    "}\n"
    "a722_raw_magic_regs_uche = [[reg, _duo_a722_blob_regs.get(reg, val)] for reg, val in a722_raw_magic_regs_uche]\n"
)

with open(DEVICES, encoding="utf-8") as f:
    s = f.read()
if "_duo_a722_blob_regs" in s:
    print(f"{NAME}: already applied")
    sys.exit(0)
if s.count(ANCHOR) != 1:
    sys.exit(f"{NAME}: the a722_raw_magic_regs_uche table of 67 was not found once in {DEVICES}")
s = s.replace(ANCHOR, ANCHOR + ADD, 1)
with open(DEVICES, "w", encoding="utf-8", newline="\n") as f:
    f.write(s)
print(f"{NAME}: the A722 takes Qualcomm's A722 value for 11 more registers (all 12 of 56)")
