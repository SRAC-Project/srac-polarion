"""Validate a dedicated local evaluation reader; keep this tool outside the kit.

GET export probes are read only. Optional REST verb-denial probes send empty
resource arrays, so no work items are identified for create/update/delete.
Only a 403 counts as verified API verb denial; other statuses remain unresolved.
"""
import argparse
from datetime import datetime,timezone
import json
from pathlib import Path
import sys
from urllib.request import Request
from urllib.error import HTTPError

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'exporter'))
from polarion_export import Client,ApiError,export,write_outputs
from soap_evidence import SoapClient
from package_integrity import verify_package


def validate(base,token_file,output,probe_verbs=False,reference_token_file=None):
    output.mkdir(parents=True,exist_ok=False)
    report={'startedAt':datetime.now(timezone.utc).isoformat(),'expectedPrincipal':'sracapireader',
            'performedBy':'development_agent','independentEvaluator':False,
            'outcome':'blocked','checks':{},'writeEnabledFixtureSetupInvoked':False}
    try:
        token=token_file.read_text(encoding='utf-8-sig').strip()
        if not token:
            report['blocker']='Reader token file is empty; administrator token was not substituted.'
            return report
        client=Client(base,token)
        identity=client.get('user?fields[users]=id')['data']['id']
        report['authenticatedPrincipal']=identity
        if identity!='sracapireader':
            report['outcome']='failed'
            report['blocker']='Token principal is not the dedicated reader; no further probes run.'
            return report
        report['checks']['RESTAuthentication']='passed'
        rest=Client(base,token)
        record,coverage,provenance=export(rest,'sracvalidation','SRAC-511',soap_client=SoapClient(base,token),history_limit=2,baseline_limit=0)
        write_outputs(output/'reader-export',record,coverage,provenance,rest.responses)
        verify_package(output/'reader-export')
        report['checks']['allowedItemRetrieval']='passed'
        report['checks']['packageCompletion']='passed'
        report['SOAPAuthentication']=record['soapEvidence']['authentication']
        report['coverage']=coverage
        if reference_token_file:
            control_token=reference_token_file.read_text(encoding='utf-8-sig').strip()
            control=Client(base,control_token)
            control_identity=control.get('user?fields[users]=id')['data']['id']
            control_target=control.get('projects/drivepilot/workitems/DP-313?fields[workitems]=id')['data']['id']
            report['referenceTargetObservation']={'principal':control_identity,'targetId':control_target,
                'httpStatus':200,'meaning':'Separate control proves target currently exists; not used for reader exports or permission probes.'}
        links=[link for link in record['links'] if link.get('targetArtifact')=='drivepilot/DP-313']
        report['restrictedEdgeObservations']=[link.get('relatedArtifactAccess') for link in links]
        try:
            client.get('projects/drivepilot/workitems/DP-313?fields[workitems]=id')
            report['checks']['restrictedTarget']='failed_target_readable'
        except ApiError as exc:
            report['restrictedTargetHTTPStatus']=exc.status
            report['checks']['restrictedTarget']='passed_access_denied' if exc.status==403 else 'passed_known_target_not_visible' if exc.status==404 and report.get('referenceTargetObservation',{}).get('targetId')=='drivepilot/DP-313' else 'ambiguous_not_found_or_not_visible' if exc.status==404 else 'unresolved'
        report['checks']['restrictedLinkReporting']='passed_preserved_access_limitation_or_ambiguity' if any(link.get('relatedArtifactAccess',{}).get('status') in ('access_denied','not_found_or_not_visible') for link in links) else 'unresolved_source_visibility_or_status'
        if probe_verbs:
            probes=[]
            for method in ('POST','PATCH','DELETE'):
                request=Request(client.base+'projects/sracvalidation/workitems',data=b'{"data":[]}',
                                headers={'Authorization':'Bearer '+token,'Content-Type':'application/json','Accept':'application/json'},method=method)
                try:
                    with client.opener.open(request,timeout=30) as response:
                        status=response.status
                except HTTPError as exc:
                    status=exc.code
                probes.append({'method':method,'httpStatus':status,'resourceArrayEmpty':True,
                               'outcome':'denied' if status==403 else 'unresolved'})
            report['verbDenialProbes']=probes
            report['checks']['RESTWriteVerbDenial']='passed' if all(p['httpStatus']==403 for p in probes) else 'unresolved'
        report['outcome']='passed' if all(v.startswith('passed') for v in report['checks'].values()) and report['SOAPAuthentication']=='success' else 'partial_or_failed'
        return report
    except (OSError,RuntimeError,ValueError,KeyError,TypeError) as exc:
        report['outcome']='failed'
        report['blocker']=str(exc).replace(locals().get('token') or 'NO_TOKEN','[REDACTED]')
        return report
    finally:
        report['finishedAt']=datetime.now(timezone.utc).isoformat()
        (output/'reader-validation.json').write_text(json.dumps(report,indent=2)+'\n',encoding='utf-8')


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--base-url',default='http://localhost/polarion')
    parser.add_argument('--token-file',type=Path,required=True)
    parser.add_argument('--output',type=Path,required=True)
    parser.add_argument('--probe-write-verb-denial',action='store_true')
    parser.add_argument('--reference-token-file',type=Path,help='Optional separate control token to confirm that a hidden linked target exists; never used for reader exports/probes')
    args=parser.parse_args()
    result=validate(args.base_url,args.token_file,args.output,args.probe_write_verb_denial,args.reference_token_file)
    print('Reader validation:',result['outcome'])
    sys.exit(0 if result['outcome']=='passed' else 1)
