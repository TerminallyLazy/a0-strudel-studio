export const starters = [
  {title:'After hours',code:'// After hours\nsetcpm(112/4)\n\n$drums: s("studio_bd*4, [~ studio_hh]*4").gain(.6)\n$bass: n("0 ~ 0 3").scale("C2:minor").s("triangle").lpf(600).gain(.45)\n$keys: n("<0 2 4 2> [4 6]").scale("C4:minor").s("sine").release(.4).room(.25).gain(.25)\n'},
  {title:'Glass garden',code:'// Glass garden\nsetcpm(84/4)\n\n$glass: n("0 2 [4 6] 2").scale("D4:minor").s("sine").decay(.3).sustain(0).room(.55).gain(.3)\n$ground: n("<0 3 5 2>").scale("D2:minor").s("triangle").attack(.2).release(1).gain(.25)\n'},
  {title:'Pocket machine',code:'// Pocket machine\nsetcpm(128/4)\n\n$kick: s("studio_bd*4").gain(.7)\n$snare: s("~ studio_sd ~ studio_sd").gain(.45)\n$hat: s("studio_hh*8").gain(".3 .15")\n$bass: n("0 ~ 0 [3 5]").scale("F1:minor").s("sawtooth").lpf(400).decay(.12).sustain(0).gain(.25)\n'}
];
export const snippets = [
  {title:'Four on the floor',code:'s("studio_bd*4, [~ studio_hh]*4").gain(.5)'},
  {title:'Scale-degree motif',code:'n("0 2 [4 6] 2").scale("C4:minor").s("triangle").gain(.3)'},
  {title:'Filter motion',code:'.lpf(sine.range(250,1800).slow(8))'},
  {title:'Occasional variation',code:'.sometimes(x => x.fast(2))'},
  {title:'Soft space',code:'.room(.35).delay(.2).gain(.3)'}
];
const LIMIT=12*1024*1024;
export function asAsset(file,name,source='Local upload') {
  if(file.size>LIMIT)throw Error('Each sample must be smaller than 12 MB');
  return new Promise((resolve,reject)=>{const reader=new FileReader();reader.onload=()=>resolve({name,data:String(reader.result).split(',')[1],source});reader.onerror=()=>reject(Error('Could not read the sample'));reader.readAsDataURL(file);});
}
function publicHttps(value,base) {
  const u=new URL(value,base);const h=u.hostname.toLowerCase().replace(/^\[|\]$/g,'');
  if(u.protocol!=='https:'||u.username||u.password||h==='localhost'||h.endsWith('.localhost')||h.endsWith('.local')||!h.includes('.')||/^\d+\.\d+\.\d+\.\d+$/.test(h)||h.includes(':'))throw Error('Use a public HTTPS URL without credentials or an IP address');
  return u.href;
}
async function boundedFetch(url,limit,deadline=Date.now()+20000) {
  if(Date.now()>=deadline)throw Error('Sample bank import timed out');
  const controller=new AbortController(),timer=setTimeout(()=>controller.abort(),Math.min(20000,deadline-Date.now()));
  try {
    const r=await fetch(url,{credentials:'omit',redirect:'error',referrerPolicy:'no-referrer',signal:controller.signal});
    if(!r.ok)throw Error(`Download failed (${r.status})`);
    const reader=r.body.getReader();let size=0;const chunks=[];
    while(true){const {done,value}=await reader.read();if(done)break;size+=value.length;if(size>limit){await reader.cancel();throw Error('Download exceeds the sample import limit');}chunks.push(value);}
    return new Blob(chunks);
  }finally{clearTimeout(timer);}
}
export async function importManifest(address) {
  const deadline=Date.now()+60000;
  const url=publicHttps(address);const blob=await boundedFetch(url,256000,deadline);const manifest=JSON.parse(await blob.text());
  if(!manifest||Array.isArray(manifest)||typeof manifest!=='object')throw Error('Expected a Strudel sample manifest object');
  const base=manifest._base?publicHttps(manifest._base,url):url;
  const items=[];let total=0;
  for(const [bank,paths] of Object.entries(manifest)){
    if(bank.startsWith('_'))continue;
    if(!/^[a-z][a-z0-9_]{0,48}$/.test(bank))throw Error('Manifest contains an invalid sample name');
    const list=typeof paths==='string'?[paths]:paths;
    if(!Array.isArray(list)||!list.every(p=>typeof p==='string'))throw Error('Each bank must contain sample paths');
    for(let i=0;i<list.length;i++){
      if(items.length>=32)throw Error('Import at most 32 files per manifest');
      const source=publicHttps(list[i],base);const sample=await boundedFetch(source,LIMIT,deadline);total+=sample.size;
      if(total>32*1024*1024)throw Error('A manifest may contain up to 32 MB of audio');
      items.push(await asAsset(sample,list.length>1?`${bank}_${i}`:bank,source));
    }
  }
  if(!items.length)throw Error('The manifest contains no samples');
  return items;
}
