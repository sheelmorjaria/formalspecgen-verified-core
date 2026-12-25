"""Stale Rust/generated identities must block the extraction gate."""
import importlib.util
from pathlib import Path
import shutil

import pytest

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location("claim_extraction", ROOT / "scripts/extract.py")
extraction = importlib.util.module_from_spec(spec)
spec.loader.exec_module(extraction)


@pytest.fixture
def identity(tmp_path, monkeypatch):
    for name in ("src/lib.rs", "Cargo.toml", "Cargo.lock", "verification/toolchain-pins.json"):
        target = tmp_path / name
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(ROOT / name, target)
    generated = tmp_path / "verification/extracted/Generated"
    generated.mkdir(parents=True)
    shutil.copyfile(ROOT / "verification/extracted/Generated/FsgClaims.lean", generated / "FsgClaims.lean")
    monkeypatch.setattr(extraction, "ROOT", tmp_path)
    monkeypatch.setattr(extraction, "GENERATED", generated)
    manifest = {"source_sha256": extraction.source_identity(),
                "generated_sha256": {p.name: extraction.sha(p) for p in generated.glob("*.lean")}}
    return tmp_path, generated, manifest


def test_matching_identity_accepted(identity):
    _, _, manifest = identity
    extraction.check_identity(manifest)


@pytest.mark.parametrize("name", ["src/lib.rs", "Cargo.toml", "Cargo.lock", "verification/toolchain-pins.json"])
def test_changed_source_or_pin_rejected(identity, name):
    root, _, manifest = identity
    with (root / name).open("a") as stream:
        stream.write("\nchanged\n")
    with pytest.raises(ValueError, match="regeneration required"):
        extraction.check_identity(manifest)


@pytest.mark.parametrize("mutation", ["changed", "extra", "missing"])
def test_changed_generated_set_rejected(identity, mutation):
    _, generated, manifest = identity
    if mutation == "changed":
        (generated / "FsgClaims.lean").write_text("changed semantics")
    elif mutation == "extra":
        (generated / "Extra.lean").write_text("unexpected output")
    else:
        (generated / "FsgClaims.lean").unlink()
    with pytest.raises(ValueError, match="identity mismatch"):
        extraction.check_identity(manifest)
