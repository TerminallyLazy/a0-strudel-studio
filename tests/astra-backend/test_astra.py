"""Offline Studio API, one-shot Agent Zero hook, native Responses and cleanup tests."""
import asyncio
import base64
import importlib.util
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import time
import types
import unittest
from types import SimpleNamespace as NS
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[2]
PLUGIN = 'usr.plugins.strudel_studio'


def module(name, **attrs):
    obj = types.ModuleType(name)
    obj.__dict__.update(attrs)
    sys.modules[name] = obj
    if '.' in name:
        parent, attr = name.rsplit('.', 1)
        setattr(sys.modules[parent], attr, obj)
    return obj


def load(name, file):
    spec = importlib.util.spec_from_file_location(name, file)
    obj = importlib.util.module_from_spec(spec)
    sys.modules[name] = obj
    spec.loader.exec_module(obj)
    return obj


class Transport:
    @staticmethod
    def from_input(items, kwargs, model):
        return {'input': items, 'tools': list(kwargs['a0_responses_function_tools'])}


class Result:
    @staticmethod
    def from_response(raw, **kwargs):
        calls = [o for o in raw['output'] if o['type'] == 'function_call']
        text = 'answer' if calls else raw['output'][-1]['content'][0]['text']
        return NS(response=text, function_calls=calls, raw=raw, usage=raw['usage'], **kwargs)


async def noop(*args, **kwargs):
    pass


def setUpModule():
    global service, astra, media, Studio, Hook, agent_api, queue, config, framework, httpx
    restore = patch.dict(sys.modules)
    restore.start()
    unittest.addModuleCleanup(restore.stop)
    for name in ('usr', 'usr.plugins', PLUGIN, 'plugins', 'plugins._model_config', 'plugins._model_config.helpers'):
        module(name, __path__=[])
    baseline = Path(os.environ.get('ASTRA_BASELINE', ROOT))
    module(PLUGIN + '.helpers', __path__=[str(ROOT/'helpers'), str(baseline/'helpers')])
    framework = module('helpers', __path__=[])
    module('helpers.api', ApiHandler=object, Request=object, Response=object)
    module('helpers.extension', Extension=NS, call_extensions_async=noop)
    queue = module('helpers.message_queue', get_queue=lambda c: c.queue,
                   log_user_message=lambda c, *args: c.messages.append(args))
    config = module('plugins._model_config.helpers.model_config', get_chat_model_config=lambda a: a.cfg)
    module('models', apply_rate_limiter=noop, get_api_key_raw=lambda _: 'None')
    module('helpers.runtime', get_web_ui_port=lambda: 5000)
    module('helpers.providers', get_provider_config=lambda *args: {'kwargs': {
        'a0_api_mode': 'responses', 'api_base': 'http://127.0.0.1/oauth/codex/v1'}})
    for name in ('plugins._oauth', 'plugins._oauth.helpers', 'plugins._oauth.helpers.providers'):
        module(name, __path__=[])
    module('plugins._oauth.helpers.config', DEFAULT_CODEX_BASE_URL='https://chatgpt.com/backend-api/codex',
           codex_config=lambda: dict(enabled=True, upstream_base_url='https://chatgpt.com/backend-api/codex',
                                    proxy_base_path='/oauth/codex'))
    agent_api = module('agent', AgentContext=NS(), UserMessage=NS)
    httpx = module('httpx')
    if os.environ.get('A0_ROOT'):
        # Exercise the installed framework's actual prompt projection and result parser
        # without importing its startup hooks, providers or configuration.
        base = Path(os.environ['A0_ROOT'])/'helpers'
        for name in ('images', 'responses_history', 'extract_tools', 'files', 'skill_tools', 'subagents', 'tool_policy'):
            module('helpers.' + name)
        framework.files.remove_code_fences = lambda text, **_: text
        module('litellm', ContentPolicyViolationError=ValueError, acompletion=noop,
               adelete_responses=noop, aresponses=noop, completion=noop, delete_responses=noop, responses=noop)
        for name in ('llm_result', 'responses_tools', 'litellm_transport'):
            load('helpers.' + name, base/(name + '.py'))
    else:
        module('helpers.llm_result', LLMResult=Result)
        module('helpers.litellm_transport', ResponsesTransport=Transport)
    from usr.plugins.strudel_studio.helpers import service, astra, astra_media as media
    Studio = load('_studio_api', ROOT/'api/studio.py').Studio
    Hook = load('_studio_astra_hook', ROOT/'extensions/python/chat_model_call_before/_90_studio_astra.py').StudioAstra


