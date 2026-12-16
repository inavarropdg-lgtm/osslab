"""Cuenta y guardado en la nube (Supabase simulado).

v35: la cuenta se crea con nombre, email, teléfono y contraseña; Supabase envía un enlace de
confirmación («Revisa tu correo») y al pulsarlo se vuelve a la app ya dentro. Después se piden
los datos del perfil y se sube el estado.
"""
import json

from fake_supabase import FakeSupabase


def crear_cuenta(app, nombre, email, tel, pw, codigo=None, sb=None):
    pg = app.pg
    app.click('[data-act=acct-open][data-v=signup]', 500)
    pg.fill('#acc-su-name', nombre)
    pg.dispatch_event('#acc-su-name', 'input')
    pg.fill('#acc-email', email)
    pg.dispatch_event('#acc-email', 'input')
    pg.fill('#acc-su-tel', tel)
    pg.dispatch_event('#acc-su-tel', 'input')
    pg.fill('#acc-su-pw', pw)
    if codigo:
        app.click('[data-act=acc-su-ac][data-v="1"]')
        pg.fill('#acc-su-code', codigo)
        pg.dispatch_event('#acc-su-code', 'input')
        pg.fill('#acc-su-pw', pw)
    else:
        app.click('[data-act=acc-su-ac][data-v="0"]')
        pg.fill('#acc-su-pw', pw)
    pg.check('#acc-cons')
    app.click('[data-act=acc-signup]', 2000)
    if sb is not None:  # abre el correo y pulsa el enlace
        assert pg.locator('.chk61').count() == 1, 'Debería decir «Revisa tu correo»'
        pg.goto(sb.confirm(email.strip().lower()))
        pg.wait_for_timeout(2500)


def test_crear_cuenta_con_correo_de_confirmacion(cloud_app):
    app, pg = cloud_app, cloud_app.pg
    sb = FakeSupabase()
    sb.attach(pg)
    app.fresh()
    crear_cuenta(app, 'Ignacio Navarro', 'Ignacio@Test.local', '600 123 456', 'clave-1234')
    us = sb.users.get('ignacio@test.local')
    assert us and not us['confirmed'], 'Debe crear la cuenta sin confirmar'
    assert sb.mails and sb.mails[-1][0] == 'ignacio@test.local', 'No pide el correo de confirmación'
    assert sb.mails[-1][1].startswith(app.url.split('#')[0].split('?')[0]), 'El enlace debe volver a la app'
    body = pg.inner_text('body')
    assert 'Revisa tu correo' in body and 'ignacio@test.local' in body
    assert app.ev('uid()') in (None, ''), 'Sin confirmar no debe entrar'
    pr = next(p for p in sb.t['profiles'] if p['id'] == us['id'])
    assert pr['phone'] == '600123456'
    # Reenviar el correo
    n = len(sb.mails)
    app.click('[data-act=acc-resend61]', 600)
    assert len(sb.mails) == n + 1 and 'reenviado' in pg.inner_text('body')
    # Intenta entrar sin confirmar: mensaje claro
    app.click('[data-act=acc-checked61]', 300)
    pg.fill('#acc-pw', 'clave-1234')
    app.click('[data-act=acc-pw]', 1200)
    assert 'no has confirmado' in pg.inner_text('body')
    # Pulsa el enlace del correo: vuelve a la app ya dentro
    pg.goto(sb.confirm('ignacio@test.local'))
    pg.wait_for_timeout(2500)
    assert app.ev('uid()') == us['id'], 'Al pulsar el enlace debe quedar dentro'
    assert '#access_token' not in pg.url
    assert pg.locator('[data-af="name"]').count() == 1, 'Debería pedir tus datos'
    assert pg.input_value('[data-af="name"]') == 'Ignacio Navarro'
    pg.fill('[data-af="birth"]', '1985')
    pg.fill('[data-af="weight"]', '80')
    pg.fill('[data-af="height"]', '178')
    pg.click('[data-act="acc-sex"][data-v="m"]')
    pg.click('#acc-save')
    pg.wait_for_timeout(4000)  # la app sube el estado a los 2,5 s
    pr = next(p for p in sb.t['profiles'] if p['id'] == us['id'])
    assert pr['name'] == 'Ignacio Navarro' and pr['birth_year'] == 1985 and pr['weight_kg'] == 80
    assert any(s['user_id'] == us['id'] for s in sb.t['app_state']), 'No sube el estado a la nube'
    assert app.errors == []


def test_errores_claros_al_crear(cloud_app):
    app, pg = cloud_app, cloud_app.pg
    sb = FakeSupabase()
    sb.add_user('ya@test.local', 'clave-1234', 'Ya')
    sb.attach(pg)
    app.fresh()
    crear_cuenta(app, 'Otra', 'ya@test.local', '600123456', 'clave-1234')
    assert 'ya tiene cuenta' in pg.inner_text('body')
    app.fresh()
    crear_cuenta(app, 'Otra', 'nueva@test.local', '600123456', 'clave-1234', codigo='NO-EXISTE')
    assert 'no existe' in pg.inner_text('body')
    assert 'nueva@test.local' not in sb.users, 'Con un código malo no debe crear la cuenta'
    app.fresh()
    crear_cuenta(app, 'Otra', 'nueva@test.local', '12', 'clave-1234')
    assert 'teléfono' in pg.inner_text('body')
    assert app.errors == []


def test_entrar_en_otro_movil_recupera_datos(cloud_app):
    app, pg = cloud_app, cloud_app.pg
    sb = FakeSupabase()
    uidv = sb.add_user('ignacio@test.local', 'clave-1234', 'Ignacio')
    pr = sb.t['profiles'][0]
    pr.update({'birth_year': 1985, 'sex': 'm', 'weight_kg': 80, 'belt': 'azul', 'stripes': 2})
    sb.attach(pg)
    app.fresh()
    app.onboarding()
    estado = json.loads(pg.evaluate("localStorage.getItem('rendai-v17')"))
    sb.t['app_state'] = [{'user_id': uidv, 'state': estado, 'updated_at': '2030-01-01T00:00:00Z'}]
    app.fresh()
    app.click('[data-act=acct-open][data-v=login]', 500)
    pg.fill('#acc-email', 'ignacio@test.local')
    pg.dispatch_event('#acc-email', 'input')
    pg.fill('#acc-pw', 'clave-1234')
    app.click('[data-act=acc-pw]', 2000)
    assert app.ev('S.phaseApp') is True, 'No recupera el plan guardado en la nube'
    assert app.ev('S.a.belt') == 'azul'
    assert app.errors == []
