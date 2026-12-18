"""v79: ver contraseña, alumno aceptado dos veces sin fichas duplicadas y vínculo que se recupera de la nube."""
from test_alta_directa import mundo  # noqa: F401
from test_cuenta_nube import crear_cuenta
from test_academia_nube import entrar


def _profe_y_alumna(sb, movil):
    P = movil()
    entrar(P, 'profe@osslab.test', 'profe-123')
    P.pg.wait_for_timeout(1500)
    A = movil()
    A.fresh()
    crear_cuenta(A, 'Ana Gil', 'ana@test.local', '611000111', 'ana-12345', codigo='OSS-ELECTI', sb=sb)
    A.pg.wait_for_timeout(1200)
    P.ev("(()=>{window.__ossNoFlash=0;return clPullStaff().then(()=>scRe())})()")
    P.pg.wait_for_timeout(1500)
    P.click('[data-sc=rq69-ok]', 1500)
    return P, A


def test_ojo_contrasena(mundo):
    sb, movil, aid = mundo
    A = movil()
    A.fresh()
    A.click('[data-act=acct-open][data-v=signup]', 500)
    pw = A.pg.locator('input[autocomplete=new-password]').first
    assert pw.get_attribute('type') == 'password'
    A.pg.locator('.pw79-b').first.click()
    assert pw.get_attribute('type') == 'text', 'El ojo muestra la contraseña'
    A.pg.locator('.pw79-b').first.click()
    assert pw.get_attribute('type') == 'password'
    assert A.errors == []


def test_segunda_solicitud_no_duplica_y_tarea_llega(mundo):
    sb, movil, aid = mundo
    P, A = _profe_y_alumna(sb, movil)
    pid = sb.users['ana@test.local']['id']
    # vuelve a pedir unirse (p. ej. desde otro móvil) y el profe acepta otra vez
    sb.t['join_requests'].append(dict(sb.t['join_requests'][0], id='req-2', status='pendiente', created_at='2099-01-01T00:00:00Z'))
    P.ev("(()=>{window.__ossNoFlash=0;return clPullStaff().then(()=>scRe())})()")
    P.pg.wait_for_timeout(1500)
    n = P.ev("scD().members.filter(m=>m.link&&m.link.pid).length")
    P.click('[data-sc=rq69-ok]', 1500)
    assert P.ev("scD().members.filter(m=>m.link&&m.link.pid).length") == n == 1, 'Misma ficha, no una nueva'
    P.ev("""(()=>{const d=scD();d.tasks=d.tasks||[];d.tasks.push({id:'tk9',type:'test',quiz:'n1',title:'',tgt:{k:'all'},due:iso(addD(today(),7)),created:iso(today()),done:{}});scSave();return clPushStaff(true)})()""")
    P.pg.wait_for_timeout(1500)
    rows = [r for r in sb.t['member_pub'] if r['profile_id'] == pid]
    assert len(rows) == 1 and any(t['id'] == 'tk9' for t in rows[0]['data']['tasks'])
    assert P.errors == [] and A.errors == []


def test_fichas_duplicadas_se_fusionan(mundo):
    sb, movil, aid = mundo
    P, A = _profe_y_alumna(sb, movil)
    pid = sb.users['ana@test.local']['id']
    # estado roto como el real: dos fichas con la misma cuenta, la evaluación en la primera
    keep = P.ev("""(()=>{const d=scD(),m=d.members.find(x=>x.link&&x.link.pid);const o=JSON.parse(JSON.stringify(m));o.id='mdup';o.link.rid='otra';d.members.push(o);
      d.evals={[ymK(today())]:{[m.id]:{tec:4,dis:5,res:5,act:4,fis:3,con:4,mej:5}}};d.tasks=[{id:'tk7',type:'test',quiz:'n1',title:'',tgt:{k:'all'},due:iso(addD(today(),7)),created:iso(today()),done:{}}];scSave();return m.id})()""")
    P.ev('clPushStaff(true)')
    P.pg.wait_for_timeout(1500)
    assert P.ev("scD().members.filter(m=>m.link&&m.link.pid).length") == 1
    assert P.ev(f"!!scD().evals[ymK(today())]['{keep}']"), 'La evaluación se conserva'
    rows = [r for r in sb.t['member_pub'] if r['profile_id'] == pid]
    assert len(rows) == 1 and rows[0]['data']['mid'] == keep and rows[0]['data']['ev']
    assert any(t['id'] == 'tk7' for t in rows[0]['data']['tasks']), 'La tarea se publica (antes fallaba la subida)'
    assert P.errors == [] and A.errors == []


def test_alumno_recupera_su_academia(mundo):
    sb, movil, aid = mundo
    P, A = _profe_y_alumna(sb, movil)
    P.ev("""(()=>{const d=scD();d.tasks=[{id:'tk5',type:'test',quiz:'n1',title:'',tgt:{k:'all'},due:iso(addD(today(),7)),created:iso(today()),done:{}}];scSave();return clPushStaff(true)})()""")
    P.pg.wait_for_timeout(1500)
    # el móvil de la alumna pierde el vínculo (empezó de nuevo, otro dispositivo...)
    A.ev("(()=>{S.link=null;save();RS79.at=0;clTick()})()")
    A.pg.wait_for_timeout(2000)
    assert A.ev("S.link&&S.link.status") == 'vinculado', 'Recupera la academia sola'
    assert A.ev("linkAcad().school.code") == 'OSS-ELECTI'
    assert A.ev("(linkAcad().members[0].tasks||[]).some(t=>t.id==='tk5')"), 'Y ve la tarea del profe'
    assert P.errors == [] and A.errors == []


def test_olvide_contrasena(mundo):
    sb, movil, aid = mundo
    A = movil()
    A.fresh()
    A.click('[data-act=acct-open][data-v=login]', 500)
    assert A.pg.locator('[data-act=acc-fg79]').count() == 1, 'Enlace «¿Has olvidado tu contraseña?» en Entrar'
    A.click('[data-act=acc-fg79]', 400)
    A.pg.fill('#acc-fg79', 'profe@osslab.test')
    A.click('[data-act=acc-fg79-send]', 900)
    assert any(m[0] == 'profe@osslab.test' and m[-1] == 'recovery' for m in sb.mails), 'Se pide el correo de recuperación'
    assert 'te llegará un correo' in A.pg.inner_text('#app')
    # vuelve desde el enlace del correo
    u = sb.users['profe@osslab.test']['id']
    A.pg.goto(A.url + f'#access_token=tok-{u}&refresh_token=ref-{u}&expires_in=3600&type=recovery')
    A.pg.wait_for_selector('#np79', timeout=5000)
    A.pg.fill('#np79-pw', 'nueva-clave-9')
    A.pg.click('#np79-ok')
    A.pg.wait_for_timeout(1200)
    assert sb.users['profe@osslab.test']['password'] == 'nueva-clave-9'
    assert A.pg.locator('#np79').count() == 0
    assert A.errors == []
