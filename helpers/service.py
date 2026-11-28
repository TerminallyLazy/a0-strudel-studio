"""Scoped music documents and browser-command receipts. No code is evaluated here."""
from __future__ import annotations

import asyncio
import base64
import hashlib
import json
import os
import re
import secrets
import shutil
import threading
import time
import uuid
from pathlib import Path

MAX_CODE = 256_000
MAX_ASSET = 12 * 1024 * 1024
LEASE_SECONDS = 15
LOCK = threading.RLock()
SESSIONS: dict[str, dict] = {}
ROOT: Path | None = None
STARTER = '''// After hours
setcpm(112/4)

$drums: s("studio_bd*4, [~ studio_hh]*4").gain(.6)
$bass: n("0 ~ 0 3").scale("C2:minor").s("triangle").lpf(600).gain(.45)
$keys: n("<0 2 4 2> [4 6]").scale("C4:minor").s("sine").release(.4).room(.25).gain(.25)
'''


class StudioError(ValueError):
    pass


def root() -> Path:
    if ROOT is not None:
        return ROOT
    from helpers import files
    return Path(files.get_abs_path('usr/strudel_studio'))


def identity(context):
    from helpers import plugins, projects
    if 'strudel_studio' not in plugins.get_enabled_plugins(context.get_agent()):
        raise StudioError('Strudel Studio is disabled for this context.')
    project = projects.get_context_project_name(context) or ''
    return context.id, hashlib.sha256(('project:' + project if project else 'chat:' + context.id).encode()).hexdigest()[:32]


def scope_for_project(project):
    return hashlib.sha256(('project:'+project).encode()).hexdigest()[:32]


def ident(value):
    if not isinstance(value, str) or not re.fullmatch(r'[a-f0-9]{32}', value):
        raise StudioError('Invalid studio identifier.')
    return value


def text(value):
    if not isinstance(value, str) or len(value) > MAX_CODE:
        raise StudioError('Code must be text under 256,000 characters.')
    return value


def digest(value):
    return hashlib.sha256(value.encode()).hexdigest()


def write(path: Path, value):
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_name(path.name + '.' + uuid.uuid4().hex + '.tmp')
    try:
        temporary.write_text(json.dumps(value, ensure_ascii=False), encoding='utf-8')
        os.replace(temporary, path)
    finally:
        temporary.unlink(missing_ok=True)


def path(scope, piece):
    return root() / ident(scope) / 'pieces' / (ident(piece) + '.json')


def load(scope, piece):
    try:
        return json.loads(path(scope, piece).read_text(encoding='utf-8'))
    except FileNotFoundError:
        raise StudioError('Piece not found in this project.') from None


def persist(scope, document):
    document['updated_at'] = time.time()
    document['hash'] = digest(document['code'])
    write(path(scope, document['id']), document)
    return document


def library(scope):
    directory = root() / ident(scope) / 'pieces'
    result = []
    for item in directory.glob('*.json'):
        data = json.loads(item.read_text(encoding='utf-8'))
        result.append({k: data.get(k) for k in ('id', 'title', 'updated_at', 'revision')})
    return sorted(result, key=lambda x: x['updated_at'], reverse=True)[:200]


def create(scope, title='Untitled piece', code=STARTER):
    document = {'schema': 1, 'id': uuid.uuid4().hex, 'title': str(title).strip()[:120] or 'Untitled piece',
                'code': text(code), 'saved_code': text(code), 'revision': 0, 'snapshots': [], 'assets': []}
    return persist(scope, document)


def active(context_id, scope):
    session = SESSIONS.get(context_id)
    if not session or session['scope'] != scope or time.monotonic() - session['seen'] > LEASE_SECONDS:
        raise StudioError('STUDIO_UNAVAILABLE: open Strudel Studio in this chat to control its editor or audio.')
    return session


def authorize(context_id, scope, token):
    session = active(context_id, scope)
    if not secrets.compare_digest(str(token or ''), session['token']):
        raise StudioError('This browser no longer controls the studio. Reopen to reconnect.')
    return session


