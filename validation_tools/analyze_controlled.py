"""Read-only comparison against predeclared controlled-scenario expectations."""
import argparse
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import re
import sys
from urllib.parse import urlencode


def many(value):
    return [] if value is None else value if isinstance(value,list) else [value]


def text(value):
    return value.get('value',value.get('content')) if isinstance(value,dict) else value


def soap_approvals(row):
    return sorted((a['user']['id'],a['status']['id']) for a in many((row.get('approvals') or {}).get('Approval')))


def uri_id(uri):
    match=re.search(r'/([^/]+)\$\{WorkItem\}([^%]+)(?:%\d+)?$',uri)
    if not match:
        raise ValueError('Unexpected work item URI')
    return '/'.join(match.groups())


def soap_links(row,anchor):
    links=[]
    for field,direction in [('linkedWorkItems','outgoing'),('linkedWorkItemsDerived','incoming')]:
        for link in many((row.get(field) or {}).get('LinkedWorkItem')):
            other=uri_id(link['workItemURI'])
            source,target=(anchor,other) if direction=='outgoing' else (other,anchor)
            links.append((source,target,link['role']['id'],direction))
    return sorted(links)


def approval_transitions(history):
    transitions=[]
    for event in history:
        for diff in many((event.get('diffs') or {}).get('item')):
            if diff.get('fieldName')!='approvals':
                continue
            removed={a['user']['id']:a['status']['id'] for a in many((diff.get('removed') or {}).get('item'))}
            added={a['user']['id']:a['status']['id'] for a in many((diff.get('added') or {}).get('item'))}
            for user in sorted(set(removed)|set(added)):
                transitions.append({'revision':event['revision'],'account':user,'before':removed.get(user),
                                    'after':added.get(user),'repositoryRecordedAt':event.get('date'),
                                    'timestampMeaning':'Repository history timestamp; not validated signing/approval action time.'})
    return transitions


