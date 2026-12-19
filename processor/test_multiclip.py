import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
import multiclip


class MultiClipTests(unittest.TestCase):
    def test_tries_next_group_and_records_selected_sources(self):
        paths=[Path(str(i)) for i in range(5)]
        selected=[]
        def reconstruct(group,config,folder,progress):
            selected.append(group)
            if len(selected)==1:raise ValueError('Weak overlap')
            (folder/'automatic-report.json').write_text('{}')
            return {'frames':[{}]}
        with tempfile.TemporaryDirectory() as folder, patch.object(multiclip,'rank_groups',return_value=([(0,1,2),(1,3,4)],{})),patch.object(multiclip,'automatic_replay',side_effect=reconstruct):
            result=multiclip.multi_replay(paths,{},folder,lambda _:None)
            self.assertEqual(result['sourceSelection'],{'uploaded':5,'selected':[2,4,5]})
            self.assertEqual(selected[1],[paths[1],paths[3],paths[4]])
            report=json.loads((Path(folder)/'automatic-report.json').read_text())
            self.assertEqual(len(report['previousAttempts']),1)

    def test_failure_does_not_become_a_successful_replay(self):
        with tempfile.TemporaryDirectory() as folder,patch.object(multiclip,'rank_groups',return_value=([(0,1,2)],{})),patch.object(multiclip,'automatic_replay',side_effect=ValueError('No shared audio')):
            with self.assertRaisesRegex(ValueError,'No reliable group'):
                multiclip.multi_replay([Path(str(i)) for i in range(4)],{},folder,lambda _:None)

if __name__=='__main__':unittest.main()
