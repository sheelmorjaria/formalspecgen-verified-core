# Normalization is a separate, unproved boundary

The Rust correspondence theorem accepts typed normalized observations. It does
not prove Python's raw-evidence normalization, optional-field decoding, numeric
conversion, status aliases or dropped-output marker detection.

In the pinned production `decide_result` boundary, `_optional_bool` accepts only
actual Python booleans. A missing field, null, the string `"false"`, integer `0`,
or a collection becomes unknown. In a successful OpenJML ESC observation without
negative evidence, unknown completeness is permitted by the existing policy.
Only the actual boolean `false` directly records incomplete obligations.

Direct calls to `decide_verification` assume the annotated input types and are
not a replacement for `decide_result` decoding. Arbitrary ill-typed direct calls
are outside the theorem's input contract. Tests must identify the API used.

Installed integration now distinguishes:

- 20,184 full normalization cases, visiting 19,872 distinct native inputs;
- 20,160 direct installed-extension cases covering the entire finite domain;
- 40 raw-observation characterization cases covering missing/null/boolean,
  string, integer and collection values in positive and negative contexts.

Any future change that rejects malformed values, or changes unknown-completeness
eligibility, is an explicit normalization/policy migration. It must have its own
specification, compatibility decision and proofs. These regressions deliberately
preserve behavior and do not establish normalization correctness or strengthen
the assurance claim.
