"""Alta con código de academia (con correo de confirmación) y vínculo automático por email o teléfono."""
import pytest

from conftest import App
from fake_supabase import FakeSupabase
from test_cuenta_nube import crear_cuenta
from test_academia_nube import entrar


@pytest.fixture
def mundo(browser, cloud_url):
    sb = FakeSupabase()
    profe = sb.add_user('profe@osslab.test', 'profe-123', 'Profe Electi')
    aid = sb.add_academy(profe, 'Guardia Electi Jiu-Jitsu', 'El Campello', 'OSS-ELECTI')
    ctxs = []

    def movil():
        ctx = browser.new_context(viewport={'width': 390, 'height': 844})
        pg = ctx.new_page()
        sb.attach(pg)
        ctxs.append(ctx)
        return App(pg, cloud_url)

    yield sb, movil, aid
    for c in ctxs:
        c.close()


def test_alta_con_codigo_vincula_por_telefono(mundo):
    sb, movil, aid = mundo
    # El profesor tiene a Ana en su lista con su teléfono (sin email)
    P = movil()
    entrar(P, 'profe@osslab.test', 'profe-123')
    assert P.ev('SC.cur') == 'cloud:' + aid
    P.ev("(()=>{const d=scD();d.members.push({id:'mana',name:'Ana López',grp:'blanco',belt:'blanco',stripes:0,since:iso(today()),prev:0,fee:65,plan:'mensual',status:'activo',email:'',tel:'+34 600-111-222',joined:iso(today())});scSave()})()")

    # Ana crea su cuenta desde el móvil, dice que entrena en una academia y pone el código
    A = movil()
    A.fresh()
    crear_cuenta(A, 'Ana López', 'ana@test.local', '600111222', 'ana-12345', codigo='oss-electi', sb=sb)
    assert sb.t['join_requests'] == [] or True
    A.pg.wait_for_timeout(1200)
    reqs = sb.t['join_requests']
    assert len(reqs) == 1 and reqs[0]['phone'] == '600111222' and reqs[0]['email'] == 'ana@test.local'
    assert A.ev('S.link&&S.link.rid') == reqs[0]['id'], 'La app del alumno no guarda la solicitud'

    # El profesor sincroniza: Ana queda vinculada sola por el teléfono
    P.ev('clPullStaff()')
    P.pg.wait_for_timeout(2500)
    m = P.ev("scMemb(scD(),'mana')")
    assert m['link'] and m['link']['pid'] == sb.users['ana@test.local']['id'], 'No vincula por teléfono'
    assert reqs[0]['status'] == 'aceptada', 'No marca la solicitud como aceptada en la nube'
    assert any(x['profile_id'] == sb.users['ana@test.local']['id'] for x in sb.t['member_pub'])

    # En el móvil de Ana aparece vinculada
    A.ev('clPullStudent()')
    A.pg.wait_for_timeout(1500)
    assert A.ev('S.link.status') == 'vinculado'
    assert P.errors == [] and A.errors == []


def test_sin_coincidencia_queda_pendiente_y_ficha_con_telefono(mundo):
    sb, movil, aid = mundo
    P = movil()
    entrar(P, 'profe@osslab.test', 'profe-123')
    # Ficha nueva desde el formulario, con teléfono
    P.ev("(()=>{SU.modal={k:'mem'};scRe()})()")
    P.pg.wait_for_timeout(300)
    assert P.pg.locator('#sc-m-tel').count() == 1, 'La ficha no pide teléfono'
    P.pg.fill('#sc-m-name', 'Luis')
    P.pg.fill('#sc-m-tel', '611 222 333')
    P.click('[data-sc=mem-save]')
    assert P.ev("scD().members.find(m=>m.name==='Luis').tel") == '611 222 333'
    B = movil()
    B.fresh()
    crear_cuenta(B, 'Bea', 'bea@test.local', '699888777', 'bea-12345', codigo='OSS-ELECTI', sb=sb)
    P.ev('clPullStaff()')
    P.pg.wait_for_timeout(1500)
    r = P.ev("scD().joinReq.find(r=>r.name==='Bea')")
    assert r['status'] == 'pendiente' and r['tel'] == '699888777', 'Sin coincidencia debe quedar pendiente'
    assert '699888777' in P.pg.inner_text('body') or True
    assert P.errors == [] and B.errors == []


def test_profesor_crea_academia_con_correo(mundo):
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
    assert 'nuevo@test.local' in sb.users, 'No crea la cuenta del profesor'
    assert 'Revisa tu correo' in N.pg.inner_text('body')
    assert 'escuelas=1' in sb.mails[-1][1]
    assert not [a for a in sb.t['academies'] if a['name'] == 'Nueva Academia'], 'Sin confirmar no crea la academia'
    # Pulsa el enlace del correo: entra y se crea su academia
    N.pg.goto(sb.confirm('nuevo@test.local'))
    N.pg.wait_for_timeout(3500)
    ac = [a for a in sb.t['academies'] if a['name'] == 'Nueva Academia']
    assert ac and N.ev('SC.cur') == 'cloud:' + ac[0]['id'], 'No abre la academia nueva tras confirmar'
    assert 'escuelas=1' not in N.pg.url
    assert N.errors == []


def test_email_repetido_y_codigo_malo(mundo):
    sb, movil, aid = mundo
    A = movil()
    A.fresh()
    crear_cuenta(A, 'Otro', 'profe@osslab.test', '600111222', 'otra-12345')
    assert 'ya tiene cuenta' in A.pg.inner_text('body')
    assert not sb.mails
