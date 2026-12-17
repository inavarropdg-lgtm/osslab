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
    pg.wait_for_timeout(500)
    assert pg.locator('#pl66').count() == 0, 'No sale encima de «Tus datos»'
    app.ev("(()=>{S.phaseApp=true;S.acctOpen=false;COVER=false;render()})()")
    pg.wait_for_timeout(800)
    assert pg.locator('#pl66.car68').count() == 1, 'Ya dentro de la app se presenta el plan en carrusel'
    assert pg.locator('#pl66 .c68-card').count() == 6
    assert pg.inner_text('#pl66 .c68-c') == '1/6'
    pg.wait_for_timeout(3000)
    assert pg.inner_text('#pl66 .c68-c') == '1/6', 'No pasa solo: se lee a tu ritmo'
    pg.click('#pl66 .c68-next')
    pg.wait_for_timeout(700)
    assert pg.inner_text('#pl66 .c68-c') == '2/6'
    assert 'tu juego' in pg.inner_text('#pl66 .c68-card.act').lower()
    pg.click('#pl66 .c68-prev')
    pg.wait_for_timeout(700)
    assert pg.inner_text('#pl66 .c68-c') == '1/6'
    # deslizar: el carrusel se mueve de derecha a izquierda
    pg.evaluate("(()=>{const t=document.querySelector('#pl66 .c68-tr'),c=t.children[2];t.scrollLeft=c.offsetLeft-(t.clientWidth-c.clientWidth)/2})()")
    pg.wait_for_timeout(600)
    assert pg.inner_text('#pl66 .c68-c') == '3/6', 'Deslizando también cambia de tarjeta'
    for _ in range(3):
        pg.click('#pl66 .c68-next')
        pg.wait_for_timeout(600)
    assert pg.inner_text('#pl66 .c68-c') == '6/6'
    assert pg.inner_text('#pl66 .c68-next') == 'Vamos'
    pg.click('#pl66 .c68-next')
    pg.wait_for_timeout(600)
    assert pg.locator('#pl66').count() == 0
    app.ev("plan66()")
    pg.wait_for_timeout(300)
    pg.click('#pl66 .pl66-x')
    pg.wait_for_timeout(600)
    assert pg.locator('#pl66').count() == 0, 'Se puede saltar'
    assert app.errors == []


def test_sonidos_y_ajuste(app):
    pg = app.pg
    app.onboarding()
    names = app.ev('SFX.names')
    assert set(['swoosh', 'clang', 'thud', 'twang', 'drum', 'horn', 'tick', 'ring']) <= set(names)
    app.ev("(()=>{SFX.log.length=0;S.tab='hoy';render();S.tab='plan';render()})()")
    assert 'swoosh' in app.ev('SFX.log'), 'Cambiar de sección suena'
    app.ev("(()=>{S.view='prof';render()})()")
    pg.wait_for_timeout(300)
    assert pg.locator('[data-act=snd-set]').count() == 2, 'Perfil › Sonidos'
    app.click('[data-act=snd-set][data-v="0"]', 300)
    assert app.ev('S.sndOff') is True
    app.ev("(()=>{SFX.play('clang')})()")
    assert app.errors == []
