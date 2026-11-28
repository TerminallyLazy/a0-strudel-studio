from helpers.extension import Extension


class StopDisabledStudio(Extension):
    def execute(self, data: dict, **kwargs):
        args, values = data['args'], data['kwargs']
        name = values.get('plugin_name', args[0] if args else '')
        enabled = values.get('enabled', args[1] if len(args)>1 else False)
        project = values.get('project_name', args[2] if len(args)>2 else '')
        if name=='strudel_studio' and not enabled:
            from usr.plugins.strudel_studio import hooks
            hooks.disable(project_name=project)
