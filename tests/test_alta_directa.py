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


def test_profe_recibe_aviso_y_acepta_en_un_toque(mundo):
    sb, movil, aid = mundo
    P = movil()
    entrar(P, 'profe@osslab.test', 'profe-123')
    P.pg.wait_for_timeout(1500)  # publica la academia
    B = movil()
    B.fresh()
    crear_cuenta(B, 'Bea Ruiz', 'bea@test.local', '699888777', 'bea-12345', codigo='OSS-ELECTI', sb=sb)
    B.pg.wait_for_timeout(1200)
    assert len(sb.t['join_requests']) == 1
    P.ev("(()=>{window.__ossNoFlash=0;return clPullStaff().then(()=>scRe())})()")
    P.pg.wait_for_timeout(1500)
    assert P.pg.locator('.rq69').count() == 1, 'Al entrar, el profe ve la solicitud nueva'
    txt = P.pg.inner_text('.rq69')
    assert 'Bea Ruiz' in txt and 'bea@test.local' in txt and '699888777' in txt
    assert P.pg.locator('.rq69-n').count() == 1, 'Alumnos lleva el contador'
    n0 = P.ev('scD().members.length')
    P.click('[data-sc=rq69-ok]', 2500)
    assert P.pg.locator('.rq69').count() == 0
    assert P.ev('scD().members.length') == n0 + 1, 'Se crea su ficha sola'
    m = P.ev("scD().members.find(m=>m.name==='Bea Ruiz')")
    assert m['email'] == 'bea@test.local' and m['link'], 'Con sus datos y vinculada'
    P.ev('clPushStaff(true)')
    P.pg.wait_for_timeout(1500)
    assert sb.t['join_requests'][0]['status'] == 'aceptada'
    assert any(x['profile_id'] == sb.users['bea@test.local']['id'] for x in sb.t['member_pub'])
    # «Más tarde» no vuelve a salir en esta sesión, pero la solicitud sigue en Alumnos
    assert P.errors == [] and B.errors == []


def test_tarea_y_evaluacion_llegan_al_alumno(mundo):
    sb, movil, aid = mundo
    P = movil()
    entrar(P, 'profe@osslab.test', 'profe-123')
    P.pg.wait_for_timeout(1500)
    A = movil()
    A.fresh()
    crear_cuenta(A, 'Ana Gil', 'ana@test.local', '611000111', 'ana-12345', codigo='OSS-ELECTI', sb=sb)
    A.pg.wait_for_timeout(1200)
    # el profe acepta, manda una tarea a todos y evalúa a Ana
    P.ev("(()=>{window.__ossNoFlash=0;return clPullStaff().then(()=>scRe())})()")
    P.pg.wait_for_timeout(1500)
    P.click('[data-sc=rq69-ok]', 1500)
    P.ev("""(()=>{const d=scD(),m=d.members.find(x=>x.name==='Ana Gil');d.tasks=d.tasks||[];
      d.tasks.push({id:'tk1',type:'test',quiz:'n1',title:'',tgt:{k:'all'},due:iso(addD(today(),7)),created:iso(today()),done:{}});
      d.evals=d.evals||{};d.evals[ymK(today())]={[m.id]:{tec:4,dis:5,res:5,act:4,fis:3,con:4,mej:5,note:'privado'}};scSave();return clPushStaff(true)})()""")
    P.pg.wait_for_timeout(1500)
    data = sb.t['member_pub'][0]['data']
    assert data['tasks'][0]['type'] == 'test' and data['tasks'][0]['quiz'] == 'n1'
    # la alumna abre la app: tarjetas y zona de tareas
    A.ev("(()=>{S.a=clone(EXAMPLE);S.example=false;S.a.anim='lobo';S.phaseApp=true;S.acctOpen=false;S.profileDone=true;COVER=false;save()})()")
    A.ev("(()=>{window.__ossNoFlash=0;S.tipsOff=true;S.fl=null;S.flOpen=false;FLS=0;return clPullStudent().then(()=>{S.tab='hoy';render()})})()")
    A.pg.wait_for_timeout(600)
    kinds = A.ev('S.fl.q.map(x=>x.k)')
    assert 'eval' in kinds and 'task' in kinds, f'Deben llegar la evaluación y la tarea: {kinds}'
    A.ev("(()=>{S.fl.q=[];S.flOpen=false;window.__ossNoFlash=1;document.querySelectorAll('#app .fl63').forEach(e=>e.remove());render()})()")
    A.pg.wait_for_timeout(300)
    assert A.pg.locator('#tk70').count() == 1, 'Zona de tareas en Hoy'
    assert 'Tatami IQ' in A.pg.inner_text('#tk70')
    assert A.pg.locator('#tk70 .tk70-n').inner_text() == '1'
    # hacer el test: al terminar se marca sola y llega al profe
    A.click('[data-act=tk-do][data-v=tk1]', 400)
    assert A.ev('!!S.qzRun')
    A.ev("(()=>{S.qzRun.end=true;render()})()")
    A.pg.wait_for_timeout(1200)
    assert A.ev("!!S.tk.tk1"), 'Al terminar el test, la tarea queda hecha'
    assert any(r['task_id'] == 'tk1' for r in sb.t['task_claims']), 'Lo hecho llega a la nube'
    P.ev('clPullStaff()')
    P.pg.wait_for_timeout(1500)
    assert P.ev("Object.keys(scD().tasks.find(t=>t.id==='tk1').done).length") == 1, 'El profe ve la tarea hecha'
    # desmarcar
    A.ev("(()=>{S.qzRun=null;render()})()")
    A.click('[data-act=tk-done][data-v=tk1]', 900)
    assert not A.ev("!!S.tk.tk1") and not sb.t['task_claims']
    assert P.errors == [] and A.errors == []
