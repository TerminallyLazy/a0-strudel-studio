import { parse } from 'acorn';

// Inspect syntax only. Never evaluate music to discover its tempo.
export function inspectTempo(code) {
  try {
    const ast=parse(code,{ecmaVersion:'latest',sourceType:'module',allowAwaitOutsideFunction:true});
    const calls=[];
    const visit=node=>{if(!node||typeof node!=='object')return;if(node.type==='CallExpression'&&node.callee.type==='Identifier'&&['setcpm','setcps'].includes(node.callee.name))calls.push(node);for(const value of Object.values(node)){if(Array.isArray(value))value.forEach(visit);else if(value&&typeof value==='object')visit(value);}};
    visit(ast);
    if(!calls.length)return {editable:true,cpm:null};
    const call=calls[0];
    const literal=n=>n?.type==='Literal'&&typeof n.value==='number'?n.value:n?.type==='BinaryExpression'&&n.operator==='/'?literal(n.left)/literal(n.right):NaN;
    const value=literal(call.arguments[0]);
    if(calls.length!==1||!ast.body.some(n=>n.type==='ExpressionStatement'&&n.expression===call)||call.arguments.length!==1||!(value>0&&Number.isFinite(value)))return {editable:false,cpm:null,reason:'Edit dynamic tempo in code'};
    return {editable:true,cpm:value*(call.callee.name==='setcps'?60:1),from:call.start,to:call.end};
  }catch{return {editable:false,cpm:null,reason:'Fix the code before changing tempo'};}
}

export function tempoChange(code,bpm,beatsPerCycle) {
  if(!(Number.isFinite(bpm)&&bpm>=20&&bpm<=300&&Number.isInteger(beatsPerCycle)&&beatsPerCycle>=1&&beatsPerCycle<=16))throw Error('Tempo must be 20–300 BPM and 1–16 beats per cycle');
  const info=inspectTempo(code);if(!info.editable)throw Error(info.reason);
  const insert=`setcpm(${bpm}/${beatsPerCycle})`;
  return info.from==null?{from:0,insert:insert+'\n'}:{from:info.from,to:info.to,insert};
}
