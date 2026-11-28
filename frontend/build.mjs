import { build } from 'esbuild';
import { mkdir, writeFile } from 'node:fs/promises';
import { fileURLToPath } from 'node:url';
import { dirname, resolve } from 'node:path';
const directory=dirname(fileURLToPath(import.meta.url));
const alias={
  'superdough':resolve(directory,'node_modules/superdough/index.mjs'),
  '@kabelsalat/web':resolve(directory,'kabel-unavailable.js'),
  '@kabelsalat/lib/src/ugens.js':resolve(directory,'kabel-ugens-unavailable.js'),
};
const worklet=await build({absWorkingDir:directory,entryPoints:['node_modules/superdough/worklets.mjs'],bundle:true,write:false,metafile:true,format:'iife',target:['chrome110','safari17'],minify:true,legalComments:'eof',alias});
const workletUrl='data:text/javascript;base64,'+Buffer.from(worklet.outputFiles[0].contents).toString('base64');
const audioWorkletPlugin={name:'owned-audio-worklet',setup(builder){
  builder.onResolve({filter:/worklets\.mjs\?audioworklet$/},()=>({path:'superdough-worklet',namespace:'studio-worklet'}));
  builder.onLoad({filter:/.*/,namespace:'studio-worklet'},()=>({contents:`export default ${JSON.stringify(workletUrl)}`,loader:'js'}));
}};
await mkdir('../webui/dist', { recursive: true });
const result=await build({absWorkingDir:directory,alias,plugins:[audioWorkletPlugin], entryPoints: ['runtime.js'], outfile: '../webui/dist/runtime.js', bundle: true, metafile:true,
  format: 'iife', target: ['chrome110', 'safari17'], minify: true, legalComments: 'eof',
  define: { 'process.env.NODE_ENV': '"production"' }, loader: { '.wasm': 'dataurl' } });
await writeFile('../webui/dist/build-meta.json',JSON.stringify(result.metafile,null,2)+'\n');
await writeFile('../webui/dist/worklet-build-meta.json',JSON.stringify(worklet.metafile,null,2)+'\n');
