import re,colorsys,os,build_base as B
HERE=os.path.dirname(os.path.abspath(__file__))
# Negro + blanco + azul chillón metalizado
ACC='#0B78B5'; ACC2='#22C1F1'; ACCL='#8FE6FF'; ACCT='#062A3D'
B.P.update(bg='#0A0B0D',surf='#1C1F23',surf2='#272B30',line='#3D444B',mut='#BAC2CA',navy='#121417',navy2='#062A3D',blue=ACC,bluel=ACC2,vio=ACC,viol='#D5DADF',viotint=ACCT)
B.ARTHUE=196;B.MID='#8A96A0';B.BLACK='#15181B'
def hexs(r,g,b):return '%02X%02X%02X'%(r,g,b)
def mapc(r,g,b):
    h,l,s=colorsys.rgb_to_hls(r/255,g/255,b/255);hd=h*360
    if 235<hd<305 and s>.3:   # morado -> azul metalizado
        t=ACCL if l>.72 else ACC2 if l>.52 else ACC if l>.22 else ACCT
        return tuple(int(t[i:i+2],16) for i in (1,3,5))
    if 190<hd<250 and s<=.55 and l<.42:   # azul marino -> negro
        t='0A0B0D' if l<.115 else '1C1F23' if l<.17 else '272B30' if l<.25 else '3D444B'
        return tuple(int(t[i:i+2],16) for i in (0,2,4))
    if 190<hd<250 and s<=.45 and l>=.5:   # gris azulado -> gris neutro
        nr,ng,nb=colorsys.hls_to_rgb(205/360,max(l,.66),.07);return round(nr*255),round(ng*255),round(nb*255)
    return None
def hexrep(m):
    h=m.group(1);r,g,b=(int(h[i:i+2],16) for i in (0,2,4));x=mapc(r,g,b)
    return m.group(0) if x is None else '#'+hexs(*x)
def rgbrep(m):
    r,g,b=int(m.group(2)),int(m.group(4)),int(m.group(6));x=mapc(r,g,b)
    if x is None:return m.group(0)
    return m.group(1)+str(x[0])+m.group(3)+str(x[1])+m.group(5)+str(x[2])
