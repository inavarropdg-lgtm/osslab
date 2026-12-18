"""v81: con academia, la técnica se valida por clase o por tu cuenta (práctica + sparring + test); sin popups."""
from test_tecnica_por_clase import AMER, _fin, _vinculo


def _abre(app):
    app.ev(f"act26({{dataset:{{}}}},'tst-cycle','{AMER}')")
    app.pg.wait_for_selector('#tv81')


def test_por_tu_cuenta_practicando_y_dominada(app):
    app.onboarding()
    _vinculo(app, [])  # vinculado, sin clases de la técnica
    assert app.ev(f"tState('{AMER}')") == 'new'
    _abre(app)
    assert app.pg.locator('.cp64').count() == 0, 'Ya no salta el aviso «Lo valida tu academia»'
    assert app.pg.locator('#tv81 [data-tv81=test-self]').count() == 0, 'Sin práctica no hay test'
    app.pg.click('#tv81 [data-tv81=log][data-v=aveces]')
    assert app.pg.locator('#tv81 [data-tv81=log]').count() == 0, 'Una vez al día'
    app.pg.click('#tv81 [data-tv81=close]')
    app.ev(f"(()=>{{S.tp81['{AMER}'].push({{d:'2026-12-01',ok:'no'}});save()}})()")  # otro día
    _abre(app)
    app.pg.click('#tv81 [data-tv81=test-self]')
    assert app.ev("S.qzRun&&S.qzRun.test.id") == 'tq:' + AMER
    _fin(app, 4)
    assert app.ev(f"tState('{AMER}')") == 'prac' and app.ev(f"S.tsrc81['{AMER}']") == 'self'
    app.ev("S.qzRun=null")
    # dominada: 5 días y 2 veces que salió en sparring
    _abre(app)
    assert app.pg.locator('#tv81 [data-tv81=test-self]').count() == 0
    app.pg.click('#tv81 [data-tv81=close]')
    app.ev(f"(()=>{{['2026-12-02','2026-12-03','2026-12-04'].forEach((d,i)=>S.tp81['{AMER}'].push({{d,ok:i<2?'si':'no'}}));save()}})()")
    _abre(app)
    app.pg.click('#tv81 [data-tv81=test-self]')
    _fin(app, 5)
    assert app.ev(f"tState('{AMER}')") == 'dom'
    assert app.errors == []


def test_camino_academia_desde_la_ficha(app):
    app.onboarding()
    _vinculo(app, ['2026-12-01|c1'])
    _abre(app)
    app.pg.click('#tv81 [data-tv81=test-acad]')
    _fin(app, 4)
    assert app.ev(f"tState('{AMER}')") == 'prac' and app.ev(f"S.tsrc81['{AMER}']") == 'acad'
    assert app.errors == []


def _con_tareas(app, tasks, att=()):
    import json
    keys = ','.join(f"'{k}'" for k in att)
    app.ev("(()=>{S.a.belt='blanco';S.link={acc:'cloud:a1',status:'vinculado',mid:'m1',rid:'r-1',name:'Ana'};const att=[%s],tw={};att.forEach(k=>tw[k]='%s');"
           "clMirror({academy_id:'a1',code:'OSS-T',name:'Guardia Electi',city:'',classes:[]},{data:{mid:'m1',name:'Ana',grp:'blanco',belt:'blanco',stripes:0,att,done:[],ev:{},tasks:%s,tw}},null);"
           "S.tvista={};S.tprac={};S.mastered={};S.tk={};S.tab='hoy';save();render()})()" % (keys, AMER, json.dumps(tasks)))


def test_tarea_test_formato_antiguo_se_puede_hacer(app):
    app.onboarding()
    _con_tareas(app, [{'id': 't1', 'title': 'Tatami IQ · Nivel 1 · Fundamentos', 'due': '2099-01-01'}])
    assert app.pg.locator('#tk70 [data-act=tk-do][data-v=t1]').count() == 1, 'Hay botón para hacer el test'
    assert app.pg.locator('#tk70 [data-act=tk-done][data-v=t1]').count() == 0, 'Sin «Marcar hecha» a mano'
    app.click('#tk70 [data-act=tk-do][data-v=t1]', 300)
    assert app.ev("S.qzRun&&S.qzRun.test.id") == 'n1'
    _fin(app, 3)
    app.pg.wait_for_timeout(300)
    assert app.ev("tkDone('t1')"), 'Al terminar el test la tarea queda hecha'
    assert app.errors == []


def test_tarea_de_tecnica_vista_en_clase_la_valida(app):
    app.onboarding()
    _con_tareas(app, [{'id': 't2', 'title': 'Vídeo', 'due': '2099-01-01', 'type': 'vtec', 'tech': AMER}], att=['2026-12-01|c1'])
    app.click('#tk70 [data-act=tk81-tq][data-v=t2]', 300)
    assert app.ev("S.qzRun&&S.qzRun.test.id") == 'tq:' + AMER
    _fin(app, 4)
    app.pg.wait_for_timeout(300)
    assert app.ev(f"tState('{AMER}')") == 'prac', 'Vista en clase + test = practicando'
    assert app.ev("tkDone('t2')")
    assert app.errors == []
