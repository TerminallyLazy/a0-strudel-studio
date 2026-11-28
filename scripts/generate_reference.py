"""Extract help from the exact installed Strudel sources, never a moving website."""
import json
import re
from pathlib import Path

root = Path(__file__).resolve().parents[1]
packages = root / 'frontend/node_modules/@strudel'
entries = {}
for package in ['core', 'mini', 'tonal', 'webaudio', 'draw']:
    manifest = json.loads((packages/package/'package.json').read_text())
    for file in sorted((packages/package).glob('*.mjs')):
        source = file.read_text()
        for match in re.finditer(r'/\*\*([\s\S]*?)\*/\s*([^\n]{0,180})', source):
            doc = re.sub(r'^\s*\* ?', '', match[1], flags=re.M).strip()
            name = re.search(r'@name\s+(\w+)', doc)
            if not name:
                name = re.search(r'(?:export\s+(?:const|function)|function)\s+(\w+)', match[2])
            if not name:
                name = re.search(r"(?:register|createParam|createParams)\(['\"](\w+)", match[2])
            if not name:
                name = re.search(r'Pattern\.prototype\.(\w+)\s*=', match[2])
            if not name:
                continue
            name = name[1]
            if name.startswith('_') or name in entries:
                continue
            description = doc.split('@')[0].strip()
            examples = re.findall(r'@example\s*([\s\S]*?)(?=\n@\w|$)', doc)
            entries[name] = {'name':name, 'description':description[:2500], 'examples':[e.strip()[:2000] for e in examples[:2]],
                             'package':f"@strudel/{package}@{manifest['version']}", 'source':f'{package}/{file.name}',
                             'url':'https://strudel.cc/reference/'}
            synonyms=re.search(r'@synonyms\s+([^\n]+)',doc)
            if synonyms:
                for alias in re.findall(r'\b[a-zA-Z]\w*\b',synonyms[1]):
                    entries.setdefault(alias,{**entries[name],'name':alias,'aliasOf':name})
(root/'webui/reference.json').write_text(json.dumps(sorted(entries.values(), key=lambda x:x['name']),ensure_ascii=False,indent=2)+'\n')
print(f'{len(entries)} version-matched help entries')
