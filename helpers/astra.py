"""Bind an explicit Studio clip to one foreground Agent Zero user message."""
from __future__ import annotations

import asyncio
import shutil
import threading
import uuid
from dataclasses import dataclass

from . import astra_media, service

MODEL = 'gpt-6.3-astra'
BASE = 'https://api.openai.com/v1'
PENDING_SECONDS = 60


def _direct(settings):
    return (all(str(settings.get(name) or BASE).rstrip('/') == BASE
                for name in ('api_base', 'base_url', 'api_base_url', 'openai_api_base'))
            and settings.get('custom_llm_provider') in (None, '', 'openai')
            and not any(settings.get(name) for name in ('oauth', 'access_token', 'azure_ad_token')))


def _responses(kwargs):
    return str(kwargs.get('a0_api_mode') or '').strip().lower() in ('responses', 'response', 'responses_api')


def _has_key(value):
    return isinstance(value, str) and value.strip() not in ('', 'None', 'NA')


def capability(agent):
    """Use the effective per-chat preset, not the browser or a global default."""
    disabled = {'model': MODEL, 'enabled': False, 'audio': False, 'video': False}
    try:
        from plugins._model_config.helpers.model_config import get_chat_model_config
        cfg = get_chat_model_config(agent)
        if cfg.get('name') != MODEL:
            return None
        kwargs = cfg.get('kwargs') or {}
        if cfg.get('provider') != 'openai' or not _direct(cfg) or not _direct(kwargs):
            return {**disabled, 'error': 'Select the direct OpenAI provider for Astra clips.'}
        if not _responses(kwargs) or not callable(getattr(agent, 'call_chat_model_turn', None)):
            return {**disabled, 'error': 'Select Responses API mode on an Agent Zero version with native Responses turns.'}
        import models
        if not _has_key(kwargs.get('api_key') or cfg.get('api_key') or models.get_api_key_raw('openai')):
            return {**disabled, 'error': 'Configure an OpenAI API key on the Agent Zero server.'}
        if not shutil.which('ffprobe'):
            return {**disabled, 'error': 'Install FFmpeg (ffprobe) on the Agent Zero server to share clips.'}
    except Exception:
        # Older Agent Zero builds may not have the model-config plugin at all.
        return None
    return {'model': MODEL, 'enabled': True, 'audio': True, 'video': True,
            'max_bytes': astra_media.MAX_BYTES, 'max_duration_ms': astra_media.MAX_DURATION_MS}


def describe(context, result):
    info = capability(context.get_agent())
    if info:
        result['astra'] = info
    return result


def _require_astra(agent):
    info = capability(agent) or {}
    if not info.get('enabled'):
        raise service.StudioError(info.get('error') or 'Select OpenAI gpt-6.3-astra to share a clip.')


@dataclass(repr=False)
class _Pending:
    context: object
    agent: object
    session: dict
    piece: str
    message_id: str
    clip: astra_media.Clip | None = None

    def check(self):
        from agent import AgentContext
        context = self.context
        context_id, scope = service.identity(context)
        with service.LOCK:
            if (AgentContext.get(context_id) is not context or self.agent.context is not context
                    or context.get_agent() is not self.agent
                    or service.active(context_id, scope) is not self.session
                    or self.session['piece'] != self.piece):
                raise service.StudioError('The Studio session or piece changed. Record again.')
        _require_astra(self.agent)

    def expire(self):
        with service.LOCK:
            self.clip = None


# Never put media in Agent.data, user attachments, logs, project files or history.
# A task may start on another event-loop thread before communicate() returns.
_pending: dict[str, _Pending] = {}


def _idle(context):
    from helpers import message_queue
    if context.is_running() or message_queue.get_queue(context):
        raise service.StudioError('Wait for this chat and its queue to finish before sharing a clip.')


