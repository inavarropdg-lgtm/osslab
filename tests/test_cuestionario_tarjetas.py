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
    assert pg.locator('.dk65-card:not([hidden]) [data-act="o1ge"]').count() == 0, 'Sin academia no sale ningún horario por defecto'
    assert pg.locator('.dk65-card:not([hidden]) [data-act="join-open"]').count() == 1
    pg.click('.dk65-card:not([hidden]) [data-act="o1ge-off"]')
    pg.wait_for_timeout(300)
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
    nube = pg.evaluate("__ossEval('supaOn()')")
    assert pg.locator('#in67 [data-i73]').count() == (3 if nube else 2), 'Saltar lleva al final: nuevo, (ya tengo cuenta) o academia'
    pg.wait_for_timeout(3000)
    assert pg.locator('#in67').count() == 1, 'Al terminar no desaparece: espera a que elijas'
    pg.click('#in67 [data-i73=acad]')
    pg.wait_for_timeout(1200)
    assert pg.evaluate("__ossEval('SC.on')") is True, 'Dirijo una academia abre el panel del profe'
    pg.evaluate("__ossEval('(()=>{SC.on=false;render()})()')")
    pg.reload()
    pg.wait_for_timeout(400)
    pg.click('#in67 .pl66-x')
    pg.wait_for_timeout(500)
    pg.click('#in67 [data-i73=new]')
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


def test_horario_segun_academia(app):
    pg = app.pg
    app.fresh()
    pg.click('.cv49-go')
    pg.wait_for_timeout(300)
    assert pg.locator('[data-act="o1ge"]').count() == 0, 'Sin academia: ningún horario'
    assert 'Guardia Electi' not in pg.inner_text('#app')
    # vinculado a una academia con horario: se cargan SUS clases
    app.ev("""(()=>{S.link={acc:'cloud:a9',status:'pendiente',rid:'r9',name:'Academia Norte',city:'Bilbao'};
      clMirror({academy_id:'a9',code:'OSS-NORTE',name:'Academia Norte',city:'Bilbao',classes:[{id:'n1',dow:1,time:'19:00',name:'BJJ Gi',mod:'gi',grp:'mix'},{id:'n2',dow:3,time:'20:00',name:'No-Gi',mod:'nogi',grp:'mix'}]},null,null);render()})()""")
    pg.wait_for_timeout(300)
    assert pg.locator('[data-act="o1ge"]').count() == 2, 'Las clases de tu academia'
    assert 'Academia Norte' in pg.inner_text('#app')
    # vinculado pero sin horario publicado: días a mano
    app.ev("""(()=>{clMirror({academy_id:'a9',code:'OSS-NORTE',name:'Academia Norte',city:'Bilbao',classes:[]},null,null);render()})()""")
    pg.wait_for_timeout(300)
    assert pg.locator('[data-act="o1ge"]').count() == 0 and pg.locator('[data-act="o1bjj"]').count() == 7
    assert 'aún no ha publicado su horario' in pg.inner_text('#app')
    assert app.errors == []
