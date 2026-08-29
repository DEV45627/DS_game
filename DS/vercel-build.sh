#!/usr/bin/env bash
set -euo pipefail

ROOT_DIR="$(cd "$(dirname "$0")" && pwd)"
STAGE_DIR="$ROOT_DIR/.vercel-game"
DEPS_DIR="$ROOT_DIR/.vercel-pygbag"

rm -rf "$STAGE_DIR" "$DEPS_DIR" "$ROOT_DIR/dist"
mkdir -p "$STAGE_DIR" "$DEPS_DIR"
cp -R "$ROOT_DIR/core" "$ROOT_DIR/game" "$ROOT_DIR/scenes" "$STAGE_DIR/"
cp "$ROOT_DIR/web/main.py" "$STAGE_DIR/main.py"

python3 -m pip install --disable-pip-version-check --target "$DEPS_DIR" pygbag==0.9.3
PYTHONPATH="$DEPS_DIR${PYTHONPATH:+:$PYTHONPATH}" \
  python3 -m pygbag --build --ume_block 0 \
  --title "DS Dungeon" "$STAGE_DIR"

cp -R "$STAGE_DIR/build/web" "$ROOT_DIR/dist"
touch "$ROOT_DIR/dist/.nojekyll"
