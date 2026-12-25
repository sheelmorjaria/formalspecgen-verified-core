#!/usr/bin/env python3
"""Bind successful scoped observations to their exact source and CI revision."""
import hashlib
import json
import os
from pathlib import Path
import re
import subprocess
import xml.etree.ElementTree as ET

ROOT = Path(__file__).resolve().parents[1]
REFERENCE = ROOT/'reference/formalspecgen'
INTEGRATION = ROOT/'reference/formalspecgen-integration'

def digest(path):
    return hashlib.file_digest(path.open('rb'),'sha256').hexdigest()

def main():
    artifacts = ROOT/'artifacts'
    differential=json.loads((artifacts/'differential.json').read_text())
    native=json.loads((artifacts/'native-integration.json').read_text())
    extraction=json.loads((artifacts/'extraction.json').read_text())
    mutations=json.loads((artifacts/'coverage-mutations.json').read_text())
    if mutations.get('detected') != 2 or set(mutations.get('mutations',[])) != {
            'installed_input_hidden_by_normalization','shared_raw_normalization_change'}:
        raise ValueError('coverage discrepancy detectors were not exercised')
    if differential['normalized_cases'] != 20160 or differential['mismatches'] != 0:
        raise ValueError('differential gate incomplete')
    if differential['python_policy_sha256'] != digest(REFERENCE/'pipeline/verification_policy.py'):
        raise ValueError('differential evidence is stale')
    if differential['rust_core_sha256'] != digest(ROOT/'src/lib.rs'):
        raise ValueError('Rust differential evidence is stale')
    if (native['cases'] != 20184 or native['native_calls'] != 20184
            or native['mismatches'] != 0 or native.get('installed_wheel_test') is not True):
        raise ValueError('installed-native integration gate incomplete')
    if (native.get('schema') != 'fsg-native-integration-v2'
            or native.get('normalization_unique_native_inputs') != 19872
            or native.get('direct_native_cases') != 20160
            or native.get('direct_unique_native_inputs') != 20160
            or native.get('raw_observation_cases') != 40
            or native.get('total_successful_native_calls') != 40384):
        raise ValueError('installed ABI coverage or raw-observation regressions incomplete')
    expected=json.loads((ROOT/'verification/extraction-manifest.json').read_text())
    for field in ('source_sha256','generated_sha256','toolchain'):
        if extraction[field] != expected[field]:
            raise ValueError('extraction evidence mismatch')
    for name,value in expected['source_sha256'].items():
        if digest(ROOT/name) != value:
            raise ValueError('stale extracted Rust source')
    for name,value in expected['generated_sha256'].items():
        if digest(ROOT/'verification/extracted/Generated'/name) != value:
            raise ValueError('stale generated semantics')
    axioms=(artifacts/'axioms.log').read_text()
    match=re.search(r"ClaimsCorrespondence.decide_correct.*depends on axioms: \[([^\]]*)\]",axioms)
    if not match or not set(filter(None,map(str.strip,match[1].split(',')))) <= {'propext','Classical.choice','Quot.sound'}:
        raise ValueError('unapproved theorem dependencies')
    junit=ET.parse(artifacts/'boundary-tests.xml').getroot()
    suites=[junit] if junit.tag=='testsuite' else list(junit.iter('testsuite'))
    if sum(int(s.get('tests',0)) for s in suites) != 31 or any(
            int(s.get(k,0)) for s in suites for k in ('errors','failures','skipped')):
        raise ValueError('boundary and stale-identity tests incomplete')
    revision=subprocess.check_output(['git','rev-parse','HEAD'],cwd=ROOT,text=True).strip()
    dirty=bool(subprocess.check_output(['git','status','--porcelain','--untracked-files=no'],cwd=ROOT,text=True).strip())
    ci=os.environ.get('GITHUB_ACTIONS')=='true'
    if ci and (dirty or os.environ.get('GITHUB_SHA') != revision):
        raise ValueError('CI source tree is not the requested committed revision')
    files=[ROOT/'src/lib.rs',ROOT/'python/src/lib.rs',ROOT/'python/Cargo.lock',
        INTEGRATION/'pipeline/claim_core.py',REFERENCE/'pipeline/verification_policy.py',
        ROOT/'verification/extracted/Correctness.lean',ROOT/'verification/lean/FsgClaims.lean',
        ROOT/'verification/extraction-manifest.json',ROOT/'verification/toolchain-pins.json']
    files += [INTEGRATION/'pipeline/verification_policy.py', ROOT/'integration/verification_policy.patch', ROOT/'integration/formalspecgen-reference.json']
    reference_pin=json.loads((ROOT/'integration/formalspecgen-reference.json').read_text())
    reference_revision=subprocess.check_output(['git','rev-parse','HEAD'],cwd=REFERENCE,text=True).strip()
    if reference_revision != reference_pin['revision'] or digest(REFERENCE/'pipeline/verification_policy.py') != reference_pin['policy_sha256']:
        raise ValueError('FormalSpecGen reference identity mismatch')
    files+=sorted((ROOT/'verification/extracted/Generated').glob('*.lean'))
    files+=sorted((artifacts/'wheels').glob('*.whl'))
    files+=[artifacts/p for p in ('differential.json','native-integration.json','extraction.json','axioms.log','boundary-tests.xml','coverage-mutations.json')]
    report={'schema':'fsg-verified-core-qualification-v1','revision':revision,
        'tree':subprocess.check_output(['git','rev-parse','HEAD^{tree}'],cwd=ROOT,text=True).strip(),
        'dirty_tracked_tree':dirty,'ci_qualified':ci,'run_id':os.environ.get('GITHUB_RUN_ID'),
        'claim_scope':'normalized Rust claim selection and request satisfaction',
        'formalspecgen_reference':reference_pin,
        'artifact_sha256':{str(p.relative_to(ROOT)):digest(p) for p in files},
        'production_deployed':False,'full_workflow_parity_changed':False}
    (artifacts/'qualification.json').write_text(json.dumps(report,indent=2)+'\n')
    print(json.dumps({k:v for k,v in report.items() if k!='artifact_sha256'},indent=2))

if __name__=='__main__': main()
