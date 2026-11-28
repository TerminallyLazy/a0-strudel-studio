import json
import base64
import asyncio
from pathlib import Path
from helpers.tool import Tool, Response
from usr.plugins.strudel_studio.helpers import service


class StrudelStudio(Tool):
    async def execute(self, action='status', **kwargs):
        try:
            context_id, scope = service.identity(self.agent.context)
            if action in ('koala_send', 'koala_import'):
                from usr.plugins.strudel_studio.helpers import koala
                function = koala.send if action == 'koala_send' else koala.receive
                result = await asyncio.to_thread(function, self.agent.context, scope, kwargs)
                if action == 'koala_import':
                    result['browser'] = await service.run_command(context_id,scope,'refresh_assets',{})
            elif action == 'help':
                entries=json.loads((Path(__file__).resolve().parents[1]/'webui/reference.json').read_text())
                query=str(kwargs.get('query','')).lower()
                matches=[x for x in entries if query in x['name'].lower() or query in x['description'].lower()]
                matches.sort(key=lambda x: (x['name'].lower()!=query, not x['name'].lower().startswith(query), x['name']))
                result={'entries':matches[:8], 'reference':'https://strudel.cc/reference/', 'note':'Installed-version help. External sample examples require importing their audio through Sounds.'}
            elif action == 'restore':
                with service.LOCK:
                    document=service.read(context_id,scope)
                    scene=next((s for s in document['snapshots'] if s['id']==kwargs.get('snapshot')),None)
                    if not scene:raise service.StudioError('Snapshot not found')
                result=await service.run_command(context_id,scope,'apply_patch',{'revision':kwargs.get('revision'),'changes':[{'from':0,'to':len(document['code'].encode('utf-16-le'))//2,'insert':scene['code']}]})
            elif action in ('status', 'read', 'sounds'):
                with service.LOCK:
                    result = service.read(context_id, scope, kwargs.get('piece'))
                if action == 'status':
                    result = {k: result[k] for k in ('id', 'title', 'revision', 'hash', 'connected', 'state', 'live_assist')}
                if action == 'sounds':
                    result = {'sounds': result['state'].get('sounds', []), 'connected': result['connected']}
                elif action == 'read':
                    result['snapshots'] = [{k:v for k,v in item.items() if k!='code'} for item in result['snapshots']]
            elif action == 'export':
                with service.LOCK:
                    document=service.document_action(context_id,scope,'export',kwargs)['document']
                    destination=service.root()/service.ident(scope)/'exports'/(document['id']+'.strudel.json')
                    service.write(destination,{'format':'strudel-studio','version':1,'document':document})
                    result={'ok':True,'path':str(destination),'bytes':destination.stat().st_size,'revision':document['revision'],'assets':len(document['assets'])}
            elif action == 'import_project':
                # Explicit agent file import; the isolated browser never receives filesystem access.
                source=Path(str(kwargs.get('path',''))).expanduser()
                if not source.is_absolute() or source.suffix.lower() not in ('.strudel','.txt','.js','.json') or source.stat().st_size>48*1024*1024:
                    raise service.StudioError('Use an absolute path to a code/project file under 48 MB.')
                with source.open('rb') as stream:raw=stream.read(48*1024*1024+1)
                if len(raw)>48*1024*1024:
                    raise service.StudioError('Project file changed or exceeded 48 MB.')
                content=raw.decode('utf-8')
                if source.suffix.lower()=='.json':
                    parsed=json.loads(content)
                    if not isinstance(parsed,dict):
                        raise service.StudioError('Use a Strudel Studio project object.')
                    incoming=parsed.get('document')
                else:
                    incoming={'schema':1,'title':source.stem,'code':content}
                with service.LOCK:
                    result=service.import_document(scope,incoming)
                if kwargs.get('open',True):
                    result['browser']=await service.run_command(context_id,scope,'open',{'piece':result['document']['id']})
            elif action == 'import_samples' and 'files' in kwargs:
                items=kwargs['files']
                if not isinstance(items,list) or not 1<=len(items)<=64:
                    raise service.StudioError('Provide 1–64 explicitly selected audio files.')
                with service.LOCK:
                    document=service.read(context_id,scope)
                    piece,existing=document['id'],document['assets']
                if len(existing)+len(items)>64:
                    raise service.StudioError('A piece can contain up to 64 samples.')
                total=sum(a['size'] for a in existing);selected=[]
                for item in items:
                    if not isinstance(item,dict):
                        raise service.StudioError('Each audio file needs a path and sample name.')
                    source=Path(str(item.get('path',''))).expanduser()
                    if not source.is_absolute() or source.suffix.lower() not in ('.wav','.mp3','.ogg','.flac') or source.stat().st_size>12*1024*1024:
                        raise service.StudioError('Use absolute paths to WAV, MP3, Ogg or FLAC files under 12 MB.')
                    total+=source.stat().st_size
                    if total>32*1024*1024:
                        raise service.StudioError('A piece can contain up to 32 MB of audio.')
                    selected.append((source,item))
                assets=[];total=sum(a['size'] for a in existing)
                for source,item in selected:
                    with source.open('rb') as stream:content=stream.read(12*1024*1024+1)
                    total+=len(content)
                    if len(content)>12*1024*1024 or total>32*1024*1024:
                        raise service.StudioError('Audio changed during import or exceeded the size limit.')
                    assets.append({'name':item.get('name'), 'data':base64.b64encode(content).decode(), 'source':item.get('source',source.name), 'license':item.get('license')})
                with service.LOCK:
                    if service.active(context_id,scope)['piece']!=piece:
                        raise service.StudioError('The active piece changed during import. Read the studio and retry intentionally.')
                    result=service.document_action(context_id,scope,'assets',{'piece':piece,'assets':assets})
                result={'assets':result['document']['assets'],'browser':await service.run_command(context_id,scope,'refresh_assets',{})}
            elif action in ('list', 'create', 'save', 'snapshot', 'duplicate', 'delete'):
                with service.LOCK:
                    result = service.document_action(context_id, scope, action, kwargs)
                if action in ('create','duplicate') and kwargs.get('open',True):
                    result['browser']=await service.run_command(context_id,scope,'open',{'piece':result['document']['id']})
            else:
                result = await service.run_command(context_id, scope, action, kwargs)
        except (service.StudioError, ValueError, TypeError, OSError) as error:
            result = {'ok': False, 'error': str(error)}
        return Response(message=json.dumps(result, ensure_ascii=False), break_loop=False)
