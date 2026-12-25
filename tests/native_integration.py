#!/usr/bin/env python3
"""Exercise the actual installed extension through production normalization."""
import importlib
import itertools
import json
import os
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
if os.environ.get('FSG_TEST_INSTALLED') != '1':
    sys.path.insert(0, str(Path(os.environ.get('FORMALSPECGEN_REFERENCE_ROOT', ROOT/'reference/formalspecgen-integration')).resolve()))
import pipeline.verification_policy as policy_module
from pipeline.verification_policy import decide_result, decide_verification

def main():
    native = importlib.import_module('fsg_verified_claims')
    if os.environ.get('FSG_TEST_INSTALLED') == '1':
        assert Path(policy_module.__file__).resolve().is_relative_to(Path(sys.prefix).resolve())
        assert Path(native.__file__).resolve().is_relative_to(Path(sys.prefix).resolve())
    tools = ['openjml','frama-c','prusti','kani','esbmc','other']
    modes = ['esc','parse','check','compile','other']
    statuses = ['VERIFIED','PARSED','STATIC_CHECKED','RUST_CHECKED','C_CHECKED','COMPILED','FAILED']
    count = 0
    seen_inputs = set()
    original = native.decide_v1
    def counted(*args):
        nonlocal count
        count += 1
        seen_inputs.add(args)
        return original(*args)
    native.decide_v1 = counted
    rows = itertools.product(tools,modes,statuses,[None,True,False],*([[False,True]]*5))
    inputs=[]
    for tool,mode,status,complete,done,drop,consistent,prior,narrow in rows:
        inputs.append(dict(tool=tool,mode=mode,status=status,obligations_complete=complete,
            exit_code=0 if done else 6,dropped_obligations=drop,
            prior_evidence_consistent=consistent,prior_request_satisfied=prior,
            claim='NO_PROOF' if narrow else None))
    # Raw boundary cases exercise counts, output markers, prior negatives and defaults.
    for counts in [(None,None),(0,0),(1,2),(2,2),(-1,2),(2,None),(None,2)]:
        for explicit in [None,True,False]:
            inputs.append(dict(tool=' OpenJML ',mode=' ESC ',exit_code=0,
                proved_obligations=counts[0],total_obligations=counts[1],obligations_complete=explicit))
    inputs.extend([
        dict(tool='openjml',mode='esc',exit_code=0,output='Not yet supported feature',dropped_obligations=False),
        dict(tool='openjml',mode='esc',exit_code=6,prior_tool_completed=True),
        dict(tool='openjml',mode='esc',exit_code=0,prior_tool_completed=False),
    ])
    for case in inputs:
        os.environ.pop('FORMALSPECGEN_REQUIRE_VERIFIED_CLAIM_CORE',None)
        sys.modules['fsg_verified_claims']=None
        reference=decide_verification(**case)
        sys.modules['fsg_verified_claims']=native
        os.environ['FORMALSPECGEN_REQUIRE_VERIFIED_CLAIM_CORE']='1'
        actual=decide_verification(**case)
        assert actual==reference,(case,actual,reference)
    assert count==len(inputs),(count,len(inputs))
    normalization_calls = count
    normalization_unique = len(seen_inputs)
    assert normalization_unique == 19872, normalization_unique

    # Normalization is many-to-one. Exercise the complete installed ABI domain
    # directly, rather than treating normalization-case count as domain coverage.
    claims = ['NO_PROOF','STATIC_CHECK','BOUNDED_EVIDENCE','BOUNDED_CPP_PROOF','DEDUCTIVE_PROOF']
    direct_seen = set()
    for b,m,s,c,done,drop,consistent,prior,narrow in itertools.product(
            range(6),range(5),range(7),range(3),*([[False,True]]*5)):
        sys.modules['fsg_verified_claims'] = None
        os.environ.pop('FORMALSPECGEN_REQUIRE_VERIFIED_CLAIM_CORE',None)
        reference = decide_verification(tool=tools[b],mode=modes[m],status=statuses[s],
            exit_code=0 if done else 6, obligations_complete=[None,True,False][c],
            dropped_obligations=drop, prior_evidence_consistent=consistent,
            prior_request_satisfied=prior, claim='NO_PROOF' if narrow else None)
        sys.modules['fsg_verified_claims'] = native
        os.environ['FORMALSPECGEN_REQUIRE_VERIFIED_CLAIM_CORE'] = '1'
        args=(b,m,s,c,done,drop,consistent,prior,narrow)
        actual=native.decide_v1(*args)
        expected=(claims.index(reference['claim']),reference['request_satisfied'])
        assert actual == expected,(args,actual,expected)
        direct_seen.add(args)
    assert len(direct_seen)==20160

    # Characterize inherited raw normalization. Non-bool values are unknown,
    # including the string "false" and integer 0; this is not policy hardening.
    missing=object()
    values=[missing,None,False,True,'false','true',0,1,[],{}]
    contexts=[{}, {'output':'Not yet supported feature'},
              {'proved_goals':1,'total_goals':2}, {'evidence_consistent':False}]
    raw_cases=0
    for value,context in itertools.product(values,contexts):
        raw={'exit_code':0,'status':'VERIFIED',**context}
        if value is not missing:
            raw['obligations_complete']=value
        sys.modules['fsg_verified_claims']=None
        os.environ.pop('FORMALSPECGEN_REQUIRE_VERIFIED_CLAIM_CORE',None)
        reference=decide_result(raw,tool='openjml',mode='esc')
        expected='DEDUCTIVE_PROOF' if not context and value is not False else 'NO_PROOF'
        assert reference['claim']==expected,(raw,reference,expected)
        sys.modules['fsg_verified_claims']=native
        os.environ['FORMALSPECGEN_REQUIRE_VERIFIED_CLAIM_CORE']='1'
        actual=decide_result(raw,tool='openjml',mode='esc')
        assert actual==reference,(raw,actual,reference)
        raw_cases+=1
    assert raw_cases==40 and count==20184+20160+40,(raw_cases,count)
    for args in [(255,0,0,0,True,False,True,True,False),
                 (0,255,0,0,True,False,True,True,False),
                 (0,0,255,0,True,False,True,True,False),
                 (0,0,0,255,True,False,True,True,False)]:
        try: original(*args)
        except ValueError: pass
        else: raise AssertionError('malformed native discriminator accepted')
    report={'schema':'fsg-native-integration-v2','cases':len(inputs),'native_calls':normalization_calls,
        'normalization_unique_native_inputs':normalization_unique,
        'direct_native_cases':len(direct_seen),'direct_unique_native_inputs':len(direct_seen),
        'raw_observation_cases':raw_cases,'total_successful_native_calls':count,
        'mismatches':0,'invalid_discriminators_rejected':4,'extension_path':native.__file__,
        'policy_path':policy_module.__file__, 'installed_wheel_test':os.environ.get('FSG_TEST_INSTALLED')=='1'}
    (ROOT/'artifacts/native-integration.json').write_text(json.dumps(report,indent=2)+'\n')
    print(json.dumps(report,indent=2))

if __name__=='__main__': main()
