import base64
import io
import tempfile
import time
import unittest
import wave
from unittest.mock import patch
from pathlib import Path
from usr.plugins.strudel_studio.helpers import service, assets


class StudioContracts(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        service.ROOT = Path(self.tmp.name)
        service.SESSIONS.clear()
        self.scope = 'a'*32
        self.opened = service.connect('chat-a', self.scope, 'b'*32)
        self.token = self.opened['session']['token']
        self.session = service.active('chat-a', self.scope)

    def tearDown(self):
        service.SESSIONS.clear()
        service.ROOT = None
        self.tmp.cleanup()

    def test_newer_human_draft_rejects_stale_patch(self):
        service.tick('chat-a', self.scope, self.token, {'code':'human draft', 'revision':1})
        with self.assertRaisesRegex(service.StudioError, 'REVISION_CONFLICT'):
            service.queue('chat-a',self.scope,'apply_patch',{'revision':0,'changes':[{'from':0,'to':0,'insert':'agent'}]})
        self.assertEqual(service.read('chat-a',self.scope)['code'],'human draft')
        self.assertEqual(self.session['commands'],{})

    def test_utf16_offsets_and_one_receipt(self):
        service.tick('chat-a',self.scope,self.token,{'code':'a🎵b','revision':1})
        _, command = service.queue('chat-a',self.scope,'apply_patch',{'revision':1,'changes':[{'from':3,'to':4,'insert':'c'}]})
        first=service.tick('chat-a',self.scope,self.token)
        second=service.tick('chat-a',self.scope,self.token)
        self.assertEqual(first['commands'][0]['id'],second['commands'][0]['id'])
        receipt={'id':command,'ok':True,'result':{'revision':2}}
        service.tick('chat-a',self.scope,self.token,{'code':'a🎵c','revision':2},[receipt])
        self.assertEqual(service.tick('chat-a',self.scope,self.token,receipts=[receipt])['commands'],[])
        self.assertEqual(service.read('chat-a',self.scope)['revision'],2)

    def test_controller_and_scope_boundaries(self):
        with self.assertRaisesRegex(service.StudioError,'controller'):
            service.connect('chat-a',self.scope,'c'*32)
        with self.assertRaises(service.StudioError):service.authorize('chat-b',self.scope,self.token)
        with self.assertRaises(service.StudioError):service.authorize('chat-a','d'*32,self.token)
        service.connect('chat-a',self.scope,'c'*32,takeover=True)
        with self.assertRaises(service.StudioError):service.authorize('chat-a',self.scope,self.token)

    def test_expired_commands_cannot_be_acknowledged(self):
        _, key=service.queue('chat-a',self.scope,'evaluate',{'revision':0})
        self.assertGreater(self.session['commands'][key]['payload']['expires_at'],time.time())
        self.session['commands'][key]['deadline']=time.monotonic()-1
        self.assertEqual(service.tick('chat-a',self.scope,self.token,receipts=[{'id':key,'ok':True}])['commands'],[])
        self.assertEqual(self.session['commands'][key]['status'],'expired')

    def test_invalid_checkin_does_not_persist_a_partial_draft(self):
        original=service.read('chat-a',self.scope)['code']
        with self.assertRaises(service.StudioError):
            service.tick('chat-a',self.scope,self.token,{'code':'partial','revision':1,'error':'x'*60_001})
        with self.assertRaises(service.StudioError):
            service.tick('chat-a',self.scope,self.token,{'code':'partial','revision':1},receipts=[None])
        self.assertEqual(service.read('chat-a',self.scope)['code'],original)
        with self.assertRaises(service.StudioError):
            service.queue('chat-a',self.scope,'apply_patch',{'revision':0,'changes':[None]})
        self.assertEqual(self.session['commands'],{})

    def test_unavailable_preserves_draft_without_replaying_commands(self):
        service.tick('chat-a',self.scope,self.token,{'code':'recovery','revision':1})
        service.queue('chat-a',self.scope,'evaluate',{'revision':1})
        self.session['seen']=time.monotonic()-60
        with self.assertRaisesRegex(service.StudioError,'UNAVAILABLE'):service.active('chat-a',self.scope)
        resumed=service.connect('chat-a',self.scope,'c'*32)
        self.assertEqual(resumed['document']['code'],'recovery')
        self.assertEqual(service.active('chat-a',self.scope)['commands'],{})

    def test_portable_project_keeps_assets_saved_version_and_snapshots(self):
        buffer=io.BytesIO()
        with wave.open(buffer,'wb') as w:w.setnchannels(1);w.setsampwidth(2);w.setframerate(24000);w.writeframes(b'\x00\x00'*240)
        service.document_action('chat-a',self.scope,'assets',{'assets':[{'name':'my_kick','data':base64.b64encode(buffer.getvalue()).decode()}]})
        service.document_action('chat-a',self.scope,'snapshot',{'title':'Verse'})
        service.tick('chat-a',self.scope,self.token,{'code':'changed','revision':1})
        original=service.document_action('chat-a',self.scope,'export',{})['document']
        imported=service.import_document(self.scope,original)['document']
        self.assertNotEqual(original['id'],imported['id'])
        self.assertEqual(imported['saved_code'],original['saved_code'])
        self.assertEqual(imported['snapshots'][0]['code'],original['snapshots'][0]['code'])
        self.assertEqual(assets.export(self.scope,imported)[0]['data'],original['assets'][0]['data'])

    def test_bad_import_is_atomic_and_paths_are_contained(self):
        count=len(service.library(self.scope))
        with self.assertRaises(service.StudioError):service.import_document(self.scope,{'schema':1,'code':'ok','assets':[{'name':'bad','data':'bm90IGF1ZGlv'}]})
        self.assertEqual(len(service.library(self.scope)),count)
        with self.assertRaises(service.StudioError):service.load(self.scope,'../../secret')
        with self.assertRaises(service.StudioError):service.queue('chat-a',self.scope,'apply_patch',{'revision':0,'changes':[{'from':10,'to':12,'insert':''},{'from':9,'to':10,'insert':''}]})

    def test_large_replacement_counts_result_and_unicode_boundaries(self):
        code='🎵'+'a'*149_999
        service.tick('chat-a',self.scope,self.token,{'code':code,'revision':1})
        service.queue('chat-a',self.scope,'apply_patch',{'revision':1,'changes':[{'from':0,'to':150_001,'insert':'b'*150_000}]})
        with self.assertRaises(service.StudioError):
            service.queue('chat-a',self.scope,'apply_patch',{'revision':1,'changes':[{'from':0,'to':1,'insert':''}]})

    def test_aggregate_audio_rejected_before_decoding(self):
        with patch.object(assets,'MAX_TOTAL',20),patch.object(assets,'validate') as decode:
            with self.assertRaises(service.StudioError):
                assets.prepare([{'name':'one','data':'AAAA'*4},{'name':'two','data':'AAAA'*4}])
            decode.assert_not_called()

    def test_disable_keeps_music(self):
        piece=self.opened['document']['id']
        service.disable()
        self.assertEqual(service.SESSIONS,{})
        self.assertEqual(service.load(self.scope,piece)['title'],'After hours')

    def test_project_disable_preserves_other_sessions(self):
        project_scope=service.scope_for_project('album')
        service.connect('project-chat',project_scope,'c'*32)
        service.disable('album')
        self.assertNotIn('project-chat',service.SESSIONS)
        self.assertIn('chat-a',service.SESSIONS)

    def test_open_cancels_old_piece_edits_and_keeps_its_own_receipt(self):
        old=self.session['piece']
        next_piece=service.create(self.scope,'Next','note("c4")')['id']
        _, pending_edit=service.queue('chat-a',self.scope,'apply_patch',{'revision':0,'changes':[{'from':0,'to':0,'insert':'old'}]})
        _, opening=service.queue('chat-a',self.scope,'open',{'piece':next_piece})
        service.activate(self.session,next_piece,opening)
        self.assertEqual(self.session['commands'][pending_edit]['status'],'cancelled')
        receipt={'id':opening,'ok':True,'result':{'piece':next_piece,'revision':0}}
        service.tick('chat-a',self.scope,self.token,{'code':'note("c4")','revision':0},[receipt])
        self.assertEqual(self.session['commands'][opening]['status'],'applied')
        self.assertFalse(service.load(self.scope,old)['code'].startswith('old'))

if __name__ == '__main__':unittest.main()
