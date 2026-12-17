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


def test_plan_en_4_bloques(app):
    app.onboarding()
    app.ev("(()=>{S.tab='plan';S.planSeg=null;render()})()")
    app.pg.wait_for_timeout(400)
    assert app.ev('S.planSeg') == 'all', '«12 semanas» es la vista por defecto'
    assert app.pg.locator('.pseg button').first.inner_text() == '12 semanas'
    assert app.pg.locator('.pb76-b').count() == 4, '4 bloques en cuadrícula'
    for k, txt in [('obj', 'Objetivo y hitos'), ('tec', '4 bloques'), ('sem', 'Tus 12 semanas'), ('juego', 'Plan A')]:
        app.click(f'[data-act=pb76][data-v={k}]', 400)
        assert txt in app.pg.inner_text('.pb76-body'), k
        assert app.pg.locator('.pb76-b').count() == 0
    app.click('.pb76-back', 300)
    assert app.pg.locator('.pb76-b').count() == 4
    assert app.errors == []
