#!/usr/bin/env python3
"""Exhaust every normalized finite input against the existing Python policy."""
import hashlib
import itertools
import json
import pathlib
import subprocess
import sys
import os

ROOT = pathlib.Path(__file__).resolve().parents[1]
REFERENCE = pathlib.Path(os.environ.get('FORMALSPECGEN_REFERENCE_ROOT', ROOT/'reference/formalspecgen')).resolve()
sys.path.insert(0, str(REFERENCE))
from pipeline.verification_policy import decide_verification

TOOLS = ['openjml', 'frama-c', 'prusti', 'kani', 'esbmc', 'other']
MODES = ['esc', 'parse', 'check', 'compile', 'other']
STATUSES = ['VERIFIED', 'PARSED', 'STATIC_CHECKED', 'RUST_CHECKED', 'C_CHECKED', 'COMPILED', 'FAILED']
CLAIMS = ['NO_PROOF', 'STATIC_CHECK', 'BOUNDED_EVIDENCE', 'BOUNDED_CPP_PROOF', 'DEDUCTIVE_PROOF']

def main():
    # The reference must remain Python-only even if the extension is installed.
    sys.modules['fsg_verified_claims'] = None
    os.environ.pop('FORMALSPECGEN_REQUIRE_VERIFIED_CLAIM_CORE', None)
    cargo = str(pathlib.Path.home() / '.cargo/bin/cargo')
    subprocess.run([cargo, 'build', '--offline', '--locked'], cwd=ROOT, check=True)
    rows = list(itertools.product(range(6), range(5), range(7), range(3), *([range(2)] * 5)))
    encoded = ''.join('1 ' + ' '.join(map(str, row)) + '\n' for row in rows)
    malformed = ['','2 0 0 0 0 1 0 1 1 0', '1 6 0 0 0 1 0 1 1 0',
                 '1 0 0 0 0 2 0 1 1 0', '1 0', 'NaN', '1 -1 0 0 0 1 0 1 1 0']
    result = subprocess.run([str(ROOT/'target/debug/claims-probe')],
        input=encoded+'\n'.join(malformed)+'\n', text=True, capture_output=True, check=True)
    actual = result.stdout.splitlines()
    assert len(actual) == len(rows)+len(malformed)
    for row, observed in zip(rows, actual):
        tool, mode, status, completeness, completed, dropped, consistent, prior, no_proof = row
        reference = decide_verification(tool=TOOLS[tool], mode=MODES[mode],
            exit_code=0 if completed else 6, status=STATUSES[status],
            obligations_complete=[None,True,False][completeness], dropped_obligations=bool(dropped),
            prior_evidence_consistent=bool(consistent), prior_request_satisfied=bool(prior),
            claim='NO_PROOF' if no_proof else None)
        expected=f"{CLAIMS.index(reference['claim'])} {int(reference['request_satisfied'])}"
        assert observed == expected, (row, observed, expected)
    assert actual[len(rows):] == ['INVALID_REQUEST']*len(malformed)
    report = {'schema':'fsg-claims-differential-v1', 'normalized_cases':len(rows),
        'malformed_protocol_cases':len(malformed), 'mismatches':0,
        'python_policy_sha256':hashlib.sha256((REFERENCE/'pipeline/verification_policy.py').read_bytes()).hexdigest(),
        'rust_core_sha256':hashlib.sha256((ROOT/'src/lib.rs').read_bytes()).hexdigest(),
        'production_integrated':False, 'aeneas_extraction_verified':False}
    (ROOT/'artifacts').mkdir(exist_ok=True)
    (ROOT/'artifacts/differential.json').write_text(json.dumps(report,indent=2)+'\n')
    print(json.dumps(report,indent=2))

if __name__ == '__main__': main()
