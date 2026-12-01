#!/usr/bin/env python3
"""gta5 variant (A/B test on top of -mixed): use upstream a730_raw_magic_regs instead of a722_raw_magic_regs.

Tests whether the A722 blob magic register table in 56-fd722-blob.py causes the
opaque prompt box in Super Mario 3D World + Bowser's Fury (works semi-transparent
in faux123, which uses upstream a730_raw_magic_regs).

All other A722 hardware properties from 56-fd722-blob.py stay intact:
num_ccu = 2, highest_bank_bit = 15, cs_shared_mem_size = 32 * 1024, has_lpac = False.
Everything else is identical to -mixed (including TU_Z_TEXFAST on by default).

Run from the Mesa source root after 56-fd722-blob.py and the -mixed patches.
A missing anchor fails the build.
"""
import sys

NAME = "90-tu-gta5-a730-magic-regs.py"
PATH = "src/freedreno/common/freedreno_devices.py"
OLD = "        raw_magic_regs = a722_raw_magic_regs,\n"
NEW = "        raw_magic_regs = a730_raw_magic_regs,\n"


def main():
    try:
        s = open(PATH, encoding="utf-8").read()
    except OSError as e:
        sys.exit(f"{NAME}: cannot read {PATH}: {e}")

    if "a730_raw_magic_regs = [" not in s:
        sys.exit(f"{NAME}: a730_raw_magic_regs definition not found in {PATH}")

    count = s.count(OLD)
    if count != 1:
        sys.exit(f"{NAME}: anchor matched {count}x (want 1) in {PATH}")

    with open(PATH, "w", encoding="utf-8", newline="\n") as f:
        f.write(s.replace(OLD, NEW, 1))

    print(f"{NAME}: applied (A722 raw_magic_regs -> a730_raw_magic_regs)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
