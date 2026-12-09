# Release notes

Each release's notes say only what is new in it, compared with the release before. They never list the whole driver
or every patch. `release_notes.py` writes them; this folder holds the new items.

## The rules

1. **One file per release: `v<version>.md`**, for example `v7.45.2.md`. Write it before running the release build.
   Add it to the branch the build runs from. Without it, and with an empty `changes` input, the build stops before
   it publishes anything.
2. **List only what changed** since the release the notes compare with. Leave out what was already there.
   - A **release** compares with the previous release (not a pre-release). 7.45.1 compares with 5.1.2, even though test
     builds came out in between.
   - A **pre-release** (a test build) compares with the release just before it, test builds included.

   The script works out which release that is and writes it into the notes' head line.
3. **Write for players**, as a bullet list:
   - what changes in games, and the setting that turns each change off;
   - one line on where a change comes from (okkyun7-cmd, Vauzi-17/710, upstream Mesa).

   Patch numbers are only for when a user may need them.
4. **A rebuild with nothing new** still gets a file. It says what the rebuild is for, for example "Rebuilt with the
   same patches to fix a broken zip".
5. **The applied patches** are no longer in the notes. Each release build's run summary keeps the full list, with the
   Mesa commit and what each patch did (applied, or nothing to change).

The `changes` workflow input adds items in front of the file's, separated by `;`.

The other `v7.*.md` files without a third number are okkyun7-cmd's notes for their own releases, kept for reference.
