# NoPopBrowser — hosted scriptlet data

This repo hosts the **data** that drives NoPopBrowser's ad-blocking scriptlet
(Layer 2). The stripping *engine* lives in the app; this file is the *list of
what to strip*, so YouTube changes become a one-file edit instead of an app release.

## Files

- `scriptlet-data.json` — the live data the app fetches on launch.

## How it's used

1. The app fetches the raw URL of `scriptlet-data.json` on launch (and ~daily),
   caches it on device.
2. When a page in `sites.<name>.hosts` loads, the on-device engine prunes each
   path in `prunePaths` from YouTube's player/innertube responses (it proxies
   `JSON.parse`, `Response.prototype.json`, and the `ytInitialPlayerResponse`
   setter), before the player reads them.
3. If the fetch fails, the app falls back to its embedded baseline copy — blocking
   never depends on this file being reachable.

## Schema

```jsonc
{
  "schemaVersion": 1,            // bump only if the shape changes
  "updated": "YYYY-MM-DD",
  "source": "where this was derived from",
  "sites": {
    "<siteKey>": {
      "hosts": ["domain.com"],   // only apply on these hostnames
      "prunePaths": ["a", "b.c"] // dotted paths to delete from matched objects
    }
  }
}
```

- `prunePaths` entries are property names or dotted paths. `"playerResponse.adPlacements"`
  means "delete `adPlacements` inside any object that has `playerResponse`".
- Add more sites under `sites` as other ad-injecting players are handled.

## Keeping it current (the mirror)

The YouTube property list tracks uBlock Origin:
- Upstream: https://github.com/gorhill/uBlock  → `src/js/resources/scriptlets.js`
  plus the YouTube rules in the uBlock filter lists (the `json-prune` arguments).
- Brave mirrors the same scriptlets: https://github.com/brave/adblock-resources

A **GitHub Action** (`.github/workflows/mirror-ublock.yml` + `scripts/extract_youtube_prune.py`)
runs daily: it pulls uBlock's YouTube `json-prune` paths, unions them with a known-good
baseline, and commits `scriptlet-data.json` if changed. You can also trigger it manually
from the Actions tab, or hand-edit `prunePaths` + `updated` anytime.

Requires repo setting: Settings → Actions → General → Workflow permissions →
**Read and write permissions** (so the Action can commit).

## Scope

This is ad-blocking scriptlet data only. It is NOT the network URL block list
(that's the app's seed + a separate `proprietary.json`), and it is unrelated to
YouTube Picture-in-Picture (YouTube blocks PiP server-side; out of scope).
