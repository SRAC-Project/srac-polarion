import copy
import io
import json
import unittest
from unittest.mock import patch
from urllib.error import HTTPError
import xml.etree.ElementTree as ET

from soap_evidence import SoapClient, retrieve_soap_evidence, xml_value
from polarion_export import export, single_evidence, verify_single_evidence


class FakeSoap:
    def __init__(self, failure=None, baselines=True):
        self.failure = failure
        self.with_baselines = baselines
        self.responses = []
        self.closed = False
        self.calls = []

    def login(self):
        if self.failure == 'login':
            raise RuntimeError('Authentication denied')

    def close(self):
        self.closed = True

    def call(self, service, method, params=()):
        self.calls.append((method, params))
        if method == self.failure:
            raise RuntimeError('Permission denied')
        args = dict(params)
        if method == 'getWorkItemById':
            return [{'id': 'R-9', 'project': {'id': 'another'},
                     '@uri': 'subterra:data-service:objects:/customrepo/another${WorkItem}R-9'}]
        if method == 'isHistoryAvailable':
            return ['true']
        if method == 'generateHistory':
            return [{'creation': 'true', 'revision': '2', 'date': '2026-01-01T00:00:00Z', 'diffs': None},
                    {'creation': 'false', 'revision': '11', 'date': '2026-02-01T00:00:00Z', 'diffs': {'fieldName': 'approvals'}}]
        if method == 'getRevisions':
            return ['2', '11']
        if method in ('queryWorkItemsInRevision', 'queryWorkItemsInBaseline'):
            rev = args.get('revision', args.get('baselineRevision'))
            return [{'id': 'R-9', '@uri': 'subterra:data-service:objects:/customrepo/another${WorkItem}R-9%'+rev}]
        if method == 'queryBaselines':
            return [{'id': 'B-8', 'project': {'id': 'another'}, 'baseRevision': '2', 'name': 'Release candidate'}] if self.with_baselines else []
        if method == 'getRevision':
            return [{'name': args['revisionId'], 'repositoryName': 'customrepo', 'created': '2026-02-01T00:00:00Z'}]
        raise AssertionError(method)


