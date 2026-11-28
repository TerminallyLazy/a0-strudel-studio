from helpers.extension import Extension
from agent import AgentContext
from usr.plugins.strudel_studio.helpers import service


class StudioEvents(Extension):
    async def execute(self, event_type='', data=None, response_data=None, sid='', **kwargs):
        if event_type != 'strudel_studio_subscribe' or response_data is None:
            return
        try:
            data = data or {}
            context = AgentContext.get(str(data.get('context') or ''))
            if not context:
                raise service.StudioError('Chat not found.')
            context_id, scope = service.identity(context)
            with service.LOCK:
                session = service.authorize(context_id, scope, data.get('token'))
                session['sid'] = sid
            response_data['strudel_studio'] = {'subscribed': True}
        except service.StudioError as error:
            response_data['strudel_studio'] = {'error': str(error)}
