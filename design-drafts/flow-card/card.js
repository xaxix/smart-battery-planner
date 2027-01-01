const C={pv:"#f5b301",battery:"#2bb673",grid:"#5b7cfa",house:"#64748b",dev:"#e0709a"};
const kw=v=>(v<1?Math.round(v*1000)+" W":v.toFixed(2).replace(".",",")+" kW");
// ---- sample values: every state adds up (house + battery + feed-in = PV + grid + battery)
function sample(o){
  const flat=o.building==="flat";
  const sun=flat?0.78:4.8;
  const pv=o.night?0:Math.round(sun*({sun:1,clouds:.4,rain:.15,storm:.08,fog:.2,snow:.1}[o.weather]*(/da|du/.test(o.time||"")&&o.time!=="day"?.15:1))*100)/100;
  const devs=(flat?[["wash","Waschmaschine",.3],["dish","Spülmaschine",.4],["air","Klimagerät",.5],["tv","Fernseher",.1]]:[...(o.hp===false?[]:[["pump","Wärmepumpe",1.2]]),...(o.wb===false?[]:[["car","Wallbox",1.4]]),["wash","Waschmaschine",.4],["dish","Spülmaschine",.6]]).slice(0,+(o.n??0)+(flat?0:(o.hp!==false)+(o.wb!==false)));
  const rest=flat?.2:.5; const total=rest+devs.reduce((a,d)=>a+d[2],0);
  const f={pvHouse:Math.min(pv,total),pvBattery:0,pvGrid:0,batteryHouse:0,gridHouse:0};
  let over=pv-f.pvHouse,need=total-f.pvHouse;
  f.pvBattery=o.bat===false?0:Math.min(over,.9);f.pvGrid=over-f.pvBattery;
  f.batteryHouse=o.bat===false?0:Math.min(need,flat?.35:1.5);f.gridHouse=need-f.batteryHouse;
  for(const k in f)f[k]=Math.round(f[k]*100)/100;
  return{pv,devs,rest,total,f,soc:o.night?46:68,battery:f.pvBattery-f.batteryHouse,net:f.gridHouse-f.pvGrid};
}
const bState=s=>`${s.soc} % · ${s.battery>0.005?"lädt":s.battery<-0.005?"liefert":"bereit"}`;
const gState=s=>s.net>0.005?"Bezug":s.net<-0.005?"Einspeisung":"Netz";
// ---- icons
const I={
 pv:(x,y)=>`<g class="ic"><circle cx="${x}" cy="${y}" r="5"/><path d="${[0,45,90,135,180,225,270,315].map(a=>{const r=a*Math.PI/180;return`M${x+Math.cos(r)*8} ${y+Math.sin(r)*8}L${x+Math.cos(r)*11} ${y+Math.sin(r)*11}`}).join("")}"/></g>`,
 grid:(x,y)=>`<path class="ic" d="M${x-7} ${y+10}L${x} ${y-10}L${x+7} ${y+10}M${x-9} ${y-4}h18M${x-5} ${y+2}h10"/>`,
 battery:(x,y,soc=68)=>`<g class="ic"><rect x="${x-6}" y="${y-9}" width="12" height="19" rx="2"/><path d="M${x-3} ${y-11}h6"/><rect x="${x-3.6}" y="${y+7.6-14*soc/100}" width="7.2" height="${14*soc/100}" style="fill:currentColor;stroke:none"/></g>`,
 house:(x,y)=>`<path class="ic" d="M${x-11} ${y-1}L${x} ${y-11}L${x+11} ${y-1}M${x-8} ${y-4}V${y+9}H${x+8}V${y-4}"/>`,
 flat:(x,y)=>`<path class="ic" d="M${x-8} ${y+9}V${y-10}H${x+8}V${y+9}ZM${x-4} ${y-5}h2M${x+2} ${y-5}h2M${x-4} ${y}h2M${x+2} ${y}h2M${x-2} ${y+9}v-4h4v4"/>`,
 pump:(x,y)=>`<g class="ic"><rect x="${x-10}" y="${y-8}" width="20" height="16" rx="2"/><circle cx="${x-2}" cy="${y}" r="5"/><path d="M${x-2} ${y-5}v10M${x-7} ${y}h10M${x+6} ${y-4}v8"/></g>`,
 car:(x,y)=>`<path class="ic" d="M${x-10} ${y+5}v-5l3-1l3-5h7l4 5l3 1v5zM${x-6} ${y-1}h10"/><g class="ic"><circle cx="${x-5}" cy="${y+5}" r="2"/><circle cx="${x+5}" cy="${y+5}" r="2"/></g>`,
 dish:(x,y)=>`<g class="ic"><rect x="${x-9}" y="${y-9}" width="18" height="18" rx="2"/><path d="M${x-9} ${y-4}h18M${x-5} ${y-6.5}h2M${x-5} ${y+5}a5 5 0 0 1 10 0z"/></g>`,
 air:(x,y)=>`<g class="ic"><rect x="${x-10}" y="${y-8}" width="20" height="8" rx="2"/><path d="M${x-5} ${y+4}v4M${x} ${y+4}v6M${x+5} ${y+4}v4"/></g>`,
 tv:(x,y)=>`<g class="ic"><rect x="${x-10}" y="${y-8}" width="20" height="13" rx="1.5"/><path d="M${x-5} ${y+9}h10"/></g>`,
 wash:(x,y)=>`<g class="ic"><rect x="${x-8}" y="${y-9}" width="16" height="18" rx="2"/><circle cx="${x}" cy="${y+2}" r="4.6"/><path d="M${x-5} ${y-6}h3"/></g>`};