class SoapEvidenceTests(unittest.TestCase):
    def test_generic_item_multiple_revisions_and_dynamic_repository(self):
        client = FakeSoap()
        result = retrieve_soap_evidence(client, 'another', 'R-9')
        self.assertEqual(result['status'], 'retrieved')
        self.assertEqual([s['revision'] for s in result['historicalWorkItems']], ['11', '2'])
        self.assertEqual(result['baselines'][0]['id'], 'B-8')
        self.assertEqual(result['baselineSnapshots'][0]['status'], 'retrieved')
        self.assertEqual(result['approvalTiming']['status'], 'unknown')
        self.assertIsNone(result['approvalTiming']['timestamp'])
        self.assertTrue(client.closed)

    def test_limits_and_explicit_revision(self):
        result = retrieve_soap_evidence(FakeSoap(), 'another', 'R-9', history_limit=1, baseline_limit=0)
        self.assertTrue(result['historicalSnapshotsTruncated'])
        self.assertTrue(result['baselineSnapshotsTruncated'])
        self.assertEqual(result['baselineSnapshots'], [])
        explicit = retrieve_soap_evidence(FakeSoap(), 'another', 'R-9', revisions=['2'])
        self.assertEqual([s['revision'] for s in explicit['historicalWorkItems']], ['2'])

    def test_empty_baselines_distinct_from_failed_discovery(self):
        empty = retrieve_soap_evidence(FakeSoap(baselines=False), 'another', 'R-9')
        failed = retrieve_soap_evidence(FakeSoap(failure='queryBaselines'), 'another', 'R-9')
        self.assertEqual(empty['baselines'], failed['baselines'])
        self.assertEqual(empty['checks']['queryBaselines'], 'success')
        self.assertEqual(empty['status'], 'retrieved')
        self.assertEqual(failed['status'], 'partial')
        self.assertTrue(failed['errors'])

    def test_login_failure_preserves_failure_and_closes(self):
        client = FakeSoap(failure='login')
        result = retrieve_soap_evidence(client, 'another', 'R-9')
        self.assertEqual(result['authentication'], 'failed')
        self.assertEqual(result['status'], 'partial')
        self.assertTrue(client.closed)
        self.assertEqual(client.calls, [])

    def test_current_identity_mismatch_prevents_history_queries(self):
        client = FakeSoap()
        original = client.call
        def wrong(service, method, params=()):
            rows = original(service, method, params)
            if method == 'getWorkItemById':
                rows[0]['project']['id'] = 'wrong-project'
            return rows
        client.call = wrong
        result = retrieve_soap_evidence(client, 'another', 'R-9')
        self.assertEqual(result['status'], 'partial')
        self.assertEqual([m for m, _ in client.calls], ['getWorkItemById'])
        self.assertTrue(client.closed)

    def test_baseline_from_other_project_is_rejected(self):
        client = FakeSoap()
        original = client.call
        def wrong(service, method, params=()):
            rows = original(service, method, params)
            if method == 'queryBaselines':
                rows[0]['project']['id'] = 'wrong-project'
            return rows
        client.call = wrong
        result = retrieve_soap_evidence(client, 'another', 'R-9')
        self.assertEqual(result['status'], 'partial')
        self.assertEqual(result['baselines'], [])
        self.assertTrue(any(e['method'] == 'queryBaselines' for e in result['errors']))

    def test_wrong_item_and_revision_snapshots_rejected(self):
        client = FakeSoap()
        original = client.call
        def wrong(service, method, params=()):
            if method == 'queryWorkItemsInRevision':
                return [{'id': 'R-9', '@uri': 'subterra:data-service:objects:/customrepo/another${WorkItem}R-9%999'}]
            return original(service, method, params)
        client.call = wrong
        result = retrieve_soap_evidence(client, 'another', 'R-9')
        self.assertEqual(result['status'], 'partial')
        self.assertTrue(all(s['status'] == 'invalid_response' and not s['workItems'] for s in result['historicalWorkItems']))

    def test_no_history_available_is_explicit(self):
        client = FakeSoap()
        original = client.call
        client.call = lambda service, method, params=(): ['false'] if method == 'isHistoryAvailable' else original(service, method, params)
        result = retrieve_soap_evidence(client, 'another', 'R-9')
        self.assertFalse(result['historyAvailable'])
        self.assertNotIn('generateHistory', [method for method, _ in client.calls])

    def test_soap_failure_keeps_rest_evidence_and_unknown_rest_revision(self):
        class Rest:
            base = 'http://localhost/polarion/rest/v1/'
            def get(self, url):
                return {'data': {'id': 'another/R-9', 'attributes': {'title': 'Other item'}}}
            def collect(self, url):
                return []
        record, coverage, provenance = export(Rest(), 'another', 'R-9', soap_client=FakeSoap(failure='login'))
        self.assertEqual(record['title'], 'Other item')
        self.assertIsNone(record['resolvedRevision'])
        self.assertEqual(coverage['coverage']['baselineDiscovery'], 'unavailable')
        self.assertEqual(provenance['crossProtocolSnapshotConsistency'], 'unverified')

    def test_consolidated_digest_detects_change(self):
        bundle = single_evidence({'objectId': 'R-9'}, {}, {}, [])
        verify_single_evidence(bundle)
        bundle['payload']['evidenceRecord']['objectId'] = 'R-10'
        with self.assertRaises(ValueError):
            verify_single_evidence(bundle)

    def test_xml_repeated_return_values_and_nulls(self):
        node = ET.fromstring('<r><field>A</field><field>B</field><nil xmlns:xsi="http://www.w3.org/2001/XMLSchema-instance" xsi:nil="true"/></r>')
        self.assertEqual(xml_value(node), {'field': ['A', 'B'], 'nil': None})

    def test_transport_session_header_not_saved_and_mutation_blocked(self):
        client = SoapClient('http://localhost/polarion', 'test-secret')
        response = b'<s:Envelope xmlns:s="http://schemas.xmlsoap.org/soap/envelope/"><s:Header><sessionID xmlns="http://ws.polarion.com/session">session-secret</sessionID></s:Header><s:Body><logInWithTokenResponse/></s:Body></s:Envelope>'
        with patch.object(client.opener, 'open', return_value=io.BytesIO(response)) as opened:
            opened.return_value.status = 200
            client.login()
            self.assertTrue(client.logged_in)
        self.assertEqual(client.responses, [])
        with self.assertRaises(ValueError):
            client.call('TrackerWebService', 'createBaseline')
        response = b'<s:Envelope xmlns:s="http://schemas.xmlsoap.org/soap/envelope/"><s:Body><isHistoryAvailableResponse><isHistoryAvailableReturn>true</isHistoryAvailableReturn></isHistoryAvailableResponse></s:Body></s:Envelope>'
        with patch.object(client.opener, 'open', return_value=io.BytesIO(response)) as opened:
            opened.return_value.status = 200
            self.assertEqual(client.call('TrackerWebService', 'isHistoryAvailable'), ['true'])
            self.assertIn(b'session-secret', opened.call_args.args[0].data)
        self.assertNotIn('session-secret', json.dumps(client.responses))
        self.assertNotIn('test-secret', json.dumps(client.responses))

    def test_soap_fault_redacts_token(self):
        client = SoapClient('http://localhost/polarion', 'test-secret')
        fault = b'<s:Envelope xmlns:s="http://schemas.xmlsoap.org/soap/envelope/"><s:Body><s:Fault><faultstring>Rejected test-secret</faultstring></s:Fault></s:Body></s:Envelope>'
        with patch.object(client.opener, 'open', side_effect=HTTPError('http://localhost', 500, 'Fault', {}, io.BytesIO(fault))):
            with self.assertRaisesRegex(RuntimeError, '\\[REDACTED\\]') as caught:
                client.login()
        self.assertNotIn('test-secret', str(caught.exception))
        self.assertEqual(client.responses, [])


if __name__ == '__main__':
    unittest.main()
