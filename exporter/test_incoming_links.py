import unittest
from polarion_export import map_link


class IncomingDirectionTests(unittest.TestCase):
    def test_backlink_resource_maps_neighbour_as_actual_source(self):
        row={'attributes':{'role':'parent','revision':'17'},'relationships':
             {'sourceWorkItem':{'data':{'id':'local/A-1'}},'workItem':{'data':{'id':'local/C-1'}}}}
        mapped=map_link(row,'incoming')
        self.assertEqual(mapped['sourceArtifact'],'local/C-1')
        self.assertEqual(mapped['targetArtifact'],'local/A-1')
        self.assertIsNone(mapped['targetRevision'])

    def test_cross_project_incoming_link_keeps_actual_target_project(self):
        row={'attributes':{'role':'duplicates'},'relationships':
             {'sourceWorkItem':{'data':{'id':'local/A-1'}},'workItem':{'data':{'id':'other/C-1'}}}}
        mapped=map_link(row,'incoming')
        self.assertEqual(mapped['sourceArtifact'],'other/C-1')
        self.assertEqual(mapped['targetProject'],'local')


if __name__=='__main__':
    unittest.main()
