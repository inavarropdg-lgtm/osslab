"""v38 · Popups con entrada de juego y avatar compañero."""

ON = "(()=>{window.__ossNoFlash=0;S.cfb=Object.assign(fbS(),{on:false});S.fbOpen=false;S.tipsOff=true;document.querySelectorAll('.tipov,#tiplayer').forEach(e=>e.remove());S.fl=null;S.flOpen=false;FLS=0;S.cmp={};CMP.n=null;CMP.q=[];render();return 1})()"


def test_hitos_se_estrellan_y_lo_demas_desliza(app):
    app.onboarding()
    app.ev(ON)
    app.ev("(()=>{flPush({k:'month',key:1,n:1});flPush({k:'badge',key:'first'});save();render()})()")
    app.pg.wait_for_timeout(1800)
    assert app.pg.locator('.fl63.in-slam').count() == 1, 'El hito debe entrar estrellándose'
    assert app.pg.locator('.fl63 .fl64-av').count() == 1, 'La tarjeta lleva el avatar'
    app.click('[data-act=fl-next]', 60)
    assert app.pg.locator('.fl63.out').count() == 1, 'Al pasar, sale hacia la derecha'
    app.pg.wait_for_timeout(900)
    assert app.pg.locator('.fl63.in-slide').count() == 1, 'La insignia entra deslizando'
    app.click('[data-act=fl-next]', 700)
    assert app.pg.locator('.fl63').count() == 0
    assert app.errors == []


def test_avatar_celebra_al_registrar(app):
    app.onboarding()
    app.ev(ON)
    app.ev("(()=>{flDetect=function(){};S.cmp.day=iso(today());render()})()")
    app.ev("(()=>{matRaw().push({date:iso(today()),min:60});save();render()})()")
    app.pg.wait_for_timeout(1400)
    assert app.pg.locator('.cp64.on').count() == 1, 'El avatar debe aparecer al registrar'
    txt = app.pg.inner_text('.cp64')
    assert 'Registrado' in txt and 'esta semana' in txt
    assert app.pg.locator('.cp64-av').count() == 1
    app.pg.click('.cp64-x')
    app.pg.wait_for_timeout(600)
    assert app.pg.locator('.cp64').count() == 0
    assert app.errors == []


def test_pendiente_una_vez_al_dia_y_nunca_con_molestias(app):
    app.onboarding()
    app.ev("(()=>{S.a.days=[dowOf(today())];S.ck={};S.a.pain=['rodilla'];save()})()")
    app.ev(ON)
    app.ev("(()=>{flDetect=function(){};render()})()")
    app.pg.wait_for_timeout(3400)
    assert app.pg.locator('.cp64').count() == 0, 'Con molestias no empuja a nada'
    app.ev("(()=>{S.a.pain=[];S.cmp={};CMP.q=[];render()})()")
    app.pg.wait_for_timeout(3400)
    assert 'Hoy hay clase' in app.pg.inner_text('.cp64')
    app.pg.click('.cp64-b')
    app.pg.wait_for_timeout(500)
    assert app.ev('S.tab') == 'hoy'
    app.ev('render()')
    app.pg.wait_for_timeout(3400)
    assert app.pg.locator('.cp64').count() == 0, 'Solo una vez al día'
    assert app.errors == []
