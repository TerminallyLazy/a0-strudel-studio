"""Lifecycle ownership. Music survives plugin updates and removal."""
from pathlib import Path
from helpers import files


def install(**kwargs):
    root = Path(files.get_abs_path('usr/strudel_studio'))
    root.mkdir(parents=True, exist_ok=True)
    return {'ready': True, 'data': str(root), 'browser_bundle': 'included'}


def disable(**kwargs):
    from usr.plugins.strudel_studio.helpers import service
    service.disable(project_name=kwargs.get('project_name',''))


def pre_update(**kwargs):
    disable()


def uninstall(**kwargs):
    disable()
    return {'preserved': 'usr/strudel_studio'}
