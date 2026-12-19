"""Demo en vivo (/demo/): registro desde cero de escuela y alumno con Supabase y correo simulados en el navegador.

Comprueba que la demo no llama nunca al Supabase real, que no toca los datos de la app real
(mismo dominio) y que el recorrido completo funciona: escuela → correo → cuestionario → código;
alumno en otra pestaña → correo → solicitud; la escuela la acepta y el alumno ve su academia.
"""
import os
import shutil
import tempfile

import pytest

ROOT = os.path.join(os.path.dirname(__file__), '..')


def _demo_copy(d):
    """La página de demo tal cual se publica, más el gancho de pruebas para leer el estado de la app."""
    from conftest import ANCHOR, HOOK
    html = open(os.path.join(ROOT, 'demo', 'index.html'), encoding='utf8').read()
    assert html.count(ANCHOR) == 1
    open(os.path.join(d, 'demo', 'index.html'), 'w', encoding='utf8').write(html.replace(ANCHOR, HOOK + ANCHOR, 1))


@pytest.fixture
def demo(browser):
    d = tempfile.mkdtemp(prefix='osslab_demo_')
    os.makedirs(os.path.join(d, 'demo'))
    _demo_copy(d)
    shutil.copy(os.path.join(ROOT, 'index.html'), os.path.join(d, 'index.html'))
    ctx = browser.new_context(viewport={'width': 390, 'height': 844})
    real = []
    ctx.route('**/*.supabase.co/**', lambda r: (real.append(r.request.url), r.abort()))
    ctx.route('**/fonts.g*/**', lambda r: r.abort())
    ctx.add_init_script('window.__ossNoFlash=1')
    pages = []

    def tab(path='demo/index.html'):
        pg = ctx.new_page()
        errs = []
        pg.on('pageerror', lambda e: errs.append(str(e)))
        pg.errors = errs
        pg.goto('file://' + os.path.join(d, path))
        pg.wait_for_timeout(500)
        pages.append(pg)
        return pg

    yield tab, real, ctx
    ctx.close()
    shutil.rmtree(d, ignore_errors=True)


def ev(pg, code):
    return pg.evaluate('c=>__ossEval(c)', code)


def abrir_correo(pg):
    pg.wait_for_selector('#dm-bar .dm-n', state='visible', timeout=5000)
    pg.click('#dm-bar [data-dm=inbox]')
    pg.click('#dm-box .dm-it >> nth=0')
    pg.click('#dm-box [data-dm=go]')
    pg.wait_for_timeout(2500)


