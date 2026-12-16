"""v39 · Flash de inicio y cuestionario inicial en tarjetas."""


def _deck(app):
    pg = app.pg
    app.fresh()
    app.ev("(()=>{window.__ossNoFlash=0;render()})()")
    pg.click('.cv49-go')
    pg.wait_for_timeout(500)


def _cur(app):
    return app.ev("S.ob.ci&&S.ob.ci[S.ob.step]||0")


def test_preguntas_en_tarjetas(app):
    pg = app.pg
    _deck(app)
    assert app.ev('S.ob.step') == 'p1'
    assert pg.locator('.dk65-card:not([hidden])').count() == 1, 'Una pregunta cada vez'
    assert pg.locator('.dk65-card').count() >= 5
    assert pg.locator('.dk65-card.in-slam').count() == 1, 'La primera entra estrellándose'
    assert not pg.is_visible('#obnext'), 'Continuar solo en la última tarjeta'
    # una sola respuesta: pasa sola
    pg.click('[data-act="o1"][data-k="modal"][data-v="gi"]')
    pg.wait_for_timeout(900)
    assert _cur(app) == 1, 'Al elegir modalidad debe pasar a la siguiente tarjeta'
    assert pg.locator('.dk65-card.in-r:not([hidden])').count() == 1, 'Entra deslizando'
    pg.click('[data-act="o1"][data-k="belt"][data-v="azul"]')
    pg.wait_for_timeout(900)
    assert 'Grados' in pg.inner_text('.dk65-card:not([hidden])')
    assert pg.inner_text('.dk65-card:not([hidden]) .dk65-go') in ('Saltar', 'Siguiente'), 'Los grados no bloquean'
    app.click('.dk65-card:not([hidden]) [data-act=dk-next]', 600)
    # varias respuestas: no pasa sin elegir
    i = _cur(app)
    app.click('.dk65-card:not([hidden]) [data-act=dk-next]', 500)
    assert _cur(app) == i, 'Sin días de BJJ no debe avanzar'
    if pg.locator('.dk65-card:not([hidden]) [data-act="o1ge"]').count():
        pg.evaluate("[...document.querySelectorAll('.dk65-card:not([hidden]) [data-act=o1ge]')].find(e=>e.dataset.v.startsWith('g01')).click()")
    else:
        pg.click('.dk65-card:not([hidden]) [data-act="o1bjj"][data-v="1"]')
    pg.wait_for_timeout(300)
    app.click('.dk65-card:not([hidden]) [data-act=dk-next]', 600)
    assert _cur(app) == i + 1
    # atrás vuelve a la tarjeta anterior
    app.click('.dk65-card:not([hidden]) [data-act=dk-prev]', 600)
    assert _cur(app) == i
    app.click('.dk65-card:not([hidden]) [data-act=dk-next]', 600)
    app.click('.dk65-card:not([hidden]) [data-act=dk-next]', 600)  # físico: opcional
    pg.click('.dk65-card:not([hidden]) [data-act="o1durp"][data-v="30"]')
    pg.wait_for_timeout(900)
    pg.click('.dk65-card:not([hidden]) [data-act="o1"][data-k="place"][data-v="ambas"]')
    pg.wait_for_timeout(500)
    assert pg.is_visible('#obnext'), 'En la última tarjeta aparece Continuar'
    app.click('[data-act=o-next]', 600)
    assert app.ev('S.ob.step') in ('p2', 'pa'), 'Debe pasar al siguiente paso'
    assert app.ev("({p1:1,p2:1,pa:1,p3:1})[S.ob.step]") == 1
    assert app.errors == []


def test_flash_de_inicio(browser, app_url):
    """Sin sesión: intro completa al cargar, siempre, y termina en «Comenzar». Con sesión: flash corto."""
    pg = browser.new_page(viewport={'width': 390, 'height': 844})
    errs = []
    pg.on('pageerror', lambda e: errs.append(str(e)))
    pg.route('**/fonts.g*/**', lambda r: r.abort())
    pg.goto(app_url)
    pg.wait_for_timeout(400)
    assert pg.locator('#in67').count() == 1, 'Sin sesión sale la intro completa'
    assert pg.locator('#in67 .bl72 svg path').count() == 4, 'El cinturón que se ata y se convierte en el logo'
    assert '360 Coach' in pg.inner_text('#in67') and 'dentro y fuera del tatami' in pg.inner_text('#in67')
    pg.wait_for_timeout(5000)
    assert pg.locator('#in67 .pl66-bars i.d').count() == 1, 'Avanza sola'
    pg.click('#in67 .pl66-x')
    pg.wait_for_timeout(500)
    assert pg.locator('#in67 .i73-go').count() == 1, 'Saltar lleva al final con Comenzar'
    pg.wait_for_timeout(3000)
    assert pg.locator('#in67').count() == 1, 'Al terminar no desaparece: espera a Comenzar'
    pg.click('#in67 .i73-go')
    pg.wait_for_timeout(1200)
    assert pg.locator('#in67').count() == 0
    assert pg.evaluate("__ossEval('S.ob&&S.ob.step')") == 'p1', 'Comenzar empieza el cuestionario'
    pg.reload()
    pg.wait_for_timeout(400)
    assert pg.locator('#in67').count() == 1, 'Sin sesión, sale cada vez que carga'
    # con sesión abierta: solo el flash corto
    pg.evaluate("__ossEval('(()=>{S.a=clone(EXAMPLE);S.phaseApp=true;S.ob=null;save()})()')")
    pg.reload()
    pg.wait_for_timeout(300)
    assert pg.locator('#in67').count() == 0, 'Con sesión abierta no hay intro'
    assert pg.locator('#sp65 .bl72.fast').count() == 1, 'Solo el flash corto'
    pg.click('#sp65')
    pg.wait_for_timeout(600)
    assert pg.locator('#sp65').count() == 0, 'Tocando se salta'
    pg.close()
    assert errs == []
