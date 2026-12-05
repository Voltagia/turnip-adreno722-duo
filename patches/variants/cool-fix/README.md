# cool-fix

The cool variant (no GPU clock forcing) plus two fixes the author made after v5.1
and never released, each checked against the v5.1 Mesa commit:

- `25-tu-fix-subpass-fence-sysmem.py` (v7.1): the cache invalidate and wait before a
  render pass that v5.1's sysmem rendering needs, so textures drawn off-screen are
  not read stale. The two Mesa backports in it are already in this Mesa commit.
- `60-fd722-tp-ubwc-hint-off.py` (v6.0's TPL1 UBWC hint fix): TPL1_DBG_ECO_CNTL1 is
  Qualcomm's 0x700 again, without the hint bit a7xx_gen1 adds.

Both fail the build if their anchor is missing.
