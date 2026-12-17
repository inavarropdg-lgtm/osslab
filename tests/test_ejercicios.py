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
    for k, txt in [('obj', 'Objetivo y hitos'), ('tec', '4 bloques'), ('sem', 'Cada semana tiene un objetivo'), ('juego', 'Plan A')]:
        app.click(f'[data-act=pb76][data-v={k}]', 400)
        assert txt in app.pg.inner_text('.pb76-body'), k
        assert app.pg.locator('.pb76-b').count() == 0
    app.click('.pb76-back', 300)
    assert app.pg.locator('.pb76-b').count() == 4
    assert app.errors == []


def test_plan_por_semanas_detallado(app):
    app.onboarding()
    app.ev("(()=>{S.tab='plan';S.planSeg='all';S.pb76=null;render()})()")
    app.click('[data-act=pb76][data-v=sem]', 500)
    assert app.pg.locator('.w77').count() == 12, '12 semanas, una a una'
    assert app.pg.locator('.w77.now').count() == 1
    assert app.pg.locator('.w77 .w77-ms').count() == 3, 'Hitos en las semanas 4, 8 y 12'
    t4 = app.pg.locator('.w77').nth(3).inner_text()
    assert 'hito 1' in t4.lower() and 'drill' in t4.lower(), t4
    app.click('[data-act=wk77][data-v="5"]', 400)
    d = app.pg.inner_text('.w77.open .w77-d')
    assert 'Técnica' in d and 'Físico' in d
    assert app.errors == []


def test_animal_en_tecnica_y_plan_de_juego(app):
    app.onboarding()
    app.ev("(()=>{S.tab='plan';S.planSeg='all';S.pb76=null;render()})()")
    app.pg.wait_for_timeout(300)
    assert app.pg.locator('.pb76-b[data-v=tec] .an78-f').count() == 1 and app.pg.locator('.pb76-b[data-v=juego] .an78-f').count() == 1
    name = app.ev('T(animOf(S.a).n)')
    for k in ['tec', 'juego']:
        app.click(f'[data-act=pb76][data-v={k}]', 500)
        assert app.pg.locator('.pb76-body .an78').count() == 1, k
        assert name in app.pg.inner_text('.pb76-body .an78')
    app.click('[data-act=pb76][data-v=obj]', 400)
    assert app.pg.locator('.pb76-body .an78').count() == 0
    assert app.errors == []
