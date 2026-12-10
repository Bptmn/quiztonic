#!/usr/bin/env bash
# Renders scripts/og-image.html to site/og.png (1200x630), the link-preview image of the landing
# page, with a headless Chrome or Chromium already on the machine: no project dependency.
# Usage: scripts/render_og_image.sh   (CHROME=/path/to/chrome to pick the browser)
set -euo pipefail

root="$(cd "$(dirname "$0")/.." && pwd)"
chrome="${CHROME:-}"
if [[ -z "$chrome" ]]; then
  for candidate in \
    "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome" \
    "/Applications/Chromium.app/Contents/MacOS/Chromium" \
    google-chrome chromium chromium-browser; do
    if command -v "$candidate" >/dev/null 2>&1; then
      chrome="$candidate"
      break
    fi
  done
fi
if [[ -z "$chrome" ]]; then
  echo "No Chrome or Chromium found: set CHROME=/path/to/chrome" >&2
  exit 1
fi

profile="$(mktemp -d)"
trap 'rm -rf "$profile"' EXIT
"$chrome" --headless --disable-gpu --hide-scrollbars --no-first-run \
  --user-data-dir="$profile" --force-device-scale-factor=1 --window-size=1200,630 \
  --virtual-time-budget=3000 --screenshot="$root/site/og.png" \
  "file://$root/scripts/og-image.html"
echo "Wrote site/og.png"
