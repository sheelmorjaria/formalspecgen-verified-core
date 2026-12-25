# Copyright 2026 Sheel Morjaria
# SPDX-License-Identifier: Apache-2.0
"""Optional installed native core; this adapter and input normalization are not proved."""
import importlib
import os

_TOOLS = ("openjml", "frama-c", "prusti", "kani", "esbmc")
_MODES = ("esc", "parse", "check", "compile")
_STATUSES = ("VERIFIED", "PARSED", "STATIC_CHECKED", "RUST_CHECKED", "C_CHECKED", "COMPILED")
_CLAIMS = ("NO_PROOF", "STATIC_CHECK", "BOUNDED_EVIDENCE", "BOUNDED_CPP_PROOF", "DEDUCTIVE_PROOF")


def native_decision(*, tool, mode, status, completeness, completed, dropped,
                    consistent, prior_allows, backend_no_proof):
    """Return a checked native decision, or None for a Python-only installation.

    A present-but-broken core is never treated as absent. Required-native
    deployments also fail closed when the optional extension is missing.
    """
    try:
        core = importlib.import_module("fsg_verified_claims")
    except ModuleNotFoundError as exc:
        if exc.name != "fsg_verified_claims" or os.environ.get("FORMALSPECGEN_REQUIRE_VERIFIED_CLAIM_CORE") == "1":
            raise
        return None
    if type(core.POLICY_SCHEMA) is not int or core.POLICY_SCHEMA != 1:
        raise ValueError("unsupported native claim policy schema")
    values = (tool, mode, status)
    discriminators = tuple(items.index(value) if value in items else len(items)
                           for items, value in zip((_TOOLS, _MODES, _STATUSES), values))
    complete = 0 if completeness is None else 1 if completeness is True else 2
    result = core.decide_v1(*discriminators, complete, completed, dropped,
                            consistent, prior_allows, backend_no_proof)
    if (type(result) is not tuple or len(result) != 2 or type(result[0]) is not int
            or not 0 <= result[0] < len(_CLAIMS) or type(result[1]) is not bool):
        raise ValueError("invalid native claim policy result")
    return _CLAIMS[result[0]], result[1]
