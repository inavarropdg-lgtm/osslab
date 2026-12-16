"""v37 · Tarjetas de novedades: solo hechos reales, de una en una, como mucho 3 por apertura."""

ON = "(()=>{window.__ossNoFlash=0;S.cfb=Object.assign(fbS(),{on:false});S.fbOpen=false;S.fl=null;S.flOpen=false;FLS=0;render();return S.fl&&S.fl.b?1:0})()"


def _log_dias(app, k, n):
    app.ev(f"(()=>{{for(let d=0;d<{n};d++)matRaw().push({{date:iso(addD(fromIso(strMon({k})),d)),min:60}});save();render()}})()")


def _vinculo(app, data):
    """Simula la academia publicada por el profe para esta alumna (como si llegara de la nube)."""
    app.ev("(()=>{S.link={acc:'cloud:a1',status:'vinculado',mid:'m1',rid:'r-1',name:'Ana'};"
           f"clMirror({{academy_id:'a1',code:'OSS-T',name:'Guardia Electi',city:'',classes:[]}},{{data:{data}}},null);save();render()}})()")


def test_primera_vez_no_inunda_y_luego_avisa(app):
    app.onboarding()
    app.ev("(()=>{matRaw().length=0;S.log.ses=[];S.ex={};save()})()")
    assert app.ev(ON) == 1, 'La primera vez debe tomar nota del estado'
    assert app.ev('S.fl.q.length') == 0, 'La primera vez no debe sacar tarjetas del pasado'
    # entrena 2 días esta semana: objetivo semanal cumplido + primera insignia
    hoy_dow = app.ev('dowOf(today())')
    _log_dias(app, 0, min(2, hoy_dow + 1))
    if hoy_dow == 0:  # lunes: el segundo día va en la semana anterior; usamos un ejercicio de hoy
        app.ev("(()=>{S.ex[iso(today())+'|x']=1;save();render()})()")
    kinds = app.ev('S.fl.q.map(x=>x.k)')
    assert 'badge' in kinds, kinds
    app.pg.wait_for_timeout(1700)
    assert app.pg.locator('.fl63').count() == 1, 'Debe abrirse la tarjeta'
    assert app.ev('S.fl.q[0].k') == kinds[0]
    n0 = app.ev('S.fl.q.length')
    app.click('[data-act=fl-next]', 900)
    assert app.ev('S.fl.q.length') == n0 - 1
    assert app.errors == []


def test_profe_evalua_da_grado_y_manda_tarea(app):
    app.onboarding()
    _vinculo(app, "{mid:'m1',name:'Ana',grp:'blanco',belt:'blanco',stripes:1,att:[],done:[],ev:{},tasks:[]}")
    app.ev(ON)
    assert app.ev('S.fl.q.map(x=>x.k)') == ['link'], 'Lo del profe sí se anuncia aunque sea la primera vez'
    app.ev("(()=>{S.fl.q=[];S.flOpen=false;save()})()")
    ev = "{tec:4,dis:5,res:5,act:4,fis:3,con:4,mej:5}"
    _vinculo(app, "{mid:'m1',name:'Ana',grp:'blanco',belt:'blanco',stripes:2,att:[],done:[],"
                  f"ev:{{[ymK(today())]:{ev}}},tasks:[{{id:'t9',title:'Vídeo: escape de montada',due:iso(addD(today(),5))}}]}}")
    kinds = app.ev('S.fl.q.map(x=>x.k)')
    assert kinds[:3] == ['belt', 'eval', 'task'], kinds
    app.pg.wait_for_timeout(1700)
    body = app.pg.inner_text('.fl63')
    assert 'Nuevo grado' in body and '2 grados' in body
    app.click('[data-act=fl-next]', 900)
    assert app.pg.locator('.fl63-ev li').count() == 7, 'La evaluación debe mostrar los 7 criterios'
    assert 'Ha evaluado tu' in app.pg.inner_text('.fl63')
    app.click('[data-act=fl-next]', 900)
    assert 'escape de montada' in app.pg.inner_text('.fl63')
    app.click('[data-act=fl-next]', 900)
    assert app.pg.locator('.fl63').count() == 0, 'Como mucho 3 tarjetas por apertura'
    assert app.errors == []


def test_no_tapa_otras_hojas(app):
    app.onboarding()
    app.ev(ON)
    app.ev("(()=>{S.strOpen=true;flPush({k:'month',key:1,n:1});save();render()})()")
    app.pg.wait_for_timeout(1700)
    assert app.pg.locator('.fl63').count() == 0, 'No debe salir encima de otra hoja'
    app.click('[data-act=str-close]', 1800)
    assert app.pg.locator('.fl63').count() == 1
    assert '1 mes entrenando' in app.pg.inner_text('.fl63')
    app.click('[data-act=fl-go]', 600)
    assert app.ev('S.tab') == 'prog'
    assert app.errors == []


def test_profe_publica_notas_sin_comentario_privado(app):
    app.onboarding()
    d = app.ev("""(()=>{const d={log:{},members:[{id:'m1',name:'Ana',status:'activo',grp:'blanco',belt:'blanco',stripes:0},{id:'m2',name:'Luis',status:'activo',grp:'azul'}],
      evals:{[ymK(today())]:{m1:{tec:4,dis:5,note:'comentario privado'}}},
      tasks:[{id:'t1',type:'vtec',tech:'escape-montada-codo-rodilla',title:'',tgt:{k:'grp',g:'blanco'},due:iso(today())},{id:'t2',title:'Solo azules',tgt:{k:'grp',g:'azul'}}]};
      return clMemberData(d,d.members[0])})()""")
    ym = app.ev('ymK(today())')
    assert d['ev'][ym] == {'tec': 4, 'dis': 5}, 'El comentario del profe no debe salir de su panel'
    assert [t['id'] for t in d['tasks']] == ['t1'], 'Solo las tareas de este alumno'
    assert app.errors == []
