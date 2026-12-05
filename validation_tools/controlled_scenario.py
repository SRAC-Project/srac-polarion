"""Explicit test-data writer and validator, separate from the read-only exporter."""
import argparse
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import sys
from urllib.error import HTTPError
from urllib.parse import urlencode
from urllib.request import Request, build_opener, HTTPRedirectHandler

PROJECT = 'sracvalidation'
RUN = 'srac-controlled-20261202-01'


def now():
    return datetime.now(timezone.utc).isoformat()


def sha(data):
    return hashlib.sha256(data).hexdigest()


def save(path, obj):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(obj, indent=2, ensure_ascii=False)+'\n', encoding='utf-8')


def expected_scenario():
    title = RUN+' response requirement'
    versions = {n: {'title': title+f' v{n}', 'description': f'{RUN}: response time shall not exceed {limit} ms.'}
                for n, limit in ((1,500),(2,400),(3,300))}
    states = [('01-created',1,None), ('02-content-v2',2,None), ('03-approval-waiting',2,'waiting'),
              ('04-approved',2,'approved'), ('05-content-v3',3,'approved'),
              ('06-approval-reset',3,'waiting'), ('07-reapproved',3,'approved'),
              ('08-links',3,'approved')]
    return {'scenarioId': RUN, 'projectId': PROJECT, 'declaredAt': now(),
            'independence': 'Expected values declared before any setup writes; never derived from exporter results. Request receipts and API source observations are retained separately. No independent human/UI audit is claimed.',
            'type': 'systemrequirement', 'approvalAccount': 'admin',
            'versions': versions,
            'checkpoints': [{'name': name, **versions[version], 'approval': approval} for name,version,approval in states],
            'finalLinks': [{'from':'subject','to':'outgoingTarget','role':'parent'},
                           {'from':'incomingSource','to':'subject','role':'parent'},
                           {'from':'subject','to':'drivepilot/DP-313','role':'duplicates'}],
            'writeBoundary': 'Create three new standalone items; update only newly created items in sracvalidation. Cross-project target is read-only; no existing demo record is patched. No deletion.',
            'unproven': ['electronic signature validity','signer authentication','exact approval event time',
                         'complete baseline membership','atomic REST/SOAP snapshot consistency']}


def description(value):
    if not isinstance(value, dict):
        return value
    return value.get('value', value.get('content'))


def approval_states(rows):
    return sorted((row.get('approver'), row.get('state')) for row in rows)


def compare_current(record, expected):
    return {'identity': record['projectId'] == PROJECT,
            'title': record['title'] == expected['title'],
            'description': description(record.get('description')) == expected['description'],
            'approvalState': approval_states(record['approvals']) == ([] if expected['approval'] is None else [('admin',expected['approval'])]),
            'unknownSignatureValidityPreserved': record['signatureEvidence']['signatureValidation']['status'] == 'unknown'}


class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


class SetupClient:
    def __init__(self, base, token, output):
        self.base, self.token, self.output = base.rstrip('/')+'/rest/v1/', token, output
        self.opener = build_opener(NoRedirect())
        self.created = set()
        self.previous_hash = '0'*64

    def request(self, method, path, data=None):
        if method not in ('GET','POST','PATCH'):
            raise ValueError('Setup operation not allowed')
        if method != 'GET':
            root = f'projects/{PROJECT}/workitems'
            if path != root and not any(path.startswith(root+'/'+item+'/') or path == root+'/'+item for item in self.created):
                raise ValueError('Write outside newly created test items')
        started = now()
        req = Request(self.base+path, data=json.dumps(data).encode() if data is not None else None,
                      headers={'Authorization':'Bearer '+self.token,'Accept':'application/json','Content-Type':'application/json'},method=method)
        try:
            with self.opener.open(req, timeout=40) as response:
                status, body = response.status, response.read()
        except HTTPError as exc:
            status, body = exc.code, exc.read()
        parsed = json.loads(body) if body else None
        event = {'startedAt':started,'finishedAt':now(),'method':method,'path':path,
                 'request':data,'httpStatus':status,'response':parsed,'previousHash':self.previous_hash}
        digest = sha(json.dumps(event,sort_keys=True,separators=(',',':')).encode())
        with (self.output/'setup-journal.jsonl').open('a',encoding='utf-8') as stream:
            stream.write(json.dumps({'event':event,'sha256':digest})+'\n')
        self.previous_hash=digest
        if status >= 300 or isinstance(parsed,dict) and parsed.get('errors'):
            raise RuntimeError(f'Setup {method} {path} HTTP {status}: '+json.dumps(parsed).replace(self.token,'[REDACTED]'))
        return parsed

    def create(self, title, text):
        body = {'data':[{'type':'workitems','attributes':{'type':'systemrequirement','title':title,
                  'description':{'type':'text/plain','value':text}}}]}
        response = self.request('POST',f'projects/{PROJECT}/workitems',body)
        item = response['data'][0]['id'].split('/')[-1]
        self.created.add(item)
        return item


