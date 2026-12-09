#!/usr/bin/env python3
"""
Writes the GitHub release notes for a build made by turnip_builder.sh.

The notes say only what is new in this release, compared with the previous one
(release_notes/README.md has the rules):
  - a release compares with the newest earlier release that is not a draft or a
    pre-release;
  - a pre-release (PRERELEASE=true) compares with the newest earlier release of
    any kind, test builds included.
The new items come from the CHANGES input and release_notes/v<version>.md. A
release must have at least one: without, this script stops the build.

Reads out/build-info.env and the zips in out/.
Environment variables:
  CHANGES       new items, separated by ";" (optional)
  PRERELEASE    "true" for a test build
  GITHUB_REPOSITORY, GH_TOKEN
                used to find the previous release
  OUT_DIR       default: out

Usage:
  python3 release_notes.py > RELEASE_NOTES.md
  python3 release_notes.py --report   applied patches per build, for the
                                      workflow's run summary (not the notes)
"""

import hashlib
import json
import os
import re
import sys
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent
OUT_DIR = Path(os.environ.get("OUT_DIR", ROOT / "out"))
PATCH_DIR = Path(os.environ.get("PATCH_DIR", ROOT / "patches"))
MESA_WEB = "https://gitlab.freedesktop.org/mesa/mesa"
DEFAULT_REPO = "Voltagia/turnip-adreno722-duo"


def log(msg):
    print(msg, file=sys.stderr)


def read_env_file(path):
    info = {}
    for line in path.read_text().splitlines():
        if "=" in line:
            key, value = line.split("=", 1)
            info[key.strip()] = value.strip()
    return info


def read_patch_log(variant):
    path = OUT_DIR / f"patches-{variant}.txt"
    if not path.exists():
        return []
    rows = []
    for line in path.read_text().splitlines():
        if "\t" in line:
            name, status = line.split("\t", 1)
            rows.append((name, status))
    return rows


def variant_description(variant):
    path = PATCH_DIR / "variants" / variant / "DESCRIPTION"
    if path.exists():
        return path.read_text().strip().splitlines()[0]
    return ""


def sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def previous_release(version, prerelease):
    """The release this one is compared with, or None for the first release.

    The release being rebuilt (same tag) never counts.
    """
    repo = os.environ.get("GITHUB_REPOSITORY")
    if not repo:
        return None
    req = urllib.request.Request(f"https://api.github.com/repos/{repo}/releases?per_page=100")
    token = os.environ.get("GH_TOKEN") or os.environ.get("GITHUB_TOKEN")
    if token:
        req.add_header("Authorization", f"Bearer {token}")
    req.add_header("Accept", "application/vnd.github+json")
    try:
        with urllib.request.urlopen(req, timeout=30) as resp:
            releases = json.load(resp)
    except Exception as e:  # no network, rate limit, ...
        sys.exit(f"could not read the earlier releases to compare with: {e}")
    earlier = [r for r in releases
               if not r.get("draft") and r.get("tag_name") != version
               and (prerelease or not r.get("prerelease"))]
    earlier.sort(key=lambda r: r.get("published_at") or "", reverse=True)
    return earlier[0] if earlier else None


def zips(version):
    """(file, variant, target) for every package in out/, standard build first."""
    files = list(OUT_DIR.glob("*.zip")) + list(OUT_DIR.glob("*.tzst"))
    rows = []
    for f in files:
        rest = f.stem.rsplit(f"v{version}", 1)[-1].lstrip("-")
        target = "android"
        if f.suffix == ".tzst":
            target = "glibc"
            rest = rest[:-len("glibc")].rstrip("-") if rest.endswith("glibc") else rest
        rows.append((f, rest or "base", target))
    rows.sort(key=lambda r: (r[2] != "android", r[1] != "base", r[0].name))
    return rows


def report(info):
    """Applied patches per build: the build record, kept out of the notes."""
    version = info["BUILD_VERSION"]
    variants = list(dict.fromkeys(v for _, v, _ in zips(version)))
    print(f"## Build record for {version}")
    print(f"Mesa [`{info['MESA_COMMIT'][:12]}`]({MESA_WEB}/-/commit/{info['MESA_COMMIT']})"
          f" ({info.get('MESA_COMMIT_DATE', '')}), Mesa {info.get('MESA_VERSION', '')},"
          f" Vulkan {info.get('VULKAN_VERSION', '')}")
    for v in ["base"] + [v for v in variants if v != "base"]:
        rows = read_patch_log(v)
        if not rows:
            continue
        print(f"\n### {v}")
        for name, status in rows:
            print(f"- `{name}`: {status}")


def main():
    info_path = OUT_DIR / "build-info.env"
    if not info_path.exists():
        sys.exit(f"{info_path} not found, run turnip_builder.sh first")
    info = read_env_file(info_path)
    if "--report" in sys.argv[1:]:
        report(info)
        return

    version = info["BUILD_VERSION"]
    prerelease = os.environ.get("PRERELEASE", "").lower() == "true"
    repo = os.environ.get("GITHUB_REPOSITORY") or DEFAULT_REPO

    changes = [c.strip() for c in os.environ.get("CHANGES", "").split(";") if c.strip()]
    notes_file = ROOT / "release_notes" / f"v{version}.md"
    notes = notes_file.read_text().strip() if notes_file.exists() else ""
    if not changes and not notes:
        sys.exit(f"No changes for {version}: write release_notes/v{version}.md (or fill the 'changes'"
                 " input) with what is new since the previous release. See release_notes/README.md.")

    lines = []
    add = lines.append
    add(f"**Turnip Duo {version}** is a Turnip (Mesa) Vulkan driver for the **Retroid Pocket Duo** (Adreno 722),"
        " made for [Peanuts Native DUO](https://github.com/Voltagia/pn-DUO).")
    add("")
    add("> An unofficial, experimental build of Mesa. Report problems in"
        f" [this repository's issues](https://github.com/{repo}/issues), not to Mesa or to the patches' authors.")
    add("")

    prev = previous_release(version, prerelease)
    add(f"## New in {version}")
    head = "A test build. " if prerelease else ""
    if prev:
        tag = prev["tag_name"]
        add(f"{head}Compared with [Turnip Duo {tag}](https://github.com/{repo}/releases/tag/{tag}):")
    else:
        add(f"{head}The first release of this fork.")
    add("")
    for c in changes:
        add(f"- {c}")
    if notes:
        add(notes)
    add("")

    add("## Install")
    add("Download the zip below and don't unzip it. In Peanuts Native DUO, open **GPU driver** (in Settings, or in a"
        " game's own settings), tap **Install…** › **Pick a zip…**, choose the file, then pick the driver from the list."
        " Apps that take AdrenoTools drivers, such as Eden, install it the same way.")
    add("")

    files = zips(version)
    add("## Files")
    for f, variant, target in files:
        desc = "standard build" if variant == "base" else (variant_description(variant) or f"{variant} variant")
        desc = f"glibc (Winlator), {desc}" if target == "glibc" else f"Android (AdrenoTools), {desc}"
        add(f"- `{f.name}` - {desc}")
    add("")
    add("<details>")
    add("<summary>SHA-256</summary>")
    add("")
    add("```")
    for f, _, _ in files:
        add(f"{sha256(f)}  {f.name}")
    add("```")
    add("")
    add("</details>")
    add("")
    add(f"<!-- turnip-duo version={version} mesa={info['MESA_COMMIT']} -->")

    print("\n".join(lines))


if __name__ == "__main__":
    main()
