"""Inventory bundled dependencies and include their exact installed source/licensing."""
import gzip
import hashlib
import io
import json
import tarfile
from pathlib import Path

root = Path(__file__).resolve().parents[1]
frontend = root / 'frontend'
meta = json.loads((root / 'webui/dist/build-meta.json').read_text())
worklet_meta=json.loads((root/'webui/dist/worklet-build-meta.json').read_text())
lock = json.loads((frontend / 'package-lock.json').read_text())
packages = {}
for source in set(meta['inputs']) | set(worklet_meta['inputs']):
    if not source.startswith('node_modules/'):
        continue
    path = frontend / source
    directory = path.parent
    while directory != frontend and not (directory / 'package.json').exists():
        directory = directory.parent
    manifest = json.loads((directory / 'package.json').read_text())
    packages[directory] = manifest

inventory = []
archive_bytes = io.BytesIO()
with tarfile.open(fileobj=archive_bytes, mode='w') as archive:
    for directory, manifest in sorted(packages.items()):
        relative = directory.relative_to(frontend).as_posix()
        licenses = []
        for file in sorted(directory.rglob('*')):
            suffix = file.relative_to(directory)
            if not file.is_file() or file.is_symlink() or 'node_modules' in suffix.parts or '.git' in suffix.parts:
                continue
            # Our build uses SuperDough source and rebuilds its worklet. Its unused
            # upstream dist embeds the excluded KabelSalat/NoiseCraft component.
            if manifest['name']=='superdough' and suffix.parts[0]=='dist':
                continue
            if file.name.lower().startswith(('license', 'copying', 'notice')):
                licenses.append(suffix.as_posix())
            data = file.read_bytes()
            info = tarfile.TarInfo('sources/' + relative.removeprefix('node_modules/') + '/' + suffix.as_posix())
            info.size = len(data)
            info.mode = 0o644
            info.mtime = 0
            archive.addfile(info, io.BytesIO(data))
        entry = lock['packages'].get(relative, {})
        supplements={'@tonaljs/progression':'tonal-progression-MIT.txt','@replit/codemirror-vscode-keymap':'replit-keymap-MIT.txt','chord-voicings':'chord-voicings-ISC.txt'}
        if not licenses and manifest['name'] in supplements:
            licenses.append('See distribution licenses/'+supplements[manifest['name']])
        inventory.append({'name': manifest['name'], 'version': manifest['version'],
                          'license': manifest.get('license', 'SEE INCLUDED LICENSE'),
                          'source': entry.get('resolved', manifest.get('repository', '')),
                          'integrity': entry.get('integrity', ''), 'license_files': licenses,
                          **({'source_exclusions':['dist/'],'build':'Rebuilt from included source by frontend/build.mjs; KabelSalat UGEN imports replaced by an empty module.'} if manifest['name']=='superdough' else {})})

(root / 'vendor').mkdir(exist_ok=True)
output = root / 'vendor/bundled-dependency-sources.tar.gz'
with output.open('wb') as raw:
    with gzip.GzipFile(fileobj=raw, mode='wb', mtime=0, filename='') as compressed:
        compressed.write(archive_bytes.getvalue())
(root / 'THIRD_PARTY_INVENTORY.json').write_text(json.dumps(inventory, indent=2) + '\n')
notice = '''Bundled dependencies

The exact source and license files for every package included by the frontend
build are in vendor/bundled-dependency-sources.tar.gz. No user data is included.
THIRD_PARTY_INVENTORY.json records versions, original package URLs, integrity
hashes and included license paths. frontend/package-lock.json pins the build.
The generated runtime preserves legal comments from dependencies.

SuperDough is rebuilt from its original source with the optional KabelSalat UGEN
module excluded. Its unused prebuilt dist is omitted from the source archive.
The core REPL's KabelSalat adapter is replaced by a clear unsupported-feature
error. No @kabelsalat package or NoiseCraft-derived worklet is distributed.
See docs/dependency-scope.md for the upstream notice and build decisions.

Strudel / SuperDough: AGPL-3.0-or-later, copyright their contributors.
CodeMirror / Lezer: MIT, copyright their respective authors and contributors.
Other licenses are retained in the source archive and inventory.

Toaster Strudel skill adaptations: GPL-3.0-only. See skills/ATTRIBUTION.md,
skills/strudel-studio/references/coverage.md and licenses/toaster-strudel-GPL-3.0.txt.
Studio-specific guidance and original synthesized drum samples: AGPL-3.0-or-later.

Dependency source archive SHA-256: ''' + hashlib.sha256(output.read_bytes()).hexdigest() + '\n'
(root / 'THIRD_PARTY_NOTICES').write_text(notice)
print(f'{len(inventory)} bundled packages; source archive {output.stat().st_size:,} bytes')
