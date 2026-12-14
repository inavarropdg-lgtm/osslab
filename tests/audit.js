(()=>{
 const P=c=>{const m=c.match(/rgba?\(([^)]+)\)/);if(!m)return null;const p=m[1].replace(/\//,',').split(/[ ,]+/).filter(Boolean).map(parseFloat);return {r:p[0],g:p[1],b:p[2],a:p.length>3?p[3]:1}};
 const lum=c=>{const f=v=>{v/=255;return v<=.03928?v/12.92:Math.pow((v+.055)/1.055,2.4)};return .2126*f(c.r)+.7152*f(c.g)+.0722*f(c.b)};
 const bl=(t,b)=>({r:t.r*t.a+b.r*(1-t.a),g:t.g*t.a+b.g*(1-t.a),b:t.b*t.a+b.b*(1-t.a),a:1});
 const cr=(a,b)=>{const x=lum(a),y=lum(b);return (Math.max(x,y)+.05)/(Math.min(x,y)+.05)};
 const hex=c=>'#'+[c.r,c.g,c.b].map(v=>Math.round(v).toString(16).padStart(2,'0')).join('');
 function bgOf(el){let L=[],img=false,e=el;while(e&&e.nodeType===1){const cs=getComputedStyle(e);if(cs.backgroundImage!=='none')img=true;const c=P(cs.backgroundColor);if(c&&c.a>0){L.push(c);if(c.a>=.99)break}e=e.parentElement}let b={r:10,g:11,b:13,a:1};for(let i=L.length-1;i>=0;i--)b=bl(L[i],b);return {bg:b,img}}
 const vis=el=>{const r=el.getBoundingClientRect();if(r.width<2||r.height<2)return false;let e=el;while(e&&e.nodeType===1){const cs=getComputedStyle(e);if(cs.display==='none'||cs.visibility==='hidden'||+cs.opacity===0)return false;e=e.parentElement}return true};
 const t=[],b=[],seen=new Set();const w=document.createTreeWalker(document.body,NodeFilter.SHOW_TEXT);
 while(w.nextNode()){const n=w.currentNode,tx=n.textContent.trim();if(tx.length<2)continue;const el=n.parentElement;if(!el||seen.has(el))continue;seen.add(el);if(!vis(el)||el.closest('svg')||el.closest('[disabled]'))continue;
  const cs=getComputedStyle(el),col=P(cs.color);if(!col)continue;let op=1,e=el;while(e){op*=+(getComputedStyle(e).opacity||1);e=e.parentElement}
  const {bg,img}=bgOf(el);const fg=bl({...col,a:col.a*op},bg);const c=cr(fg,bg);const fs=parseFloat(cs.fontSize),big=fs>=24||(fs>=18.6&&+cs.fontWeight>=700);
  if(c<(big?3:4.5)&&!img)t.push({txt:tx.slice(0,40),cr:+c.toFixed(2),fg:hex(fg),bg:hex(bg),cls:String(el.className).slice(0,40)})}
 document.querySelectorAll('#app *, body > div *').forEach(el=>{if(el.closest('svg')||el.closest('.tabbar'))return;const cs=getComputedStyle(el);const rad=parseFloat(cs.borderTopLeftRadius)||0;const r=el.getBoundingClientRect();
  if(rad<10||r.width<70||r.height<40||!vis(el))return;if(!el.innerText||el.innerText.trim().length<2)return;
  const own=P(cs.backgroundColor);const hasImg=cs.backgroundImage!=='none';const me=bgOf(el).bg;const par=el.parentElement?bgOf(el.parentElement).bg:me;
  const bw=parseFloat(cs.borderTopWidth)||0,bc=P(cs.borderTopColor);const bord=bw>=1&&bc&&bc.a>.15&&cr(bl(bc,me),me)>1.25;
  const sep=cr(me,par);let why='';
  if(lum(me)<.0045&&!hasImg)why='negro';else if(sep<1.12&&!bord&&!hasImg&&(own&&own.a>0))why='sin_contraste';
  if(why)b.push({cls:(el.tagName.toLowerCase()+'.'+String(el.className).split(' ').filter(Boolean).slice(0,2).join('.')).slice(0,45),why,bg:hex(me),par:hex(par)})});
 return {t,b};})()
