import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
from urllib.error import HTTPError

from polarion_export import Client, export, map_link, write_outputs


class ExportTests(unittest.TestCase):
    def test_wrong_identity_and_revision_rejected(self):
        client = Client('http://localhost/polarion', 'secret')
        with patch.object(client, 'get', return_value={'data': {'id': 'other/DP-313', 'revision': '42'}}):
            with self.assertRaisesRegex(RuntimeError, 'identity'):
                export(client, 'drivpilot', 'DP-313')
        with patch.object(client, 'get', return_value={'data': {'id': 'drivpilot/DP-313', 'revision': '42'}}):
            with self.assertRaisesRegex(RuntimeError, 'revision'):
                export(client, 'drivpilot', 'DP-313', '41')

    def test_revision_pin_and_unavailable_evidence(self):
        class FakeClient:
            base = 'http://localhost/polarion/rest/v1/'
            def get(self, url):
                return {'data': {'id': 'drivpilot/DP-313', 'revision': '42', 'attributes': {'type': 'requirement', 'title': 'Real title'}}}
            def collect(self, url):
                self_test.assertIn('revision=42', url)
                if '/approvals?' in url:
                    raise RuntimeError('HTTP 403')
                return []
        self_test = self
        record, coverage, provenance = export(FakeClient(), 'drivpilot', 'DP-313')
        self.assertEqual(record['resolvedRevision'], '42')
        self.assertEqual(record['approvals'], [])
        self.assertEqual(coverage['coverage']['approvalStatus'], 'partial')
        self.assertEqual(coverage['coverage']['electronicSignatures'], 'unavailable')
        self.assertEqual(provenance['retrievalMethod'], 'REST')
        self.assertTrue(any('403' in note for note in coverage['notes']))

    def test_pagination_and_foreign_link(self):
        client = Client('http://localhost/polarion', 'secret')
        pages = [{'data': [1], 'links': {'next': '?page=2'}}, {'data': [2]}]
        with patch.object(client, 'get', side_effect=pages):
            self.assertEqual(client.collect('projects/a?page=1'), [1, 2])
        with self.assertRaises(ValueError):
            client.get('http://other-server/polarion/rest/v1/projects')

    def test_pagination_loop_rejected(self):
        client = Client('http://localhost/polarion', 'secret')
        with patch.object(client, 'get', return_value={'data': [], 'links': {'next': 'http://localhost/polarion/rest/v1/projects'}}):
            with self.assertRaises(RuntimeError):
                client.collect('projects')

    def test_http_error_does_not_expose_token(self):
        client = Client('http://localhost/polarion', 'secret')
        with patch.object(client.opener, 'open', side_effect=HTTPError('http://localhost', 401, 'secret', {}, None)):
            with self.assertRaisesRegex(RuntimeError, 'HTTP 401') as error:
                client.get('projects')
        self.assertNotIn('secret', str(error.exception))

    def test_unknown_link_fields_remain_unknown(self):
        row = {'attributes': {'role': 'verifies'}, 'relationships': {'workItem': {'data': {'id': 'other/TC-1'}}}}
        link = map_link(row, 'outgoing')
        self.assertEqual(link['targetProject'], 'other')
        self.assertIsNone(link['targetRevision'])
        self.assertIsNone(link['suspect'])

    def test_integrity_manifest_and_no_overwrite(self):
        import hashlib
        with tempfile.TemporaryDirectory() as root:
            dest = Path(root) / 'export'
            write_outputs(dest, {'title': 'Evidence'}, {}, {}, [])
            manifest = json.loads((dest / 'sha256-manifest.json').read_text())
            for name, digest in manifest.items():
                self.assertEqual(hashlib.sha256((dest / name).read_bytes()).hexdigest(), digest)
            with self.assertRaises(FileExistsError):
                write_outputs(dest, {}, {}, {}, [])


if __name__ == '__main__':
    unittest.main()
