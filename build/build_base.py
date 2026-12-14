import re, colorsys, base64, io, os
from PIL import Image, ImageOps, ImageFilter
import numpy as np
HERE=os.path.dirname(os.path.abspath(__file__))
SRC=os.path.join(HERE,'..','source','index.src.html'); IMG=os.path.join(HERE,'..','source','img')+os.sep
# ---- palette ----
P=dict(bg='#0E1626',surf='#16213A',surf2='#1E2B48',line='#33415F',ink='#F5F5F7',mut='#B3BDD0',
       navy='#121B30',navy2='#2E2257',blue='#7A52E0',bluel='#B49CFF',vio='#7A52E0',viol='#C7CFDD',viotint='#262350')
def hx(c):
    c=c.lstrip('#'); c=''.join(x*2 for x in c) if len(c)==3 else c
    return tuple(int(c[i:i+2],16)/255 for i in (0,2,4))
def th(rgb): return '#%02x%02x%02x'%tuple(max(0,min(255,round(v*255))) for v in rgb)
def hls(c): r,g,b=hx(c) if isinstance(c,str) else c; return colorsys.rgb_to_hls(r,g,b)
def kind(rgb):
    h,l,s=colorsys.rgb_to_hls(*rgb); hd=h*360
    if s>0.3 and (hd<45 or hd>330): return 'warm',h,l,s
    if s>0.25 and 140<hd<200 and l>0.45: return 'bright',h,l,s   # bright teal/mint
    if s>0.3 and 200<=hd<290: return 'blue',h,l,s
    return 'neutral',h,l,s
def text_map(rgb):
    k,h,l,s=kind(rgb)
    if k=='warm': return hx('#C7CFDD') if l<0.75 else hx('#E6E7EB')
    if k=='bright': return hx(P['bluel'])
    if k=='blue': return hx(P['bluel'])
    # neutral/teal text: dark -> light
    if l<0.5: return colorsys.hls_to_rgb(0.61,min(0.97,0.99-l*0.45),0.14)
    return colorsys.hls_to_rgb(0.61,max(l,0.80),0.14)
def surf_map(rgb):
    k,h,l,s=kind(rgb)
    if k=='warm':
        if l>0.82: return hx(P['viotint'])
        return hx(P['blue']) if l<0.5 else hx(P['vio'])
    if k=='bright': return hx(P['vio']) if l<0.7 else hx(P['viotint'])
    if k=='blue': return hx(P['blue'])
    if l>0.6: return colorsys.hls_to_rgb(0.615,0.10+(1-l)*0.50,0.42)   # light bg -> near black
    if s>0.15: return colorsys.hls_to_rgb(0.62,max(0.14,min(l*0.85,0.20)),0.38)  # dark teal cards -> charcoal-indigo
    return colorsys.hls_to_rgb(0.615,max(0.11,l*0.85),0.36)
TEXTP=re.compile(r'^(color|fill|stroke|caret-color|-webkit-text-fill-color|text-decoration-color|accent-color)$')
VARTEXT={'--ink','--mut','--onacc','--teal','--vio','--amb','--red'}
VARFIX={'--acc':'#7A52E0','--acc2':'#B49CFF','--brand':'#F2F2F2','--brand2':'#F2F2F2','--accs':'#262350','--onacc':'#0E1626'}
HEX=re.compile(r'#[0-9A-Fa-f]{6}\b|#[0-9A-Fa-f]{3}\b(?![0-9A-Fa-f])')
RGB=re.compile(r'rgba?\(\s*(\d+)\s*,\s*(\d+)\s*,\s*(\d+)\s*(,\s*[\d.]+\s*)?\)')
def mapval(v,fn):
    v=HEX.sub(lambda m: th(fn(hx(m.group(0)))),v)
    return RGB.sub(lambda m: ('rgba(' if m.group(4) else 'rgb(')+','.join(str(round(x*255)) for x in fn((int(m.group(1))/255,int(m.group(2))/255,int(m.group(3))/255)))+(m.group(4) or '')+')',v)
