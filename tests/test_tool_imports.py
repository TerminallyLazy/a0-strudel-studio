import asyncio
import json
import tempfile
import unittest
import wave
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch
from usr.plugins.strudel_studio.helpers import service
from usr.plugins.strudel_studio.tools.strudel_studio import StrudelStudio


class ToolImportBoundaries(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();service.ROOT=Path(self.tmp.name);service.SESSIONS.clear()
        self.scope='a'*32;self.document=service.connect('music',self.scope,'b'*32)['document']
        self.tool=SimpleNamespace(agent=SimpleNamespace(context=SimpleNamespace(id='music')))

    def tearDown(self):
        service.SESSIONS.clear();service.ROOT=None;self.tmp.cleanup()

    def execute(self,action,**arguments):
        with patch.object(service,'identity',return_value=('music',self.scope)):
            return json.loads(asyncio.run(StrudelStudio.execute(self.tool,action,**arguments)).message)

    def test_non_object_project_returns_structured_error_without_creating_piece(self):
        source=Path(self.tmp.name)/'invalid.json'
        for value in ([],None,42,'text'):
            with self.subTest(value=value):
                source.write_text(json.dumps(value))
                result=self.execute('import_project',path=str(source))
                self.assertFalse(result['ok']);self.assertIn('project object',result['error'])
                self.assertEqual(len(service.library(self.scope)),1)

    def test_file_import_rejects_piece_switch_during_read(self):
        source=Path(self.tmp.name)/'audio.wav'
        with wave.open(str(source),'wb') as audio:
            audio.setnchannels(1);audio.setsampwidth(2);audio.setframerate(24000);audio.writeframes(b'\x00\x01'*240)
        other=service.create(self.scope,'Other','');original_open=Path.open
        def changed(path,*args,**kwargs):
            if path==source and args and args[0]=='rb':
                service.activate(service.active('music',self.scope),other['id'])
            return original_open(path,*args,**kwargs)
        with patch.object(Path,'open',changed):
            result=self.execute('import_samples',files=[{'path':str(source),'name':'loop'}])
        self.assertFalse(result['ok']);self.assertIn('piece changed',result['error'])
        for piece in (self.document['id'],other['id']):
            self.assertEqual(service.load(self.scope,piece)['assets'],[])

    def test_elapsed_command_deadline_has_structured_result_and_preserves_receipt(self):
        original_queue=service.queue
        for applied in (False,True):
            with self.subTest(applied=applied):
                def elapsed(*args,**kwargs):
                    session,key=original_queue(*args,**kwargs)
                    item=session['commands'][key];item['deadline']=-2
                    if applied:item.update(status='applied',receipt={'ok':True,'result':{'revision':0}})
                    return session,key
                with patch.object(service,'queue',elapsed):
                    result=asyncio.run(service.run_command('music',self.scope,'stop',{}))
                self.assertEqual(result['status'],'applied' if applied else 'unavailable')
                self.assertEqual(result['ok'],applied)


if __name__=='__main__':unittest.main()
