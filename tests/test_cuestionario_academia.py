"""v80: al crear la academia, el profe pasa por el cuestionario completo antes de entrar al panel."""
from test_alta_directa import mundo  # noqa: F401


def test_cuestionario_academia_completo(mundo):
    sb, movil, aid = mundo
    N = movil()
    N.fresh()
    N.ev("(()=>{SC.on=true;SC.authed=false;SU.page='signup';render()})()")
    N.pg.wait_for_timeout(300)
    N.pg.fill('#sc-f-sch', 'Nueva Academia')
    if N.pg.locator('#sc-f-name').count():
        N.pg.fill('#sc-f-name', 'Profe Nuevo')
    N.pg.fill('#sc-f-mail', 'nuevo@test.local')
    N.pg.fill('#sc-f-pass', 'nuevo-1234')
    N.click('[data-sc=signup-go]', 2000)
    N.pg.goto(sb.confirm('nuevo@test.local'))
    N.pg.wait_for_timeout(3500)
    pg = N.pg
    # 1 · datos de la academia (nombre ya relleno), sin nombre no avanza
    assert 'Paso 1/10' in pg.inner_text('.sc-wz'), 'Al empezar sale el cuestionario de academia'
    assert pg.input_value('[data-wz80=sch]') == 'Nueva Academia'
    pg.fill('[data-wz80=sch]', '')
    N.click('[data-sc=wz-next]')
    assert 'Paso 1/10' in pg.inner_text('.sc-wz') and pg.locator('.sc-err').count() == 1
    pg.fill('[data-wz80=sch]', 'Nueva Academia BJJ')
    pg.fill('[data-wz80=city]', 'Alicante')
    pg.fill('[data-wz80=tag]', 'Oss siempre')
    N.click('[data-sc=wz-next]')
    # 2-4 · tipo, alumnos, niveles (con valores por defecto)
    for _ in range(3):
        N.click('[data-sc=wz-next]')
    # 5 · objetivos (obligatorio, máx 3)
    assert 'Paso 5/10' in pg.inner_text('.sc-wz')
    assert pg.locator('[data-sc=wz-next]').is_disabled()
    for g in ['retener', 'asist', 'nivel', 'comp']:
        N.click(f'[data-sc=wz80-goal][data-v={g}]')
    assert N.ev('SU.wz.a.goals.length') == 3
    N.click('[data-sc=wz-next]')
    # 6-8 · cómo enseñas, temporada, calendario
    for _ in range(3):
        N.click('[data-sc=wz-next]')
    # 9 · horario propuesto, editable
    assert 'Paso 9/10' in pg.inner_text('.sc-wz')
    n = pg.locator('.wz80-r').count()
    assert n >= 2
    N.click('[data-sc=wz80-add]')
    assert pg.locator('.wz80-r').count() == n + 1
    pg.fill('.wz80-r:last-child input[type=time]', '07:30')
    N.click('[data-sc=wz-next]')
    # 10 · código para alumnos
    code = N.ev('scD().school.code')
    assert 'Paso 10/10' in pg.inner_text('.sc-wz') and code in pg.inner_text('#wz80-code')
    assert code in pg.get_attribute('.wz80-wa', 'href').replace('%20', ' ').replace('%2F', '/') or 'wa.me' in pg.get_attribute('.wz80-wa', 'href')
    N.click('[data-sc=wz-next]', 2500)
    d = N.ev('scD()')
    assert d['cfg']['done'] and d['cfg']['goals'] == ['retener', 'asist', 'nivel']
    assert d['school']['name'] == 'Nueva Academia BJJ' and d['school']['city'] == 'Alicante' and d['school']['tag'] == 'Oss siempre'
    assert len(d['classes']) == n + 1 and any(c['time'] == '07:30' for c in d['classes'])
    assert pg.locator('.sc-wz').count() == 0, 'Tras el cuestionario entra al panel'
    # se publica para los alumnos
    pub = [p for p in sb.t['academy_pub'] if p['code'] == code]
    assert pub and pub[0]['name'] == 'Nueva Academia BJJ' and len(pub[0]['classes']) == n + 1
    assert N.errors == []
