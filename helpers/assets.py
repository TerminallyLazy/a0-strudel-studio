"""Bounded audio import/export. No remote requests or caller-controlled paths."""
import base64
import binascii
import hashlib
import re
import uuid

MAX_ASSET = 12 * 1024 * 1024
MAX_TOTAL = 32 * 1024 * 1024


def validate(item):
    from .service import StudioError
    if not isinstance(item, dict):
        raise StudioError('Invalid audio asset.')
    encoded = item.get('data', '')
    if not isinstance(encoded, str) or len(encoded) > MAX_ASSET * 4 // 3 + 8:
        raise StudioError('Each sample must be smaller than 12 MB.')
    try:
        data = base64.b64decode(encoded, validate=True)
    except (ValueError, binascii.Error):
        raise StudioError('Invalid sample encoding.') from None
    mime = ('audio/wav' if data[:4] == b'RIFF' and data[8:12] == b'WAVE' else
            'audio/ogg' if data[:4] == b'OggS' else
            'audio/flac' if data[:4] == b'fLaC' else
            'audio/mpeg' if data[:3] == b'ID3' or len(data) > 2 and data[0] == 255 and data[1] & 224 == 224 else None)
    if not mime or not 16 <= len(data) <= MAX_ASSET:
        raise StudioError('Use a valid WAV, Ogg, FLAC, or MP3 sample under 12 MB.')
    name = item.get('name')
    if not isinstance(name, str) or not re.fullmatch(r'[a-z][a-z0-9_]{0,63}', name):
        raise StudioError('Sample names use lowercase letters, digits, and underscores, beginning with a letter.')
    source = str(item.get('source') or 'Local upload')[:1000]
    return data, {'id': uuid.uuid4().hex, 'name': name, 'mime': mime, 'size': len(data),
                  'sha256': hashlib.sha256(data).hexdigest(), 'source': source,
                  'license': str(item.get('license') or 'User supplied; permission not independently verified')[:300]}


def prepare(items, existing=()):
    from . import service
    if not isinstance(items, list) or not 1 <= len(items) <= 64:
        raise service.StudioError('Import between 1 and 64 samples.')
    total=sum(a['size'] for a in existing)
    if len(existing)+len(items)>64:
        raise service.StudioError('A piece can contain up to 64 samples.')
    # Bound the whole encoded payload before allocating any decoded audio.
    for item in items:
        encoded=item.get('data') if isinstance(item,dict) else None
        if not isinstance(encoded,str) or len(encoded)>MAX_ASSET*4//3+8:
            raise service.StudioError('Invalid or oversized audio asset.')
        total += len(encoded)//4*3-(2 if encoded.endswith('==') else 1 if encoded.endswith('=') else 0)
        if total>MAX_TOTAL:
            raise service.StudioError('A piece can contain up to 32 MB of audio.')
    entries=[];total=sum(a['size'] for a in existing)
    for item in items:
        data,metadata=validate(item);total+=len(data)
        if total>MAX_TOTAL:
            raise service.StudioError('A piece can contain up to 32 MB of audio.')
        entries.append((data,metadata))
    names = [a['name'] for a in existing] + [meta['name'] for _, meta in entries]
    if len(names) != len(set(names)):
        raise service.StudioError('Sample names must be unique in a piece.')
    return entries


def install(scope, document, items, *, prepared=None):
    from . import service
    existing=document.get('assets',[])
    entries=prepare(items,existing) if prepared is None else prepared
    directory = service.root() / service.ident(scope) / 'assets' / service.ident(document['id'])
    directory.mkdir(parents=True, exist_ok=True)
    for data, meta in entries:
        (directory / meta['id']).write_bytes(data)
    document['assets'] = existing + [meta for _, meta in entries]
    service.persist(scope, document)
    return document


def export(scope, document):
    from . import service
    result = []
    for asset in document.get('assets', []):
        location = service.root() / service.ident(scope) / 'assets' / service.ident(document['id']) / service.ident(asset['id'])
        result.append({**asset, 'data': base64.b64encode(location.read_bytes()).decode('ascii')})
    return result
