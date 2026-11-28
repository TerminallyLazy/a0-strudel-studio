import base64
import hashlib
import io
import tempfile
import unittest
import wave
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

from usr.plugins.strudel_studio.helpers import assets, koala, service


class KoalaExchange(unittest.TestCase):
    def setUp(self):
        self.temporary=tempfile.TemporaryDirectory()
        service.ROOT=Path(self.temporary.name);service.SESSIONS.clear()
        self.scope='a'*32;self.context=SimpleNamespace(id='music')
        self.document=service.connect('music',self.scope,'b'*32)['document']
        buffer=io.BytesIO()
        with wave.open(buffer,'wb') as audio:
            audio.setnchannels(1);audio.setsampwidth(2);audio.setframerate(24000);audio.writeframes(b'\x00\x01'*240)
        self.audio=buffer.getvalue();self.digest=hashlib.sha256(self.audio).hexdigest()
        assets.install(self.scope,self.document,[{'name':'loop','data':base64.b64encode(self.audio).decode()}])

    def tearDown(self):
        service.SESSIONS.clear();service.ROOT=None;self.temporary.cleanup()

    def test_send_is_new_verified_file_and_does_not_claim_pad_import(self):
        written=[]
        def write(path,stream,expected):
            self.assertIsNone(expected);written.append((path,stream.read()));return self.digest
        host=SimpleNamespace(mkdir=lambda path:None,write=write)
        with patch.object(koala,'connection',return_value=(host,{'root_path':'/music'})):
            result=koala.send(self.context,self.scope,{'asset':'loop'})
        self.assertEqual(written[0][1],self.audio)
        self.assertTrue(result['transferred']);self.assertFalse(result['imported_into_koala'])
        self.assertTrue(result['host_path'].startswith('/music/Strudel Studio/loop-'))
        self.assertEqual(result['sha256'],self.digest)

    def test_invalid_host_paths_never_contact_connector(self):
        with patch.object(koala,'connection') as connect:
            for path in ('/private/audio.wav','../escape.wav','C:\\audio.wav','song.koala','~/audio.wav'):
                with self.assertRaises(service.StudioError):koala.receive(self.context,self.scope,{'path':path,'name':'imported'})
            connect.assert_not_called()

    def test_import_checks_hash_and_active_piece_before_persistence(self):
        def read(path,stream,limit):
            self.assertEqual(limit,assets.MAX_ASSET);stream.write(self.audio);return self.digest
        host=SimpleNamespace(read=read)
        with patch.object(koala,'connection',return_value=(host,{})):
            result=koala.receive(self.context,self.scope,{'path':'Strudel Studio/export.wav','name':'returned'})
        self.assertEqual(result['sha256'],self.digest)
        self.assertEqual(len(service.load(self.scope,self.document['id'])['assets']),2)
        other=service.create(self.scope,'Other','')
        def changed(path,stream,limit):
            stream.write(self.audio);service.activate(service.active('music',self.scope),other['id']);return self.digest
        with patch.object(koala,'connection',return_value=(SimpleNamespace(read=changed),{})):
            with self.assertRaisesRegex(service.StudioError,'piece changed'):
                koala.receive(self.context,self.scope,{'path':'Strudel Studio/export.wav','name':'wrong_piece'})
        self.assertEqual(service.load(self.scope,other['id'])['assets'],[])


if __name__=='__main__':unittest.main()
