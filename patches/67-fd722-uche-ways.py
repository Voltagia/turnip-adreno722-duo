#!/usr/bin/env python3
"""FD722: UCHE_CACHE_WAYS = 0x00040004, the A7xx value (v7.32).

Since v7.19 the Adreno 722 uses the upstream a730_raw_magic_regs (56). In
upstream Mesa only the A730 table sets UCHE_CACHE_WAYS to 0x00840004; the A710
and A720 (the A722's a7xx_gen1 siblings) and the A740 tables use 0x00040004,
and Qualcomm's A722 driver writes 0x00040004 too. The meaning of bit 23 is not
public. This gives the A722 its own copy of the A730 table that differs only
in that register; every other register stays the A730 value, so the v7.19 fix
for semi-transparent UI in Super Mario 3D World + Bowser's Fury is kept.

FD725 and FD730 keep the A730 table unchanged. Not measured; v7.31 is the
build without this change.

Run from the Mesa source root after 56 and 57. Idempotent.
"""
import re
import sys

NAME = "67-fd722-uche-ways.py"
DEVICES = "src/freedreno/common/freedreno_devices.py"

TABLE = "a722_raw_magic_regs_uche"
DEFINE = (
    "\n# Turnip Duo (67-fd722-uche-ways.py): the A730 table with the A7xx UCHE_CACHE_WAYS value.\n"
    f"{TABLE} = [[reg, 0x00040004] if reg == A6XXRegs.REG_A6XX_UCHE_CACHE_WAYS else [reg, val]\n"
    "                            for reg, val in a730_raw_magic_regs]\n"
)


def main():
    s = open(DEVICES, encoding="utf-8").read()
    if f"{TABLE} = [" in s:
        print(f"{NAME}: already applied")
        return 0

    # 1. define the table right after a730_raw_magic_regs
    start = s.find("a730_raw_magic_regs = [\n")
    if start == -1:
        sys.exit(f"{NAME}: a730_raw_magic_regs not found in {DEVICES}")
    m = re.compile(r"\n[ \t]*\]\n").search(s, start)
    if not m:
        sys.exit(f"{NAME}: end of a730_raw_magic_regs not found")
    end = m.end()
    if s[start:end].count("REG_A6XX_UCHE_CACHE_WAYS, 0x00840004") != 1:
        sys.exit(f"{NAME}: UCHE_CACHE_WAYS 0x00840004 not found once in a730_raw_magic_regs")
    s = s[:end] + DEFINE + s[end:]

    # 2. point only the A722 entry at it
    idx = s.find("Adreno (TM) 722")
    if idx == -1:
        sys.exit(f"{NAME}: Adreno (TM) 722 entry not found")
    blk_start = s.rfind("add_gpus(", 0, idx)
    blk_end = s.find("    ))", idx)
    if blk_start == -1 or blk_end == -1:
        sys.exit(f"{NAME}: could not delineate the Adreno 722 add_gpus block")
    block = s[blk_start:blk_end]
    old = "raw_magic_regs = a730_raw_magic_regs,"
    if block.count(old) != 1:
        sys.exit(f"{NAME}: the A722 block does not use a730_raw_magic_regs once (56 not applied?)")
    s = s[:blk_start] + block.replace(old, f"raw_magic_regs = {TABLE},") + s[blk_end:]

    with open(DEVICES, "w", encoding="utf-8", newline="\n") as f:
        f.write(s)
    print(f"{NAME}: applied (A722 UCHE_CACHE_WAYS 0x00040004, other A730 registers unchanged)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
