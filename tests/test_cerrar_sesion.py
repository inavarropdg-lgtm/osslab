"""v82: cerrar sesión no borra el móvil si no se ha podido guardar en la nube; texto de la academia en la nube."""
from test_alta_directa import mundo  # noqa: F401
from test_cuenta_nube import crear_cuenta
from test_academia_nube import entrar


def test_sin_conexion_no_borra_y_permite_forzar(mundo):
    sb, movil, aid = mundo
    A = movil()
    A.fresh()
    crear_cuenta(A, 'Ana Gil', 'ana@test.local', '611000111', 'ana-12345', sb=sb)
    A.pg.wait_for_timeout(1000)
    A.ev("(()=>{S.acctOpen=true;ACC.step='done';render()})()")
    # se corta la conexión con la nube
    A.pg.route('**/rest/v1/app_state**', lambda r: r.abort())
    A.click('[data-act=acc-out]', 1500)
    assert A.ev('!!uid()'), 'Sigue con la sesión abierta'
    assert A.ev("!!localStorage.getItem('rendai-v17')"), 'No borra los datos del móvil'
    assert 'no están guardados' in A.pg.inner_text('#app')
    assert A.pg.locator('[data-act=acc-out-force]').count() == 1
    # con conexión, cierra y guarda antes
    A.pg.unroute('**/rest/v1/app_state**')
    A.click('[data-act=acc-out]', 2500)
    assert not A.ev('!!uid()') and not A.ev("!!localStorage.getItem('rendai-v17')")
    assert any(r['user_id'] == sb.users['ana@test.local']['id'] for r in sb.t['app_state'])


def test_texto_ajustes_academia_en_la_nube(mundo):
    sb, movil, aid = mundo
    P = movil()
    entrar(P, 'profe@osslab.test', 'profe-123')
    P.pg.wait_for_timeout(1200)
    P.ev("(()=>{SU.view='ajustes';scRe()})()")
    P.pg.wait_for_timeout(300)
    t = P.pg.inner_text('#app')
    assert 'se guarda en tu cuenta de academia' in t and 'solo en este navegador' not in t