let uid=0;
function dots(d,c,v,o={}){const dur=Math.max(.9,Math.min(5,2.6/Math.sqrt(v+.05)));
  return `<path d="${d}" fill="none" stroke="${c}" stroke-width="${o.w||3}" stroke-opacity="${o.op||.35}" stroke-linecap="round" stroke-linejoin="round"/>`+[0,1,2].map(k=>`<circle r="${o.r||3.6}" fill="${o.dot||c}" ${o.glow?`style="filter:drop-shadow(0 0 4px ${c})"`:""}><animateMotion dur="${dur}s" begin="-${k*dur/3}s" repeatCount="indefinite" path="${d}"/></circle>`).join("")}
const T=(x,y,s,size,w=400,extra="")=>`<text x="${x}" y="${y}" font-size="${size}" font-weight="${w}" text-anchor="middle" ${extra}>${s}</text>`;
function ring(x,y,r,s,w){const c=2*Math.PI*r;let off=0;return[["pv",s.f.pvHouse],["battery",s.f.batteryHouse],["grid",s.f.gridHouse]].map(([k,v])=>{const l=v/s.total*c;const e=l>.5?`<circle cx="${x}" cy="${y}" r="${r}" fill="none" stroke="${C[k]}" stroke-width="${w}" stroke-dasharray="${l} ${c}" stroke-dashoffset="${-off}" transform="rotate(-90 ${x} ${y})"/>`:"";off+=l;return e}).join("")}
const wrap=(b,cls,h=300)=>`<svg class="d ${cls}" viewBox="0 0 360 ${h}">${b}</svg>`;

