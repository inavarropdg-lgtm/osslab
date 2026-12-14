"""Contraste de textos: recorre 26 pantallas y falla si algún texto no se lee bien.

Usa tests/audit.js (contraste WCAG de cada texto contra su fondo real).
Con OSSLAB_SHOTS=carpeta guarda una captura de cada pantalla.
"""
import os

AUDIT = open(os.path.join(os.path.dirname(__file__), 'audit.js'), encoding='utf8').read()

STATES = [('hoy', []), ('plan', []), ('plan', ['pseg=hist']), ('plan', ['pseg=all']),
          ('plan', ['day-open=1']), ('plan', ['ew-open']), ('tec', []), ('tec', ['th-peek=pas']),
          ('tec', ['th-open-sel=pas']), ('tec', ['tec-mode46=flow']), ('tec', ['tec-mode46=mine']),
          ('tec', ['tec-open=lucha-agarres']), ('com', []), ('com', ['vs-start']), ('prog', []),
          ('prog', ['sk-open']), ('prog', ['comp-form']), ('hoy', ['karma-open']), ('hoy', ['qz-hub']),
          ('hoy', ['prof-open']), ('hoy', ['anim-open']), ('hoy', ['cal-open']), ('hoy', ['seen-open']),
          ('hoy', ['open-matlog']), ('hoy', ['pl-top']), ('plan', ['EX'])]


def test_contraste(app):
    pg = app.pg
    shots = os.environ.get('OSSLAB_SHOTS')
    if shots:
        os.makedirs(shots, exist_ok=True)
    app.onboarding()
    app.ev("""(()=>{S.trial={start:iso(today()),price:'4'};S.mastered=S.mastered||{};S.tprac=S.tprac||{};
      TECH.forEach((t,i)=>{if(i%3===0)S.mastered[t.id]=1;else if(i%5===1)S.tprac[t.id]=1});save()})()""")
    ls = pg.evaluate('JSON.stringify(Object.assign({},localStorage))')
    fallos = []
    for i, (tab, acts) in enumerate(STATES):
        pg.evaluate("ls=>{localStorage.clear();const o=JSON.parse(ls);for(const k in o)localStorage.setItem(k,o[k])}", ls)
        pg.reload()
        pg.wait_for_timeout(500)
        app.ev(f"(()=>{{S.play&&(S.play.open=false);S.lvlUp=null;S.inst='later';S.instOpen=false;"
               f"S.tab='{tab}';render()}})()")
        pg.wait_for_timeout(500)
        for a in acts:
            if a == 'EX':
                app.ev('(()=>{S.example=true;render()})()')
                continue
            k, _, v = a.partition('=')
            sel = f'[data-act="{k}"]' + (f'[data-v="{v}"]' if v else '')
            pg.evaluate("s=>{const e=document.querySelector(s);e&&e.dispatchEvent(new MouseEvent('click',{bubbles:true}))}", sel)
            pg.wait_for_timeout(700)
        app.clean()
        name = f'{i:02d}_{tab}_{"_".join(acts) or "top"}'.replace('=', '-')
        if shots:
            pg.screenshot(path=os.path.join(shots, name + '.png'), full_page=True)
        r = pg.evaluate(AUDIT)
        fallos += [f"{name}: {x['txt']!r} contraste {x['cr']}" for x in r['t']]
    assert fallos == [], 'Textos con poco contraste:\n' + '\n'.join(fallos[:30])
    assert app.errors == []
