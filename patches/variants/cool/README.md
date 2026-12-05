# cool

Turnip Duo v5.1 without GPU clock forcing. `17-wn-apply-perf-variant.py` sees
`BUILD_VARIANT=cool` and leaves the KGSL governor on (the standard build turns it
off for as long as any queue is open, holding the GPU at its highest clock).
Everything else is the v5.1 patch set, unchanged.

This folder has no patches of its own: it only makes the build produce the
`-cool` zip.
