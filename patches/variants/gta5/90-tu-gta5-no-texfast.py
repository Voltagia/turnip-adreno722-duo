#!/usr/bin/env python3
"""gta5 variant (-mixed for FivePocket / GTA V): texture fast path off.

32-tu-z-texfast.py forces a nearest mip filter, no anisotropy and a +0.45 LOD
bias on every sampler without compare/YCbCr/unnormalized coordinates. GTA V
reads its own downsampled render targets (bloom, exposure, water reflection
blur) through such samplers; reading the wrong mip level there is the most
likely cause of the black tiles seen on water and when looking outside from an
interior. This variant only changes the default of TU_Z_TEXFAST from true to
false, so TU_Z_TEXFAST=1 (or debug.mesa.tu.z.texfast) brings it back.

Run from the Mesa source root after the -mixed patches. A missing anchor fails
the build.
"""
import sys

NAME = "90-tu-gta5-no-texfast.py"
PATH = "src/freedreno/vulkan/tu_sampler.cc"
OLD = 'DEBUG_GET_ONCE_BOOL_OPTION(tu_z_texfast, "TU_Z_TEXFAST", true)'
NEW = 'DEBUG_GET_ONCE_BOOL_OPTION(tu_z_texfast, "TU_Z_TEXFAST", false)'


def main():
    try:
        s = open(PATH, encoding="utf-8").read()
    except OSError as e:
        sys.exit(f"{NAME}: cannot read {PATH}: {e}")
    if s.count(NEW) == 1 and OLD not in s:
        print(f"{NAME}: already applied")
        return 0
    if s.count(OLD) != 1:
        sys.exit(f"{NAME}: anchor matched {s.count(OLD)}x (want 1) in {PATH}")
    with open(PATH, "w", encoding="utf-8", newline="\n") as f:
        f.write(s.replace(OLD, NEW))
    print(f"{NAME}: applied (TU_Z_TEXFAST off by default)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
