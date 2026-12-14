"""Plan → Ejercicios: tabla de fuerza (Fácil/Base, tarjetas/tabla) y que se guarda."""


def test_ejercicios(app):
    pg = app.pg
    app.onboarding()
    app.ev("(()=>{S.tab='plan';render()})()")
    pg.wait_for_timeout(400)
    app.click('[data-act=pseg][data-v=ex]', 600)
    app.clean()
    assert pg.locator('.ex55-g, .ex55-tw').count() >= 1, 'No se ve la tabla de ejercicios'
    app.click('[data-act=ex-lvl][data-v=base]', 400)
    app.click('[data-act=ex-view]', 400)
    assert pg.locator('.ex55-tw').count() == 1, 'No cambia a vista tabla'
    pg.reload()
    pg.wait_for_timeout(800)
    assert app.ev('S.planSeg') == 'ex'
    assert app.ev('S.exLvl') == 'base'
    assert app.ev('S.exView') == 'table'
    assert app.errors == []