METAL='''<style id="metal">
:root{--metal:linear-gradient(100deg,#03141F 0%,#0A5E8E 18%,#22C1F1 32%,#B8F1FF 38%,#12A3DB 46%,#0B78B5 62%,#5ED6FF 80%,#063049 100%);--brush:repeating-linear-gradient(90deg,rgb(255 255 255 / .025) 0 1px,transparent 1px 3px)}
.hero46::after{background:radial-gradient(110% 80% at 100% 0%,rgb(18 163 219 / .42),transparent 60%),linear-gradient(115deg,transparent 30%,rgb(184 241 255 / .10) 44%,transparent 54%),var(--brush)!important}
.t46::before{background:var(--metal)!important;height:4px!important}
.kp46 div{position:relative;overflow:hidden}.kp46 div::before{content:"";position:absolute;left:0;right:0;top:0;height:2px;background:var(--metal)}
.sg46,.rp47,.tools46 button,.pk48,.fc46,.t46{box-shadow:inset 0 1px 0 rgb(94 214 255 / .18)!important}
.sg46 button[aria-selected=true]{background-color:#FFFFFF!important;background-image:linear-gradient(180deg,#FFFFFF,#D9F4FF)!important;color:#050607!important}
.ctr46{stroke:#22C1F1!important;stroke-width:2!important}
.qn.done .qc,.qzcat .qzci{background:var(--metal)!important;color:#FFFFFF!important}
.ms44:not(.lo){background:linear-gradient(110deg,#042235 0%,#0A5E8E 55%,#0B78B5 80%,#0A5E8E 100%)!important;color:#FFFFFF!important;border:1px solid #22C1F1!important}.ms44:not(.lo) *{color:#FFFFFF!important}
.tabbar button[aria-current=page] .ic{background:var(--metal)!important;box-shadow:0 0 14px rgb(34 193 241 / .45)!important;color:#FFFFFF!important}
.tabbar{border-top:1px solid #12A3DB!important;box-shadow:0 -1px 0 rgb(18 163 219 / .25),0 -12px 30px rgb(0 0 0 / .6)!important}
.wsvg46 .c2,.p46,.tp46,.pp48{text-shadow:0 0 18px rgb(34 193 241 / .35)}
.k46{color:#22C1F1!important;letter-spacing:.14em}
.ti46{border-color:rgb(34 193 241 / .35)!important}
header,.topbar,.apphead{border-bottom:1px solid rgb(18 163 219 / .35)!important}
.cta:not(.link){box-shadow:0 0 0 1px rgb(34 193 241 / .6),0 6px 20px rgb(18 163 219 / .25)!important}
.prog i,.lc .bar.p2,.lf,.wk2 .p2 i,.obhead .pg i,.fdots i.on,.rounds i.cur,.rounds i.on,.seg i.on,.gbbar span,.vstrack i,.pb .p,.ls .p,.th45sum .d,.led-on,.qzdot{background:var(--metal)!important;background-size:200% 100%!important}
.prog i,.lf,.pb .p,.ls .p,.gbbar span{box-shadow:0 0 10px rgb(34 193 241 / .45)}
#app .coachline,.coachline{color:#F2F4F5!important;background:linear-gradient(135deg,#272B30,#1C1F23)!important;border:1px solid rgb(34 193 241 / .4)!important;border-left:3px solid #22C1F1!important}
.coachline .av{background:var(--metal)!important;color:#FFFFFF!important}
.fc46,.t46,.rp47,.tools46 button,.kp46 div,.sg46,.pk48{border-color:rgb(34 193 241 / .38)!important}
body,#app{background-color:#0A0B0D}
#app .gx{background-color:#1C1F23!important;border:1px solid rgb(34 193 241 / .30)!important}
#app .gx .gx{background-color:#272B30!important}
#app .gx2{background-color:#272B30!important;border:1px solid rgb(34 193 241 / .22)!important}
.kchip.k-def,.kchip.k-att{color:#FFFFFF!important}
#app .tcat,#app .tcat *,#app .pg-sub{color:#7FDBFF!important}
html body #app .kcats button[aria-selected="true"],html body #app .chipb[aria-pressed="true"],html body #app .pltog button[aria-pressed="true"]{background:#FFFFFF!important;color:#0A0B0D!important;border-color:#22C1F1!important}
.dayhero,.wrow.today,.pr47{box-shadow:0 0 0 1.5px #22C1F1,0 0 24px rgb(34 193 241 / .35)!important;border-color:#22C1F1!important}
.wrow.today{background-color:#16303F!important}
</style>'''
BOXBG=re.compile(r'background(?:-color)?:\s*(?:var\(--surf2?\)|#1C1F23|#272B30)',re.I)
def boxes(s):
    def f(m):
        sel,body=m.group(1),m.group(2)
        if not BOXBG.search(body) or 'radius' not in body or 'tabbar' in sel or 'button' in sel and 'card' not in sel:return m.group(0)
        if re.search(r'(?<![-\w])border(?:-color)?:',body):return '%s{%s;border-color:rgb(34 193 241 / .32)}'%(sel,body)
        return '%s{%s;border:1px solid rgb(34 193 241 / .32)}'%(sel,body)
    return re.sub(r'([^{}<>@;]{1,200})\{([^{}]*)\}',f,s)
