#!/usr/bin/env python3
"""Mirror uBlock Origin's YouTube json-prune property paths into scriptlet-data.json.

Best-effort and conservative:
  - Pulls the json-prune argument lists from uBlock's filter files.
  - Skips commented (`!`) lines and uBlock's `[]` array-notation tokens (our
    on-device engine handles simple dotted paths only).
  - Unions the result with a known-good BASELINE floor so we never regress.
  - If nothing is extracted (upstream format changed), leaves the file untouched.

Run from the repo root (where scriptlet-data.json lives). Used by the GitHub
Action in .github/workflows/mirror-ublock.yml. See NoPopBrowser/ADBLOCK.md.
"""
import datetime
import json
import pathlib
import re
import sys
import urllib.request

SOURCES = [
    "https://raw.githubusercontent.com/uBlockOrigin/uAssets/master/filters/quick-fixes.txt",
    "https://raw.githubusercontent.com/uBlockOrigin/uAssets/master/filters/filters.txt",
]

# Floor — always kept, so core YouTube blocking never regresses even if upstream
# parsing yields less than expected.
BASELINE = [
    "adPlacements", "adSlots", "playerAds", "adBreakHeartbeatParams",
    "playerLegacyDesktopWatchAdsRenderer",
    "playerResponse.adPlacements", "playerResponse.adSlots", "playerResponse.playerAds",
]

DATA_FILE = pathlib.Path("scriptlet-data.json")
ARG_RE = re.compile(r"youtube[^\n#]*##\+js\(json-prune[^,]*,\s*([^,)]+)")
TOK_RE = re.compile(r"^[A-Za-z0-9_.]+$")


def fetch(url: str) -> str:
    try:
        with urllib.request.urlopen(url, timeout=60) as r:
            return r.read().decode("utf-8", "replace")
    except Exception as e:  # noqa: BLE001
        print(f"warn: fetch failed {url}: {e}", file=sys.stderr)
        return ""


def extract() -> set:
    found = set()
    for url in SOURCES:
        for line in fetch(url).splitlines():
            s = line.strip()
            if not s or s.startswith("!"):       # skip blanks + uBlock comments
                continue
            m = ARG_RE.search(s)
            if not m:
                continue
            for tok in m.group(1).split():
                if TOK_RE.match(tok):            # dotted props only (skip [] tokens)
                    found.add(tok)
    return found


def main() -> int:
    found = extract()
    if not found:
        print("no paths extracted (upstream format changed?) — leaving file untouched")
        return 0

    data = json.loads(DATA_FILE.read_text())
    current = data["sites"]["youtube"]["prunePaths"]
    merged = list(dict.fromkeys(BASELINE + sorted(found)))

    if merged == current:
        print("no change")
        return 0

    data["sites"]["youtube"]["prunePaths"] = merged
    data["updated"] = datetime.date.today().isoformat()
    data["source"] = "Mirrored from uBlock Origin (uBlockOrigin/uAssets) by GitHub Action."
    DATA_FILE.write_text(json.dumps(data, indent=2) + "\n")
    print(f"updated: {len(merged)} paths -> {merged}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