def recording(kind, seconds=1):
    audio, video = kind != 'visual', kind != 'music'
    duration = int(seconds * 1000)
    if os.environ.get('ASTRA_CLIPS') and seconds == 1:
        file = Path(os.environ['ASTRA_CLIPS'])/(kind + ('.mp4' if video else '.webm'))
        metadata = json.loads(file.with_name(file.name + '.json').read_text())
        return {**metadata, 'data_base64': base64.b64encode(file.read_bytes()).decode()}
    tracks = (['-f', 'lavfi', '-i', 'color=size=160x90:rate=8'] if video else [])
    if audio:
        tracks += ['-f', 'lavfi', '-i', 'sine=frequency=440:sample_rate=48000']
    fmt = (['-c:v', 'libx264', '-bf', '0', '-c:a', 'aac', '-movflags', 'frag_keyframe+empty_moov',
            '-f', 'mp4'] if video else ['-c:a', 'libopus', '-f', 'webm'])
    data = subprocess.check_output(['ffmpeg', '-v', 'error', *tracks, '-t', str(seconds), *fmt, 'pipe:1'])
    return dict(audio=audio, video=video, mime_type='video/mp4' if video else 'audio/webm',
                started_at_ms=1700000000000, duration_ms=duration, data_base64=base64.b64encode(data).decode())


class Server:
    """Recording HTTP double: no credentials, socket activity or user recordings."""
    def __init__(self):
        self.calls = []
        self.fail = None
        self.after_upload = lambda: None

    def __call__(self, **options):
        self.options = options
        return self

    async def __aenter__(self):
        return self

    async def __aexit__(self, *args):
        pass

    async def post(self, path, **params):
        self.calls.append((path, params))
        if self.fail == 'cancel' and path == '/responses':
            raise asyncio.CancelledError()
        if self.fail == 'timeout' and path == '/responses':
            raise TimeoutError('provider body should never be logged')
        if path == '/files':
            self.after_upload()
            data = {'id': 'file-synthetic'}
        else:
            data = {'id': 'resp-not-persisted', 'status': 'completed', 'output': [
                {'type': 'video_read_call_output', 'output': {'audio': 'private data'}},
                {'type': 'function_call', 'name': 'response', 'call_id': 'call-sample',
                 'arguments': '{"text":"A rising melody"}'}]}
            if self.fail == 'hosted_text':
                data['output'][-1] = {'type': 'message', 'role': 'assistant', 'content': [
                    {'type': 'output_text', 'text': 'The bass enters at 0:02.'}]}
        return NS(is_success=self.fail != path, status_code=403, json=lambda: data)

    async def delete(self, path):
        self.calls.append((path, {}))
        return NS(is_success=True, status_code=200, json=lambda: {'deleted': self.fail != 'delete'})


