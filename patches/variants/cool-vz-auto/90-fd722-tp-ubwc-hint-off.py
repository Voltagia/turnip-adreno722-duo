#!/usr/bin/env python3
"""FD722: no TP UBWC flag hint (from Turnip Duo v6.0, "TPL1 UBWC Hint Fix").

The A722 entry uses a7xx_gen1, which sets enable_tp_ubwc_flag_hint = True, so
tu_cmd_buffer.cc ORs TP_UBWC_FLAG_HINT (0x40000) into TPL1_DBG_ECO_CNTL1 on top
of the 0x700 that 56-fd722-blob.py takes from Qualcomm's driver. Turning the
property off makes the register the driver's own value again.

On the 7.42 patch set, 56-fd722-blob.py leaves the hint on for UBWC texture
reads that 29-tu-z-mutable-ubwc.py makes common; this variant turns it off
again, as cool-fix did on 5.1.

Run from the Mesa source root, after 56-fd722-blob.py. Fails when its anchor is
missing, so the variant never ships without it.
"""
import sys

DEVICES = "src/freedreno/common/freedreno_devices.py"
OLD = "GPUProps(has_lpac = False)"
NEW = "GPUProps(has_lpac = False, enable_tp_ubwc_flag_hint = False)"

s = open(DEVICES, encoding="utf-8").read()
if NEW in s:
    print("90-fd722-tp-ubwc-hint-off.py: already applied")
    sys.exit(0)
if s.count(OLD) != 1:
    print(f"90-fd722-tp-ubwc-hint-off.py: expected one '{OLD}' (56-fd722-blob.py's A722 entry), found {s.count(OLD)}", file=sys.stderr)
    sys.exit(1)
open(DEVICES, "w", encoding="utf-8", newline="\n").write(s.replace(OLD, NEW))
print("90-fd722-tp-ubwc-hint-off.py: A722 enable_tp_ubwc_flag_hint = False")
