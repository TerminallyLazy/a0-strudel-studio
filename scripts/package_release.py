"""Create a clean install ZIP and standalone source tree; never publish or commit."""
import argparse
import hashlib
import json
import shutil
import zipfile
from pathlib import Path

parser=argparse.ArgumentParser()
parser.add_argument('destination', type=Path)
args=parser.parse_args()
root=Path(__file__).resolve().parents[1]
destination=args.destination.resolve()
if destination.is_relative_to(root):
    raise SystemExit('Choose an output directory outside the plugin source.')
destination.mkdir(parents=True,exist_ok=True)
source=destination/'strudel_studio'
if source.exists():
    raise SystemExit('Standalone output already exists; choose a new destination.')
source.mkdir()
included=[]
for file in sorted(root.rglob('*')):
    relative=file.relative_to(root)
    if not file.is_file() or file.is_symlink() or any(p in ('node_modules','__pycache__','.git') for p in relative.parts):
        continue
    if file.suffix=='.pyc' or file.name=='.DS_Store' or file.name.startswith('.toggle'):
        continue
    target=source/relative
    target.parent.mkdir(parents=True,exist_ok=True)
    shutil.copyfile(file,target)
    included.append(relative)
archive=destination/'strudel_studio-0.1.0.zip'
with zipfile.ZipFile(archive,'w',zipfile.ZIP_DEFLATED,compresslevel=9) as zipped:
    for relative in included:
        info=zipfile.ZipInfo(relative.as_posix(),date_time=(2026,11,28,0,0,0))
        info.compress_type=zipfile.ZIP_DEFLATED
        info.external_attr=0o100644<<16
        zipped.writestr(info,(source/relative).read_bytes())
receipt={'file':archive.name,'bytes':archive.stat().st_size,'sha256':hashlib.sha256(archive.read_bytes()).hexdigest(),'files':len(included)}
(destination/'package-receipt.json').write_text(json.dumps(receipt,indent=2)+'\n')
print(json.dumps(receipt))