def connect(context_id, scope, client, piece=None, takeover=False):
    if not isinstance(client, str) or not re.fullmatch(r'[a-f0-9-]{32,36}', client):
        raise StudioError('Invalid browser identity.')
    previous = SESSIONS.get(context_id)
    if previous and time.monotonic() - previous['seen'] <= LEASE_SECONDS:
        if previous['client'] != client and not takeover:
            raise StudioError('This chat already has a studio controller. Close it there or choose Take control.')
        if previous['client'] == client and previous['scope'] == scope and not piece:
            previous['seen'] = time.monotonic()
            return {'session': public_session(previous, include_token=True), 'document': load(scope, previous['piece']), 'pieces': library(scope)}
    pieces = library(scope)
    document = load(scope, piece) if piece else load(scope, pieces[0]['id']) if pieces else create(scope, 'After hours')
    session = {'context': context_id, 'scope': scope, 'client': client, 'piece': document['id'],
               'token': secrets.token_urlsafe(32), 'epoch': uuid.uuid4().hex, 'seen': time.monotonic(),
               'commands': {}, 'state': {}, 'sid': '', 'live_assist': False}
    SESSIONS[context_id] = session
    return {'session': public_session(session, include_token=True), 'document': document, 'pieces': library(scope)}


def public_session(session, include_token=False):
    result = {k: session[k] for k in ('context', 'piece', 'epoch', 'live_assist')}
    if include_token:
        result['token'] = session['token']
    return result


def activate(session, piece, command_id=None):
    """Switch within the existing controller and cancel commands for the old piece."""
    document = load(session['scope'], piece)
    for key, command in session['commands'].items():
        if key != command_id and command['status'] in ('queued', 'delivered'):
            command['status'] = 'cancelled'
    session['piece'] = document['id']
    session['state'] = {}
    session['live_assist'] = False
    return {'session': public_session(session, include_token=True), 'document': document, 'pieces': library(session['scope'])}


def update_state(session, state):
    if not isinstance(state, dict):
        raise StudioError('Studio status must be an object.')
    next_state = {k: state[k] for k in ('revision', 'evaluatedRevision', 'playing', 'unlocked', 'error', 'selection', 'sounds', 'voices', 'recording', 'recordingInfo', 'masterGain', 'visualMode', 'preferences', 'workspace', 'cps', 'capabilities') if k in state}
    # Validate the entire check-in before persisting its draft.
    if len(json.dumps(next_state)) > 60_000:
        raise StudioError('Studio status exceeds its size limit.')
    document = load(session['scope'], session['piece'])
    if 'code' in state:
        code = text(state['code'])
        revision = state.get('revision')
        if not isinstance(revision, int) or isinstance(revision, bool) or revision < document['revision']:
            raise StudioError('REVISION_CONFLICT: the server has a newer draft.')
        if code != document['code'] and revision <= document['revision']:
            raise StudioError('REVISION_CONFLICT: draft revision did not advance.')
        if code != document['code'] or revision != document['revision']:
            document['code'], document['revision'] = code, revision
            persist(session['scope'], document)
    session['state'] = next_state


def tick(context_id, scope, token, state=None, receipts=None):
    session = authorize(context_id, scope, token)
    receipts = [] if receipts is None else receipts
    if not isinstance(receipts, list) or len(receipts) > 30 or any(not isinstance(r, dict) or not isinstance(r.get('id'), str) or len(json.dumps(r)) > 256_000 for r in receipts):
        raise StudioError('Invalid or oversized studio receipts.')
    session['seen'] = time.monotonic()
    if state is not None:
        update_state(session, state)
    now = time.monotonic()
    for receipt in receipts:
        command = session['commands'].get(receipt.get('id'))
        if command and command['status'] in ('queued', 'delivered') and command['epoch'] == session['epoch']:
            if now > command['deadline']:
                command['status'] = 'expired'
                continue
            command['status'] = 'applied' if receipt.get('ok') else 'failed'
            # An acknowledgement cannot supply arbitrary persisted file data.
            command['receipt'] = {k: receipt.get(k) for k in ('ok', 'error', 'result')}
    commands = []
    now = time.monotonic()
    for item in session['commands'].values():
        if item['status'] in ('queued', 'delivered'):
            if now > item['deadline']:
                item['status'] = 'expired'
            else:
                commands.append(item['payload'])
                item['status'] = 'delivered'
    if len(session['commands']) > 100:
        session['commands'] = dict(list(session['commands'].items())[-100:])
    return {'commands': commands, 'epoch': session['epoch'], 'revision': load(scope, session['piece'])['revision']}


def read(context_id, scope, piece=None):
    session = SESSIONS.get(context_id)
    if not piece:
        session = active(context_id, scope)
        piece = session['piece']
    document = load(scope, piece)
    connected = bool(session and session['scope'] == scope and session['piece'] == piece and time.monotonic() - session['seen'] <= LEASE_SECONDS)
    return {**document, 'connected': connected, 'state': session['state'] if connected else {},
            'live_assist': session['live_assist'] if connected else False}


