#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
cargo=${CARGO_BIN:-$HOME/.cargo/bin/cargo}
python=${PYTHON_BIN:-python3}
"$cargo" fmt --check
"$cargo" test --offline --locked
"$cargo" clippy --offline --locked --all-targets -- -D warnings
"$python" tests/differential.py
cd verification/lean
"${LAKE_BIN:-lake}" build
echo 'Rust/differential/native-Lean checks passed; Rust extraction is a separate gate.'