def main(args):
    sys.path.insert(0,str(args.repo/'exporter'))
    from polarion_export import Client, verify_single_evidence
    root=args.scenario
    load=lambda path: json.loads(path.read_text(encoding='utf-8'))
    expected_path=root/'expected-results.json'
    digest=hashlib.sha256(expected_path.read_bytes()).hexdigest()
    if digest!=(root/'expected-results.sha256').read_text().strip():
        raise ValueError('Expected manifest digest changed')
    expected=load(expected_path)
    items=load(root/'created-items.json')['items']
    subject=expected['projectId']+'/'+items['subject']
    checkpoints=load(root/'checkpoint-results.json')
    states={}
    for checkpoint in checkpoints:
        for revision in checkpoint['observedRevisions']:
            states.setdefault(int(revision),checkpoint['expected'])
    previous='0'*64
    for line in (root/'setup-journal.jsonl').read_text().splitlines():
        entry=json.loads(line)
        calculated=hashlib.sha256(json.dumps(entry['event'],sort_keys=True,separators=(',',':')).encode()).hexdigest()
        if entry['event']['previousHash']!=previous or calculated!=entry['sha256']:
            raise ValueError('Setup journal chain changed')
        previous=entry['sha256']
    bundle=load(root/'revision-19-export/consolidated-evidence.json')
    verify_single_evidence(bundle)
    record=bundle['payload']['evidenceRecord']
    client=Client(args.base_url,(args.repo/'temp/polarion-token.txt').read_text(encoding='utf-8-sig').strip())
    results=[]
    path=f'projects/{expected["projectId"]}/workitems/{items["subject"]}'
    for snapshot in record['soapEvidence']['historicalWorkItems']:
        revision=snapshot['revision']
        desired=states[max(number for number in states if number<=int(revision))]
        rest=client.get(path+'?'+urlencode({'revision':revision,'fields[workitems]':'@all'}))['data']
        approvals=client.collect(path+'/approvals?'+urlencode({'revision':revision,'fields[workitem_approvals]':'@all','page[size]':100}))
        rest_approval=sorted((r['relationships']['user']['data']['id'],r['attributes']['status']) for r in approvals)
        edges=[]
        for endpoint,direction in [('linkedworkitems','outgoing'),('backlinkedworkitems','incoming')]:
            for row in client.collect(path+'/'+endpoint+'?'+urlencode({'revision':revision,'fields[linkedworkitems]':'@all','page[size]':100})):
                neighbour=row['relationships']['workItem']['data']['id']
                source,target=(subject,neighbour) if direction=='outgoing' else (neighbour,subject)
                edges.append((source,target,row['attributes']['role'],direction))
        edges.sort()
        soap=snapshot['workItems'][0]
        wanted_approval=[] if desired['approval'] is None else [('admin',desired['approval'])]
        comparisons={
            'restIdentityAndRevision':rest['id']==subject and rest.get('revision')==revision,
            'soapIdentityAndRevision':uri_id(soap['@uri'])==subject and soap['@uri'].endswith('%'+revision),
            'restTitleVsExpected':rest['attributes']['title']==desired['title'],
            'soapTitleVsExpected':soap['title']==desired['title'],
            'restDescriptionVsExpected':text(rest['attributes'].get('description'))==desired['description'],
            'soapDescriptionVsExpected':text(soap.get('description'))==desired['description'],
            'restApprovalVsExpected':rest_approval==wanted_approval,
            'soapApprovalVsExpected':soap_approvals(soap)==wanted_approval,
            'crossProtocolDirectedLinks':edges==soap_links(soap,subject),
        }
        results.append({'revision':revision,'expectedCheckpoint':desired['name'],'checks':comparisons,
                        'restEdges':edges,'soapEdges':soap_links(soap,subject),
                        'outcome':'passed' if all(comparisons.values()) else 'gap_or_mismatch'})
    transitions=approval_transitions(record['soapEvidence']['history'])
    desired_transitions=[(None,'waiting'),('waiting','approved'),('approved','waiting'),('waiting','approved')]
    approval_checks=[(t['before'],t['after']) for t in transitions]==desired_transitions
    desired_edges=sorted((expected['projectId']+'/'+items[link['from']],
                          expected['projectId']+'/'+items[link['to']] if link['to'] in items else link['to'],
                          link['role'],'incoming' if link['to']=='subject' else 'outgoing') for link in expected['finalLinks'])
    actual_edges=sorted((l['sourceArtifact'],l['targetArtifact'],l['role'],l['direction']) for l in record['links'])
    report={
        'scenarioId':expected['scenarioId'],'projectId':expected['projectId'],'subject':subject,
        'checkedAt':datetime.now(timezone.utc).isoformat(),'formatVersion':'0.3',
        'expectedResultsSha256':digest,'setupJournalHeadVerified':previous,
        'expectedValueIndependence':expected['independence'],
        'revisionBinding':'Post-write observed repository revisions bind the predeclared expected states to checkpoints; expected content/approval values were not derived from exported content.',
        'checkpointCount':len(checkpoints),'sameRevisionComparisons':results,
        'ordinaryApprovalTransitions':transitions,'approvalSequenceMatchesExpected':approval_checks,
        'finalDirectedEdges':actual_edges,'finalLinksMatchExpected':actual_edges==desired_edges,
        'atomicCrossProtocolSnapshot':'not_demonstrated',
        'comparisonScope':'Same explicitly returned/requested revision and equality of identity, title, description, ordinary approval state, and directed internal links. No claim about unqueried fields or full repository consistency.',
        'approvalActionTime':'unknown','signatureValidity':'unknown','baselineMembership':'not_tested',
        'knownFailures':['Approval POST with status and user together returned HTTP 500 before any approval was created. Recovery used separate user creation and status update; failed receipt is retained.'],
        'exporterDefectsFoundAndCorrected':['Incoming link endpoints were reversed in normalized links. Historical snapshots omitted descriptions. Both corrected before final comparison.'],
        'earlierCheckpoints':'Preserved as original observations; their old incoming link mapping is superseded by revision-19-export and this directed-edge comparison.',
        'outcome':'passed_with_explicit_gaps' if approval_checks and actual_edges==desired_edges and all(r['outcome']=='passed' for r in results) else 'gaps_or_mismatches',
    }
    (root/'comparison-report.json').write_text(json.dumps(report,indent=2)+'\n',encoding='utf-8')
    (root/'same-revision-rest-responses.json').write_text(json.dumps(client.responses,indent=2)+'\n',encoding='utf-8')
    print(json.dumps({'outcome':report['outcome'],'revisionsCompared':len(results),
                      'perRevision':[(r['revision'],r['outcome']) for r in results],
                      'approvalSequence':approval_checks,'directedLinks':report['finalLinksMatchExpected']}))


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--repo',type=Path,required=True)
    parser.add_argument('--scenario',type=Path,required=True)
    parser.add_argument('--base-url',default='http://localhost/polarion')
    main(parser.parse_args())