TEXB64=open(os.path.join(HERE,'metal_tex.b64')).read()
SCRIPT=r"""<style id="skin-lx">
html body #app .lx,html body #app .lx.cta{background-color:#D7DBDF!important;background-image:linear-gradient(135deg,rgb(255 255 255 / .55),rgb(255 255 255 / .05) 45%,rgb(255 255 255 / .35) 70%,rgb(0 0 0 / .04)),url(data:image/jpeg;base64,TEX)!important;background-size:cover,480px auto!important;border:1px solid rgb(11 120 181 / .55)!important;box-shadow:0 1px 0 rgb(255 255 255 / .6) inset,0 8px 24px rgb(0 0 0 / .45)!important;color:#15181B!important;--ink:#15181B;--mut:#4A525A;--line:#AEB5BC}
html body #app .lx .lx2,html body #app .lx2{background-color:#C3C9CF!important;background-image:linear-gradient(180deg,rgb(255 255 255 / .35),rgb(255 255 255 / 0))!important;border:1px solid #9EA6AE!important;box-shadow:none!important;color:#15181B!important}
html body #app .lx input:not([type=checkbox]):not([type=radio]):not([type=range]),html body #app .lx select,html body #app .lx textarea{background:#F4F6F7!important;background-image:none!important;color:#15181B!important;border:1px solid #9EA6AE!important}
html body #app .lx input::placeholder,html body #app .lx textarea::placeholder{color:#5A636B!important}
#app .lx .lxt{background-color:rgb(0 0 0 / .14)!important}
</style><script id="skin-lx-js">(function(){
const P=c=>{if(!c)return null;const k=c.match(/color\(srgb ([^)]+)\)/);if(k){const p=k[1].replace('/',' ').split(/\s+/).filter(Boolean).map(parseFloat);return {r:p[0]*255,g:p[1]*255,b:p[2]*255,a:p.length>3?p[3]:1}}const m=c.match(/rgba?\(([^)]+)\)/);if(!m)return null;const p=m[1].replace('/',',').split(/[ ,]+/).filter(Boolean).map(parseFloat);return {r:p[0],g:p[1],b:p[2],a:p.length>3?p[3]:1}};
const lin=v=>{v/=255;return v<=.03928?v/12.92:Math.pow((v+.055)/1.055,2.4)};const lum=c=>.2126*lin(c.r)+.7152*lin(c.g)+.0722*lin(c.b);
const cr=(a,b)=>{const x=lum(a),y=lum(b);return (Math.max(x,y)+.05)/(Math.min(x,y)+.05)};
const bl=(t,b)=>({r:t.r*t.a+b.r*(1-t.a),g:t.g*t.a+b.g*(1-t.a),b:t.b*t.a+b.b*(1-t.a),a:1});
const PAGE={r:10,g:11,b:13,a:1},LX={r:215,g:219,b:223,a:1},LX2={r:195,g:201,b:207,a:1};
function effBg(el){const L=[];let e=el;while(e&&e.nodeType===1){if(e.classList.contains('lx2'))return L.reduceRight((b,c)=>bl(c,b),LX2);if(e.classList.contains('lx'))return L.reduceRight((b,c)=>bl(c,b),LX);const cs=getComputedStyle(e);if(cs.backgroundImage!=='none')return null;const c=P(cs.backgroundColor);if(c&&c.a>0){L.push(c);if(c.a>=.99)break}e=e.parentElement}return L.reduceRight((b,c)=>bl(c,b),PAGE)}
function darken(c,bg,need){let h=c,i=0;while(cr(h,bg)<need&&i<24){h={r:h.r*.86,g:h.g*.86,b:h.b*.86,a:1};i++}return h}
const SKIP='svg,.tabbar,.sc-nav,.sc-top,.wh46,.cv49,.hero46,.t46,.fc46[style*="url("],.dayhero,#tflow,#tiplayer,.tipov,.lvlup,.xpfly,.pl-sheet,.vsp,.cv49';
let q=0;function run(){q=0;const R=document.getElementById('app');if(!R)return;
 R.querySelectorAll('section,div,button,details,article,li,a,label').forEach(el=>{if(el.classList.contains('lx')||el.classList.contains('lx2')||el.closest(SKIP))return;
  const cs=getComputedStyle(el);if((parseFloat(cs.borderTopLeftRadius)||0)<8||cs.backgroundImage!=='none')return;const r=el.getBoundingClientRect();if(r.width<56||r.height<30)return;
  const own=P(cs.backgroundColor);const inLx=el.parentElement&&el.parentElement.closest('.lx');
  if(inLx){if(own&&own.a>.35&&lum(own)<.25&&(Math.max(own.r,own.g,own.b)-Math.min(own.r,own.g,own.b))<45)el.classList.add('lx2');return}
  const bg=effBg(el);if(bg&&lum(bg)<.08)el.classList.add('lx')});
 R.querySelectorAll('.lx *').forEach(el=>{if(el.closest('.tabbar'))return;const cs=getComputedStyle(el);
  if(el.tagName==='svg'||el.closest('svg')){if(el.tagName!=='svg')return}
  const hasText=el.tagName==='svg'||[...el.childNodes].some(n=>n.nodeType===3&&n.textContent.trim());
  const r=el.getBoundingClientRect();
  if(!hasText){const own=P(cs.backgroundColor);if(r.height>0&&r.height<=12&&own&&own.a>0&&own.a<.4&&lum(own)>.5)el.classList.add('lxt');return}
  const bg=effBg(el);if(!bg)return;const col=P(cs.color);if(!col)return;const fg=bl(col,bg);const fs=parseFloat(cs.fontSize),big=el.tagName==='svg'||fs>=24||(fs>=18.6&&+cs.fontWeight>=700);const need=big?3:4.5;
  if(cr(fg,bg)>=need)return;const dk=lum(bg)>.3;let n;
  if(dk){const sat=Math.max(col.r,col.g,col.b)-Math.min(col.r,col.g,col.b);n=sat>40?darken(col,bg,need):{r:21,g:24,b:27}}else n={r:242,g:244,b:245};
  el.style.setProperty('color',`rgb(${Math.round(n.r)},${Math.round(n.g)},${Math.round(n.b)})`,'important')})}
const sch=()=>{if(!q)q=requestAnimationFrame(run)};
new MutationObserver(m=>{if(m.some(x=>[...x.addedNodes].some(n=>n.nodeType===1)))sch()}).observe(document.documentElement,{childList:true,subtree:true});addEventListener('load',sch);sch()})();</script>""".replace('TEX',TEXB64)
def post(s):
    s=re.sub(r'#([0-9A-Fa-f]{6})\b',hexrep,s)
    s=re.sub(r'(rgba?\()(\d{1,3})(\s*,\s*|\s+)(\d{1,3})(\s*,\s*|\s+)(\d{1,3})',rgbrep,s)
    s=boxes(s)
    s=re.sub(r'(?<![-\w])color:\s*#0B78B5','color:#3CC8F5',s,flags=re.I)
    s=s.replace('</body>',SCRIPT+'</body>',1) if '</body>' in s else s+SCRIPT
    return s.replace('</head>',METAL+'</head>',1)
B.POST=post
out=os.path.join(HERE,'..','index.html')
B.build(out)
# quitar el gancho de pruebas
h=open(out).read().replace('/*DBG*/window.__ossEval=c=>eval(c);','')
open(out,'w').write(h);print('ok ->',out)
# página de demo: misma app con Supabase y correo simulados en el navegador (no toca la base de datos real)
demo_js=open(os.path.join(HERE,'..','source','demo.js')).read()
i=h.find('<meta charset="utf-8">')
assert i>=0,'sin meta charset'
i+=len('<meta charset="utf-8">')
dh=h[:i]+'<meta name="robots" content="noindex"><script>'+demo_js+'</script>'+h[i:]
dh=re.sub(r'<title>[^<]*</title>','<title>OSSLAB · Demo en vivo</title>',dh,count=1)
os.makedirs(os.path.join(HERE,'..','demo'),exist_ok=True)
open(os.path.join(HERE,'..','demo','index.html'),'w').write(dh);print('ok -> demo/index.html')
