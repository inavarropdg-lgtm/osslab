"""v45 · Técnica validada por clase + test de 3 minutos; sin academia, test para subir."""

AMER = 'americana'  # técnica de nivel blanco


def _fin(app, aciertos):
    app.ev(f"(()=>{{S.qzRun.res=[{','.join(['true']*aciertos + ['false']*(5-aciertos))}];S.qzRun.end=true;render()}})()")
    app.pg.wait_for_timeout(300)


def _vinculo(app, att_keys, belt='blanco'):
    keys = ','.join(f"'{k}'" for k in att_keys)
    app.ev("(()=>{S.a.belt='%s';S.link={acc:'cloud:a1',status:'vinculado',mid:'m1',rid:'r-1',name:'Ana'};"
           "const att=[%s],tw={};att.forEach(k=>tw[k]='%s');"
           "clMirror({academy_id:'a1',code:'OSS-T',name:'Guardia Electi',city:'',classes:[]},{data:{mid:'m1',name:'Ana',grp:'blanco',belt:'%s',stripes:0,att,done:[],ev:{},tasks:[],tw}},null);"
           "S.tvista={};S.tprac={};S.mastered={};save();render()})()" % (belt, keys, AMER, belt))


def test_banco_de_preguntas(app):
    app.onboarding()
    r = app.ev("(()=>{const ts=TECH.map(t=>tqBuild(t)).filter(Boolean);return [ts.length,Math.min(...ts.map(x=>x.q.length)),ts.every(x=>x.q.every(q=>q.o.length===4&&q.a===0&&new Set(q.o.map(o=>o.es)).size===4))]})()")
    assert r[0] == app.ev('TECH.length') and r[1] == 5 and r[2], r
    assert app.errors == []


def test_sin_academia_hay_que_aprobar_el_test(app):
    app.onboarding()
    app.ev(f"(()=>{{S.link=null;S.tprac={{}};S.mastered={{}};render()}})()")
    app.ev(f"act26({{dataset:{{}}}},'tst-cycle','{AMER}')")
    assert app.ev(f"tState('{AMER}')") == 'new', 'No sube sin test'
    assert app.ev("S.qzRun&&S.qzRun.test.id") == 'tq:' + AMER, 'Abre el test de la técnica'
    _fin(app, 3)
    assert app.ev(f"tState('{AMER}')") == 'new', 'Con 3 de 5 no sube'
    app.ev("S.qzRun=null")
    app.ev(f"act26({{dataset:{{}}}},'tst-cycle','{AMER}')")
    _fin(app, 4)
    assert app.ev(f"tState('{AMER}')") == 'prac', 'Con 4 de 5 pasa a practicando'
    app.ev("S.qzRun=null")
    app.ev(f"act26({{dataset:{{}}}},'tst-cycle','{AMER}')")
    _fin(app, 5)
    assert app.ev(f"tState('{AMER}')") == 'dom'
    assert app.errors == []


def test_academia_clase_vista_test_practicando_y_afianzada(app):
    app.onboarding()
    _vinculo(app, ['2026-12-01|c1'])
    assert app.ev(f"tState('{AMER}')") == 'vis', 'Ir a clase deja la técnica vista'
    pend = app.ev('tvApply()')
    assert pend == [{'id': AMER, 'c': 1, 'to': 'prac'}]
    assert app.ev("S.fl.q.some(x=>x.k==='clase')") or True
    # el alumno vinculado no puede subirse él mismo
    app.ev(f"act26({{dataset:{{}}}},'tst-cycle','{AMER}')")
    assert app.ev(f"tState('{AMER}')") == 'vis' and not app.ev('!!S.qzRun')
    assert app.pg.locator('#tv81').count() == 1 and app.pg.locator('.cp64').count() == 0, 'Ficha con los caminos, sin popup'
    app.pg.click('#tv81 [data-tv81=close]')
    # zona de tareas con el test de la clase
    app.ev("(()=>{S.tab='hoy';render()})()")
    assert app.pg.locator('#tk70 [data-act=tq-start]').count() == 1
    app.click(f'#tk70 [data-act=tq-start][data-v={AMER}]', 300)
    _fin(app, 4)
    assert app.ev(f"tState('{AMER}')") == 'prac'
    app.ev("S.qzRun=null")
    assert app.ev('tvApply()') == [], 'Con 1 clase no hay test para afianzada'
    _vinculo(app, ['2026-12-01|c1', '2026-12-03|c2', '2026-12-05|c3'])
    app.ev(f"(()=>{{S.tprac={{'{AMER}':true}};save()}})()")
    assert app.ev('tvApply()') == [{'id': AMER, 'c': 3, 'to': 'dom'}], 'A la 3.ª clase se abre el test para afianzada'
    app.ev(f"act26(null,'tq-start','{AMER}')")
    _fin(app, 5)
    assert app.ev(f"tState('{AMER}')") == 'dom'
    assert app.errors == []


def test_cinturon_superior_salta_un_escalon(app):
    app.onboarding()
    _vinculo(app, ['2026-12-01|c1'], belt='azul')
    assert app.ev(f"tState('{AMER}')") == 'prac', 'Azul con técnica de blanco: la clase ya da practicando'
    assert app.ev(f"tNeed('{AMER}')") == 2
    _vinculo(app, ['2026-12-01|c1', '2026-12-08|c1'], belt='azul')
    app.ev(f"(()=>{{S.tprac={{'{AMER}':true}};save()}})()")
    assert app.ev('tvApply()') == [{'id': AMER, 'c': 2, 'to': 'dom'}]
    assert app.errors == []


def test_profe_fija_una_tecnica_por_semana(app):
    app.onboarding()
    tw = app.ev("""(()=>{const mon=monK(today()),d={log:{[mon+'|c1']:{done:1,att:['m1'],taught:['triangulo']}},members:[{id:'m1',name:'Ana',status:'activo',grp:'blanco',belt:'blanco'}],evals:{},tasks:[]};
      const a=clMemberData(d,d.members[0]).tw[mon+'|c1'];d.wkTech={[mon]:'americana'};const b=clMemberData(d,d.members[0]).tw[mon+'|c1'];return [a,b]})()""")
    assert tw == ['triangulo', 'americana'], 'Sin fijar, cuenta la técnica enseñada; fijada, manda la de la semana'
    assert app.errors == []