async def ask(context, scope, body):
    from agent import UserMessage
    from helpers import extension, message_queue
    token = body.get('token')
    if not isinstance(token, str) or not token.isascii():
        raise service.StudioError('Reconnect to Studio before sharing a clip.')
    with service.LOCK:
        session = service.authorize(context.id, scope, token)
    question = body.get('question')
    if not isinstance(question, str) or not question.strip() or len(question) > 16_000:
        raise service.StudioError('Ask a question up to 16,000 characters long.')
    ticket = _Pending(context, context.get_agent(), session, body.get('piece'), str(uuid.uuid4()))
    ticket.check()
    _idle(context)
    ticket.clip = await asyncio.to_thread(astra_media.validate, body.get('media'))
    data = {'message': question.strip(), 'attachment_paths': []}
    await extension.call_extensions_async('user_message_ui', agent=ticket.agent, data=data)
    if data.get('model_not_configured') or data.get('attachment_paths') or not data.get('message'):
        raise service.StudioError('This chat cannot accept a Studio clip right now.')

    timer = threading.Timer(PENDING_SECONDS, ticket.expire)
    timer.daemon = True

    def discard(_=None):
        timer.cancel()
        with service.LOCK:
            ticket.expire()
            _pending.pop(ticket.message_id, None)

    with service.LOCK:
        ticket.check()
        _idle(context)
        _pending[ticket.message_id] = ticket
        try:
            timer.start()
            message_queue.log_user_message(context, data['message'], [], ticket.message_id)
            task = context.communicate(UserMessage(message=data['message'], id=ticket.message_id))
            task.add_done_callback(discard)
        except Exception:
            discard()
            raise service.StudioError('Could not start the Studio chat turn.') from None
    return {'ok': True}


def attach(agent, call_data):
    """chat_model_call_before also runs for legacy/background calls; leave those alone."""
    if call_data.get('background') or 'responses_local_input_items' not in call_data:
        return
    loop = getattr(agent, 'loop_data', None)
    message_id = getattr(getattr(loop, 'user_message', None), 'id', None)
    if not isinstance(message_id, str) or not message_id:
        return
    with service.LOCK:
        ticket = _pending.get(message_id)
        if ticket is None or ticket.agent is not agent:
            return
        _pending.pop(message_id)
    call_data['model'] = _AstraTurn(call_data['model'], ticket)


class _AstraTurn:
    """A request-local transport override. Never mutate the shared model or its kwargs."""
    def __init__(self, model, ticket):
        self.model = model
        self.ticket = ticket

    def __getattr__(self, name):
        return getattr(self.model, name)

    def check(self):
        self.ticket.check()
        agent = self.ticket.agent
        conf = getattr(self.model, 'a0_model_conf', None)
        kwargs = getattr(self.model, 'kwargs', {})
        if (getattr(agent.last_user_message, 'id', None) != self.ticket.message_id
                or agent.loop_data.iteration != 0 or getattr(conf, 'name', None) != MODEL
                or conf.provider != 'openai' or not _direct({'api_base': conf.api_base})
                or self.model.provider != 'openai' or self.model.model_name != 'openai/' + MODEL
                or not _direct(kwargs) or not _responses(kwargs) or not _has_key(kwargs.get('api_key'))):
            raise service.StudioError('The active Astra turn changed. The clip was not attached.')

    async def unified_turn(self, *, messages, rate_limiter_callback=None, response_callback=None, **kwargs):
        import models
        from . import astra_responses
        self.check()
        limiter = await models.apply_rate_limiter(self.model.a0_model_conf, str(messages), rate_limiter_callback)
        with service.LOCK:
            clip, self.ticket.clip = self.ticket.clip, None
        if not clip:
            raise service.StudioError('Studio clip expired. Record again.')
        result = await astra_responses.send(self, clip, kwargs)
        if limiter:
            limiter.add(output=result.usage.get('output_tokens') or models.approximate_tokens(result.response))
        if response_callback and result.response:
            await response_callback(result.response, result.response)
        return result
