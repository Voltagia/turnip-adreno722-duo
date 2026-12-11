#!/usr/bin/env python3
"""FD722 (Retroid Pocket Duo, chip_id 0x43020100): guard only, never edits files.

Runs after 05-upstream-8c589b89-a722-ccu-count.patch and 56-fd722-blob.py and
fails the build if the FD722 block is not what the Duo was tested with:

  num_ccu = 2            upstream 8c589b89: A722 pvtmem is sized per SP, so 2 CCUs.
                         num_ccu is multiplied into the colour/depth CCU offsets in
                         GMEM, so a change must be looked at by a human.
  tile_align_h = 16      upstream value.
  cs_shared_mem_size = 32 * 1024
                         the OEM blob reports maxComputeSharedMemorySize = 32768;
                         advertising more broke compute shaders (blank Mario Kart 8 icon).
  raw_magic_regs = a722_raw_magic_regs
                         set by 56-fd722-blob.py.

Prints "guard ok (...)" and exits 0, or says which value differs and exits 1.

Run from the Mesa source root.
"""
import re
import sys

NAME = "57-fd722-duo.py"
DEVICES_PY = "src/freedreno/common/freedreno_devices.py"

EXPECT = (
    ("num_ccu", r"num_ccu\s*=\s*2\s*,", "num_ccu = 2"),
    ("tile_align_h", r"tile_align_h\s*=\s*16\s*,", "tile_align_h = 16"),
    ("cs_shared_mem_size", r"cs_shared_mem_size\s*=\s*32\s*\*\s*1024\s*,", "cs_shared_mem_size = 32 * 1024"),
    ("raw_magic_regs", r"raw_magic_regs\s*=\s*a722_raw_magic_regs\s*,", "raw_magic_regs = a722_raw_magic_regs"),
)


def main():
    try:
        with open(DEVICES_PY, encoding="utf-8") as f:
            src = f.read()
    except OSError as e:
        print(f"{NAME}: ERROR cannot read {DEVICES_PY}: {e}")
        return 1

    idx = src.find("GPUId(chip_id=0x43020100")
    start = src.rfind("add_gpus([", 0, idx) if idx != -1 else -1
    end = src.find("\n    ))", idx) if idx != -1 else -1
    if start == -1 or end == -1:
        print(f"{NAME}: ERROR FD722 (0x43020100) block not found")
        return 1
    block = src[start:end]

    bad = False
    for key, pattern, text in EXPECT:
        if not re.search(r"\b" + pattern, block):
            m = re.search(rf"\b{key}\s*=\s*([^,\n]+)", block)
            print(f"{NAME}: ERROR FD722 {key} is {m.group(1).strip() if m else 'missing'}, expected {text.split('= ', 1)[1]}")
            bad = True
    if bad:
        return 1

    print("guard ok (" + ", ".join(t for _, _, t in EXPECT) + ")")
    return 0


if __name__ == "__main__":
    sys.exit(main())
