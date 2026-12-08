# PGO profile

`turnip.profdata` is the clang profile for `-fprofile-use`. It is used by
variants whose folder holds a `PGO_USE` file (`variants/pgo`), or by every
Android build when `ANDROID_PGO=1`.

Trained 2026-12-08 on the Retroid Pocket Duo (Adreno 722) with the v7.43
`-pgo-train` build (-auto with `-fprofile-generate`):
Eden Duo (Skyrim, Yo-kai Watch 4, Dark Souls, Batman: Arkham City) and
Peanuts Duo (BotW), one .profraw per app run, merged with the NDK r29
(LLVM 21) `llvm-profdata`. `turnip.profdata.summary.txt` is its
`llvm-profdata show --detailed-summary`: 6,250 functions, 92,585 blocks,
total count 743,124,645,742.

Functions whose code changed since training get no profile and build as
without PGO; retrain with `variants/pgo-train` after large patch changes.