DECL=re.compile(r'(?<![\w-])(--[\w-]+|[a-z-]+)\s*:\s*([^;{}"\'`]*?(?:#[0-9A-Fa-f]{3,6}|rgba?\()[^;{}"\'`]*)')
def remap_all(s):
    def d(m):
        prop,val=m.group(1),m.group(2)
        if prop in VARFIX: return prop+':'+HEX.sub(VARFIX[prop],val,count=1) if HEX.search(val) else prop+':'+val
        if prop.startswith('--'):
            fn=text_map if prop in VARTEXT else surf_map
        else:
            fn=text_map if TEXTP.match(prop) else surf_map
        return prop+':'+mapval(val,fn)
    s=DECL.sub(d,s)
    s=re.sub(r'(fill|stroke)="(#[0-9A-Fa-f]{3,6})"',lambda m: f'{m.group(1)}="{th(text_map(hx(m.group(2))))}"',s)
    # leftover hexes (JS data like col:'#113838') -> surface map
    s=HEX.sub(lambda m: th(surf_map(hx(m.group(0)))),s) if False else s
    return s
def fix_vars(s):
    # force dark scheme tokens
    root=(":root{color-scheme:dark;--bg:%(bg)s;--ink:%(ink)s;--mut:%(mut)s;--surf:%(surf)s;--surf2:%(surf2)s;--line:%(line)s;--acc:%(vio)s;--acc2:%(viol)s;--accs:%(viotint)s;--onacc:#ffffff;--teal:%(bluel)s;--teals:%(navy)s;--vio:%(viol)s;--vios:%(viotint)s;--amb:#E8C77A;--red:#E0313F}"%P)
    s=s.replace('</style>',root+'</style>',1)
    over='''<style id="noir-fix">
html body [aria-pressed="true"]:not(.tabbar *):not(.belt):not(.lang button):not(.wkd),html body #app [aria-pressed="true"]:not(.tabbar *):not(.belt):not(.lang button):not(.wkd){background:#F5F5F7!important;color:#0E1626!important;border-color:#F5F5F7!important;font-weight:600!important}
html body #app [aria-pressed="true"]:not(.tabbar *):not(.belt) *{color:#0E1626!important}
html body .lang button[aria-pressed=true]{background:#F2F2F2!important;color:#0E1626!important}
html body #app .belt,html body .belt{background:#16213A!important;color:#F2F2F2!important}
html body #app .belt[aria-pressed=true],html body .belt[aria-pressed=true]{background:#1E2B48!important;border-color:#F5F5F7!important;box-shadow:0 0 0 2px #F5F5F7!important}
.belt .bs{border:1px solid rgba(255,255,255,.28)!important}
.stripes button i,.stripes5 button i{background:#F2F2F2!important}
html body #app .hfaces button{background:#16213A!important;border:1.5px solid #45567A!important;color:#F2F2F2!important}
html body #app .hfaces button small{color:#C7CFDD!important}
html body #app .hfaces button span{filter:grayscale(1) brightness(1.15)}
html body #app .hfaces button[aria-pressed=true]{background:#F5F5F7!important;border-color:#F5F5F7!important}
html body #app .hfaces button[aria-pressed=true] small{color:#0E1626!important}
html body #app .hfaces button[aria-pressed=true] span{filter:none}
html body .qwld.def,html body .qwld{background-image:none!important}

html body .sc-belt.b-blanco em{color:#151515!important}
html body .sc-mic,html body .sc-mic span{color:#fff!important}

/* ===== v7 · tríada negro/blanco/morado: seleccionar=blanco, avanzar=morado ===== */
html body #app .chipb,html body #app .opt,html body #app .belt,html body .stripes button,html body .stripes5 button{border:1.5px solid #5E6E90!important}
html body #app .chipb[aria-pressed=true],html body #app .opt[aria-pressed=true]{border-color:#F5F5F7!important}
html body #app .wkd{border:1.5px solid #56688A!important;background:transparent!important;color:#F5F5F7!important}
html body #app .wkd span{color:#93A0B8!important}
html body #app .wkd.s-bjj{background:#F5F5F7!important;border-color:#F5F5F7!important;color:#0E1626!important}
html body #app .wkd.s-bjj span,html body #app .wkd.s-bjj b{color:#0E1626!important;font-weight:700}
html body #app .wkd.s-gym{background:#1E2B48!important;border-color:#7A52E0!important;color:#F5F5F7!important}
html body #app .wkd.s-gym span{color:#B49CFF!important;font-weight:700}
html body #app .wkd.s-both{background:#F5F5F7!important;border:2px solid #7A52E0!important;color:#0E1626!important;box-shadow:0 0 0 1px #7A52E0!important}
html body #app .wkd.s-both span,html body #app .wkd.s-both b{color:#0E1626!important;font-weight:700}
/* camino de 12 semanas */
html body .qwld,html body .qwld.def,html body .qwld.sty{background:#16213A!important;background-image:none!important;border:1px solid #2C3A58!important}
html body .qwld.on{border:2px solid #7A52E0!important;box-shadow:0 0 28px rgba(122,82,224,.22)!important}
html body .qwt{color:#93A0B8!important;letter-spacing:.08em}
html body .qwld.on .qwt{color:#F5F5F7!important}
html body .qn,html body .qn *{opacity:1!important}
html body .qn.lock .qc{background:transparent!important;border:1.5px solid #56688A!important;color:#93A0B8!important}
html body .qn.lock .qwk{color:#93A0B8!important;font-weight:600!important}
html body .qn.cur .qc{background:#F5F5F7!important;box-shadow:0 0 0 3px #7A52E0!important;border-color:#F5F5F7!important}
html body .qn.cur .qwk{color:#F5F5F7!important;font-weight:800!important;font-size:13px!important}
html body .qn.done .qc{background:#7A52E0!important;color:#fff!important;border-color:#7A52E0!important}
html body .qn.done .qwk{color:#B49CFF!important}
html body .qn.ms .qc{border-style:dashed!important}
/* leyenda y foco */
html body .gm-h .small{font-size:13px!important;color:#B3BDD0!important}
html body .lgb,html body .lgl{min-width:10px!important;min-height:10px!important}
html body :focus-visible{outline:2px solid #9B7BF0!important;outline-offset:2px!important}
html body .cta[disabled]{background:#1E2B48!important;color:#93A0B8!important;border:1px dashed #45567A!important}

html body .kick,html body #app .kick,html body #app [class~=kick]{color:#B49CFF!important}
html body .sc-tc.on{color:#C7CFDD!important;background:#16213A!important;border-color:#45567A!important}
html body .stripes button,html body .stripes5 button{background:#16213A!important;color:#F2F2F2!important;border:1.5px solid #5E6E90!important}
html body .stripes button[aria-pressed=true],html body .stripes5 button[aria-pressed=true]{background:#F5F5F7!important;border-color:#F5F5F7!important;box-shadow:none!important}
html body .stripes button[aria-pressed=true] i,html body .stripes5 button[aria-pressed=true] i{background:#0E1626!important}
.cta:not(.ghost):not([disabled]),#app .cta:not(.ghost):not([disabled]),.cta.hero-cta:not(.ghost):not([disabled]){background:#F2F2F2!important;color:#0E1626!important;border-color:#F2F2F2!important}
.cta:not(.ghost):not([disabled]) *{color:#0E1626!important}
.cta:not(.ghost):not([disabled]):hover{background:#FFFFFF!important}
.cta.ghost{background:transparent!important;color:#F2F2F2!important;border:1px solid #45567A!important}
.cta[disabled]{background:#1E2B48!important;color:#5A6886!important}
.tabbar [aria-current],.tabbar .on{color:#F2F2F2!important}
a{color:#B49CFF}
:root{--acct:#B49CFF;--line:#33415F;--sca-t:#B49CFF;--k2-t:#C9B8FF;--teal-t:#B49CFF;--brand2-t:#B49CFF;--brand-t:#F2F2F2;--pos-t-t:#C9B8FF;--risk-t-t:#FF8A95}
/* --- auditoría: superficies y bordes --- */
.cta.ghost{border:1px solid #56688A!important}
.cta[disabled]{background:#1E2B48!important;color:#8C99B2!important}
/* check-in: neutro sin seleccionar, morado solo en el elegido; emojis monocromo */
.faces button{background:#16213A!important;border:1.5px solid #45567A!important}
.faces button small{color:#C7CFDD!important;font-size:12px!important}
.faces button span{filter:grayscale(1) brightness(1.15)}
.faces button[aria-pressed=true]{background:#F5F5F7!important;border-color:#F5F5F7!important}
.faces button[aria-pressed=true] small{color:#0E1626!important}
.faces button[aria-pressed=true] span{filter:none}
/* botón de estilo: secundario en contorno, el primario es blanco */
.tq-btn.tq-mine{background:transparent!important;border:1.5px solid #7A52E0!important;color:#F2F2F2!important}
/* legibilidad de texto pequeño */
.tabbar button{font-size:11.5px!important;color:#9AA6BE!important}
.tabbar button[aria-current],.tabbar button.on,.tabbar button[aria-selected=true]{color:#F2F2F2!important}
small,.ts,.chs{letter-spacing:.005em}
/* --- legibilidad: más tamaño, más interlineado, menos texto atenuado --- */
#app{zoom:1.06}
.cv49{min-height:calc(100vh / 1.06)!important;min-height:calc(100dvh / 1.06)!important}
#app p,#app li{line-height:1.5}
#app small,#app .sub,#app .ts,#app .chs{color:#C2CADA!important}
html body #app .cta:not(.ghost) small{color:#33415F!important}
#app .card,#app .rowcard,#app .pr-card,#app .sc-card{box-shadow:inset 0 1px 0 rgba(180,200,255,.06)!important}
.tabbar{background:#0B1220!important;border-top:1px solid #33415F!important}
/* v8 · azul marino: tarjetas con borde gris-azulado para separar capas */
#app .card,#app .rowcard,#app .pr-card,#app .sc-card,.sheet .x4kpi,.qzcat,.ancard2,.x4ld{border-color:#33415F!important}
#app .pr-card,#app .card,#app .rowcard{border:1px solid #2C3A58!important}
.sheet{background:#121C31!important;border-top:1px solid #33415F}
.modal{background:rgba(3,7,16,.72)!important}
.ancard2 .an-s{color:#B49CFF!important}
.qzcat .qzci{background:#7A52E0!important;color:#fff!important}
.pp-ring b{background:#16213A!important}
.x4abar,.skbar{background:#2C3A58!important}
.x4abar .x4am{background:#F5F5F7!important}.x4abar .x4aavg{background:#B49CFF!important;box-shadow:0 0 0 2px #0E1626!important}
#mapfullbar button{background:#0B1220!important;color:#F5F5F7!important;border:1px solid #F5F5F7!important}
.profpct .cta:not(.ghost){background:#F5F5F7!important;color:#0E1626!important;border-color:#F5F5F7!important}
.x4lg2{background:#B49CFF!important}.x4lg1{background:#F5F5F7!important}.x4ar small,.x4av{color:#C2CADA!important}
.x4kpis .gm-h,.x4areas .gm-h,.x4leads .gm-h{display:block!important}
html body #app .cta:not(.ghost):not([disabled]):hover,html:root[data-mode=dark] body #app .cta:not(.ghost):not([disabled]):hover,html body #app .cta.hero-cta:not(.ghost):not([disabled]):hover{background:#FFFFFF!important;color:#0E1626!important}
html body #app .cta.ghost:hover{background:#1E2B48!important}
.pic.pic-t{background:#262350!important;color:#B49CFF!important}
.tic,.hic{background:#262350!important;color:#B49CFF!important}.aic,.fbsic{color:#B49CFF!important}.chipb[aria-pressed=true] .aic{color:#0E1626!important}
.pl42-c{background:#16213A!important;border-color:#33415F!important}.pl42-c.on{border-color:#F5F5F7!important}.pl42-k,.x4dl.up,.x4kpi small.up,.pl42-c li svg{color:#B49CFF!important}.in42 li span{background:#262350!important;color:#B49CFF!important}
.fk43,.fk43b,.rk43c{background:#1E2B48!important;border-color:#2C3A58!important}.fk43t,.rk43i{color:#B49CFF!important}.rg43 .f{stroke:#7A52E0!important}.cf43 input{background:#16213A!important;color:#F5F5F7!important;border-color:#5E6E90!important}
.ms44{background:#7A52E0!important;color:#FFFFFF!important}.ms44.lo{background:#16213A!important;color:#F5F5F7!important}.ms44 b,.ms44 p{color:inherit!important}.pc44{border-color:rgba(180,156,255,.4)!important}.pc44 b{color:#FFFFFF!important}.tier44,.tri44k,.ef44 .p,.ms44s span{color:#B49CFF!important}.ms44q select{background:#16213A!important;color:#F5F5F7!important}
.th45c,.th45today{background:#1E2B48!important}.th45c{border-color:#2C3A58!important}.th45c.on,.th45today{border-color:#7A52E0!important}.th45i,.th45r .f{color:#B49CFF!important}.th45x,.th45st,.th45path .dot{background:#16213A!important;color:#F5F5F7!important}.th45path li.done .dot{background:#B49CFF!important;color:#0E1626!important}.th45path li.next .dot{background:#7A52E0!important;color:#FFFFFF!important}.th45lv{color:#B49CFF!important}.th45path .nm{color:#F5F5F7!important}.th45b{color:#F5F5F7!important}
.dsel{background:#16213A!important;border:1.5px solid #5E6E90!important;color:#F5F5F7!important}
</style>'''
    i=s.rfind('</body>'); return s[:i]+over+s[i:] if i>0 else s+over
