import { store } from '/plugins/strudel_studio/webui/studio-store.js?v=2';
export default function(surfaces) {
  surfaces.registerSurface({ id:'strudel_studio', title:'Strudel Studio', icon:'piano', image:'/plugins/strudel_studio/webui/logo.svg', order:35,
    modalPath:'/plugins/strudel_studio/webui/main.html',
    async open() { const element=document.querySelector('.strudel-studio');if(element)await store.mount(element); }, async close() { await store.cleanup(null,true); },
    canClose() { return !store.recording; }
  });
}
