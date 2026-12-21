from __future__ import annotations

import asyncio
from itertools import islice
from agent import AgentContext
from helpers.api import ApiHandler, Request, Response
from usr.plugins.strudel_studio.helpers import astra, service


class Studio(ApiHandler):
    async def process(self, input: dict, request: Request):
        try:
            if request.content_length and request.content_length>60*1024*1024:
                raise service.StudioError('Studio requests must be smaller than 60 MB.')
            context_id=input.get('context')
            if not isinstance(context_id,str) or not context_id.strip():
                raise service.StudioError('Select a chat before opening the studio.')
            context = AgentContext.get(context_id)
            if not context:
                raise service.StudioError('Select a chat before opening the studio.')
            context_id, scope = service.identity(context)
            action = input.get('action')
            if action == 'astra_ask':
                return await astra.ask(context, scope, input)
            if action == 'command':
                with service.LOCK:
                    service.authorize(context_id, scope, input.get('token'))
                return await service.run_command(context_id, scope, input.get('command'), input)
            with service.LOCK:
                if action == 'connect':
                    result = service.connect(context_id, scope, input.get('client'), input.get('piece'), input.get('takeover') is True)
                    return astra.describe(context, result)
                if action == 'tick':
                    result = service.tick(context_id, scope, input.get('token'), input.get('state'), input.get('receipts'))
                    document=service.read(context_id,scope)
                    result['document_meta']={'piece':document['id'],'title':document['title'],'saved_hash':service.digest(document['saved_code']),'snapshots':','.join(s['id'] for s in document['snapshots'])}
                    if input.get('chat'):
                        recent = islice((entry for entry in reversed(context.log.logs) if entry.type in ('user', 'response', 'error')), 40)
                        result['logs'] = [item.output() for item in recent][::-1]
                        result['progress'] = context.log.progress
                    return astra.describe(context, result)
                session = service.authorize(context_id, scope, input.get('token'))
                if action == 'activate':
                    return service.activate(session, input.get('piece'), input.get('command_id'))
                if action == 'close':
                    service.SESSIONS.pop(context_id, None)
                    return {'ok': True}
                if action == 'live_assist':
                    session['live_assist'] = input.get('enabled') is True
                    return {'enabled': session['live_assist']}
                if action == 'read':
                    return service.read(context_id, scope)
                return service.document_action(context_id, scope, action, input)
        except service.StudioError as error:
            return {'ok': False, 'error': str(error)}
