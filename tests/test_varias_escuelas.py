"""v83: con la misma cuenta, varias escuelas con nombre distinto; cada una con su código y su cuestionario desde cero."""
from test_alta_directa import mundo  # noqa: F401
from test_academia_nube import entrar


def test_crear_y_cambiar_de_escuela(mundo):
    sb, movil, aid = mundo
    P = movil()
    entrar(P, 'profe@osslab.test', 'profe-123')
    P.pg.wait_for_timeout(1500)
    P.ev("(()=>{SU.view='ajustes';scRe()})()")
    P.pg.wait_for_selector('#ms83 .ms83-r')
    assert P.pg.locator('#ms83 .ms83-r').count() == 1
    # mismo nombre: no deja
    P.click('[data-sc=ms83-new]', 200)
    P.pg.fill('#ms83-n', 'guardia electi jiu-jitsu')
    P.click('[data-sc=ms83-create]', 400)
    assert P.pg.locator('#ms83 .sc-err').count() == 1
    # nombre distinto: escuela nueva con código propio y cuestionario desde cero
    P.pg.fill('#ms83-n', 'Electi Kids San Juan')
    P.pg.fill('#ms83-c', 'San Juan')
    P.click('[data-sc=ms83-create]', 3000)
    codes = sorted(a['code'] for a in sb.t['academies'])
    assert 'OSS-ELECTI' in codes and 'OSS-ELECTI2' in codes, codes
    assert P.ev('scD().school.code') == 'OSS-ELECTI2'
    assert 'Paso 1/10' in P.pg.inner_text('.sc-wz'), 'Empieza el cuestionario desde cero'
    assert P.pg.input_value('[data-wz80=sch]') == 'Electi Kids San Juan'
    # otra con nombre sin repetir palabra → código del nombre
    assert P.ev("ms83Base('Academia Lobo Blanco BJJ')") == 'BLANCO'
    # volver a la primera escuela
    P.ev("(()=>{SU.wz=null;MS83.list=null;SU.view='ajustes';scD().cfg.done=true;scRe()})()")
    P.pg.wait_for_selector('#ms83 [data-sc=ms83-open]')
    P.click('#ms83 [data-sc=ms83-open]', 2500)
    assert P.ev('scD().school.code') == 'OSS-ELECTI'
    assert P.errors == []


def _alta_escuela(N, sch, mail, pw):
    N.fresh()
    N.ev("(()=>{SC.on=true;SC.authed=false;SU.page='signup';render()})()")
    N.pg.wait_for_timeout(300)
    N.pg.fill('#sc-f-sch', sch)
    if N.pg.locator('#sc-f-name').count():
        N.pg.fill('#sc-f-name', 'Profe')
    N.pg.fill('#sc-f-mail', mail)
    N.pg.fill('#sc-f-pass', pw)
    N.click('[data-sc=signup-go]', 3000)


def test_alta_escuela_con_email_que_ya_tiene_cuenta(mundo):
    sb, movil, aid = mundo
    N = movil()
    # contraseña equivocada: no crea nada y lo explica
    _alta_escuela(N, 'Lobo Blanco BJJ', 'profe@osslab.test', 'otra-clave-1')
    assert 'la contraseña no coincide' in N.pg.inner_text('#app')
    assert len(sb.t['academies']) == 1
    # contraseña buena: crea la escuela en la misma cuenta y empieza el cuestionario
    _alta_escuela(N, 'Lobo Blanco BJJ', 'profe@osslab.test', 'profe-123')
    profe = sb.users['profe@osslab.test']['id']
    mine = [s for s in sb.t['academy_staff'] if s['user_id'] == profe]
    assert len(mine) == 2 and any(a['code'] == 'OSS-BLANCO' for a in sb.t['academies'])
    assert N.ev('scD().school.code') == 'OSS-BLANCO'
    assert 'Paso 1/10' in N.pg.inner_text('.sc-wz')
    # mismo nombre que una suya: la abre, no la duplica
    _alta_escuela(N, 'Guardia Electi Jiu-Jitsu', 'profe@osslab.test', 'profe-123')
    assert len(sb.t['academies']) == 2 and N.ev('scD().school.code') == 'OSS-ELECTI'
    assert N.errors == []