def art(path):
    im=Image.open(path).convert('RGB')
    hsv=np.asarray(im.convert('HSV')).astype(np.float32)
    h=hsv[...,0]*360/255; s=hsv[...,1]/255; v=hsv[...,2]/255
    warm=((h<40)|(h>330))&(s>0.35)
    # splashes -> violet-blue gradient by brightness
    hsv[...,0]=np.where(warm,ARTHUE*255/360,hsv[...,0]); hsv[...,1]=np.where(warm,s*0.62*255,hsv[...,1]*0.35); hsv[...,2]=np.where(warm,v*0.80*255,hsv[...,2])
    out=np.asarray(Image.fromarray(hsv.astype(np.uint8),'HSV').convert('RGB')).astype(np.float32)/255
    # white paper -> black
    lum=out.mean(-1); sat=out.max(-1)-out.min(-1)
    w=np.clip((lum-0.90)/0.07,0,1)*np.clip((0.10-sat)/0.06,0,1)
    w=np.asarray(Image.fromarray((w*255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(1.2))).astype(np.float32)/255
    bg=np.array(hx(P['bg']))
    out=out*(1-w[...,None])+bg*w[...,None]
    return Image.fromarray((out*255).astype(np.uint8))
ARTHUE=258
POST=None
MID='#5F6A8A'
BLACK='#0A1120'
def build(out):
    s=open(SRC).read().replace('🏁','⚑')
    s=re.sub(r'(?<![-\w])color:var\(--acc\)','color:var(--acct)',s)
    for v_ in ['sca','k2','teal','brand2','brand','pos-t','risk-t']:
        s=re.sub(r'(?<![-\w])color:var\(--'+re.escape(v_)+r'\)','color:var(--'+v_+'-t)',s)
    s=s.replace("font-family:'Space Grotesk'","font-family:'Outfit'").replace('font-family:"Space Grotesk"','font-family:"Outfit"').replace("'Space Grotesk',","'Outfit',")
    PROT=[]
    def keep(m): PROT.append(m.group(0)); return f'@@PROT{len(PROT)-1}@@'
    for pat in [r'\.b-[a-z]+(?:\s+\.bs)?\{[^}]*\}', r'\.sc-belt[^{]*\{[^}]*\}']:
        s=re.sub(pat,keep,s)
    s=remap_all(s)
    s=re.sub(r'@@PROT(\d+)@@',lambda m: PROT[int(m.group(1))],s)
    s=fix_vars(s)
    s=POST(s) if POST else s
    s=s.replace('<html','<html data-theme="dark"',1) if 'data-theme' not in s[:500] else s
    cache={}
    def rep(m):
        p=m.group(0); f=IMG+p[4:]
        if not os.path.exists(f): return p
        if p.endswith('.svg'): return 'data:image/svg+xml;base64,'+base64.b64encode(remap_all(open(f).read()).encode()).decode()
        im=art(f) if 'anim-' in p else ImageOps.colorize(ImageOps.grayscale(Image.open(f).convert('RGB')),black=BLACK,white='#F2F1F6',mid=MID)
        b=io.BytesIO(); im.save(b,'JPEG',quality=86); return 'data:image/jpeg;base64,'+base64.b64encode(b.getvalue()).decode()
    s=re.sub(r"img/[A-Za-z0-9_/.-]+\.(?:jpg|jpeg|png|webp|svg)",rep,s)
    open(out,'w').write(s)
if __name__=='__main__':
    build(os.path.join(HERE,'osslab_morado.html'))
