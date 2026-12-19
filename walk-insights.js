(function(root){
 'use strict';
  function toCsv(rows){
    const cell=value=>{
      if(typeof value==='number'&&Number.isFinite(value))return String(value);
      const s=String(value??'');
      const safe=/^[\s\uFEFF]*[=+@-]|^[\t\r\n]/.test(s)?"'"+s:s;
      return '"'+safe.replace(/"/g,'""')+'"';
    };
    return '\uFEFF'+rows.map(row=>row.map(cell).join(',')).join('\r\n')+'\r\n';
  }
  function downloadCsv(rows,filename){
    const url=URL.createObjectURL(new Blob([toCsv(rows)],{type:'text/csv;charset=utf-8'}));
    const link=document.createElement('a');link.href=url;link.download=filename;
    document.body.append(link);
    try{link.click()}finally{link.remove();setTimeout(()=>URL.revokeObjectURL(url),30000)}
  }
  function dateKey(d){
    return [d.getFullYear(),String(d.getMonth()+1).padStart(2,'0'),String(d.getDate()).padStart(2,'0')].join('-');
  }
  function last7(sessions,now=new Date()){
    const dates=new Map(Array.from({length:7},(_,i)=>{
      const date=dateKey(new Date(now.getFullYear(),now.getMonth(),now.getDate()-6+i,12));
      return [date,{date,minutes:0,km:0}];
    }));
    for(const s of sessions){const d=dates.get(s.date);if(d){if(Number.isFinite(s.minutes)&&s.minutes>=0)d.minutes+=s.minutes;if(Number.isFinite(s.km)&&s.km>=0)d.km+=s.km;}}
    return [...dates.values()];
  }
  function normalSession(s){
    if(!s||typeof s!=='object'||!Number.isSafeInteger(s.id)||s.id<=0||typeof s.date!=='string'||!/^\d{4}-\d{2}-\d{2}$/.test(s.date)||typeof s.time!=='string'||s.time.length>40||![s.minutes,s.km].every(Number.isFinite)||s.minutes<1||s.minutes>43200||s.km<0||s.km>10000||!['gps','manual','time'].includes(s.type)||(s.notes!=null&&(typeof s.notes!=='string'||s.notes.length>10000)))throw Error('Invalid session');
    const [y,m,d]=s.date.split('-').map(Number);
    if(dateKey(new Date(y,m-1,d,12))!==s.date)throw Error('Invalid date');
    return {id:s.id,date:s.date,time:s.time,minutes:s.minutes,km:s.km,type:s.type,notes:s.notes??''};
  }
  function mergeWalk(input,current){
    if(!input||!Array.isArray(input.sessions)||input.sessions.length>10000)throw Error('Invalid backup');
    const byId=new Map(current.map(s=>[s.id,s]));
    for(const value of input.sessions){
      const s=normalSession(value),existing=byId.get(s.id);
      if(existing){
        if(JSON.stringify(normalSession(existing))!==JSON.stringify(s))throw Error('Conflicting session');
      }else byId.set(s.id,s);
    }
    if(byId.size>10000)throw Error('Too many sessions');
    const added=byId.size-current.length;
    return {sessions:added?[...byId.values()].sort((a,b)=>b.id-a.id):current,added};
  }
 function goalProgress(minutes,km,settings={}){
   const m=Number(settings.goalMinutes),d=Number(settings.goalKm ?? 2);
   const targetMinutes=Number.isFinite(m)&&m>0?m:30;
   const targetKm=Number.isFinite(d)&&d>=0?d:2;
   const safe=n=>Number.isFinite(n)?Math.max(0,n):0;
   const ratio=Math.max(safe(minutes)/targetMinutes,targetKm>0?safe(km)/targetKm:0);
   return {percent:ratio>=1-1e-10?100:Math.max(0,Math.floor(ratio*100)),targetMinutes,targetKm};
 }
 const api={toCsv,downloadCsv,last7,mergeWalk,goalProgress};
 if(typeof module!=='undefined'&&module.exports)module.exports=api;
 else root.movementTools=api;
})(typeof globalThis!=='undefined'?globalThis:this);
