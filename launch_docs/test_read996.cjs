// Optional developer check: node launch_docs/test_read996.cjs
const fs = require('node:fs');
const path = require('node:path');
const vm = require('node:vm');
const assert = require('node:assert/strict');
const {test} = require('node:test');
const source = fs.readFileSync(path.join(__dirname,'../library/static/library/recovery72.js'),'utf8');
function setup(fetch) {
  const ctx = {window:{}, fetch, AbortController, DOMException, TypeError, setTimeout, clearTimeout};
  vm.runInNewContext(source, ctx);
  return ctx.window.csBoundedRead;
}
const stall = signal => new Promise((resolve,reject)=>{
  if(signal.aborted) reject(new DOMException('Aborted','AbortError'));
  else signal.addEventListener('abort',()=>reject(new DOMException('Aborted','AbortError')),{once:true});
});
test('returns parsed content on success', async()=>{
  const read=setup(async()=>({json:async()=>({ok:true})}));
  assert.deepEqual(await read('/search',{},r=>r.json(),50,false),{ok:true});
});
test('bounds a stalled fetch',async()=>{
  const read=setup((url,opts)=>stall(opts.signal));
  await assert.rejects(read('/search',{},r=>r.json(),15,false),{name:'TimeoutError'});
});
test('deadline covers response body',async()=>{
  const read=setup(async(url,opts)=>({json:()=>stall(opts.signal)}));
  await assert.rejects(read('/search',{},r=>r.json(),15,false),{name:'TimeoutError'});
});
test('outer cancellation is not a timeout',async()=>{
  const read=setup((url,opts)=>stall(opts.signal));
  const outer=new AbortController();
  const pending=read('/search',{signal:outer.signal},r=>r.json(),200,false);
  outer.abort(); await assert.rejects(pending,{name:'AbortError'});
});
test('already cancelled request never reaches fetch',async()=>{
  let calls=0; const read=setup(async()=>{calls++;}); const outer=new AbortController(); outer.abort();
  await assert.rejects(read('/search',{signal:outer.signal},r=>r.json(),50,false),{name:'AbortError'});
  assert.equal(calls,0);
});
test('suggestion fetch does not retry',async()=>{
  let calls=0; const read=setup(async()=>{calls++;throw new TypeError('offline');});
  await assert.rejects(read('/search',{},r=>r.json(),50,false),{name:'TypeError'});
  assert.equal(calls,1);
});