def test_demo_aislada_y_recorrido_completo(demo):
    tab, real, ctx = demo
    # la app real (mismo dominio) tiene sus datos: la demo no los toca
    R = tab('index.html')
    R.evaluate("localStorage.setItem('osslab-auth','REAL');localStorage.setItem('rendai-v17','{\"real\":1}')")
    E = tab()
    assert E.locator('#dm-bar').count() == 1 and 'DEMO' in E.inner_text('#dm-bar')
    assert ev(E, "localStorage.getItem('osslab-auth')") is None, 'La demo no ve la sesión real'

    # ---------- escuela desde cero ----------
    ev(E, "(()=>{SC.on=true;SC.authed=false;SU.page='signup';render()})()")
    E.wait_for_timeout(300)
    E.fill('#sc-f-sch', 'Academia Lobo Blanco')
    if E.locator('#sc-f-city').count():
        E.fill('#sc-f-city', 'Alicante')
    if E.locator('#sc-f-name').count():
        E.fill('#sc-f-name', 'Profe Lobo')
    E.fill('#sc-f-mail', 'lobo@escuela.demo')
    E.fill('#sc-f-pass', 'lobo-1234')
    E.click('[data-sc=signup-go]')
    E.wait_for_timeout(1500)
    assert 'Revisa tu correo' in E.inner_text('#app'), 'Pide confirmar el correo'
    E.wait_for_selector('.dm-toast', timeout=4000)
    abrir_correo(E)
    assert 'Paso 1/10' in E.inner_text('.sc-wz'), 'Tras confirmar entra al cuestionario de escuela'
    for i in range(10):
        if 'Paso 5/10' in E.inner_text('.sc-wz'):
            E.click('[data-sc=wz80-goal][data-v=retener]')
            E.wait_for_timeout(150)
        E.click('[data-sc=wz-next]')
        E.wait_for_timeout(350)
    E.wait_for_timeout(1500)
    assert ev(E, 'SU.view') == 'plan' and 'Currículum' in E.inner_text('#app'), 'Al terminar enseña el plan anual generado'
    ev(E, "(()=>{SU.view='panel';scRe()})()")
    E.wait_for_timeout(300)
    assert E.locator('.sc85-hero').count() == 1, 'Inicio de la escuela'
    code = ev(E, 'scD().school.code')
    assert code == 'OSS-BLANCO', code

    # ---------- alumno en otra pestaña («otro móvil») ----------
    A = tab()
    assert ev(A, 'typeof uid==="function"&&!uid()'), 'Otra pestaña = otra persona sin sesión'
    A.click('[data-act=acct-open][data-v=signup]')
    A.wait_for_timeout(400)
    A.fill('#acc-su-name', 'Marta Alumna')
    A.dispatch_event('#acc-su-name', 'input')
    A.fill('#acc-email', 'marta@alumna.demo')
    A.dispatch_event('#acc-email', 'input')
    A.fill('#acc-su-tel', '600111222')
    A.dispatch_event('#acc-su-tel', 'input')
    A.click('[data-act=acc-su-ac][data-v="1"]')
    A.fill('#acc-su-code', code)
    A.dispatch_event('#acc-su-code', 'input')
    A.fill('#acc-su-pw', 'marta-1234')
    A.check('#acc-cons')
    A.click('[data-act=acc-signup]')
    A.wait_for_timeout(1500)
    assert A.locator('.chk61').count() == 1, 'Alumno: «Revisa tu correo»'
    abrir_correo(A)
    assert ev(A, '!!uid()'), 'El alumno entra tras confirmar'
    A.wait_for_timeout(1500)
    assert ev(A, 'S.link&&S.link.status') == 'pendiente', 'Solicitud enviada a la escuela'

    # ---------- la escuela acepta ----------
    ev(E, "(()=>{window.__ossNoFlash=0;return clPullStaff().then(()=>scRe())})()")
    E.wait_for_timeout(1500)
    assert E.locator('[data-sc=rq69-ok]').count() == 1, 'A la escuela le llega la solicitud'
    E.click('[data-sc=rq69-ok]')
    E.wait_for_timeout(2500)
    assert ev(E, "scD().members.some(m=>m.name==='Marta Alumna'&&m.link)")

    # ---------- el alumno ya es de la escuela ----------
    ev(A, "(()=>{return clPullStudent().then(()=>render())})()")
    A.wait_for_timeout(1500)
    assert ev(A, 'S.link&&S.link.status') == 'vinculado'
    assert ev(A, 'linkAcad().school.code') == code

    # nada salió hacia el Supabase real y la app real sigue intacta
    assert real == [], real
    assert R.evaluate("localStorage.getItem('osslab-auth')") == 'REAL'
    assert R.evaluate("localStorage.getItem('rendai-v17')") == '{"real":1}'
    for p in (E, A):
        assert p.errors == [], p.errors


