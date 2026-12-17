const {test}=require('node:test'),a=require('node:assert/strict');
const M=require('../walk-insights.js');
const s={id:1,date:'2026-12-31',time:'11:00',minutes:11,km:1.2,type:'gps',notes:'اختبار'};
test('last seven local dates includes empty days but never future days',()=>{const w=M.last7([s,{...s,date:'2027-01-01',minutes:22},{...s,date:'2027-01-02',minutes:33}],new Date(2027,0,1,19));a.deepEqual(w.map(x=>x.date),['2026-12-26','2026-12-27','2026-12-28','2026-12-29','2026-12-30','2026-12-31','2027-01-01']);a.deepEqual(w.map(x=>x.minutes),[0,0,0,0,0,11,22])});
test('backup merge preserves prior records, rejects collisions and invalid dates',()=>{const old=[s],fresh={...s,id:2};a.deepEqual(M.mergeWalk({sessions:[s,fresh]},old),{sessions:[fresh,s],added:1});a.deepEqual(old,[s]);a.throws(()=>M.mergeWalk({sessions:[{...s,km:9}]},old));a.throws(()=>M.mergeWalk({sessions:[{...fresh,date:'2026-02-30'}]},old));a.throws(()=>M.mergeWalk({sessions:[{...fresh,km:'9'}]},old));});
test('Excel-friendly CSV escapes quotation marks, formulas, commas and line breaks',()=>a.equal(M.toCsv([['عربي','+11','a"b\nc',0]]),'\uFEFF"عربي","\'+11","a""b\nc",0\r\n'));
