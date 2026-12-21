from helpers.extension import Extension
from usr.plugins.strudel_studio.helpers import astra


class StudioAstra(Extension):
    async def execute(self, call_data=None, **kwargs):
        if self.agent and isinstance(call_data, dict):
            astra.attach(self.agent, call_data)