// ---- circles: Standard and Dunkel
function circles(o,s,dark){
  const n={pv:[180,42,34],grid:[52,140,34],battery:[308,140,34],house:[180,140,42]};
  const id="g"+(++uid),night=o.night||dark;let b="";
  if(dark)b+=`<rect width="360" height="300" rx="14" fill="#0b1020"/>`;
  else b+=`<defs><linearGradient id="${id}" x2="0" y2="1"><stop offset="0" stop-color="${night?"#0d1b3d":"#d3e7ff"}"/><stop offset="1" stop-color="${night?"#243b6b":"#fafcff"}"/></linearGradient><radialGradient id="${id}s"><stop offset="0" stop-color="#ffd54f" stop-opacity=".6"/><stop offset="1" stop-color="#ffd54f" stop-opacity="0"/></radialGradient></defs><rect width="360" height="300" rx="14" fill="url(#${id})"/>`+(night?`<path d="M330 18a14 14 0 1 0 10 24a11 11 0 1 1-10-24z" fill="#f4f1de"/>`:`<circle cx="40" cy="34" r="46" fill="url(#${id}s)"/>`);
  const col=dark?{pv:"#ffd23f",battery:"#2dffa8",grid:"#5da8ff",dev:"#ff6fb5"}:C;
  const opt=dark?{glow:1,op:.55,w:2}:{};
  const E=(d,c,v,x,y,a="middle")=>v>.01?dots(d,c,v,opt)+`<text class="lab" x="${x}" y="${y}" font-size="10.5" font-weight="600" text-anchor="${a}">${kw(v)}</text>`:"";
  b+=E("M180 78V94",col.pv,s.f.pvHouse,190,90,"start")+E("M214 40Q300 44 308 104",col.pv,s.f.pvBattery,282,58)+E("M146 40Q60 44 52 104",col.pv,s.f.pvGrid,78,58)+E("M88 140H132",col.grid,s.f.gridHouse,110,130)+E("M272 140H228",col.battery,s.f.batteryHouse,250,130);
  const xs=s.devs.length>1?[128,232]:[180];
  s.devs.forEach((d,i)=>b+=dots(s.devs.length>1?`M${i?206:154} ${178}L${i?220:140} ${214}`:"M180 188V212",col.dev,d[2],opt));
  const N=(k,ic,v,st)=>{const[x,y,r]=n[k];return`<circle cx="${x}" cy="${y}" r="${r}" fill="${dark?"#121a30":col[k]}" fill-opacity="${dark?1:night?.28:.16}" stroke="${col[k]}" stroke-width="2.5" ${dark?`style="filter:drop-shadow(0 0 6px ${col[k]})"`:""}/>${ic(x,y-10,s.soc)}${T(x,y+13,v,13,600)}${T(x,y+25,st,8.6,400,'opacity=".85"')}`};
  b+=N("pv",I.pv,kw(s.pv),"PV")+N("grid",I.grid,kw(Math.abs(s.net)),gState(s))+N("battery",I.battery,kw(Math.abs(s.battery)),bState(s));
  b+=`<circle cx="180" cy="140" r="42" fill="${dark?"#121a30":night?"#1a2a52":"#fff"}"/>`+ring(180,140,46,s,6)+I[o.building](180,128)+T(180,160,kw(s.rest),15,600);
  s.devs.forEach((d,i)=>{const x=xs[i];b+=`<circle cx="${x}" cy="240" r="26" fill="${dark?"#121a30":col.dev}" fill-opacity="${dark?1:.16}" stroke="${col.dev}" stroke-width="2"/>${I[d[0]](x,232)}${T(x,254,kw(d[2]),10.5,600)}${T(x,279,d[1],9.5,400,'opacity=".85"')}`});
  return wrap(b,(night?"light":"")+(dark?" neon":""));
}
// ---- Tablet: few words, big numbers
function tablet(o,s){
  const night=o.night,bg=night?"#111827":"#f8fafc";let b=`<rect width="360" height="300" rx="14" fill="${bg}"/>`;
  const L=(d,c,v)=>v>.01?dots(d,c,v,{w:7,op:.25,r:6}):"";
  b+=L("M180 97V116",C.pv,s.f.pvHouse)+L("M238 54H300V116",C.pv,s.f.pvBattery)+L("M122 54H60V116",C.pv,s.f.pvGrid)+L("M104 150H138",C.grid,s.f.gridHouse)+L("M256 150H222",C.battery,s.f.batteryHouse);
  const big=(x,y,ic,v,c)=>`<g transform="translate(${x} ${y-16}) scale(1.7)" style="color:${c}">${ic(0,0,s.soc)}</g>`+T(x,y+28,v,22,700);
  b+=big(180,55,I.pv,kw(s.pv),C.pv)+big(60,162,I.grid,kw(Math.abs(s.net)),C.grid)+big(300,162,I.battery,s.soc+" %",C.battery)+big(180,162,I[o.building],kw(s.rest),night?"#e5e7eb":"#334155");
  const w=s.devs.length>1?[110,250]:[180];
  s.devs.forEach((d,i)=>b+=`<rect x="${w[i]-62}" y="222" width="124" height="58" rx="16" fill="${C.dev}" fill-opacity=".16"/><g transform="translate(${w[i]-36} 251) scale(1.5)" style="color:${C.dev}">${I[d[0]](0,0)}</g>${T(w[i]+20,258,kw(d[2]),17,700)}`);
  return wrap(b,night?"light":"");
}
// ---- Schlicht: tiles
function tiles(o,s){
  const night=o.night,bg=night?"#1c1c1e":"#fff",tile=night?"#2c2c2e":"#f4f5f7";let b=`<rect width="360" height="300" rx="14" fill="${bg}"/>`;
  const X=(x,y,w,ic,name,v,st,c)=>`<rect x="${x}" y="${y}" width="${w}" height="66" rx="12" fill="${tile}"/><rect x="${x}" y="${y+14}" width="3" height="38" rx="1.5" fill="${c}"/><g style="color:${c}">${ic(x+24,y+33,s.soc)}</g><text x="${x+46}" y="${y+20}" font-size="10" opacity=".7">${name}</text><text x="${x+46}" y="${y+38}" font-size="16" font-weight="600">${v}</text><text x="${x+46}" y="${y+54}" font-size="9.5" opacity=".7">${st}</text>`;
  const from=[["PV",s.f.pvHouse],["Batterie",s.f.batteryHouse],["Netz",s.f.gridHouse]].filter(a=>a[1]>.01).map(a=>`${a[0]} ${Math.round(a[1]/s.total*100)} %`).join(" · ");
  b+=X(12,12,164,I.pv,"PV",kw(s.pv),s.pv?"erzeugt":"keine Sonne",C.pv)+X(184,12,164,I.grid,"Netz",kw(Math.abs(s.net)),gState(s),C.grid)+X(12,86,164,I.battery,"Batterie",kw(Math.abs(s.battery)),bState(s),C.battery)+X(184,86,164,I[o.building],"Übriger Verbrauch",kw(s.rest),"ohne Geräte unten",C.house);
  const w=s.devs.length>1?164:336;s.devs.forEach((d,i)=>b+=X(12+i*172,160,w,I[d[0]],d[1],kw(d[2]),"läuft",C.dev));
  b+=`<text x="14" y="250" font-size="10.5" opacity=".75">Gesamtverbrauch ${kw(s.total)}: ${from}</text>`;let x=12;
  [["pv",s.f.pvHouse],["battery",s.f.batteryHouse],["grid",s.f.gridHouse]].forEach(([k,v])=>{const l=336*v/s.total;if(l>1)b+=`<rect x="${x}" y="262" width="${l-2}" height="12" rx="4" fill="${C[k]}"/>`;x+=l});
  return wrap(b,night?"light":"");
}
// ---- Hausansicht: drawn scene
// ---- Hausansicht: rendered picture, everything that changes is drawn on top
const PL={house:[-30,48,410],flat:[-39,42,438]};
const at=(b,k)=>{const p=typeof k==="string"?A[b][k]:k;const[x,y,w]=PL[b];return[x+p[0]*w,y+p[1]*w*.68]};
const G2={pv:"#ffb300",battery:"#1fd17c",grid:"#4f8cff",dev:"#ff5c9e"};
function photo(o,s){
  const{weather,night,building:b}=o,season=weather==="snow"?"winter":o.season,low=o.time==="dawn"||o.time==="dusk",clear=weather==="sun",light=night?"night":!clear?"overcast":low?"dawn":"sun",id="p"+(++uid);
  const SH=o.bat===false?338:366,BY=338,H=SH+Math.ceil(s.devs.length/2)*52+(s.devs.length?3:-4);
  const sky=weather==="storm"?(night?["#0c111c","#252e3f"]:["#3f4a59","#8c98a5"]):weather==="fog"?(night?["#1d2533","#4a5568"]:low?["#c9b8b4","#f0e2d8"]:["#bcc6cf","#edf0f2"]):low?(clear?(o.time==="dawn"?["#7f9fd0","#ffd2a1"]:["#5a5a96","#ff9a5c"]):["#8f8fa3","#e9c9b4"]):night?(weather==="sun"?["#0a1430","#26386a"]:["#161d2e","#39445c"]):weather==="sun"?{spring:["#a9d8fa","#f3faff"],summer:["#8cc8f5","#f2f9ff"],autumn:["#b5d3ea","#fff4e6"],winter:["#bcd8ee","#f8fbfe"]}[season]:["#a9b7c4","#e6ebf0"];
  let h=`<defs><linearGradient id="${id}" x2="0" y2="1"><stop offset="0" stop-color="${sky[0]}"/><stop offset="1" stop-color="${sky[1]}"/></linearGradient><clipPath id="${id}c"><rect width="360" height="${H}" rx="14"/></clipPath><filter id="blur" x="-30%" y="-30%" width="160%" height="160%"><feGaussianBlur stdDeviation="2.6"/></filter><filter id="soft" x="-50%" y="-50%" width="200%" height="200%"><feGaussianBlur stdDeviation="6"/></filter><filter id="wide" x="-60%" y="-60%" width="220%" height="220%"><feGaussianBlur stdDeviation="26"/></filter><radialGradient id="sunny"><stop offset="0" stop-color="#fff8dc"/><stop offset=".25" stop-color="#ffe9a3" stop-opacity=".9"/><stop offset="1" stop-color="#ffe9a3" stop-opacity="0"/></radialGradient></defs><g clip-path="url(#${id}c)"><rect width="360" height="${H}" fill="url(#${id})"/>`;
  if(weather==="sun"&&night)h+=[[30,24],[88,40],[140,14],[222,26],[262,10],[340,66],[14,90],[346,120],[70,12],[196,44]].map((p,i)=>`<circle cx="${p[0]}" cy="${p[1]}" r="${i%3?.8:1.2}" fill="#fff" opacity=".85"/>`).join("")+`<circle cx="330" cy="76" r="22" fill="#dfe8ff" opacity=".18" filter="url(#soft)"/><path transform="translate(150 50)" d="M180 16a11 11 0 1 0 8 18a9 9 0 1 1-8-18z" fill="#f6f2df"/>`;
  if(clear&&low)h+=`<ellipse cx="${o.time==="dawn"?40:322}" cy="196" rx="190" ry="96" fill="${o.time==="dawn"?"#ffb25e":"#ff6a3c"}" opacity=".55" filter="url(#wide)"/><circle cx="${o.time==="dawn"?22:338}" cy="176" r="52" fill="url(#sunny)"/><circle cx="${o.time==="dawn"?22:338}" cy="176" r="12" fill="#fff3cf"/>`;
  else if(clear&&!night)h+=`<circle cx="330" cy="76" r="50" fill="url(#sunny)"/>`;
  const cl=(x,y,k,a)=>`<g transform="translate(${x} ${y}) scale(${k})" fill="${weather==="storm"?(night?"#2c3546":"#5b6674"):night?"#5a667e":low?"#ffe3d3":"#fff"}" opacity="${a}" filter="url(#soft)"><ellipse rx="46" ry="13"/><circle cx="-16" cy="-9" r="17"/><circle cx="10" cy="-14" r="21"/><circle cx="30" cy="-5" r="13"/></g>`;
  if(weather!=="sun"&&weather!=="fog")h+=(weather==="storm"?cl(130,14,1.7,.95)+cl(270,10,1.8,.95):"")+cl(70,34,1.3,.85)+cl(200,24,1.5,.9)+cl(320,40,1.2,.8);else if(!night&&weather==="sun")h+=cl(262,26,.7,.8);
  if(weather==="storm")h+=`<g class="bolt" transform="translate(122 30)" fill="none" stroke-linejoin="round" stroke-linecap="round"><path d="M206 22l-5 13 7 8-9 15 5 6-8 15 4 7-10 20M199 58l-12 8-3 9-9 6M204 43l11 7 3 10 8 5" stroke="#a9c4ff" stroke-width="6" opacity=".6" filter="url(#blur)"/><path d="M206 22l-5 13 7 8-9 15 5 6-8 15 4 7-10 20M199 58l-12 8-3 9-9 6M204 43l11 7 3 10 8 5" stroke="#fff" stroke-width="1.5"/></g>`;
  h+=`<ellipse cx="180" cy="${b==="house"?284:296}" rx="${b==="house"?158:118}" ry="${b==="house"?46:40}" fill="${night?"#000":"#3b4a5c"}" opacity="${night?.5:.28}" filter="url(#soft)"/><g style="filter:${weather==="storm"?(night?"brightness(1.25)":"brightness(.72) contrast(1.08)"):weather==="fog"?"saturate(.55) contrast(.82) brightness(1.08)":low&&!clear?"sepia(.22) saturate(1.15)":low&&o.time==="dusk"?"saturate(1.12) hue-rotate(-8deg) brightness(.93)":"none"}">${(()=>{const n=(b==="house"?"scene":"flat")+"-"+season+"-"+light,[X,Y,W]=PL[b];return`<image href="${IMG[n]}" x="${X}" y="${Y}" width="${W}" height="${W*.68}"/>`+Object.entries(LAY[n]).filter(([k])=>o[k]!==false).map(([k,l])=>`<image data-dev="${k}" href="${l[0]}" x="${X+l[1]*W}" y="${Y+l[2]*W}" width="${l[3]*W}" height="${l[4]*W}"/>`).join("")})()}</g>`;
  if(weather==="storm")h+=`<rect class="flash" width="360" height="${H}" fill="#eaf1ff"/>`;
  if(weather==="fog")h+=`<g fill="${night?"#8792a6":low?"#f6e6db":"#f4f6f8"}" filter="url(#wide)"><ellipse class="fog" cx="90" cy="130" rx="170" ry="34" opacity=".75"/><ellipse class="fog b" cx="290" cy="196" rx="190" ry="36" opacity=".8"/><ellipse class="fog" cx="150" cy="268" rx="210" ry="40" opacity=".85"/></g>`;
  if(weather==="rain"||weather==="storm"){const st=weather==="storm",n=st?180:100,dx=st?-10:-3.5,dy=st?19:13;h+=`<g ${st?'transform="skewX(-26) translate(84 0)"':""}><g class="rain${st?" fast":""}">`+Array.from({length:n},(_,i)=>{const x=(i*53)%(st?520:380)-(st?60:0),y=(i*37)%460,k=st?0:dx;return`<path d="M${x} ${y}l${k} ${dy}M${x} ${y-460}l${k} ${dy}" stroke="${night||st?"#c9d8f0":"#5f7c9c"}" stroke-width="${st?1.1:.9}" stroke-linecap="round" opacity=".5"/>`}).join("")+"</g></g>"}
  if(weather==="snow")h+=`<g class="snow">`+Array.from({length:110},(_,i)=>{const R=k=>{const v=Math.sin(i*k+1)*43758.5;return v-Math.floor(v)},x=(R(12.99)*360).toFixed(1),y=Math.round(R(78.23)*460),r=(.9+i%4*.45).toFixed(1);return`<circle cx="${x}" cy="${y}" r="${r}" fill="#fff"/><circle cx="${x}" cy="${y-460}" r="${r}" fill="#fff"/>`}).join("")+"</g>";
  const lit=night||weather==="storm"||clear&&o.time==="dusk",ink=lit?"#fff":"#1e293b",halo=lit?"#0b1220":"#fff";
  const mark=(k,big,small,c,on,down)=>{const[x,y]=at(b,k),L=down&&x>210,tx=L?x-7:x+7,an=L?' text-anchor="end"':"",y0=down?down+18:14;
    return`<path d="M${x} ${y}V${y0}" stroke="${halo}" stroke-width="2.4" stroke-opacity=".35"/><path d="M${x} ${y}V${y0}" stroke="${ink}" stroke-width=".9" stroke-opacity=".75"/>${on?`<circle class="pulse" cx="${x}" cy="${y}" r="3" fill="${c}"/>`:""}<circle cx="${x}" cy="${y}" r="3" fill="${on?c:"#94a3b8"}" stroke="#fff" stroke-width="1"/>
    <g class="mk" style="color:${ink};stroke:${halo}"><text x="${tx}"${an} y="${down?down+4:26}" font-size="16" font-weight="700">${big}</text><text x="${tx}"${an} y="${down?down+17:39}" font-size="9.6">${small}</text></g>`};
  h+=mark("T_grid",kw(Math.abs(s.net)),s.net<-.005?"Einspeisung":s.net>.005?"Netzbezug":"Netz",G2.grid,Math.abs(s.net)>.005)
    +mark(b==="house"?"T_pv":"pv",kw(s.pv),"Solarmodule",G2.pv,s.pv>.005)+mark("T_house",kw(s.rest),s.devs.length?(b==="house"?"Übriges Haus":"Übrige Wohnung"):(b==="house"?"Haus":"Wohnung"),"#ff9f43",true)
    +(o.bat===false?"":mark("T_bat",s.soc+" %",`Batterie ${s.battery>.005?"lädt "+kw(s.battery):s.battery<-.005?"liefert "+kw(-s.battery):"bereit"}`,G2.battery,Math.abs(s.battery)>.005,BY));
  const dark=night||weather==="storm";
  s.devs.forEach((d,i)=>{const alone=i===s.devs.length-1&&i%2===0,x=10+(i%2)*173,y=SH+Math.floor(i/2)*52,w=alone?340:167;
    h+=`<rect x="${x}" y="${y}" width="${w}" height="45" rx="12" fill="${dark?"#323a4f":"#fff"}" fill-opacity="${dark?.88:.9}"/><g transform="translate(${x+24} ${y+22.5}) scale(1.15)" style="color:${G2.dev}">${I[d[0]](0,0)}</g><g style="color:${dark?"#f1f5f9":"#1f2937"}"><text x="${x+46}" y="${y+19}" font-size="11" font-weight="600">${d[1]}</text><text x="${x+46}" y="${y+34}" font-size="11" opacity=".75">${kw(d[2])}</text></g>`});
  return wrap(h+"</g>",night?"light":"",H);
}
const DESIGNS={standard:["Standard",(o,s)=>circles(o,s,false)],tablet:["Tablet",tablet],dunkel:["Dunkel",(o,s)=>circles(o,s,true)],schlicht:["Schlicht",tiles],haus:["Hausansicht",photo]};
const draw=(d,o)=>DESIGNS[d][1](o,sample(d==="haus"?o:{...o,n:o.building==="flat"?1:0,hp:true,wb:true,bat:true}));
const CSS=`svg.d{display:block;width:100%;height:auto;color:#1f2937;font-family:Roboto,"Segoe UI",system-ui,sans-serif}svg.d.light{color:#eef2ff}svg.d text{fill:currentColor}.ic,.ic *{fill:none;stroke:currentColor;stroke-width:1.8;stroke-linecap:round;stroke-linejoin:round}.lab{paint-order:stroke;stroke:#fff;stroke-width:4px;stroke-linejoin:round}.light .lab{stroke:#1a2a52}.neon .lab{stroke:#0b1020}.rain,.snow{animation:fall 1.1s linear infinite}.snow{animation-duration:14s}@keyframes drift{to{transform:translateX(46px)}}@keyframes flash{0%,91%,94%,100%{opacity:0}92%{opacity:.5}95.5%{opacity:.35}}@keyframes bolt{0%,91%,97%,100%{opacity:0}92%,96%{opacity:1}}.fast{animation-duration:.55s}.fog{animation:drift 14s ease-in-out infinite alternate}.fog.b{animation-direction:alternate-reverse}.flash{opacity:0;animation:flash 7s linear infinite}.bolt{opacity:0;animation:bolt 7s linear infinite}svg .mk text{paint-order:stroke;stroke-width:3px;stroke-linejoin:round;stroke-opacity:.45}.pulse{transform-box:fill-box;transform-origin:center;animation:pulse 2.2s ease-out infinite}@keyframes pulse{0%{transform:scale(1);opacity:.7}100%{transform:scale(3.6);opacity:0}}@keyframes fall{to{transform:translateY(460px)}}@media(prefers-reduced-motion:reduce){.rain,.snow,.fog,.flash,.pulse{animation:none}.bolt{animation:none;opacity:1}}`;
