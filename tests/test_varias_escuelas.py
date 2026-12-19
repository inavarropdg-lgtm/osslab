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
