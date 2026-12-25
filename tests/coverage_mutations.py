#!/usr/bin/env python3
"""Confirm that installed-ABI gaps and shared normalization drift are detected."""
import json
import os
from pathlib import Path
import subprocess
import sys

ROOT=Path(__file__).resolve().parents[1]
mutations={
    'installed_input_hidden_by_normalization': '''
import fsg_verified_claims as native
original=native.decide_v1
def altered(*args):
    if args==(0,0,0,0,True,True,True,True,False):
        return 4,True
    return original(*args)
native.decide_v1=altered
''',
    'shared_raw_normalization_change': '''
import pipeline.verification_policy as policy
original=policy._optional_bool
def altered(result,key):
    if key=='obligations_complete' and result.get(key)=='false':
        return False
    return original(result,key)
policy._optional_bool=altered
''',
}
for name,setup in mutations.items():
    code=setup+'\nimport runpy\nrunpy.run_path('+repr(str(ROOT/'tests/native_integration.py'))+',run_name="__main__")\n'
    result=subprocess.run([sys.executable,'-c',code],text=True,capture_output=True,
                          env=dict(os.environ,FSG_TEST_INSTALLED='1'))
    if result.returncode==0 or 'AssertionError' not in result.stderr:
        raise AssertionError((name,result.returncode,result.stderr))
    (ROOT/'artifacts'/f'mutation-{name}.log').write_text(result.stderr)
report={'schema':'fsg-coverage-mutations-v1','mutations':list(mutations),'detected':len(mutations)}
(ROOT/'artifacts/coverage-mutations.json').write_text(json.dumps(report,indent=2)+'\n')
print(json.dumps(report,indent=2))
