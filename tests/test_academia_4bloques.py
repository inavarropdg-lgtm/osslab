"""v85: academia en 4 bloques, equipo técnico, objetivos y eventos, planificación semanal, tesorería y publicación al alumno."""
from test_alta_directa import mundo  # noqa: F401
from test_academia_nube import entrar


def _demo(app):
    app.fresh()
    app.ev("(()=>{SC.on=true;scDemo(true);SU.wz=null;SU.page=null;SU.view='panel';render()})()")
    app.pg.wait_for_timeout(300)


def _ver(app, v):
    app.ev(f"(()=>{{SU.view='{v}';scRe()}})()")
    app.pg.wait_for_timeout(200)


def test_inicio_en_4_bloques_y_navegacion(app):
    _demo(app)
    pg = app.pg
    assert pg.locator('.sc85-hero').count() == 1 and 'OSS-ELECTI' in pg.inner_text('.sc85-hero')
    assert pg.locator('.sc85-b').count() == 4
    names = [pg.locator('.sc85-b h3').nth(i).inner_text() for i in range(4)]
    assert names == ['Tu plan', 'Planificación', 'Alumnos', 'Cobros y cuenta']
    for v in ['miplan', 'planif', 'alumnos', 'tesoreria']:
        _ver(app, 'panel')
        app.click(f'.sc85-b[data-v={v}]', 200)
        assert app.ev('SU.view') == v
        assert pg.locator('.sc-body .sc-err').count() == 0
    # todas las secciones del menú se pintan sin errores
    for k in app.ev("scNavFlat().map(x=>x[0])"):
        _ver(app, k)
        assert pg.locator('#sc-main h1').inner_text().strip(), k
    assert app.errors == []


def test_equipo_tecnico_alta_edicion_y_baja(app):
    _demo(app)
    _ver(app, 'equipo')
    pg = app.pg
    n = pg.locator('.sc85-coach').count()
    assert n == 3
    app.click('.sc85-intro [data-sc=sc85-team-new]', 200)
    app.click('[data-sc=sc85-team-save]', 200)
    assert pg.locator('#sc85-tf .sc-err').count() == 1, 'Sin nombre no guarda'
    pg.fill('#sc85-n', 'Ana Profe')
    pg.fill('#sc85-r', 'Profesora de kids')
    pg.select_option('#sc85-b', 'morado')
    pg.fill('#sc85-sp', 'Kids, Judo')
    pg.fill('#sc85-bio', 'Diez años enseñando.')
    pg.fill('#sc85-ach', 'Oro Open Valencia\nPlata Copa')
    # foto: se recorta y se guarda pequeña
    pg.set_input_files('#sc85-photo', files=[{'name': 'f.png', 'mimeType': 'image/png', 'buffer': bytes.fromhex(
        '89504e470d0a1a0a0000000d4948445200000002000000020802000000fdd49a730000001649444154789c63f8cfc0f01f0418c0c0c0c0f01f00002ffe05fb5d6a2e1e0000000049454e44ae426082')}])
    pg.wait_for_timeout(600)
    assert pg.input_value('#sc85-n') == 'Ana Profe', 'La foto no borra lo escrito'
    app.click('[data-sc=sc85-team-save]', 300)
    t = app.ev('scD().team85')
    ana = [p for p in t if p['name'] == 'Ana Profe'][0]
    assert ana['belt'] == 'morado' and ana['specs'] == ['Kids', 'Judo'] and len(ana['ach']) == 2 and ana['photo'].startswith('data:image/jpeg')
    assert pg.locator('.sc85-coach').count() == n + 1
    pg.locator(".sc85-coach:has-text('Ana Profe') [data-sc=sc85-team-edit]").first.click(); pg.wait_for_timeout(200)
    pg.fill('#sc85-r', 'Head kids')
    app.click('[data-sc=sc85-team-save]', 200)
    assert [p for p in app.ev('scD().team85') if p['name'] == 'Ana Profe'][0]['role'] == 'Head kids'
    pg.locator(".sc85-coach:has-text('Ana Profe') [data-sc=sc85-team-edit]").first.click(); pg.wait_for_timeout(200)
    app.click('[data-sc=sc85-team-del]', 200)
    assert pg.locator('.sc85-coach').count() == n
    assert app.errors == []


