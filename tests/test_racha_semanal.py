"""v36 · Racha semanal: objetivo elegido, días distintos, semanas congeladas y comodín."""


def _setup(app, semanas, extra=''):
    """semanas: {k: dias} → k semanas atrás (0 = esta), con 'dias' días distintos entrenados."""
    app.onboarding()
    js = ("(()=>{S.log.mat=[];S.log.ses=[];S.ex={};S.str=null;"
          + "".join(f"for(let d=0;d<{n};d++)matRaw().push({{date:iso(addD(fromIso(strMon({k})),d)),min:60}});"
                    for k, n in semanas.items())
          + extra + "save();render();return strCalc()})()")
    return app.ev(js)


def test_racha_avanza_y_cuenta_dias_distintos(app):
    c = _setup(app, {3: 2, 2: 2, 1: 2},
               extra="matRaw().push({date:iso(fromIso(strMon(1))),min:30});")  # mismo día dos veces
    assert c['run'] == 3 and c['best'] == 3
    assert c['cur']['n'] == 0 and c['cur']['g'] == 2
    txt = app.ev('streakTxt()')
    assert 'Racha de 3 semanas' in txt and 'llevas 0 de 2' in txt
    assert 'mantener' not in txt and 'perder' not in txt
    # una semana con 1 día (aunque sean 2 sesiones el mismo día) no cumple el objetivo de 2
    c = _setup(app, {2: 2, 1: 1}, extra="matRaw().push({date:iso(fromIso(strMon(1))),min:30});")
    assert c['run'] == 0 and c['best'] == 1
    assert 'Semana 1 de tu nueva racha' in app.ev('streakTxt()')
    assert app.errors == []


def test_semana_de_lesion_congela(app):
    c = _setup(app, {3: 2, 1: 2}, extra="S.str={goals:{},fz:{[strMon(2)]:'lesion'}};")
    assert c['run'] == 2, 'La semana de lesión no debe romper la racha'
    assert c['hist'][app.ev('strMon(2)')]['k'] == 'fz'
    # Marcar esta semana desde la hoja
    app.ev("(()=>{S.tab='hoy';S.strOpen=true;render()})()")
    app.pg.wait_for_timeout(200)
    assert app.pg.locator('.s62').count() == 1
    app.click('[data-act=str-fz][data-v="' + app.ev('strMon(0)') + '|descarga"]', 300)
    assert app.ev('S.str.fz[strMon(0)]') == 'descarga'
    assert '❄️' in app.ev('streakTxt()')
    assert app.errors == []


def test_comodin_cubre_una_semana_floja(app):
    c = _setup(app, {6: 2, 5: 2, 4: 2, 3: 2, 1: 2})  # semana -2 sin entrenar
    assert c['hist'][app.ev('strMon(2)')]['k'] == 'jok'
    assert c['run'] == 5 and c['jok'] == 0
    # sin comodín, otra semana floja sí rompe
    c = _setup(app, {6: 2, 5: 2, 4: 2, 3: 2, 1: 0})
    assert c['run'] == 0 and c['best'] == 4
    assert app.errors == []


def test_objetivo_propio_solo_desde_esta_semana(app):
    _setup(app, {2: 2, 1: 2, 0: 2})
    assert app.ev('strCalc().run') == 3
    app.ev("(()=>{S.strOpen=true;render()})()")
    app.pg.wait_for_timeout(200)
    app.click('[data-act=str-goal][data-v="3"]', 300)
    assert app.ev('strGoal()') == 3
    c = app.ev('strCalc()')
    assert c['run'] == 2 and c['cur']['g'] == 3, 'Subir el objetivo no debe romper las semanas pasadas'
    assert 'llevas 2 de 3' in app.ev('streakTxt()')
    app.click('[data-act=str-close]', 300)
    assert app.pg.locator('.s62').count() == 0
    assert app.errors == []


def test_con_molestias_sugiere_congelar_no_entrenar(app):
    _setup(app, {1: 2}, extra="S.a.pain=['rodilla'];")
    txt = app.ev('streakTxt()')
    assert 'Congela la semana' in txt or 'congela la semana' in txt.lower()
    assert 'registra' not in txt
    assert app.errors == []
