"""Academia en la nube: profesor y alumno en móviles distintos (Supabase simulado).

Recorre el demo completo: el profesor entra con contraseña y abre su academia, el alumno se une
con el código, el profesor le acepta, el alumno apunta su clase, el profesor la confirma y al
alumno le cuenta. También: reportar un problema y salir de la academia.
"""
import pytest

from conftest import App
from fake_supabase import FakeSupabase


@pytest.fixture
def mundo(browser, cloud_url):
    sb = FakeSupabase()
    profe = sb.add_user('profe@osslab.test', 'profe-123', 'Profe Electi')
    alumno = sb.add_user('ana@osslab.test', 'ana-12345', 'Ana')
    aid = sb.add_academy(profe, 'Guardia Electi Jiu-Jitsu', 'El Campello', 'OSS-ELECTI')
    pages = []

    def movil():
        ctx = browser.new_context(viewport={'width': 390, 'height': 844})
        pg = ctx.new_page()
        sb.attach(pg)
        a = App(pg, cloud_url)
        pages.append(ctx)
        return a

    yield sb, movil, dict(profe=profe, alumno=alumno, aid=aid)
    for c in pages:
        c.close()


def entrar(app, email, pw):
    pg = app.pg
    app.fresh()
    app.click('[data-act=acct-open]', 500)
    pg.fill('#acc-email', email)
    pg.dispatch_event('#acc-email', 'input')
    pg.check('#acc-cons')
    pg.fill('#acc-pw', pw)
    app.click('[data-act=acc-pw]', 2500)


def test_demo_completo(mundo):
    sb, movil, ids = mundo

    # --- El profesor entra con contraseña y aparece directamente en su academia ---
    P = movil()
    entrar(P, 'profe@osslab.test', 'profe-123')
    assert P.ev('SC.on') is True, 'El profesor no entra en su academia'
    assert P.ev('SC.cur') == 'cloud:' + ids['aid']
    assert P.ev('scD().members.length') == 0, 'La academia real no debe traer alumnos inventados'
    P.pg.wait_for_timeout(1800)  # sube la academia
    pub = sb.t['academy_pub'][0]
    assert pub['code'] == 'OSS-ELECTI' and len(pub['classes']) == 16, 'No publica el horario'
    assert sb.t['academy_state'], 'No guarda la academia en la nube'

    # --- Una contraseña mal escrita da un error claro ---
    X = movil()
    entrar(X, 'ana@osslab.test', 'mal-mal-mal')
    assert 'incorrectos' in X.pg.inner_text('body')

    # --- La alumna entra y se une con el código ---
    A = movil()
    entrar(A, 'ana@osslab.test', 'ana-12345')
    pg = A.pg
    pg.click('.cv49-go')
    pg.wait_for_timeout(400)
    A.click('[data-act=join-open]')
    pg.fill('#js-code', 'oss-electi')
    A.click('[data-act=join-check]', 1200)
    pg.fill('#js-name', 'Ana López')
    A.click('[data-act=join-share]')
    pg.fill('#js-name', 'Ana López')
    A.click('[data-act=join-send]', 1500)
    reqs = sb.t['join_requests']
    assert len(reqs) == 1 and reqs[0]['display_name'] == 'Ana López', 'La solicitud no llega a la nube'
    assert A.ev('S.link.rid') == reqs[0]['id']
    A.click('[data-act=join-close]')
    pg.click('[data-act="o1"][data-k="modal"][data-v="gi"]')
    A.onboarding(join=True)

    # --- El profesor ve la solicitud y la acepta ---
    P.ev('clPullStaff()')
    P.pg.wait_for_timeout(800)
    P.ev("(()=>{SU.view='alumnos';render()})()")
    P.pg.wait_for_timeout(400)
    assert P.pg.locator('.rq54-i').count() == 1, 'El profesor no ve la solicitud'
    P.click('[data-sc=rq-ok]', 2200)
    assert len(sb.t['member_pub']) == 1 and sb.t['member_pub'][0]['profile_id'] == ids['alumno']
    assert reqs[0]['status'] == 'aceptada'

    # --- La alumna queda vinculada y apunta la clase de hoy ---
    A.ev('clPullStudent()')
    pg.wait_for_timeout(1200)
    assert A.ev('S.link.status') == 'vinculado'
    hay_clase = A.ev("(linkAcad().classes||[]).some(c=>c.dow===dw(today()))")
    if hay_clase:
        A.ev("(()=>{matRaw().push({date:iso(today()),type:'normal',min:60,rpe:6});save();render()})()")
        pg.wait_for_timeout(300)
        A.ev('clPullStudent()')
        pg.wait_for_timeout(1200)
        claims = sb.t['att_claims']
        assert len(claims) == 1, 'La clase de la alumna no llega al profesor'
        key = claims[0]['key']
        assert A.ev("S.log.mat.filter(e=>e.date===iso(today())).length") == 0, 'Sin confirmar no debe contar'

        # --- El profesor la confirma ---
        P.ev('clPullStaff()')
        P.pg.wait_for_timeout(800)
        assert P.ev(f"Object.keys((scD().log['{key}']||{{}}).self||{{}}).length") == 1
        P.ev(f"scAct('att-accept','{key}')")
        P.pg.wait_for_timeout(2000)
        assert key in sb.t['member_pub'][0]['data']['att']

        # --- A la alumna le cuenta ---
        A.ev('clPullStudent()')
        pg.wait_for_timeout(1200)
        assert A.ev("matRaw().find(e=>e.date===iso(today())).ok") is True
        assert A.ev("S.log.mat.filter(e=>e.date===iso(today())).length") == 1, 'Confirmada debe contar'

    # --- Reportar un problema ---
    A.ev("(()=>{S.view='prof';render()})()")
    pg.wait_for_timeout(400)
    pg.fill('#fb-text', 'No encuentro dónde cambiar mis días')
    A.click('[data-act=fb-send]', 1200)
    assert sb.t['feedback'] and sb.t['feedback'][0]['user_id'] == ids['alumno']
    assert 'Enviado' in pg.inner_text('body')

    # --- Salir de la academia ---
    A.ev("(()=>{window.confirm=()=>true;act26(null,'join-leave')})()")
    pg.wait_for_timeout(1200)
    assert sb.t['member_pub'] == [] and reqs[0]['status'] == 'cancelada'
    P.ev('clPullStaff()')
    P.pg.wait_for_timeout(800)
    assert P.ev("scD().members[0].link.left") is not None, 'El profesor no se entera de la baja'

    for app in (P, A):
        assert app.errors == [], app.errors


