# Qualification gates

The standalone workflow runs without optional proof skips. It binds its own
Git commit and the exact FormalSpecGen baseline in
`integration/formalspecgen-reference.json`.

1. Prepare the pristine oracle and the separately patched integration checkout.
2. Build the pinned extraction toolchain and dependencies.
3. Check Rust formatting, tests, Clippy, exhaustive differential conformance and
   the independent Lean specification.
4. Regenerate LLBC and Lean from the actual Rust, compare identities, check total
   correspondence, and allowlist the theorem's axiom dependencies.
5. Build native and patched FormalSpecGen wheels, install into a fresh environment,
   and exercise both installed artifacts. Run 31 ABI/stale-identity tests.

The artifact bundle is named for the core revision and retained for 90 days.
The qualification index also records the pinned upstream revision and policy
identity. Branch protection, upstream integration and deployment remain separate.
