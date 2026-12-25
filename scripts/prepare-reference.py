#!/usr/bin/env python3
"""Capture the pinned Python baseline and stage its separately reviewed adapter."""
import hashlib
import json
from pathlib import Path
import shutil
import subprocess

ROOT = Path(__file__).resolve().parents[1]

def main():
    pin=json.loads((ROOT/'integration/formalspecgen-reference.json').read_text())
    reference=ROOT/'reference/formalspecgen'
    integrated=ROOT/'reference/formalspecgen-integration'
    reference.parent.mkdir(exist_ok=True)
    if not (reference/'.git').exists():
        subprocess.run(['git','init',str(reference)],check=True)
        subprocess.run(['git','-C',str(reference),'remote','add','origin',pin['repository']],check=True)
        subprocess.run(['git','-C',str(reference),'fetch','--depth','1','origin',pin['revision']],check=True)
        subprocess.run(['git','-C',str(reference),'checkout','--detach',pin['revision']],check=True)
    if subprocess.check_output(['git','rev-parse','HEAD'],cwd=reference,text=True).strip()!=pin['revision']:
        raise ValueError('wrong reference revision')
    subprocess.run(['git','diff','--exit-code','HEAD'],cwd=reference,check=True)
    policy=reference/'pipeline/verification_policy.py'
    if hashlib.sha256(policy.read_bytes()).hexdigest()!=pin['policy_sha256']:
        raise ValueError('reference policy digest mismatch')
    if not (integrated/'.git').exists():
        subprocess.run(['git','clone','--shared',str(reference),str(integrated)],check=True)
    if subprocess.check_output(['git','rev-parse','HEAD'],cwd=integrated,text=True).strip()!=pin['revision']:
        raise ValueError('wrong integration baseline')
    patch=ROOT/'integration/verification_policy.patch'
    current=subprocess.check_output(['git','diff','--','pipeline/verification_policy.py'],cwd=integrated)
    if not current:
        subprocess.run(['git','apply',str(patch)],cwd=integrated,check=True)
    current=subprocess.check_output(['git','diff','--','pipeline/verification_policy.py'],cwd=integrated)
    if current!=patch.read_bytes():
        raise ValueError('unexpected integration policy changes')
    adapter=ROOT/'integration/formalspecgen/pipeline/claim_core.py'
    destination=integrated/'pipeline/claim_core.py'
    if destination.exists() and destination.read_bytes()!=adapter.read_bytes():
        raise ValueError('unexpected integration adapter changes')
    shutil.copyfile(adapter,destination)
    print('Prepared exact FormalSpecGen reference and integration patch.')

if __name__=='__main__': main()
