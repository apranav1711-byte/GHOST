"""Isolated Wi-Fi lesson lifecycle and ownership regression checks."""
import os
import tempfile
import unittest
import json
from pathlib import Path
from unittest.mock import patch
from fastapi.testclient import TestClient

workspace = tempfile.TemporaryDirectory()
os.environ['GHOST_LIBRARY_DIR'] = workspace.name
import lesson_server as server

class LessonServerTests(unittest.TestCase):
    def test_multiple_upload_accepts_five_and_rejects_thirteen(self):
        settings=json.dumps({'scene':'static','duration':1,'fps':12,'start':0})
        def clips(count):
            return [('recordings',(f'{i}.mp4',b'test clip','video/mp4')) for i in range(count)]
        bad=self.client.post(self.base+'/multi-videos',headers=self.headers,data={'details':settings},files=clips(13))
        self.assertEqual(bad.status_code,422)
        with patch.object(server.pool,'submit') as submit:
            good=self.client.post(self.base+'/multi-videos',headers=self.headers,data={'details':settings},files=clips(5))
            self.assertEqual(good.status_code,200,good.text)
            self.assertEqual(len(submit.call_args.args[2]),5)
            for path in submit.call_args.args[2]:path.unlink()

    def setUp(self):
        self.client = TestClient(server.app)
        token = self.client.post('/api/profile', data={'name':'Creator'}).json()['token']
        self.headers = {'Authorization':'Bearer '+token}
        self.key = self.client.post('/api/lessons', headers=self.headers,
            data={'title':'Circuit lesson'}).json()['id']
        self.base = '/api/lesson/'+self.key

    def test_private_until_ready_and_published(self):
        self.assertEqual(self.client.get(self.base).status_code,404)
        self.assertEqual(self.client.post(self.base+'/publish',headers=self.headers).status_code,409)
        self.assertEqual(self.client.post(self.base+'/example',headers=self.headers,data={'sample':'soldering'}).status_code,200)
        self.assertEqual(self.client.get('/replay/'+self.key).status_code,404)
        self.assertEqual(self.client.post(self.base+'/publish',headers=self.headers).status_code,200)
        response=self.client.get(self.base)
        self.assertEqual(response.json()['status'],'published')
        self.assertNotIn('owner',response.json())
        self.assertNotIn('replay',response.json())
        self.assertEqual(self.client.get('/lesson/'+self.key).status_code,200)
        self.assertEqual(self.client.get('/replay/'+self.key).status_code,200)
        other=self.client.post('/api/profile',data={'name':'Other'}).json()['token']
        self.assertEqual(self.client.post(self.base+'/example',headers={'Authorization':'Bearer '+other},data={'sample':'packing'}).status_code,403)

    def test_failed_import_can_be_retried(self):
        response=self.client.post(self.base+'/replay',headers=self.headers,files={'replay':('bad.html',b'<script>alert(1)</script>','text/html')})
        self.assertEqual(response.status_code,422)
        self.assertEqual(self.client.get(self.base,headers=self.headers).json()['status'],'failed')
        self.assertEqual(self.client.post(self.base+'/example',headers=self.headers,data={'sample':'packing'}).status_code,200)
        self.assertEqual(self.client.post(self.base+'/example',headers=self.headers,data={'sample':'packing'}).status_code,409)

    def test_failed_processing_cleans_sources(self):
        folder=server.reserve(self.key,self.headers['Authorization'])
        paths=[folder/'a.mp4',folder/'b.mp4']
        for path in paths:path.write_bytes(b'invalid clip')
        import surface
        with patch.object(surface,'make_replay',side_effect=ValueError('Invalid camera recording')):
            server.process(self.key,paths,{'views':[{},{}],'aligned':True,'start':0,'duration':1,'fps':12},folder)
        self.assertEqual(self.client.get(self.base,headers=self.headers).json()['status'],'failed')
        self.assertTrue(all(not path.exists() for path in paths))

    def test_automatic_upload_needs_no_profiles_or_flash_times(self):
        settings={'mode':'automatic','scene':'moving','start':0,'duration':10,'fps':12}
        files={key:(key+'.mp4',b'queued test recording','video/mp4') for key in 'abc'}
        with patch.object(server.pool,'submit') as submit:
            response=self.client.post(self.base+'/videos',headers=self.headers,
                data={'details':json.dumps(settings)},files=files)
            self.assertEqual(response.status_code,200,response.text)
            self.assertEqual(response.json()['status'],'queued')
            self.assertEqual(submit.call_args.args[3]['mode'],'automatic')
            for path in submit.call_args.args[2]:path.unlink()

    def test_automatic_rejects_missing_third_view_and_nonfinite_start(self):
        settings={'mode':'automatic','scene':'moving','start':0,'duration':10,'fps':12}
        files={key:(key+'.mp4',b'clip','video/mp4') for key in 'ab'}
        response=self.client.post(self.base+'/videos',headers=self.headers,
            data={'details':json.dumps(settings)},files=files)
        self.assertEqual(response.status_code,422)
        files['c']=('c.mp4',b'clip','video/mp4')
        settings['start']=float('nan')
        response=self.client.post(self.base+'/videos',headers=self.headers,
            data={'details':json.dumps(settings)},files=files)
        self.assertEqual(response.status_code,422)

if __name__=='__main__':unittest.main()
