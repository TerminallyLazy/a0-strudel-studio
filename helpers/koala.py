"""Optional sample exchange through A0's existing, permission-gated host provider.

This module never launches apps, grants permissions, or runs host shell commands.
Koala UI work belongs to the standard computer_use_remote tool and its skills.
"""
import base64
import io
import uuid
from pathlib import PurePosixPath

from . import assets, service


def relative_path(value):
    if not isinstance(value, str) or not value or len(value) > 1000 or '\\' in value or '\0' in value:
        raise service.StudioError('Choose a relative audio path inside the connected host folder.')
    path = PurePosixPath(value)
    if path.is_absolute() or '..' in path.parts or value.startswith('~') or ':' in value:
        raise service.StudioError('The audio path must stay inside the connected host folder.')
    if path.suffix.lower() not in ('.wav', '.mp3', '.ogg', '.flac'):
        raise service.StudioError('Choose a WAV, MP3, Ogg or FLAC audio file.')
    return path.as_posix()


def connection(context, writing=False):
    from helpers import plugins
    if '_a0_connector' not in plugins.get_enabled_plugins(context.get_agent()):
        raise service.StudioError('Koala exchange requires the enabled A0 Connector and a connected host.')
    try:
        from plugins._a0_connector.helpers import ws_runtime
        from plugins._a0_connector.helpers.file_browser import Provider, HostFiles
    except ImportError:
        raise service.StudioError('This Agent Zero version does not provide host file exchange.') from None
    sid = ws_runtime.select_remote_file_target_sid(context.id, require_writes=writing)
    candidates = [item for item in Provider().connections().values() if item['_sid'] == sid]
    if len(candidates) != 1:
        raise service.StudioError('Connect one host folder with file access in A0 Launcher or CLI. No host settings were changed.')
    item = candidates[0]
    if not item['permissions']['upload' if writing else 'download']:
        raise service.StudioError('The connected host has not enabled the required file access.')
    return HostFiles(item), item


def send(context, scope, arguments):
    with service.LOCK:
        document = service.read(context.id, scope, arguments.get('piece'))
        asset = next((a for a in document['assets'] if arguments.get('asset') in (a['id'], a['name'])), None)
        if not asset:
            raise service.StudioError('Choose an imported sample by asset ID or name. Keep a recording as a sample first.')
        source = service.root()/service.ident(scope)/'assets'/service.ident(document['id'])/service.ident(asset['id'])
    host, item = connection(context, writing=True)
    directory = 'Strudel Studio'
    try:
        host.mkdir(directory)
    except ValueError:
        existing = host.stat(directory)
        if not existing.get('is_dir') or existing.get('is_link'):
            raise service.StudioError('The Strudel Studio exchange path must be a real directory.') from None
    extension = {'audio/wav':'.wav','audio/ogg':'.ogg','audio/flac':'.flac','audio/mpeg':'.mp3'}[asset['mime']]
    relative = f'{directory}/{asset["name"]}-{uuid.uuid4().hex[:12]}{extension}'
    with source.open('rb') as content:
        digest = host.write(relative, content, expected=None)
    if digest != asset['sha256']:
        raise service.StudioError('The host transfer hash did not match the sample. Do not import it into Koala.')
    separator = '\\' if '\\' in item['root_path'] else '/'
    return {'ok':True, 'transferred':True, 'imported_into_koala':False,
            'relative_path':relative, 'host_path':item['root_path'].rstrip('/\\')+separator+relative.replace('/',separator),
            'sha256':digest, 'bytes':asset['size'],
            'next':'Load koala-sampler and use computer_use_remote to inspect Koala and import this file into a confirmed empty pad.'}


def receive(context, scope, arguments):
    relative = relative_path(arguments.get('path'))
    with service.LOCK:
        document = service.read(context.id, scope)
        piece = document['id']
    host, _ = connection(context)
    content = io.BytesIO()
    digest = host.read(relative, content, assets.MAX_ASSET)
    encoded = {'name':arguments.get('name'), 'data':base64.b64encode(content.getvalue()).decode(),
               'source':'Koala export: '+PurePosixPath(relative).name, 'license':arguments.get('license')}
    _, metadata = assets.validate(encoded)
    if digest != metadata['sha256']:
        raise service.StudioError('The host audio changed during transfer. Select the export again.')
    with service.LOCK:
        if service.active(context.id, scope)['piece'] != piece:
            raise service.StudioError('The active piece changed during import. Read the studio and retry intentionally.')
        document = service.document_action(context.id, scope, 'assets', {'piece':piece,'assets':[encoded]})['document']
    return {'ok':True, 'assets':document['assets'], 'imported':metadata['name'], 'sha256':digest}