def run(args):
    global RUN
    sys.path.insert(0,str(args.repo/'exporter'))
    from polarion_export import Client, export, write_outputs
    from soap_evidence import SoapClient
    expectation_path = args.output/'expected-results.json'
    if not args.execute:
        RUN=args.scenario_id
        args.output.mkdir(parents=True,exist_ok=False)
        save(expectation_path,expected_scenario())
        (args.output/'expected-results.sha256').write_text(sha(expectation_path.read_bytes())+'\n')
        print('Expected results sealed before setup writes:',expectation_path)
        return
    if (args.output/'setup-journal.jsonl').exists() and not args.resume:
        raise ValueError('A setup journal already exists; inspect the previous run instead of replaying mutations')
    expected = json.loads(expectation_path.read_text())
    RUN=expected['scenarioId']
    if sha(expectation_path.read_bytes()) != (args.output/'expected-results.sha256').read_text().strip():
        raise ValueError('Predeclared expected results changed')
    token = (args.repo/'temp/polarion-token.txt').read_text(encoding='utf-8-sig').strip()
    setup = SetupClient(args.base_url,token,args.output)
    results=[]
    if args.resume:
        previous='0'*64
        for line in (args.output/'setup-journal.jsonl').read_text().splitlines():
            entry=json.loads(line)
            if entry['event']['previousHash']!=previous or sha(json.dumps(entry['event'],sort_keys=True,separators=(',',':')).encode())!=entry['sha256']:
                raise ValueError('Setup journal chain changed')
            previous=entry['sha256']
        setup.previous_hash=previous
        ids=json.loads((args.output/'created-items.json').read_text())['items']
        for value in ids.values():
            observed=setup.request('GET',f'projects/{PROJECT}/workitems/{value}?fields%5Bworkitems%5D=title')['data']
            if not observed['attributes']['title'].startswith(RUN):
                raise ValueError('Refusing to resume against an unlabelled item')
        setup.created.update(ids.values())
        results=json.loads((args.output/'checkpoint-results.json').read_text())
        if any(r['outcome']!='passed' for r in results):
            raise ValueError('A failed checkpoint needs investigation before resume')
    else:
        setup.request('GET',f'projects/{PROJECT}')
        collision = setup.request('GET',f'projects/{PROJECT}/workitems?'+urlencode({'query':'title:"'+RUN+'"','page[size]':100}))
        if collision.get('data'):
            raise ValueError('Scenario label already exists; do not duplicate or alter it')
        ids = {}
        for name,title in [('outgoingTarget',RUN+' outgoing target'),('incomingSource',RUN+' incoming source')]:
            ids[name] = setup.create(title,'Controlled link fixture; no production data.')
        initial = expected['checkpoints'][0]
        ids['subject'] = setup.create(initial['title'],initial['description'])
        save(args.output/'created-items.json',{'scenarioId':RUN,'projectId':PROJECT,'items':ids,'createdAt':now()})
    item = ids['subject']
    path = f'projects/{PROJECT}/workitems/{item}'
    for state in expected['checkpoints']:
        name=state['name']
        if name in {r['checkpoint'] for r in results}:
            continue
        if name in ('02-content-v2','05-content-v3'):
            setup.request('PATCH',path,{'data':{'type':'workitems','id':PROJECT+'/'+item,
                'attributes':{'title':state['title'],'description':{'type':'text/plain','value':state['description']}}}})
        elif name=='03-approval-waiting':
            existing=setup.request('GET',path+'/approvals')['data']
            if not existing:
                # This installation deserializes status before the user during POST;
                # supply user first, then use the separate status update operation.
                setup.request('POST',path+'/approvals',{'data':[{'type':'workitem_approvals',
                              'relationships':{'user':{'data':{'type':'users','id':'admin'}}}}]})
            setup.request('PATCH',path+'/approvals/admin',{'data':{'type':'workitem_approvals','id':PROJECT+'/'+item+'/admin',
                          'attributes':{'status':'waiting'}}})
        elif name in ('04-approved','06-approval-reset','07-reapproved'):
            setup.request('PATCH',path+'/approvals/admin',{'data':{'type':'workitem_approvals','id':PROJECT+'/'+item+'/admin',
                          'attributes':{'status':state['approval']}}})
        elif name=='08-links':
            for link in expected['finalLinks']:
                source=ids[link['from']]
                target=PROJECT+'/'+ids[link['to']] if link['to'] in ids else link['to']
                setup.request('POST',f'projects/{PROJECT}/workitems/{source}/linkedworkitems',
                              {'data':[{'type':'linkedworkitems','attributes':{'role':link['role'],'suspect':False},
                                        'relationships':{'workItem':{'data':{'type':'workitems','id':target}}}}]})
        rest=Client(args.base_url,token)
        record,coverage,provenance=export(rest,PROJECT,item,soap_client=SoapClient(args.base_url,token),history_limit=50,baseline_limit=0)
        directory=args.output/'checkpoints'/name
        write_outputs(directory,record,coverage,provenance,rest.responses)
        checks=compare_current(record,state)
        result={'checkpoint':name,'expected':state,'checks':checks,
                'observedRevisions':record['soapEvidence']['availableRevisions'],
                'soapErrors':record['soapEvidence']['errors'],
                'outcome':'passed' if all(checks.values()) and not record['soapEvidence']['errors'] else 'failed'}
        results.append(result)
        save(args.output/'checkpoint-results.json',results)
        print(name,result['outcome'], 'revisions='+str(result['observedRevisions']),flush=True)
        if result['outcome']!='passed':
            raise RuntimeError('Checkpoint failed; setup halted without deleting test evidence')
    save(args.output/'setup-complete.json',{'finishedAt':now(),'items':ids,'checkpointCount':len(results),'journalHead':setup.previous_hash})


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--repo',type=Path,required=True)
    parser.add_argument('--output',type=Path,required=True)
    parser.add_argument('--base-url',default='http://localhost/polarion')
    parser.add_argument('--execute',action='store_true',help='Create/update the predeclared controlled evaluation items; without this flag only writes the expectation file')
    parser.add_argument('--resume',action='store_true',help='Resume inspected successful checkpoints; verifies the journal and scenario item labels')
    parser.add_argument('--scenario-id',default=RUN,help='Unique label used when preparing a new scenario; execution uses the sealed manifest label')
    run(parser.parse_args())
