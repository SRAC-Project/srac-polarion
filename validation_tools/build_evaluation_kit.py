"""Build the versioned, read-only evaluator ZIP from an explicit file allowlist."""
import argparse
import hashlib
import json
from pathlib import Path
import posixpath
import re
import subprocess
import tempfile
from urllib.parse import urlsplit,quote
import zipfile


def build(repo,output,allow_dirty=False):
    commit=subprocess.check_output(['git','rev-parse','HEAD'],cwd=repo,text=True).strip()
    dirty=bool(subprocess.check_output(['git','status','--porcelain'],cwd=repo,text=True).strip())
    if dirty and not allow_dirty:
        raise ValueError('Commit reviewed source before preparing a versioned release; use --allow-dirty only for local previews')
    version=(repo/'VERSION').read_text(encoding='utf-8').strip()
    if not re.fullmatch(r'v[0-9]+\.[0-9]+(?:\.[0-9]+)?-[a-z0-9-]+',version):
        raise ValueError('Unexpected evaluation release version')
    listing=json.loads((repo/'docs/portal/listing.json').read_text())
    if listing['version']!=version or listing['license']!='Apache-2.0':
        raise ValueError('Release metadata is inconsistent')
    files={f'exporter/{name}':repo/'exporter'/name for name in (
        'polarion_export.py','soap_evidence.py','signature_evidence.py','package_integrity.py','verify_evidence.py')}
    files.update({name:repo/name for name in ('LICENSE','NOTICE','VERSION','RELEASE_NOTES.md')})
    files['README.md']=repo/'docs/INSTALL.md'
    for name in ('INSTALL.md','USER_GUIDE.md','RELEASE_NOTES.md','EVALUATOR_GUIDE.md','SCREENSHOTS.md'):
        files['docs/'+name]=repo/'docs'/name
    for name in ('icon.svg','icon-83.png','icon-512.png','ARTWORK.md','LISTING.md','listing.json','tested-environment.json'):
        files['docs/portal/'+name]=repo/'docs/portal'/name
    for stem in ('01-dp313-evidence','02-coverage','03-five-item-validation'):
        for suffix in ('.png','.html'):
            name='docs/screenshots/'+stem+suffix;files[name]=repo/name
    for name in ('consolidated-evidence.json','coverage-report.json','evidence-record.json','provenance-report.json','raw-responses.json','sha256-manifest.json'):
        name='samples/DP-313/'+name;files[name]=repo/name
    aliases={source.resolve():target for target,source in files.items()}
    content={}
    for target,source in files.items():
        raw=source.read_bytes()
        if source.suffix=='.md':
            def link(match):
                value=match[2];parts=urlsplit(value)
                if parts.scheme or value.startswith(('#','/')):return match[0]
                resolved=(source.parent/parts.path).resolve()
                if resolved in aliases:
                    value=posixpath.relpath(aliases[resolved],posixpath.dirname(target) or '.')
                elif resolved.is_relative_to(repo.resolve()):
                    value='https://github.com/SRAC-Project/srac-polarion/blob/'+version+'/'+quote(resolved.relative_to(repo.resolve()).as_posix())
                else:
                    raise ValueError('Documentation link escapes the project')
                if parts.fragment:value+='#'+parts.fragment
                return match[1]+value+match[3]
            raw=re.sub(r'(!?\[[^\]]*\]\()([^\s)]+)(\))',link,raw.decode('utf-8')).encode('utf-8')
        content[target]=raw
    metadata={'kit':'srac-polarion-readonly-evaluation','extensionVersion':version,
              'publisher':listing['publisher'],'license':'Apache-2.0','priceType':'Free',
              'consolidatedFormat':'0.3','completionProtocol':'1','sourceCommit':commit,
              'sourceWorkingTreeDirty':dirty,'independentEvaluatorReproduction':'pending',
              'downstreamInteroperability':'not_validated','writeEnabledSetupIncluded':False,
              'credentialsIncluded':False,'testedEnvironment':json.loads((repo/'docs/portal/tested-environment.json').read_text())}
    signoff={'status':'pending_external_evaluator','evaluator':None,'date':None,'environment':None,
             'serverUrl':None,'polarionVersion':None,'pythonVersion':None,'tokenAccountId':None,
             'exportCommand':None,'evidenceDigest':None,'coverageGaps':[],
             'restrictedTargetObservation':None,'note':'Never include token values; developer-agent runs are not independent-person reproduction.'}
    encode=lambda obj:(json.dumps(obj,indent=2)+'\n').encode()
    content['KIT-METADATA.json']=encode(metadata)
    content['EVALUATOR_SIGNOFF.template.json']=encode(signoff)
    if any(b'sparta' in raw.lower() for raw in content.values()):
        raise ValueError('Out-of-scope integration in release')
    for name,raw in content.items():
        if re.search(rb'eyJ[A-Za-z0-9_-]{40,}\.[A-Za-z0-9_-]{20,}\.[A-Za-z0-9_-]{20,}',raw):
            raise ValueError('Credential pattern in '+name)
    content['KIT-MANIFEST.json']=encode({name:hashlib.sha256(raw).hexdigest() for name,raw in sorted(content.items())})
    output.parent.mkdir(parents=True,exist_ok=True)
    with tempfile.NamedTemporaryFile(dir=output.parent,suffix='.zip',delete=False) as stream:
        temporary=Path(stream.name)
    try:
        with zipfile.ZipFile(temporary,'w',zipfile.ZIP_DEFLATED) as archive:
            for name,raw in sorted(content.items()):
                info=zipfile.ZipInfo('srac-readonly-evaluation-kit/'+name,date_time=(2026,12,4,0,0,0))
                info.compress_type=zipfile.ZIP_DEFLATED
                archive.writestr(info,raw)
        with zipfile.ZipFile(temporary) as archive:
            if archive.testzip():raise ValueError('Archive CRC check failed')
        temporary.replace(output)
    finally:
        temporary.unlink(missing_ok=True)
    output.with_suffix(output.suffix+'.sha256').write_text(hashlib.sha256(output.read_bytes()).hexdigest()+'  '+output.name+'\n',encoding='utf-8')
    print('Built versioned Polarion-only kit:',len(content),'files; source',commit)


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--repo',type=Path,default=Path(__file__).resolve().parents[1])
    parser.add_argument('--output',required=True,type=Path)
    parser.add_argument('--allow-dirty',action='store_true',help='Local preview only; metadata explicitly records uncommitted source')
    args=parser.parse_args()
    build(args.repo,args.output,args.allow_dirty)
