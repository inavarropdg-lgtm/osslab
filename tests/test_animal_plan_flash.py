"""v40 · Tarjeta del animal antes de elegirlo y presentación del plan en ~10 s."""


def test_tarjeta_del_animal_antes_de_elegir(app):
    pg = app.pg
    app.fresh()
    pg.click('.cv49-go')
    pg.wait_for_timeout(300)
    app.ev("(()=>{window.__ossNoFlash=0;S.ob.step='pa';render()})()")
    pg.wait_for_timeout(300)
    app.click('[data-act=o-anim][data-v=lobo]', 700)
    assert pg.locator('#an66').count() == 1, 'Al tocar el animal se abre su tarjeta'
    assert app.ev('obD().anim') != 'lobo', 'Todavía no está elegido'
    txt = pg.inner_text('#an66').lower()
    assert 'lobo' in txt and 'tu técnica se va a centrar en' in txt
    assert pg.locator('#an66 .an66-f li').count() == 2
    pg.click('#an66 .an66-no')
    pg.wait_for_timeout(500)
    assert pg.locator('#an66').count() == 0
    assert app.ev('obD().anim') != 'lobo'
    app.click('[data-act=o-anim][data-v=tiburon]', 700)
    pg.click('#an66 .an66-pick')
    pg.wait_for_timeout(500)
    assert app.ev('obD().anim') == 'tiburon', 'Elijo este lo selecciona'
    assert pg.locator('#an66').count() == 0
    # «Aún no lo sé» se elige directamente
    app.click('[data-act=o-anim][data-v=nose]', 400)
    assert app.ev('obD().anim') == 'nose' and pg.locator('#an66').count() == 0
    assert app.errors == []


def test_presentacion_del_plan(app):
    pg = app.pg
    app.onboarding()
    app.ev("(()=>{window.__ossNoFlash=0;S.ob={step:'p4'};S.phaseApp=false;act26(null,'o-start')})()")
    pg.wait_for_timeout(400)
    assert pg.locator('#pl66').count() == 1, 'Al terminar el cuestionario se presenta el plan'
    assert pg.locator('#pl66 .pl66-bars i').count() == 6
    assert 'tu plan está listo' in pg.inner_text('#pl66').lower()
    pg.wait_for_timeout(1800)
    assert 'tu juego' in pg.inner_text('#pl66').lower(), 'Avanza solo'
    pg.click('#pl66 .pl66-r-z')
    pg.wait_for_timeout(300)
    assert 'tu semana' in pg.inner_text('#pl66').lower()
    pg.click('#pl66 .pl66-l-z')
    pg.wait_for_timeout(300)
    assert 'tu juego' in pg.inner_text('#pl66').lower(), 'Tocando a la izquierda vuelve'
    pg.wait_for_timeout(4 * 1750 + 600)
    assert '¡Oss!' in pg.inner_text('#pl66'), 'En unos 10 s llega al final'
    pg.click('#pl66 .pl66-go')
    pg.wait_for_timeout(600)
    assert pg.locator('#pl66').count() == 0
    # saltar
    app.ev("plan66()")
    pg.wait_for_timeout(300)
    pg.click('#pl66 .pl66-x')
    pg.wait_for_timeout(600)
    assert pg.locator('#pl66').count() == 0
    assert app.errors == []