def test_objetivos_y_eventos(app):
    _demo(app)
    _ver(app, 'miplan')
    pg = app.pg
    assert pg.locator('.sc85-goal').count() == 3
    assert pg.locator('.sc85-m').count() == 12 and pg.locator('.sc85-m.on').count() == 1
    app.click('[data-sc=sc85-ev-new]', 200)
    pg.fill('#sc85-en', 'Open de Murcia')
    pg.select_option('#sc85-et', 'comp')
    app.click('[data-sc=sc85-ev-save]', 200)
    assert 'Open de Murcia' in pg.inner_text('.sc-body')
    n = len(app.ev('scD().events85'))
    pg.locator(".sc85-ev:has-text('Open de Murcia') [data-sc=sc85-ev-del]").first.click(); pg.wait_for_timeout(200)
    assert len(app.ev('scD().events85')) == n - 1
    # objetivos: máximo 3
    app.ev("(()=>{document.querySelector('.sc85-gpick').open=true})()")
    app.click('[data-sc=sc85-goal][data-v=captar]', 200)
    assert len(app.ev('scD().cfg.goals')) == 3
    app.click('[data-sc=sc85-goal][data-v=retener]', 200)
    app.ev("(()=>{document.querySelector('.sc85-gpick').open=true})()")
    app.click('[data-sc=sc85-goal][data-v=captar]', 200)
    assert 'captar' in app.ev('scD().cfg.goals') and 'retener' not in app.ev('scD().cfg.goals')
    assert app.errors == []


def test_planificacion_semanal(app):
    _demo(app)
    _ver(app, 'planif')
    pg = app.pg
    mon = app.ev('sc85Mon(0)')
    pg.fill(f'[data-sc85n="{mon}"]', 'Trabajar base en pie')
    pg.wait_for_timeout(900)
    assert app.ev(f"scD().wkNotes85['{mon}']") == 'Trabajar base en pie'
    pg.fill('#sc85-cu', 'ftp://mal')
    app.click('[data-sc=sc85-cont-pub]', 200)
    assert pg.locator('.sc85-cont .sc-err').count() == 1
    pg.fill('#sc85-cu', 'https://youtu.be/abc')
    pg.fill('#sc85-cn', 'Pie en cadera')
    app.click('[data-sc=sc85-cont-pub]', 300)
    tk = app.ev('scD().tasks[0]')
    assert tk['type'] == 'vtec' and tk['url'] == 'https://youtu.be/abc' and tk['title'].startswith('Técnica de la semana')
    assert pg.locator('.sc85-pub .sc-row').count() == 1
    app.click('[data-sc=sc85-pw][data-v="1"]', 200)
    assert app.ev('sc85Mon(SU.pw85)') != mon and pg.locator(f'[data-sc85n="{mon}"]').count() == 0
    assert app.errors == []


def test_tesoreria(app):
    _demo(app)
    _ver(app, 'tesoreria')
    pg = app.pg
    ym = app.ev('ymK(today())')
    before = app.ev(f"sc85Month(scD(),'{ym}')")
    app.click('[data-sc=sc85-x-new][data-v=exp]', 200)
    app.click('[data-sc=sc85-x-save]', 200)
    assert pg.locator('.sc85-form .sc-err').count() == 1, 'Importe obligatorio'
    pg.fill('#sc85-xa', '100')
    pg.fill('#sc85-xn', 'Limpieza')
    pg.check('#sc85-xr')
    app.click('[data-sc=sc85-x-save]', 200)
    app.click('[data-sc=sc85-x-new][data-v=inc]', 200)
    pg.fill('#sc85-xa', '50,5')
    app.click('[data-sc=sc85-x-save]', 200)
    after = app.ev(f"sc85Month(scD(),'{ym}')")
    assert after['exp'] == before['exp'] + 100 and abs(after['inc'] - before['inc'] - 50.5) < 0.01
    assert abs(after['res'] - (before['res'] - 100 + 50.5)) < 0.01
    # el gasto fijo cuenta también el mes que viene
    nxt = app.ev("ymK(new Date(today().getFullYear(),today().getMonth()+1,1,12))")
    assert app.ev(f"sc85Month(scD(),'{nxt}').exp") >= 100
    assert pg.locator('.sc85-chart rect').count() == 12
    assert app.errors == []


