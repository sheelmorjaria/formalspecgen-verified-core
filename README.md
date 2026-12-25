# FormalSpecGen Verified Core

An experimental Rust claim-policy core with Aeneas-generated Lean semantics,
Lean correspondence proofs, and an optional Python extension for FormalSpecGen.

This is a separate repository, not a rewrite or released replacement of
FormalSpecGen. The Python integration is a proposed patch against an exact pinned
upstream revision; it has not been deployed to the existing MCP service.

## Implemented scope

`src/lib.rs` is safe, dependency-free, deterministic `no_std` Rust. It selects the
claim and request-satisfaction flag from normalized observations for ESC, parse,
check and compile across five verifier backends and unknown identifiers.
Unknown obligation completeness retains the existing Python behavior.

Charon extracts the actual `decide` function and its reachable dependencies.
Aeneas generates `verification/extracted/Generated/FsgClaims.lean`; this file is
never edited by hand. `ClaimsCorrespondence.decide_correct` proves that every
normalized input returns successfully with both output fields equal to the
independent policy model. The axiom gate allows only Lean's standard `propext`,
`Classical.choice` and `Quot.sound`, rejecting `sorryAx` and custom axioms.

Raw observation parsing, counts, contradiction collection, Python/PyO3 ABI,
compiler, translators, OS isolation and verifier correctness remain outside the
proof. This proves policy correspondence, not external proof soundness or
specification adequacy.

## Pinned FormalSpecGen reference

`integration/formalspecgen-reference.json` binds the upstream commit, tree and
Python policy digest. `scripts/prepare-reference.py` creates two ignored checkouts:
a pristine differential oracle and a baseline with the proposed adapter patch.
Neither depends on an adjacent working copy or its uncommitted changes.

```bash
python scripts/prepare-reference.py
PYTHON_BIN=python bash scripts/bootstrap-extraction.sh
LAKE_BIN="$PWD/tools/lean-4.36.0-linux/bin/lake" PYTHON_BIN=python bash scripts/check.sh
PYTHON_BIN=python bash scripts/check-extraction.sh
```

The bootstrap requires Linux x86-64, a Rustup installation, C build tools,
pkg-config, GMP development files, Bubblewrap, curl, git, unzip and zstd. It
provisions pinned OCaml, Aeneas, Charon and Lean under ignored `tools/`. It does
not install system packages or change shell profiles. The extraction and native
model both use Lean 4.36.0, matching this Aeneas backend.

## Optional Python integration

`integration/verification_policy.patch` and `integration/formalspecgen/` contain
the proposed production hook. Python-only installations retain existing decisions.
When installed, the native core is invoked and cross-checked; a broken,
incompatible or disagreeing core fails closed. Setting
`FORMALSPECGEN_REQUIRE_VERIFIED_CLAIM_CORE=1` also rejects absence.

```bash
maturin build --locked --release --manifest-path python/Cargo.toml --out artifacts/wheels
python -m build reference/formalspecgen-integration --wheel --outdir "$PWD/artifacts/wheels"
python -m venv artifacts/installed
artifacts/installed/bin/python -m pip install --no-deps artifacts/wheels/*.whl
FSG_TEST_INSTALLED=1 artifacts/installed/bin/python tests/native_integration.py
```

Use Maturin 1.17.0. Tests cover 20,160 finite-domain Python/Rust comparisons,
20,184 installed-extension normalization cases (19,872 distinct native inputs),
20,160 direct installed-extension cases covering the full finite domain, 40 raw
observation regressions, and 31 ABI/identity boundary tests. Deliberate installed
ABI and shared-normalizer mutations must be detected. The integration test checks
imports from the fresh installation prefix.
These tests provide conformance evidence; they do not prove the ABI or normalizer.
See `verification/NORMALIZATION.md` for the inherited malformed-value semantics.

## CI and evidence

The workflow in `.github/workflows/verified-core.yml` regenerates semantics,
checks source/output identities and proofs, and tests both installed wheels.
It retains a qualification index and observations bound to the actual core
revision and pinned FormalSpecGen baseline. Local success is not CI qualification.
No main-project workflow parity count, coverage policy or deployment is changed.
See `verification/EXTRACTION.md` and `verification/CI.md` for claim limits.

License: Apache-2.0. The reference implementation remains in the separate
FormalSpecGen repository with its own copyright and license notices.
