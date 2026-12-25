#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
python=${PYTHON_BIN:-python3}
python=$("$python" -c 'import sys; print(sys.executable)')
"$python" scripts/extract.py
cd verification/extracted
lake_bin=${LAKE_BIN:-../../tools/lean-4.36.0-linux/bin/lake}
"$lake_bin" build
"$lake_bin" env lean Correctness.lean > ../../artifacts/axioms.log
"$python" -c 'from pathlib import Path; import re; text=Path("../../artifacts/axioms.log").read_text(); match=re.search(r"ClaimsCorrespondence.decide_correct.*depends on axioms: \[([^\]]*)\]", text); assert match, "missing axiom audit"; assert set(filter(None,map(str.strip,match[1].split(",")))) <= {"propext","Classical.choice","Quot.sound"}, "unapproved proof axiom"; print(text)'
echo 'Regenerated Rust semantics and kernel-checked correspondence passed.'
