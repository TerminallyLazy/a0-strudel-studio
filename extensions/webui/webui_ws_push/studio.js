import { store, sync } from '/plugins/strudel_studio/webui/studio-store.js?v=2';
export default async function(eventType, envelope) {
  if(eventType==='strudel_studio_command' && typeof envelope?.data?.epoch==='string' && envelope.data.epoch===store.session?.epoch) await sync();
}