class TestAstra(unittest.IsolatedAsyncioTestCase):
    @classmethod
    def setUpClass(cls):
        cls.clips = {name: recording(name) for name in ('music', 'visual', 'combined')}

    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        service.ROOT = Path(tmp.name)
        service.SESSIONS.clear()
        service.identity = lambda c: (c.id, c.scope)
        self.server = httpx.AsyncClient = Server()
        self.errors = []
        self.callbacks = []
        self.ctx = c = NS(id='chat', scope='b'*32, messages=[], queue=[], busy=False,
                          log=NS(log=lambda **kw: self.errors.append(kw)))
        self.cfg = dict(name=astra.MODEL, provider='openai', kwargs={'a0_api_mode': 'responses'}, api_key='fixture')
        self.agent = a = NS(context=c, cfg=self.cfg, call_chat_model_turn=noop)
        c.get_agent = lambda: a
        c.is_running = lambda: c.busy
        def communicate(message):
            a.last_user_message = message
            a.loop_data = NS(iteration=0, user_message=message)
            return NS(add_done_callback=self.callbacks.append)
        c.communicate = communicate
        agent_api.AgentContext.get = lambda name: c if name == c.id else None
        self.model = NS(model_name='openai/' + astra.MODEL, provider='openai',
                        kwargs=dict(a0_api_mode='responses', api_key='fixture'),
                        a0_model_conf=NS(name=astra.MODEL, provider='openai', api_base=''))
        self.items = [{'role': 'system', 'content': 'rules'}, {'role': 'user', 'content': 'How does it sound?'}]
        self.tools = [{'type': 'function', 'name': 'response', 'parameters': {'type': 'object'}}]
        self.ticket = {}

    def tearDown(self):
        for callback in self.callbacks:
            callback(None)
        self.assertFalse(astra._pending)
        service.SESSIONS.clear()

    async def api(self, action, **body):
        return await Studio().process({'action': action, 'context': self.ctx.id, **self.ticket, **body},
                                      NS(content_length=0))

    async def connect(self):
        result = await self.api('connect', client='a'*32)
        self.ticket = {name: result['session'][name] for name in ('piece', 'token')}
        return result

    async def submit(self, kind='music', **kw):
        return await self.api('astra_ask', **{'question': 'How does it sound?', 'media': self.clips[kind], **kw})

    async def hook(self, agent=None, **kwargs):
        data = dict(model=self.model, responses_local_input_items=self.items,
                    a0_responses_function_tools=self.tools, previous_response_id='old', **kwargs)
        await Hook(agent=agent or self.agent).execute(call_data=data)
        return data

    async def turn(self, kind='combined'):
        self.assertEqual(await self.submit(kind), {'ok': True})
        data = await self.hook()
        return await data.pop('model').unified_turn(messages=[], **data)

    def test_exported_metadata_roundtrip(self):
        with tempfile.TemporaryDirectory() as folder, patch.dict(os.environ, ASTRA_CLIPS=folder):
            recording_path = Path(folder)/'combined.mp4'
            original = {**self.clips['combined'], 'started_at_ms': 1797000123456, 'duration_ms': 2873}
            metadata = original.copy()
            recording_path.write_bytes(base64.b64decode(metadata.pop('data_base64')))
            recording_path.with_name('combined.mp4.json').write_text(json.dumps(metadata))
            self.assertEqual(recording('combined'), original)

    async def test_connect_tick_and_no_text_regression(self):
        self.cfg['name'] += '-other'
        with patch.object(media, 'validate', side_effect=AssertionError):
            self.assertNotIn('astra', await self.connect())
            self.assertNotIn('astra', await self.api('tick'))
            self.assertFalse((await self.submit(model=astra.MODEL))['ok'])
            self.assertEqual((await self.api('read'))['id'], self.ticket['piece'])
            self.assertIs((await self.hook())['model'], self.model)
        self.cfg['name'] = astra.MODEL
        self.assertTrue((await self.api('tick'))['astra']['enabled'])
        self.assertFalse(self.server.calls)

    async def test_unsupported_settings(self):
        await self.connect()
        for override in (dict(provider='other'), dict(api_base='https://proxy.invalid'), dict(api_key=''),
                         dict(kwargs={'a0_api_mode': 'chat'}), dict(kwargs={'a0_api_mode': 'responses', 'oauth': True})):
            self.agent.cfg = {**self.cfg, **override}
            self.assertFalse((await self.api('tick'))['astra']['enabled'])
            self.assertFalse((await self.submit())['ok'])
        self.agent.cfg = self.cfg
        with patch('shutil.which', return_value=None):
            self.assertIn('ffprobe', (await self.api('tick'))['astra']['error'])
            self.assertFalse((await self.submit())['ok'])
        self.assertFalse(self.ctx.messages)

    def use_codex(self):
        self.cfg.clear()
        self.cfg.update(provider='codex_oauth', name=astra.MODEL)
        self.oauth = NS(is_connected=lambda: True, api_key=lambda: 'local-only')
        sys.modules['plugins._oauth.helpers.providers'].get_provider = lambda _: self.oauth
        self.model.a0_model_conf.provider = 'codex_oauth'
        self.model.kwargs.update(api_key='local-only', api_base=astra.CODEX_DEFAULT,
                                 extra_body={'client_metadata': {'thread_id': 'a0-thread', 'session_id': 'a0-chat'},
                                             'store': True, 'previous_response_id': 'never'})
        self.clips = {'music': dict(audio=True, video=False, started_at_ms=1700000000000, duration_ms=1000,
                                    pcm_base64=base64.b64encode(bytes(192000)).decode(), frames_base64=[])}
        self.ticket['provider'] = 'codex_oauth'

    async def test_codex_uses_only_connected_account(self):
        await self.connect()
        self.use_codex()
        with patch('models.get_api_key_raw', side_effect=AssertionError), patch('shutil.which', return_value=None):
            info = (await self.api('tick'))['astra']
            self.assertTrue(info['enabled'] and info['video'] and info['audio'])
            self.assertEqual(info['provider'], 'codex_oauth')
            self.assertTrue((await self.turn('music')).function_calls)
        self.assertEqual(self.server.options['base_url'], 'http://127.0.0.1:5000/oauth/codex/v1')
        self.assertFalse(self.server.options['trust_env'] or self.server.options['follow_redirects'])
        self.assertEqual([p for p, _ in self.server.calls], ['/responses'])
        req = self.server.calls[0][1]['json']
        self.assertEqual(req['client_metadata'], {'session_id': 'a0-chat', 'thread_id': 'a0-thread'})
        self.assertFalse(req['store'])
        self.assertNotIn('previous_response_id', req)
        audio = req['input'][-1]['content'][0]
        self.assertTrue(audio['audio_url'].startswith('data:audio/wav;base64,UklGR'))
        self.assertNotIn('local-only', str(req))
        self.assertNotIn('audio_url', str(self.ctx.messages))
        self.server.fail = '/responses'
        with self.assertRaisesRegex(service.StudioError, 'Codex/ChatGPT'):
            await self.turn('music')
        self.assertEqual(len(self.server.calls), 2)

    async def test_codex_video_uses_timestamped_frames_without_files(self):
        await self.connect()
        self.use_codex()
        for audio in (False, True):
            clip = media.Clip(b'sound' if audio else b'', audio, True, 1700000000000, 1000, (b'first', b'last'))
            with patch.object(media, 'validate_codex', return_value=clip):
                await self.turn('music')
            self.assertEqual(len(self.server.calls), 1)
            path, params = self.server.calls.pop()
            req = params['json']
            self.assertEqual(path, '/responses')
            self.assertEqual([t['type'] for t in req['tools']], ['function'])
            parts = req['input'][-1]['content']
            self.assertEqual(len([p for p in parts if p['type'] == 'input_audio']), int(audio))
            self.assertEqual([p['text'] for p in parts if p['type'] == 'input_text'][:-1],
                             ['Frame at 0.0 s:', 'Frame at 0.5 s:'])
            self.assertEqual([p['image_url'] for p in parts if p['type'] == 'input_image'],
                             ['data:image/jpeg;base64,' + base64.b64encode(b).decode() for b in clip.frames])

    async def test_codex_rejects_route_changes_and_untrusted_media(self):
        await self.connect()
        self.use_codex()
        with patch.object(self.oauth, 'is_connected', return_value=False):
            self.assertIn('Connect', (await self.api('tick'))['astra']['error'])
            self.assertFalse((await self.submit())['ok'])
        self.cfg['kwargs'] = {'a0_api_mode': 'chat'}
        self.assertFalse((await self.submit())['ok'])
        self.cfg['kwargs'] = {}
        for base in (astra.BASE, 'http://127.0.0.1:9999/oauth/codex/v1', astra.CODEX_DEFAULT+'?redirect=1'):
            self.cfg['api_base'] = base
            self.assertFalse((await self.submit())['ok'])
        self.cfg.pop('api_base')
        for override in (dict(frames_base64=['unexpected']), dict(pcm_base64='!'), dict(duration_ms=8000),
                         dict(pcm_base64='YQ=='), dict(audio=False), dict(video=True), dict(data_base64='file-id')):
            self.assertFalse((await self.submit(media={**self.clips['music'], **override}))['ok'])
        self.assertFalse(self.ctx.messages)
        for override in (dict(api_key='direct-key'), dict(api_base=astra.BASE), dict(api_base=''),
                         dict(base_url='https://other.invalid')):
            with patch.dict(self.model.kwargs, override):
                with self.assertRaises(service.StudioError):
                    await self.turn('music')
        self.assertTrue((await self.submit())['ok'])
        self.cfg.update(provider='openai', kwargs={'a0_api_mode':'responses'}, api_key='fixture')
        data = await self.hook()
        with self.assertRaisesRegex(service.StudioError, 'provider changed'):
            await data.pop('model').unified_turn(messages=[], **data)
        self.assertFalse(self.server.calls)

    async def test_session_guards_and_busy(self):
        await self.connect()
        for override in (dict(token='wrong'), dict(token='☀'), dict(context='other'), dict(piece='0'*32), dict(question='')):
            self.assertFalse((await self.submit(**override))['ok'])
        self.ctx.busy = True
        self.assertFalse((await self.submit())['ok'])
        self.ctx.busy = False
        self.ctx.queue.append('waiting')
        self.assertFalse((await self.submit())['ok'])
        self.ctx.queue.clear()
        service.SESSIONS['chat']['seen'] = time.monotonic() - 16
        self.assertFalse((await self.submit())['ok'])
        self.assertFalse(self.ctx.messages)

    async def test_reject_before_dispatch(self):
        await self.connect()
        for change in (dict(mime_type='audio/mp3'), dict(file_id='file-external'), dict(audio=1),
                       dict(started_at_ms=False), dict(duration_ms=0), dict(duration_ms=10001),
                       dict(data_base64='???'), dict(data_base64='AAAA'), dict(data_base64='a' * 5600000),
                       dict(duration_ms=9000), dict(data_base64=self.clips['visual']['data_base64'])):
            self.assertFalse((await self.submit(media={**self.clips['music'], **change}))['ok'])
        self.assertFalse((await self.submit(media={**self.clips['combined'], 'audio': False}))['ok'])
        self.assertFalse((await self.submit(media={**recording('music', 11), 'duration_ms': 10000}))['ok'])
        self.assertFalse(self.ctx.messages)

    async def test_audio_exact_turn_and_no_replay(self):
        info = (await self.connect())['astra']
        self.assertEqual((info['max_bytes'], info['max_duration_ms']), (4194304, 10000))
        self.assertTrue((await self.submit())['ok'])
        other = NS(loop_data=self.agent.loop_data)
        self.assertIs((await self.hook(other))['model'], self.model)
        self.assertIs((await self.hook(background=True))['model'], self.model)
        data = await self.hook()
        result = await data.pop('model').unified_turn(messages=[], **data)
        self.assertIs((await self.hook())['model'], self.model)
        self.assertEqual(len(self.server.calls), 1)
        path, params = self.server.calls[0]
        self.assertEqual(path, '/responses')
        req = params['json']
        self.assertNotIn('previous_response_id', req)
        self.assertNotIn('extra_body', req)
        self.assertFalse(req['store'])
        self.assertEqual(req['model'], astra.MODEL)
        self.assertEqual(req['input'][:-1], self.items)
        self.assertEqual(req['input'][-1]['content'][0], {'type': 'input_audio',
            'audio_url': 'data:audio/webm;base64,' + self.clips['music']['data_base64']})
        self.assertEqual([t['type'] for t in req['tools']], ['function'])
        self.assertTrue(result.function_calls)
        self.assertNotIn('input_audio', str(result.raw))
        self.assertNotIn('video_read', str(result.raw))
        self.assertNotIn('resp-not-persisted', str(result.raw))
        self.assertNotIn(self.clips['music']['data_base64'], str(self.ctx.messages))
        self.assertEqual(self.server.options['base_url'], 'https://api.openai.com/v1')
        self.assertFalse(self.server.options['trust_env'])
        self.assertFalse(self.server.options['follow_redirects'])

    async def test_video_and_combined_with_finally_delete(self):
        await self.connect()
        for kind in ('visual', 'combined'):
            self.server.calls.clear()
            await self.turn(kind)
            post, response, delete = self.server.calls
            self.assertEqual([post[0], response[0], delete[0]], ['/files', '/responses', '/files/file-synthetic'])
            self.assertEqual(post[1]['data']['purpose'], 'user_data')
            self.assertEqual(post[1]['data']['expires_after[seconds]'], '3600')
            self.assertEqual(post[1]['files']['file'][1], base64.b64decode(self.clips[kind]['data_base64']))
            req = response[1]['json']
            self.assertIn({'type': 'video_read', 'execution': 'server'}, req['tools'])
            self.assertEqual(req['input'][-1]['content'][0],
                             {'type': 'input_video_reference', 'file_id': 'file-synthetic', 'execution': 'server'})
            self.assertNotIn('input_audio', str(req))
            label = req['input'][-1]['content'][1]['text']
            self.assertIn('visible editor lines and live visualizer', label)
            self.assertIn('synchronized music' if kind == 'combined' else 'silent', label)

    async def test_hosted_read_final_text_uses_agent_response(self):
        await self.connect()
        self.server.fail = 'hosted_text'
        result = await self.turn()
        self.assertEqual(json.loads(result.response),
                         {'tool_name': 'response', 'tool_args': {'text': 'The bass enters at 0:02.'}})
        self.assertNotIn('private data', str(result.raw))
        self.assertEqual(len(self.server.calls), 3)

    async def test_model_controller_piece_and_scope_rechecked(self):
        for case in ('config', 'provider', 'controller', 'piece', 'project', 'closed', 'expiry'):
            self.cfg['name'], self.ctx.scope, self.model.provider = astra.MODEL, 'b'*32, 'openai'
            service.SESSIONS.clear()
            await self.connect()
            self.assertTrue((await self.submit())['ok'])
            if case == 'config': self.cfg['name'] = 'other'
            if case == 'provider': self.model.provider = 'proxy'
            if case == 'controller': await self.api('connect', client='d'*32, takeover=True)
            if case == 'piece': service.SESSIONS['chat']['piece'] = 'f'*32
            if case == 'project': self.ctx.scope = 'c'*32
            if case == 'closed': await self.api('close')
            if case == 'expiry': next(iter(astra._pending.values())).expire()
            data = await self.hook()
            with self.assertRaises(service.StudioError):
                await data.pop('model').unified_turn(messages=[], **data)
            self.callbacks[-1](None)
        self.assertFalse(self.server.calls)

    async def test_task_cleanup_before_send(self):
        await self.connect()
        await self.submit()
        item = next(iter(astra._pending.values()))
        self.callbacks[-1](None)
        self.assertIsNone(item.clip)
        self.assertIs((await self.hook())['model'], self.model)

    async def test_provider_failures_cancellation_and_delete_warning(self):
        await self.connect()
        for failure in ('/files', '/responses', 'timeout', 'cancel', 'delete', 'model_change'):
            self.server.calls.clear()
            self.server.fail = failure
            if failure == 'delete':
                await self.turn()
                self.assertIn('one-hour', self.errors[0]['content'])
                continue
            if failure == 'model_change':
                self.server.after_upload = lambda: self.cfg.update(name='other')
            with self.assertRaises(asyncio.CancelledError if failure == 'cancel' else service.StudioError) as err:
                await self.turn()
            self.assertNotIn('provider body', str(err.exception))
            self.assertEqual(self.server.calls[-1][0], '/files' if failure == '/files' else '/files/file-synthetic')
            if failure == 'model_change':
                self.assertEqual(len(self.server.calls), 2)
