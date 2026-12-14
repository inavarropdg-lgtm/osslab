"""La app carga, el alta funciona y las pestañas principales se abren sin errores."""


def test_carga_sin_errores(app):
    app.fresh()
    assert app.pg.locator('.cv49-go').count() == 1, 'Falta el botón de la portada'
    assert app.errors == []


def test_alta_y_pestanas(app):
    app.onboarding()
    assert app.ev('S.phaseApp') or app.pg.locator('[data-act="tab"]').count(), 'No se entra en la app tras el alta'
    for t in ['hoy', 'plan', 'tec', 'com', 'prog']:
        app.ev(f"(()=>{{S.tab='{t}';render()}})()")
        app.pg.wait_for_timeout(300)
        assert len(app.pg.inner_text('#app').strip()) > 50, f'La pestaña {t} sale vacía'
    assert app.errors == []


def test_academia_se_abre(app):
    app.fresh()
    app.ev("(()=>{scLoad();acadByCode('OSS-ELECTI');SC.on=true;SC.cur='demo@osslab.app';"
           "SC.authed=true;scSave();render()})()")
    app.pg.wait_for_timeout(500)
    for v in ['panel', 'calendario', 'alumnos', 'horario', 'ajustes']:
        app.ev(f"(()=>{{SU.view='{v}';render()}})()")
        app.pg.wait_for_timeout(300)
        assert app.pg.locator('#sc-main').count() == 1, f'No se pinta la vista {v}'
    assert app.errors == []
