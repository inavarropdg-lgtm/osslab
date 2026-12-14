"""Alta en una academia por código, aceptación del profesor y validación de clases.

Reglas que se comprueban (ver docs/REGLAS.md):
- Una clase de academia no cuenta hasta que el profesor la valida.
- Si el profesor te marca presente, la app lo propone ("Tu profe te validó...").
- Al dejar la academia, lo pendiente queda como "no validada" y no cuenta.
"""


def _alta_con_academia(app):
    pg = app.pg
    app.fresh()
    pg.click('.cv49-go')
    pg.wait_for_timeout(400)
    app.click('[data-act=join-open]')
    pg.fill('#js-code', 'oss-xxxx')
    app.click('[data-act=join-check]')
    assert pg.locator('.js-err').count() == 1, 'Un código inexistente debería dar error'
    pg.fill('#js-code', 'oss-electi')
    app.click('[data-act=join-check]')
    pg.fill('#js-name', 'Ignacio Navarro')
    app.click('[data-act=join-share]')
    pg.fill('#js-name', 'Ignacio Navarro')
    app.click('[data-act=join-send]')
    assert app.ev('S.link.status') == 'pendiente'
    app.click('[data-act=join-close]')
    pg.click('[data-act="o1"][data-k="modal"][data-v="gi"]')
    # Sin consentimiento de salud no se muestran los dolores (se ponen a "ninguno").
    app.onboarding(join=True)


def _academia(app, view, extra=''):
    app.ev(f"(()=>{{scLoad();SC.on=true;SC.cur='demo@osslab.app';SC.authed=true;"
           f"SU.view='{view}';{extra}scSave();render()}})()")
    app.pg.wait_for_timeout(600)
    app.clean()


def _alumno(app):
    app.ev("(()=>{SC.on=false;scSave();S.tab='hoy';render()})()")
    app.pg.wait_for_timeout(500)
    app.clean()


def test_flujo_completo(app):
    pg = app.pg
    _alta_con_academia(app)

    # El alumno apunta la clase de hoy: queda pendiente y no cuenta.
    app.ev("(()=>{matRaw().push({date:iso(today()),type:'normal',min:60,rpe:6});save();render()})()")
    pg.wait_for_timeout(300)
    hoy = "e=>e.date===iso(today())"
    assert app.ev(f"matRaw().filter({hoy}).length") == 1

    # La academia ve la solicitud y la acepta.
    _academia(app, 'alumnos')
    assert pg.locator('.nb54').count() >= 1, 'Falta el aviso de solicitudes pendientes'
    assert pg.locator('.rq54-i').count() == 1
    app.click('[data-sc=rq-ok]', 500)

    _alumno(app)
    assert app.ev('S.link.status') == 'vinculado'
    ak = app.ev("(matRaw().find(e=>e.ak)||{}).ak||null")
    if ak:  # Había clase de la academia hoy: debe estar pendiente y no contar.
        assert app.ev("matRaw().find(e=>e.ak).pv") is True
        assert app.ev(f"S.log.mat.filter({hoy}).length") == 0, 'Una clase sin validar no debe contar'

        # El profesor acepta lo marcado en su lista del día.
        _academia(app, 'calendario', f"SU.day='{ak.split('|')[0]}';")
        assert pg.locator('[data-sc=att-accept]').count() == 1
        app.click('[data-sc=att-accept]', 400)
        _alumno(app)
        assert app.ev("matRaw().find(e=>e.ak).ok") is True
        assert app.ev(f"S.log.mat.filter({hoy}).length") == 1, 'Una clase validada debe contar'

    # QR de la academia.
    _academia(app, 'ajustes')
    assert pg.locator('.qr54-i svg').count() == 1, 'Falta el QR de la academia'

    # Privacidad en el perfil del alumno.
    _alumno(app)
    app.click('[data-act=prof-open]', 600)
    assert pg.locator('.pv54').count() >= 1, 'Falta la tarjeta de privacidad'
    assert app.errors == []


def test_dejar_academia(app):
    _alta_con_academia(app)
    _academia(app, 'alumnos')
    app.click('[data-sc=rq-ok]', 500)
    _alumno(app)
    antes = app.ev('S.log.mat.length')
    app.ev("(()=>{matRaw().push({date:iso(today()),type:'normal',min:60,rpe:6,"
           "ak:iso(today())+'|g00b',pv:true});save();render()})()")
    assert app.ev('S.log.mat.length') == antes, 'Una clase pendiente no debe contar'
    app.ev("(()=>{window.confirm=()=>true;act26(null,'join-leave')})()")
    app.pg.wait_for_timeout(400)
    assert app.ev("matRaw().find(e=>e.ak===iso(today())+'|g00b').pv") == 'no'
    assert app.ev('S.log.mat.length') == antes, 'Al dejar la academia, lo pendiente no cuenta'
    assert app.errors == []
