# Extracted Rust correspondence

`toolchain-pins.json` binds Aeneas, its exact Charon compatibility revision,
Charon's compiler, Lean, OCaml and the OPAM executable digest. Aeneas's Lean
manifest pins Mathlib and transitive dependencies. Both proof projects now use
Lean 4.36.0, as required by this backend.

`scripts/bootstrap-extraction.sh` provisions tools under ignored `tools/`, using
recorded OCaml package versions. Its CI job provisions system build prerequisites
separately; the bootstrap does not install system packages.

`scripts/extract.py --update` deliberately regenerates checked-in Lean and the
source/generated digest manifest. Ordinary checks omit `--update`: they reject
changed source identities, incompatible or modified extractor checkouts, Charon
errors, changed generated output, or unproved generated declarations. Extraction
starts at `fsg_claims::decide` and its reachable dependencies in the library only.
The distributed Rust sysroot is selected explicitly, without a failed-tool
fallback. Standard comparison semantics are modelled by the Aeneas backend and
remain part of the translation trust boundary.

`scripts/check-extraction.sh` regenerates from Rust, compiles the independent
model, generated semantics and `Correctness.lean`, then audits dependencies.
`ClaimsCorrespondence.decide_correct` establishes successful termination and exact
claim/satisfaction outputs for every input, rather than assuming success. Only
standard Lean axioms `propext`, `Classical.choice` and `Quot.sound` are allowed.

The theorem does not prove the compiler, Charon or Aeneas sound; authenticate
external observations; or verify normalization, the Python/PyO3 ABI, isolation,
receipt authenticity or specification adequacy. Unknown-completeness behavior is
preserved rather than strengthened.

Local `artifacts/` reports retain tool binary digests, LLBC identity, invocations,
source identities, generated output and proof logs. Their `ci_qualified: false`
field does not make a remote acceptance assertion.

Upstream procedure: https://github.com/AeneasVerif/aeneas