def test_escuela_de_ejemplo_y_reinicio(demo):
    tab, real, ctx = demo
    E = tab()
    # el profe de ejemplo entra con contraseña y ve la escuela llena
    E.click('[data-act=acct-open][data-v=login]')
    E.wait_for_timeout(300)
    E.fill('#acc-email', 'profe@demo.osslab')
    E.dispatch_event('#acc-email', 'input')
    E.fill('#acc-pw', 'demo1234')
    E.click('[data-act=acc-pw]')
    E.wait_for_timeout(3000)
    assert ev(E, 'SC.on&&scD().school.code') == 'OSS-DEMO'
    assert ev(E, 'scD().members.length') > 10 and E.locator('.sc85-b').count() == 4
    # olvidé mi contraseña: el correo llega a la bandeja
    n = ev(E, 'OSS_DEMO_API.db().mails.length')
    ev(E, "fetch(SUPA.url+'/auth/v1/recover',{method:'POST',headers:{apikey:'x','Content-Type':'application/json'},body:JSON.stringify({email:'profe@demo.osslab'})})")
    E.wait_for_timeout(900)
    assert ev(E, 'OSS_DEMO_API.db().mails.length') == n + 1
    # reiniciar borra la demo
    E.click('#dm-bar [data-dm=reset]')
    E.click('#dm-rs [data-dm=rs-yes]')
    E.wait_for_timeout(1500)
    assert ev(E, "OSS_DEMO_API.db().mails.length") == 0 and ev(E, '!uid()')
    assert real == []
    assert E.errors == []


def test_intro_real_sin_atajos(browser):
    """Sin desactivar la intro: la intro de 10 s termina en «¿Cómo entras?» y «Dirijo una academia» abre las escuelas."""
    d = tempfile.mkdtemp(prefix='osslab_demo_')
    os.makedirs(os.path.join(d, 'demo'))
    _demo_copy(d)
    ctx = browser.new_context(viewport={'width': 390, 'height': 844})
    ctx.route('**/*.supabase.co/**', lambda r: r.abort())
    ctx.route('**/fonts.g*/**', lambda r: r.abort())
    pg = ctx.new_page()
    errs = []
    pg.on('pageerror', lambda e: errs.append(str(e)))
    pg.goto('file://' + os.path.join(d, 'demo', 'index.html'))
    pg.wait_for_selector('[data-i73=acad]', timeout=20000)
    pg.click('[data-i73=acad]')
    pg.wait_for_timeout(800)
    assert pg.evaluate("c=>__ossEval(c)", 'SC.on') is True
    assert pg.locator('#dm-bar').is_visible()
    assert errs == [], errs
    ctx.close()
    shutil.rmtree(d, ignore_errors=True)


def test_alumna_de_ejemplo(demo):
    tab, real, ctx = demo
    A = tab()
    A.click('[data-act=acct-open][data-v=login]')
    A.wait_for_timeout(300)
    A.fill('#acc-email', 'alumno@demo.osslab')
    A.dispatch_event('#acc-email', 'input')
    A.fill('#acc-pw', 'demo1234')
    A.click('[data-act=acc-pw]')
    A.wait_for_timeout(3000)
    assert ev(A, '!!uid()') and not ev(A, 'SC.on'), 'Entra como alumna'
    A.wait_for_timeout(2500)
    assert ev(A, 'S.phaseApp&&!!S.a'), 'La alumna de ejemplo entra directa a la app con su plan'
    assert ev(A, 'S.link&&S.link.status') == 'vinculado'
    assert ev(A, 'linkAcad().school.code') == 'OSS-DEMO'
    assert len(ev(A, 'linkAcad().school.team')) == 3, 'Ve el equipo técnico de la escuela'
    # y el profe la tiene en su lista
    E = tab()
    E.click('[data-act=acct-open][data-v=login]')
    E.wait_for_timeout(300)
    E.fill('#acc-email', 'profe@demo.osslab')
    E.dispatch_event('#acc-email', 'input')
    E.fill('#acc-pw', 'demo1234')
    E.click('[data-act=acc-pw]')
    E.wait_for_timeout(3000)
    assert ev(E, "scD().members.some(m=>m.name==='Marta García'&&m.link)")
    assert real == [] and A.errors == [] and E.errors == []
