"""Build the Polarion-only evaluation kit from an explicit source allowlist."""
import argparse
import hashlib
import json
from pathlib import Path
import subprocess
import tempfile
import zipfile


def build(repo, output):
    files={f'exporter/{name}':repo/'exporter'/name for name in (
        'polarion_export.py','soap_evidence.py','signature_evidence.py',
        'package_integrity.py','verify_evidence.py')}
    files['README.md']=repo/'docs/EVALUATOR_GUIDE.md'
    for name in ('INSTALL.md','USER_GUIDE.md','RELEASE_NOTES.md','EVALUATION_READINESS.md','EVALUATOR_GUIDE.md','VALIDATION.md','CONTROLLED_SCENARIO.md'):
        files['docs/'+name]=repo/'docs'/name
    for name in ('README.md','RELEASE_NOTES.md'):
        files['repository-'+name]=repo/name
    content={name:path.read_bytes() for name,path in files.items()}
    metadata={'kit':'srac-polarion-readonly-evaluation','consolidatedFormat':'0.3',
              'completionProtocol':'1','distribution':'free_of_charge',
              'independentEvaluatorReproduction':'pending','downstreamInteroperability':'not_validated',
              'writeEnabledSetupIncluded':False,'credentialsIncluded':False,
              'sourceCommit':subprocess.check_output(['git','rev-parse','HEAD'],cwd=repo,text=True).strip()}
    signoff={'status':'pending_external_evaluator','evaluator':None,'date':None,
             'environment':None,'serverUrl':None,'polarionVersion':None,'pythonVersion':None,
             'tokenAccountId':None,'exportCommand':None,'evidenceDigest':None,
             'coverageGaps':[],'restrictedTargetObservation':None,
             'note':'Never include token values. A development-agent smoke run is not independent reproduction.'}
    encode=lambda obj:(json.dumps(obj,indent=2)+'\n').encode()
    content['KIT-METADATA.json']=encode(metadata)
    content['EVALUATOR_SIGNOFF.template.json']=encode(signoff)
    if any(b'sparta' in raw.lower() for raw in content.values()):
        raise ValueError('Out-of-scope integration referenced in the kit')
    content['KIT-MANIFEST.json']=encode({name:hashlib.sha256(raw).hexdigest() for name,raw in sorted(content.items())})
    output.parent.mkdir(parents=True,exist_ok=True)
    with tempfile.NamedTemporaryFile(dir=output.parent,suffix='.zip',delete=False) as stream:
        temporary=Path(stream.name)
    try:
        with zipfile.ZipFile(temporary,'w',zipfile.ZIP_DEFLATED) as archive:
            for name,raw in sorted(content.items()):
                archive.writestr('srac-readonly-evaluation-kit/'+name,raw)
        with zipfile.ZipFile(temporary) as archive:
            if archive.testzip():
                raise ValueError('Archive CRC check failed')
        temporary.replace(output)
    finally:
        temporary.unlink(missing_ok=True)
    output.with_suffix(output.suffix+'.sha256').write_text(hashlib.sha256(output.read_bytes()).hexdigest()+'  '+output.name+'\n',encoding='utf-8')
    print('Built Polarion-only evaluation kit:',len(content),'files')


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--repo',type=Path,default=Path(__file__).resolve().parents[1])
    parser.add_argument('--output',required=True,type=Path)
    args=parser.parse_args()
    build(args.repo,args.output)
