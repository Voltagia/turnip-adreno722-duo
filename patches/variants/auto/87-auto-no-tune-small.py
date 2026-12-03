#!/usr/bin/env python3
"""-auto variant: on the Adreno 722, default the autotuner flags to SETTLE only.

85-armsx2-autotune.patch makes the A722 default BANDWIDTH with TUNE_SMALL and
SETTLE, measured by ARMSX2 on PS2 GS dumps (hundreds of small passes a frame).
For Switch games in Eden Duo the passes of fewer than 5 draws are mostly
full-screen post-processing, clears and copies, where GMEM gains little and
community drivers report glitches. TUNE_SMALL is therefore off by default:
those passes go to direct-to-memory rendering as upstream does, and the
chooser does not spend time measuring them. SETTLE stays on.

TU_AUTOTUNE_FLAGS still replaces the flags: TU_AUTOTUNE_FLAGS=tune_small,settle
restores ARMSX2's default (Eden Duo's "small pass tuning" switch sets exactly
that), TU_AUTOTUNE_FLAGS=none leaves no flags.

Run from the Mesa source root, after 85-armsx2-autotune.patch.
"""
import sys

NAME = "87-auto-no-tune-small.py"
PATH = "src/freedreno/vulkan/tu_autotune.cc"

OLD = ("         mod_flags = static_cast<uint32_t>(mod_flag::TUNE_SMALL) | "
       "static_cast<uint32_t>(mod_flag::SETTLE);\n")
NEW = ("         /* Turnip Duo (87-auto-no-tune-small.py): TUNE_SMALL off by default for Eden's\n"
       "          * small post-processing passes; TU_AUTOTUNE_FLAGS=tune_small,settle restores it. */\n"
       "         mod_flags = static_cast<uint32_t>(mod_flag::SETTLE);\n")

with open(PATH, encoding="utf-8") as f:
    text = f.read()

if NEW in text:
    print(f"{NAME}: already applied")
    sys.exit(0)

count = text.count(OLD)
if count != 1:
    sys.exit(f"{NAME}: expected the A722 default flag line once in {PATH}, found {count}")

with open(PATH, "w", encoding="utf-8", newline="\n") as f:
    f.write(text.replace(OLD, NEW))
print(f"{NAME}: A722 autotune default flags = SETTLE")
