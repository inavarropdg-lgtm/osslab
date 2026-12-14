"""«Tus primeros 90 días»: fase de iniciación para cinturón blanco sin rayas."""
import os

from conftest import PERFIL

AUDIT = open(os.path.join(os.path.dirname(__file__), 'audit.js'), encoding='utf8').read()
BLANCO = dict(PERFIL, belt='blanco')


def _contraste(app, donde):
    r = app.pg.evaluate(AUDIT)
    fallos = [f"{donde}: {x['txt']!r} contraste {x['cr']}" for x in r['t']]
    assert fallos == [], '\n'.join(fallos[:20])


def _semana(app, dias):
    app.ev(f"(()=>{{S.ini.start=iso(scAddD(today(),-{dias}));save();render()}})()")
    app.pg.wait_for_timeout(300)


def test_blanco_cero_rayas(app):
    pg = app.pg
    app.onboarding(BLANCO)
    # Al registrarse aparece la bienvenida.
    assert pg.locator('#i90-root [data-act=i90-go]').count() == 1, 'No aparece la bienvenida de los 90 días'
    _contraste(app, 'bienvenida')
    app.click('#i90-root [data-act=i90-go]')
    assert pg.locator('#i90-root .js-ov').count() == 0
    # Tarjeta en Hoy: semana 1, fase Sobrevivir.
    app.ev("(()=>{S.tab='hoy';render()})()")
    card = pg.inner_text('.i90c')
    assert 'semana 1/13' in card.lower() and 'Sobrevivir' in card
    _contraste(app, 'tarjeta Hoy')

    # Fase: prueba de paso.
    app.click('[data-act=i90-open][data-v=fase]')
    _contraste(app, 'fase')
    app.click('#i90-root [data-act=i90-pass][data-v=sob]')
    assert app.ev("S.ini.pass.sob") is True
    # Semana: hábitos.
    app.click('#i90-root [data-act=i90-open][data-v=semana]')
    app.click('#i90-root [data-act=i90-wk][data-v="0"]')
    assert app.ev("S.ini.wk[1]") == [0]
    _contraste(app, 'semana')
    app.click('#i90-root [data-act=i90-open][data-v=palmear]')
    _contraste(app, 'palmear')
    # Diario.
    app.click('#i90-root [data-act=i90-open][data-v=diario]')
    pg.fill('[data-i90j=tec]', 'Codo-rodilla: rodilla al codo, no al revés')
    pg.fill('[data-i90j=meta]', 'No estirar los brazos')
    app.click('#i90-root [data-act=i90-jm][data-v=si]')
    app.click('#i90-root [data-act=i90-jr]')
    assert app.ev("S.ini.jr.length") == 1 and app.ev("S.ini.jr[0].cum") == 'si'
    assert 2 in app.ev("S.ini.wk[1]"), 'Escribir el diario debe marcar el hábito del diario'
    _contraste(app, 'diario')
    app.click('#i90-root [data-act=i90-close]')

    # Se guarda al recargar.
    pg.reload()
    pg.wait_for_timeout(800)
    assert app.ev("S.ini.pass.sob") is True and app.ev("S.ini.jr.length") == 1
    assert pg.locator('#i90-root .js-ov').count() == 0, 'La bienvenida solo debe salir una vez'

    # Avanza en el tiempo: semana 5 → Escapar; semana 10 → Tu primer juego; día 95 → completado.
    _semana(app, 30)
    assert 'Escapar' in pg.inner_text('.i90c')
    _semana(app, 65)
    assert 'Tu primer juego' in pg.inner_text('.i90c')
    app.click('[data-act=i90-open][data-v=fase]')
    pg.fill('[data-i90g=guard]', 'Guardia cerrada')
    pg.dispatch_event('[data-i90g=guard]', 'input')
    assert app.ev("S.ini.game.guard") == 'Guardia cerrada'
    app.click('#i90-root [data-act=i90-close]')
    _semana(app, 95)
    assert 'Completados' in pg.inner_text('.i90c')
    assert app.errors == []


def test_no_sale_a_otros_cinturones(app):
    app.onboarding()  # azul
    assert app.ev("S.ini||null") is None
    assert app.pg.locator('.i90c').count() == 0


def test_ya_llevo_tiempo(app):
    app.onboarding(BLANCO)
    app.click('#i90-root [data-act=i90-off]')
    assert app.ev("S.ini.off") is True
    assert app.pg.locator('.i90c').count() == 0
    assert app.errors == []
