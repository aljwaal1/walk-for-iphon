'use strict';
const {test}=require('node:test');
const assert=require('node:assert/strict');
const fs=require('node:fs');
const vm=require('node:vm');
const path=require('node:path');
const root=path.join(__dirname,'..');
const helpers=fs.readFileSync(path.join(root,'walk-insights.js'),'utf8');
const html=fs.readFileSync(path.join(root,'index.html'),'utf8');
const hasState=(ctx,k)=>vm.runInContext('state.'+k,ctx);
const sessions=[{id:10,date:'2026-12-19',minutes:30,km:2,time:'08:00',type:'gps',notes:'first'}];
function boot(storage=new Map([['walking_pwa_v2',JSON.stringify({settings:{goalMinutes:30,goalKm:2},sessions})]])){
 const els=new Map(), el=()=>({classList:{add(){},remove(){},toggle(){}},style:{setProperty(){}},dataset:{},setAttribute(){},replaceChildren(){},append(){}});let fail=false;
 const document={getElementById(id){if(!els.has(id))els.set(id,el());return els.get(id)},addEventListener(){},visibilityState:'visible',querySelectorAll(){return[]},createElement:el};
 for(const id of ['manualMinutes','manualKm','manualNotes']) document.getElementById(id);
 const localStorage={getItem:k=>storage.get(k)??null,setItem(k,v){if(fail)throw Error('quota');storage.set(k,v)},removeItem(k){storage.delete(k)}};
 const ctx=vm.createContext({document,window:{addEventListener(){}},navigator:{},walkReminder:{westernDigits:String,formatHistoryTime:()=> '08:00'},localStorage,structuredClone,confirm:()=>true,setTimeout(){},clearTimeout(){},setInterval(){},clearInterval(){}});
 vm.runInContext(helpers,ctx);
 vm.runInContext([...html.matchAll(/<script>([\s\S]*?)<\/script>/g)].at(-1)[1],ctx);
 return {ctx,els,storage,fail:()=>{fail=true;}};
}
test('a restored snapshot persists across reload and does not discard a newly saved session',()=>{
  const first=boot();
  first.els.get('clearHistory').onclick();
  assert.equal(hasState(first.ctx,'sessions.length'),0);
  const second=boot(first.storage);
  assert.equal(second.els.get('undoHistory').hidden,false);
  Object.assign(second.els.get('manualMinutes'),{value:'10'});
  Object.assign(second.els.get('manualKm'),{value:'1.2'});
  Object.assign(second.els.get('manualNotes'),{value:'new walk'});
  second.els.get('manualForm').onsubmit();
  second.els.get('undoHistory').onclick();
  assert.equal(hasState(second.ctx,'sessions.length'),2);
  assert.equal(hasState(second.ctx,'sessions.some(x=>x.id===10)'),true);
  assert.equal(boot(first.storage).els.get('undoHistory').hidden,true);
});
test('quota failure never wipes visible or persisted history',()=>{
  const r=boot();r.fail();r.els.get('clearHistory').onclick();
  assert.equal(hasState(r.ctx,'sessions.length'),1);
  assert.equal(JSON.parse(r.storage.get('walking_pwa_v2')).sessions.length,1);
});
test('daily attainment uses either enabled target, keeps 0km as duration-only, and does not round early',()=>{
 const {ctx}=boot();
 const check=code=>vm.runInContext('movementTools.goalProgress('+code+')',ctx);
 assert.equal(check('5,2,{goalMinutes:30,goalKm:2}').percent,100);
 assert.equal(check('29.9,8,{goalMinutes:30,goalKm:0}').percent,99);
 assert.equal(check('30,0,{goalMinutes:30,goalKm:0}').percent,100);
 assert.equal(check('0,0.3+0.6,{goalMinutes:30,goalKm:0.9}').percent,100);
});
test('manual settings preserve explicit zero distance',()=>{
 const {ctx,els}=boot();
 els.get('goalKm').value='0';
 els.get('saveSettings').onclick();
 assert.equal(hasState(ctx,'settings.goalKm'),0);
 assert.equal(hasState(ctx,'settings.goalMinutes'),30);
});
test('another tab’s new record is not overwritten by a stale clear',()=>{
 const {ctx,els,storage}=boot();
 const other=JSON.parse(storage.get('walking_pwa_v2'));
 other.sessions.unshift({...other.sessions[0],id:20,notes:'second tab'});
 storage.set('walking_pwa_v2',JSON.stringify(other));
 els.get('clearHistory').onclick();
 assert.equal(hasState(ctx,'sessions.length'),2);
 assert.equal(JSON.parse(storage.get('walking_pwa_v2')).sessions.length,2);
});
test('permanent deletion removes only the recovery snapshot, not subsequent activity',()=>{
 const {ctx,els,storage}=boot();
 els.get('clearHistory').onclick();
 Object.assign(els.get('manualMinutes'),{value:'5'});
 Object.assign(els.get('manualKm'),{value:'0.2'});
 Object.assign(els.get('manualNotes'),{value:'new'});
 els.get('manualForm').onsubmit();
 els.get('purgeHistory').onclick();
 assert.equal(hasState(ctx,'sessions.length'),1);
 assert.equal(hasState(ctx,'sessions[0].notes'),'new');
 assert.deepEqual(JSON.parse(storage.get('walking_pwa_v2')).clearedSessions,[]);
});
