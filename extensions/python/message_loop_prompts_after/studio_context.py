import json
from helpers.extension import Extension
from usr.plugins.strudel_studio.helpers import service


class StudioContext(Extension):
    async def execute(self, loop_data=None, **kwargs):
        if not self.agent or loop_data is None:
            return
        try:
            context_id, scope = service.identity(self.agent.context)
            with service.LOCK:
                session = service.active(context_id, scope)
                state = session['state']
                brief = {'piece': session['piece'], 'revision': state.get('revision'), 'selection': state.get('selection'),
                         'playing': state.get('playing'), 'live_assist': session['live_assist']}
            loop_data.extras_temporary['strudel_studio'] = 'Strudel Studio is open in this chat. Read the current unsaved buffer with strudel_studio before editing. Load strudel-studio for operation guidance and the relevant strudel-* craft skills (composition, bass, harmony, groove, sampling, effects, arrangement, mixing and more); style-bonobo and turn-the-crank are also available. Load only the skills needed for this request. ' + json.dumps(brief)
        except service.StudioError:
            loop_data.extras_temporary.pop('strudel_studio', None)
