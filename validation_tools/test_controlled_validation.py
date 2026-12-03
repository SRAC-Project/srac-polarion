import sys
from pathlib import Path
import unittest

sys.path.insert(0,str(Path(__file__).resolve().parent))
from analyze_controlled import approval_transitions, uri_id, soap_links


class ControlledComparisonTests(unittest.TestCase):
    def test_ordinary_approval_transitions_preserve_event_time_qualification(self):
        def approval(state):
            return {'user':{'id':'admin'},'status':{'id':state}}
        history=[{'revision':'15','date':'2026-12-03T00:51:08Z','diffs':{'item':
                  {'fieldName':'approvals','removed':{'item':approval('approved')},'added':{'item':approval('waiting')}}}}]
        transitions=approval_transitions(history)
        self.assertEqual((transitions[0]['before'],transitions[0]['after']),('approved','waiting'))
        self.assertIn('not validated',transitions[0]['timestampMeaning'])
        self.assertNotIn('approvalChangeTime',transitions[0])

    def test_incoming_outgoing_and_cross_project_edges(self):
        row={'linkedWorkItems':{'LinkedWorkItem':{'role':{'id':'duplicates'},'workItemURI':'subterra:data-service:objects:/default/other${WorkItem}B-1%19'}},
             'linkedWorkItemsDerived':{'LinkedWorkItem':{'role':{'id':'parent'},'workItemURI':'subterra:data-service:objects:/default/local${WorkItem}C-1%19'}}}
        self.assertEqual(soap_links(row,'local/A-1'),[('local/A-1','other/B-1','duplicates','outgoing'),('local/C-1','local/A-1','parent','incoming')])

    def test_unrecognized_uri_is_rejected(self):
        with self.assertRaises(ValueError):
            uri_id('https://unrelated.example/item')


if __name__=='__main__':
    unittest.main()
