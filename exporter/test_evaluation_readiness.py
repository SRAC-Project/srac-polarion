import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

import package_integrity
from package_integrity import verify_package
from polarion_export import ApiError, export, write_outputs


class EvaluationReadinessTests(unittest.TestCase):
    def test_complete_package_requires_verified_status_and_components(self):
        with tempfile.TemporaryDirectory() as root:
            path=Path(root)/'evidence'
            write_outputs(path,{'objectId':'A-1'},{'coverage':{'workItems':'partial'}},{},[])
            self.assertEqual(verify_package(path)['status'],'complete')
            self.assertEqual(json.loads((path/'coverage-report.json').read_text())['coverage']['workItems'],'partial')
            (path/'EXPORT_STATUS.json').unlink()
            with self.assertRaises(ValueError):
                verify_package(path)

    def test_interrupted_write_does_not_publish_final_directory(self):
        with tempfile.TemporaryDirectory() as root:
            path=Path(root)/'evidence'
            original=package_integrity._write_bytes
            def interrupted(target,data):
                if target.name=='coverage-report.json':
                    raise KeyboardInterrupt('Simulated process interruption')
                original(target,data)
            with patch.object(package_integrity,'_write_bytes',side_effect=interrupted):
                with self.assertRaises(KeyboardInterrupt):
                    write_outputs(path,{}, {}, {}, [])
            self.assertFalse(path.exists())
            stage=next(Path(root).glob('*.incomplete'))
            self.assertEqual(json.loads((stage/'EXPORT_STATUS.json').read_text())['status'],'in_progress')
            with self.assertRaises(ValueError):
                verify_package(stage)

    def test_failed_publication_leaves_staging_unusable_as_final_package(self):
        with tempfile.TemporaryDirectory() as root:
            path=Path(root)/'evidence'
            with patch.object(package_integrity.os,'rename',side_effect=PermissionError('Simulated rename failure')):
                with self.assertRaises(PermissionError):
                    write_outputs(path,{}, {}, {}, [])
            self.assertFalse(path.exists())
            stage=next(Path(root).glob('*.incomplete'))
            with self.assertRaises(ValueError):
                verify_package(stage)

    def test_inconsistent_views_never_publish_a_final_package(self):
        from polarion_export import single_evidence
        with tempfile.TemporaryDirectory() as root:
            path=Path(root)/'evidence'
            payloads={'evidence-record.json': {'objectId':'WRONG'},
                      'coverage-report.json': {}, 'provenance-report.json': {},
                      'raw-responses.json': [],
                      'consolidated-evidence.json': single_evidence({'objectId':'A-1'}, {}, {}, [])}
            with self.assertRaisesRegex(ValueError, 'views differ'):
                package_integrity.publish_package(path,payloads)
            self.assertFalse(path.exists())

    def test_tampered_component_and_manifest_rejected(self):
        with tempfile.TemporaryDirectory() as root:
            path=Path(root)/'evidence'
            write_outputs(path,{}, {}, {}, [])
            original=(path/'evidence-record.json').read_bytes()
            (path/'evidence-record.json').write_bytes(original+b' ')
            with self.assertRaisesRegex(ValueError,'digest mismatch'):
                verify_package(path)
            (path/'evidence-record.json').write_bytes(original)
            (path/'sha256-manifest.json').write_text('{}')
            with self.assertRaisesRegex(ValueError,'manifest digest mismatch'):
                verify_package(path)

    def test_resource_scope_403_retains_cross_project_edge(self):
        record,coverage,_=export(self.client(403),'local','A-1')
        self.assertEqual(len(record['links']),1)
        self.assertEqual(record['links'][0]['targetArtifact'],'restricted/B-1')
        self.assertEqual(record['links'][0]['relatedArtifactAccess']['status'],'access_denied')
        self.assertEqual(coverage['coverage']['relatedArtifactAccess'],'partial')

    def test_404_is_not_proof_of_absence(self):
        record,_,_=export(self.client(404),'local','A-1')
        self.assertEqual(record['links'][0]['relatedArtifactAccess']['status'],'not_found_or_not_visible')

    def test_link_limit_does_not_hide_the_edge(self):
        record,_,_=export(self.client(403),'local','A-1',linked_target_limit=0)
        self.assertEqual(len(record['links']),1)
        self.assertEqual(record['links'][0]['relatedArtifactAccess']['status'],'not_checked_limit')

    @staticmethod
    def client(status):
        class Fake:
            base='http://localhost/polarion/rest/v1/'
            def get(self,url):
                if 'restricted' in url:
                    raise ApiError(status,'Access limitation')
                return {'data':{'id':'local/A-1','attributes':{'title':'Allowed item'}}}
            def collect(self,url):
                if '/linkedworkitems?' in url:
                    return [{'id':'local/A-1/parent/restricted/B-1','attributes':{'role':'parent'},
                             'relationships':{'sourceWorkItem':{'data':{'id':'local/A-1'}},'workItem':{'data':{'id':'restricted/B-1'}}}}]
                return []
        return Fake()


if __name__=='__main__':
    unittest.main()