def queue(context_id, scope, action, arguments):
    session = active(context_id, scope)
    document = load(scope, session['piece'])
    if action not in ('apply_patch', 'evaluate', 'stop', 'undo', 'redo', 'voices', 'audition', 'record', 'tempo', 'level', 'scene', 'select', 'open', 'refresh_assets', 'import_samples', 'preferences', 'workspace', 'visual', 'panic', 'download', 'live_assist', 'keep_recording'):
        raise StudioError('Unsupported browser command.')
    if sum(c['status'] in ('queued', 'delivered') for c in session['commands'].values()) >= 12:
        raise StudioError('Studio command queue is full.')
    args = {k: v for k, v in arguments.items() if k in ('revision', 'hash', 'changes', 'operation', 'cycles', 'voice', 'value', 'sound', 'bpm', 'beatsPerCycle', 'snapshot', 'from', 'to', 'url', 'theme', 'fontSize', 'wrap', 'panel', 'query', 'mode', 'format', 'enabled', 'name')}
    if action == 'open':
        args['target'] = load(scope, ident(arguments.get('piece')))['id']
    if action == 'import_samples' and (not isinstance(args.get('url'), str) or len(args['url']) > 2048):
        raise StudioError('Provide an HTTPS sample manifest URL.')
    if action in ('apply_patch', 'evaluate', 'scene', 'select', 'tempo'):
        if args.get('revision') != document['revision']:
            raise StudioError('REVISION_CONFLICT: read the current buffer before editing or evaluating.')
        if args.get('hash') and args['hash'] != document['hash']:
            raise StudioError('REVISION_CONFLICT: content hash changed.')
    if action == 'apply_patch':
        changes = args.get('changes')
        if not isinstance(changes, list) or not 1 <= len(changes) <= 100:
            raise StudioError('changes must contain 1 to 100 replacements.')
        previous_end = 0
        # Offsets are CodeMirror UTF-16 code units, not Python code points.
        length = len(document['code'].encode('utf-16-le')) // 2
        for change in changes:
            if not isinstance(change, dict):
                raise StudioError('Each replacement must be an object with from, to and insert.')
            a, b = change.get('from'), change.get('to')
            if type(a) is not int or type(b) is not int or not previous_end <= a <= b <= length:
                raise StudioError('Changes must be ordered, non-overlapping UTF-16 ranges.')
            text(change.get('insert'))
            previous_end = b
        original=document['code'].encode('utf-16-le')
        parts=[];previous_end=0
        for change in changes:
            parts.extend((original[previous_end*2:change['from']*2],change['insert'].encode('utf-16-le')))
            previous_end=change['to']
        parts.append(original[previous_end*2:])
        try:
            result_code=b''.join(parts).decode('utf-16-le')
        except UnicodeError:
            raise StudioError('A replacement splits a Unicode character.') from None
        text(result_code)
    if action == 'apply_patch':
        snapshot(scope, document, 'Before agent edit')
    if action == 'scene':
        scene = next((s for s in document.get('snapshots', []) if s['id'] == args.get('snapshot')), None)
        if not scene:
            raise StudioError('Snapshot not found.')
        args['code'] = scene['code']
    if action == 'select':
        length = len(document['code'].encode('utf-16-le')) // 2
        a, b = args.get('from'), args.get('to')
        if type(a) is not int or type(b) is not int or not 0 <= a <= b <= length:
            raise StudioError('Selection must be a valid UTF-16 range.')
    command_id = uuid.uuid4().hex
    lifetime = 90 if action == 'import_samples' else 10
    payload = {**args, 'id': command_id, 'action': action, 'epoch': session['epoch'], 'piece': session['piece'], 'live_assist': session['live_assist'], 'expires_at': time.time() + lifetime}
    session['commands'][command_id] = {'status': 'queued', 'payload': payload, 'epoch': session['epoch'], 'deadline': time.monotonic() + lifetime}
    return session, command_id


async def run_command(context_id, scope, action, arguments):
    with LOCK:
        session, command_id = queue(context_id, scope, action, arguments)
        sid = session['sid']
        end = session['commands'][command_id]['deadline'] + 1
    if sid:
        try:
            from helpers.ws_manager import send_data
            await asyncio.wait_for(send_data('strudel_studio_command', {'epoch': session['epoch']}, connection_id=sid), timeout=.5)
        except Exception:
            pass  # Authenticated HTTP tick is the delivery fallback.
    while time.monotonic() < end:
        with LOCK:
            if SESSIONS.get(context_id) is not session:
                raise StudioError('Studio controller changed before acknowledgement.')
            item = session['commands'].get(command_id)
            if item and item['status'] in ('applied', 'failed'):
                return {'command_id': command_id, 'status': item['status'], **item['receipt']}
            if item and item['status'] in ('cancelled', 'expired'):
                return {'command_id': command_id, 'status': item['status'], 'ok': False, 'error': 'Command cancelled or expired; read the current studio before retrying.'}
        await asyncio.sleep(.08)
    with LOCK:
        if SESSIONS.get(context_id) is not session:
            raise StudioError('Studio controller changed before acknowledgement.')
        item=session['commands'].get(command_id)
        if item and item['status'] in ('applied','failed'):
            return {'command_id':command_id,'status':item['status'],**item['receipt']}
        if item and item['status'] in ('queued','delivered'):
            item['status'] = 'expired'
    return {'command_id': command_id, 'status': 'unavailable', 'ok': False,
            'error': 'No browser acknowledgement. Read studio state before retrying; never assume playback or an edit happened.'}


