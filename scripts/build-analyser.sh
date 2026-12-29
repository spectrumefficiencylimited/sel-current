#!/bin/bash
# Build analyser.html from SEFF's own band plan analyser (seff-frontend, a private repository), so this site and
# spectrumefficiency.co.nz/band-plan are the same tool. Run it when that page changes, then commit the result.
#
#   ./scripts/build-analyser.sh [frontend commit]     # default: HEAD of ~/seff-frontend
#
# It builds a committed version in a temporary folder: nothing is written to seff-frontend, and its uncommitted work is
# never published.
set -euo pipefail
SITE="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
FRONTEND="${SEL_FRONTEND:-$HOME/seff-frontend}"
COMMIT="$(git -C "$FRONTEND" rev-parse --short "${1:-HEAD}")"
WORK="$(mktemp -d)"
trap 'rm -rf "$WORK"' EXIT

git -C "$FRONTEND" archive "$COMMIT" src tailwind.config.ts postcss.config.js tsconfig.json tsconfig.app.json tsconfig.node.json package.json public/fonts | tar -x -C "$WORK"
ln -s "$FRONTEND/node_modules" "$WORK/node_modules"
mkdir "$WORK/src/standalone"
cp "$SITE"/analyser-src/*.ts "$SITE"/analyser-src/*.tsx "$WORK/src/standalone/"
cp "$SITE/analyser-src/analyser.html" "$SITE/analyser-src/vite.config.mjs" "$WORK/"
# Fonts by a relative address: this site is not at the root of its domain.
mv "$WORK/public/fonts" "$WORK/src/fonts"
sed -i.bak 's#/fonts/#./fonts/#g' "$WORK/src/index.css"
# Only the styles this page uses.
sed -i.bak 's#"./src/\*\*/\*.{ts,tsx}"#"./src/pages/band-plan/*.tsx", "./src/standalone/*.tsx"#' "$WORK/tailwind.config.ts"
(cd "$WORK" && node_modules/.bin/vite build --config vite.config.mjs)

rm -rf "$SITE/assets"
cp -R "$WORK/standalone-dist/assets" "$SITE/assets"
cp "$WORK/src/fonts/OFL.txt" "$SITE/assets/OFL.txt"   # the fonts' licence travels with them
{ cat "$WORK/standalone-dist/analyser.html"; echo "<!-- seff-frontend $COMMIT, scripts/build-analyser.sh -->"; } > "$SITE/analyser.html"
echo "built from seff-frontend $COMMIT"