def test_alumno_ve_equipo_y_eventos(mundo):
    sb, movil, aid = mundo
    P = movil()
    entrar(P, 'profe@osslab.test', 'profe-123')
    P.pg.wait_for_timeout(1500)
    P.ev("""(()=>{const d=scD();d.cfg.done=true;d.team85=[{id:'t1',head:true,name:'Profe Uno',role:'Head coach',belt:'negro',stripes:1,specs:['Guardia'],bio:'Bio',ach:['Oro']}];
      d.events85=[{id:'e1',type:'comp',date:iso(addD(today(),10)),title:'Open Test',place:'Alicante'}];scSave();return clPushStaff(true)})()""")
    P.pg.wait_for_timeout(1500)
    pub = [p for p in sb.t['academy_pub'] if p['academy_id'] == aid][0]
    assert pub['team'][0]['name'] == 'Profe Uno' and pub['events'][0]['title'] == 'Open Test'
    from test_cuenta_nube import crear_cuenta
    A = movil()
    A.fresh()
    crear_cuenta(A, 'Ana Gil', 'ana@test.local', '611000111', 'ana-12345', codigo='OSS-ELECTI', sb=sb)
    A.pg.wait_for_timeout(1200)
    P.ev("(()=>{window.__ossNoFlash=0;return clPullStaff().then(()=>scRe())})()")
    P.pg.wait_for_timeout(1500)
    P.click('[data-sc=rq69-ok]', 2000)
    A.ev("(()=>{RS79.at=0;clTick()})()")
    A.pg.wait_for_timeout(2500)
    A.ev("(()=>{S.a=clone(EXAMPLE);S.example=false;S.a.anim='lobo';S.phaseApp=true;S.acctOpen=false;S.profileDone=true;COVER=false;S.tipsOff=true;save()})()")
    A.ev("(()=>{window.__ossNoFlash=1;S.fl=null;S.flOpen=false;return clPullStudent().then(()=>{S.tab='hoy';S.view=null;render()})})()")
    A.pg.wait_for_timeout(500)
    assert A.pg.locator('#ac85').count() == 1, 'El alumno ve su academia'
    t = A.pg.inner_text('#ac85')
    assert 'Profe Uno' in t and 'Open Test' in t
    assert P.errors == [] and A.errors == []


def test_extras_convocatoria_prevision_pasos_y_avisos(app):
    _demo(app)
    pg = app.pg
    # convocar alumnos a una competición
    _ver(app, 'miplan')
    eid = app.ev("scD().events85.find(e=>e.type==='comp'&&e.date>=iso(today())).id")
    n = len(app.ev(f"scD().events85.find(e=>e.id==='{eid}').who||[]"))
    app.click(f'[data-sc=sc85-evw][data-v={eid}]', 200)
    mid = app.ev("scD().members.find(m=>m.status==='activo'&&!scD().events85.find(e=>e.id==='%s').who.includes(m.id)).id" % eid)
    app.click(f'[data-sc=sc85-evm][data-v="{eid}|{mid}"]', 200)
    assert len(app.ev(f"scD().events85.find(e=>e.id==='{eid}').who")) == n + 1
    # previsión de caja
    _ver(app, 'tesoreria')
    assert pg.locator('.sc85-fc').count() == 1
    # alumnos sin venir y «listos para grado» compacto
    _ver(app, 'alumnos')
    assert pg.locator('.sc85-risk .sc85-rr').count() == 2
    assert pg.locator('.sc-ready .sc-rc:visible').count() == 6
    app.click('[data-sc=sc85-rdall]', 200)
    assert pg.locator('.sc-ready .sc-rc:visible').count() > 6
    # cuotas pendientes con aviso
    _ver(app, 'finanzas')
    assert pg.locator('.sc85-due').count() == 1
    # primeros pasos en una academia nueva
    app.ev("(()=>{const d=scBlank('Nueva','Alicante');d.cfg.done=true;SC.acc.nb={hash:'',owner:'',plan:'pro',trial:iso(today()),d};SC.cur='nb';scSave();SU.view='panel';scRe()})()")
    pg.wait_for_timeout(200)
    assert pg.locator('.sc85-steps li').count() == 5 and pg.locator('.sc85-steps li.ok').count() == 0
    app.click('[data-sc=sc85-steps-off]', 200)
    assert pg.locator('.sc85-steps').count() == 0
    assert app.errors == []
