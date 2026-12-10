#!/usr/bin/env bash
# Regenerates starter/ and index.lab.md from solution/, exports the codelab to HTML with claat,
# adds the "About this codelab" card and copy buttons, and copies the site to ../docs.
set -euo pipefail
export PATH=$PATH:$(go env GOPATH)/bin

SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"
CODELAB_ID="agent-eval-using-google-agent-platform"
CODELAB_DIR="$SCRIPT_DIR/$CODELAB_ID"

python3 "$SCRIPT_DIR/scripts/build_starter.py"
python3 "$SCRIPT_DIR/scripts/build_codelab.py"

# claat adds to its output folder without removing old files: start from an empty one, so images that
# are no longer used are dropped
cd "$SCRIPT_DIR"
rm -rf "$CODELAB_DIR"
claat export index.lab.md

python3 "$SCRIPT_DIR/scripts/inject_about.py" "$CODELAB_DIR/index.html"

# Copy to root /docs: GitHub Pages serves from there. It only holds the export, so it is replaced
ROOT_DOCS_DIR="$(dirname "$SCRIPT_DIR")/docs"
rm -rf "$ROOT_DOCS_DIR"
mkdir -p "$ROOT_DOCS_DIR"
cp -r "$CODELAB_DIR/." "$ROOT_DOCS_DIR/"
touch "$ROOT_DOCS_DIR/.nojekyll"

echo "✅ Export complete → $ROOT_DOCS_DIR"
