#!/usr/bin/env python3
"""Per-device flushall: TU_DUO_FLUSHALL=1 cleans and invalidates every GPU cache before each draw,
as TU_DEBUG=flushall does. Off by default.

TU_DEBUG is read once per process (tu_env_init, call_once), so an emulator cannot change it per
game. This variable is read when the logical device is created (debug_get_bool_option, not
cached), so an app can set it before vkCreateDevice for one game (Eden Duo: per-game option).

Why: Peanuts Native found decals that read depth written earlier in the same pass drawing dark
16-pixel blocks on Turnip; only TU_DEBUG=flushall removed them (Batman: Arkham Knight). The
missing flush is not known, so this is a per-game workaround that costs GPU time.

Run from the Mesa source root.
"""
import sys

NAME = "75-fd722-duo-flushall.py"
ENV = "TU_DUO_FLUSHALL"


def edit(path, old, new, count=1):
    with open(path, encoding="utf-8") as f:
        text = f.read()
    if new in text:
        return
    n = text.count(old)
    if n != count:
        sys.exit(f"{NAME}: {path}: expected {count} match(es), found {n}:\n{old}")
    with open(path, "w", encoding="utf-8", newline="\n") as f:
        f.write(text.replace(old, new))


VK = "src/freedreno/vulkan/"

edit(VK + "tu_device.h",
     "   bool use_lrz;\n",
     "   bool use_lrz;\n"
     "   /* Turnip Duo (75): TU_DUO_FLUSHALL, flushall for this device only. */\n"
     "   bool duo_flushall;\n")

edit(VK + "tu_device.cc",
     "   device->use_lrz = !TU_DEBUG_START(NOLRZ);\n",
     "   device->use_lrz = !TU_DEBUG_START(NOLRZ);\n"
     f"   device->duo_flushall = debug_get_bool_option(\"{ENV}\", false);\n"
     "   if (device->duo_flushall)\n"
     f"      mesa_logi(\"{ENV}: every GPU cache is flushed before each draw\");\n")

edit(VK + "tu_cmd_buffer.cc",
     "   if (TU_DEBUG(FLUSHALL))\n"
     "      flushes |= TU_CMD_FLAG_ALL_CLEAN | TU_CMD_FLAG_ALL_INVALIDATE;\n",
     "   if (TU_DEBUG(FLUSHALL) || cmd_buffer->device->duo_flushall)\n"
     "      flushes |= TU_CMD_FLAG_ALL_CLEAN | TU_CMD_FLAG_ALL_INVALIDATE;\n")

print(f"{NAME}: {ENV} (default off)")