def test_alta_academia_real(mundo):
    """«Crear tu academia» y «Entrar» de Escuelas usan cuentas reales, no el móvil."""
    sb, movil, ids = mundo
    P = movil()
    pg = P.pg
    P.fresh()
    # Entrar desde Escuelas con la cuenta del profesor
    P.ev("(()=>{scLoad();SC.on=true;SC.authed=false;SU.page=null;render()})()")
    pg.wait_for_timeout(400)
    P.click('[data-sc=go-login]', 500)
    pg.fill('#sc-f-mail', 'profe@osslab.test')
    pg.fill('#sc-f-pass', 'profe-123')
    P.click('[data-sc=login-go]', 100)
    pg.wait_for_timeout(2500)
    assert P.ev('SC.cur') == 'cloud:' + ids['aid'], 'Entrar en Escuelas no abre la academia de la nube'
    # Una cuenta sin academia ve «Crea tu academia» y la crea en la nube
    sb.add_user('nuevo@osslab.test', 'nuevo-123', 'Nuevo')
    N = movil()
    N.fresh()
    N.ev("(()=>{SC.on=true;SC.authed=false;SU.page='login';render()})()")
    N.pg.wait_for_timeout(300)
    N.pg.fill('#sc-f-mail', 'nuevo@osslab.test')
    N.pg.fill('#sc-f-pass', 'nuevo-123')
    N.click('[data-sc=login-go]', 100)
    N.pg.wait_for_timeout(2000)
    assert N.pg.locator('[data-sc=cl-create]').count() == 1, 'Sin academia debe ofrecer crearla'
    assert P.errors == [] and N.errors == []
