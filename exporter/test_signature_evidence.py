import unittest

from signature_evidence import signature_evidence
from polarion_export import export


def approval():
    return {'id': 'drivepilot/DP-313/rProject', 'attributes': {'status': 'approved'},
            'relationships': {'user': {'data': {'id': 'rProject'}}}}


def comment(title='Item was e-signed'):
    return {'id': 'drivepilot/DP-313/1',
            'attributes': {'title': title, 'created': '2017-05-23T08:25:41.167Z',
                           'text': {'type': 'text/html', 'value': 'Approval verdict: <img src="tick.png" /> Approved'}},
            'relationships': {'author': {'data': {'id': 'rProject'}}}}


class SignatureEvidenceTests(unittest.TestCase):
    def extract(self, approvals=None, comments=None, complete=True):
        return signature_evidence('drivepilot', 'DP-313', approvals or [], comments or [], True, complete, '2026-12-02T04:00:00Z')

    def test_e_sign_comment_is_observed_not_a_validated_signature(self):
        result = self.extract([approval()], [comment()])
        observed = result['eSignComments'][0]
        self.assertEqual(observed['observationStatus'], 'verified_api_observation')
        self.assertEqual(observed['sourceCommentCreatedAt'], '2017-05-23T08:25:41.167Z')
        self.assertEqual(observed['sourceTextPlain'], 'Approval verdict: Approved')
        self.assertIsNone(observed['verifiedSigningTime'])
        self.assertIsNone(observed['verifiedSigner'])
        self.assertEqual(result['signatureValidation']['status'], 'unknown')
        self.assertIsNone(result['approvalRecords'][0]['approvalChangeTime'])
        self.assertTrue(result['correlations'][0]['sameAccountId'])

    def test_no_comment_does_not_mean_no_signature(self):
        result = self.extract([approval()], [])
        self.assertEqual(result['eSignCommentDiscovery'], 'none_returned')
        self.assertEqual(result['signatureValidation']['status'], 'unknown')

    def test_failed_comments_remain_unknown(self):
        result = self.extract([approval()], [], complete=False)
        self.assertEqual(result['eSignCommentDiscovery'], 'unknown')
        self.assertEqual(result['extractionStatus'], 'partial')

    def test_unrelated_comment_excluded_and_errors_not_verified(self):
        unrelated = comment('Review notes')
        unrelated['attributes']['text']['value'] = 'Please review this requirement.'
        broken = comment()
        broken['meta'] = {'errors': [{'status': '403'}]}
        self.assertEqual(self.extract([], [unrelated, broken], complete=False)['eSignComments'], [])

    def test_different_author_not_correlated(self):
        row = comment()
        row['relationships']['author']['data']['id'] = 'other'
        self.assertEqual(self.extract([approval()], [row])['correlations'], [])

    def test_cross_work_item_evidence_rejected(self):
        row = comment()
        row['id'] = 'drivepilot/DP-314/1'
        with self.assertRaisesRegex(ValueError, 'does not belong'):
            self.extract([], [row])

    def test_export_retrieves_comments_and_preserves_source(self):
        class FakeClient:
            base = 'http://localhost/polarion/rest/v1/'
            def get(self, url):
                return {'data': {'id': 'drivepilot/DP-313', 'attributes': {'title': 'Requirement'}}}
            def collect(self, url):
                if '/comments?' in url:
                    return [comment()]
                if '/approvals?' in url:
                    return [approval()]
                return []
        record, coverage, _ = export(FakeClient(), 'drivepilot', 'DP-313')
        self.assertEqual(record['comments'], [comment()])
        self.assertEqual(record['signatureEvidence']['approvalRecords'][0]['state'], 'approved')
        self.assertEqual(len(record['signatureEvidence']['eSignComments']), 1)
        self.assertEqual(coverage['coverage']['electronicSignatures'], 'unavailable')


if __name__ == '__main__':
    unittest.main()