def snapshot(scope, document, title='Snapshot'):
    entry = {'id': uuid.uuid4().hex, 'title': str(title)[:120], 'code': document['code'], 'revision': document['revision'], 'created_at': time.time()}
    document['snapshots'] = (document.get('snapshots', []) + [entry])[-40:]
    persist(scope, document)
    return entry


def document_action(context_id, scope, action, args):
    if action == 'list':
        return {'pieces': library(scope)}
    if action == 'import':
        return import_document(scope, args.get('document'))
    if action == 'create':
        return {'document': create(scope, args.get('title', 'Untitled piece'), args.get('code', STARTER))}
    document = read(context_id, scope, args.get('piece'))
    document.pop('state', None); document.pop('connected', None); document.pop('live_assist', None)
    if action == 'save':
        if args.get('revision') != document['revision']:
            raise StudioError('REVISION_CONFLICT: sync the draft before saving.')
        document['saved_code'] = document['code']
        if 'title' in args:
            document['title'] = str(args['title']).strip()[:120] or 'Untitled piece'
        persist(scope, document)
    elif action == 'snapshot':
        snapshot(scope, document, args.get('title', 'Snapshot'))
    elif action == 'assets':
        from .assets import install
        document = install(scope, document, args.get('assets'))
    elif action == 'duplicate':
        from .assets import export
        return import_document(scope, {**document, 'title': document['title'] + ' copy', 'assets': export(scope, document)})
    elif action == 'export':
        from .assets import export
        document['assets'] = export(scope, document)
    elif action == 'delete':
        if args.get('confirm_title') != document['title'] or args.get('revision') != document['revision']:
            raise StudioError('Deletion requires the exact title and current revision. Export anything you want to keep first.')
        if any(s['scope']==scope and s['piece']==document['id'] and time.monotonic()-s['seen']<=LEASE_SECONDS for s in SESSIONS.values()):
            raise StudioError('Open another piece before deleting this one.')
        path(scope,document['id']).unlink()
        directory=root()/ident(scope)/'assets'/ident(document['id'])
        if directory.exists():
            shutil.rmtree(directory)
        return {'deleted':document['id'],'pieces':library(scope)}
    elif action != 'export':
        raise StudioError('Unknown document action.')
    return {'document': document}


def disable(project_name=''):
    with LOCK:
        if not project_name:
            SESSIONS.clear()
        else:
            scope=scope_for_project(project_name)
            for context in [key for key,value in SESSIONS.items() if value['scope']==scope]:
                SESSIONS.pop(context,None)


def import_document(scope, incoming):
    if not isinstance(incoming, dict) or incoming.get('schema') != 1:
        raise StudioError('Unsupported project format or version.')
    code = text(incoming.get('code'))
    saved_code = text(incoming.get('saved_code', code))
    snapshots = incoming.get('snapshots', [])
    if not isinstance(snapshots, list) or len(snapshots) > 40:
        raise StudioError('A project can contain up to 40 snapshots.')
    clean = []
    for scene in snapshots:
        if not isinstance(scene, dict):
            raise StudioError('Invalid snapshot.')
        clean.append({'id': uuid.uuid4().hex, 'title': str(scene.get('title', 'Snapshot'))[:120],
                      'code': text(scene.get('code')), 'revision': 0, 'created_at': time.time()})
    # Validate every asset before creating a document; an invalid import changes nothing.
    from .assets import prepare, install
    items = incoming.get('assets', [])
    if not isinstance(items, list) or len(items) > 64:
        raise StudioError('A project can contain up to 64 samples.')
    checked = prepare(items) if items else []
    document = create(scope, incoming.get('title', 'Imported piece'), code)
    document['saved_code'], document['snapshots'] = saved_code, clean
    if items:
        install(scope, document, items, prepared=checked)
    persist(scope, document)
    return {'document': document}
