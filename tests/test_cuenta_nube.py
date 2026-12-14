"""Cuenta y guardado en la nube (Supabase), con el servidor simulado.

Comprueba lo que la app envía a Supabase: código por email, perfil y estado.
No llama al Supabase real.
"""
import json

USER = {'id': '11111111-1111-1111-1111-111111111111', 'email': 'ignacio@test.local'}


class FakeSupabase:
    def __init__(self, page):
        self.calls = []
        self.profiles = [{'id': USER['id'], 'name': None}]  # el registro crea el perfil vacío
        self.state = []
        page.route('**/*.supabase.co/**', self.handle)

    def handle(self, route):
        req = route.request
        url, method = req.url, req.method
        body = req.post_data_json if req.post_data else None
        self.calls.append((method, url.split('.supabase.co')[1], body))

        def ok(data, status=200):
            route.fulfill(status=status, content_type='application/json', body=json.dumps(data))

        if '/auth/v1/otp' in url:
            return ok({})
        if '/auth/v1/verify' in url:
            assert body['token'] == '123456'
            return ok({'access_token': 'tok', 'refresh_token': 'ref', 'expires_in': 3600, 'user': USER})
        if '/auth/v1/user' in url:
            return ok(USER)
        if '/rest/v1/profiles' in url:
            if method == 'GET':
                return ok(self.profiles)
            self.profiles = [body]
            return ok(None, 201)
        if '/rest/v1/app_state' in url:
            if method == 'GET':
                return ok(self.state)
            self.state = [body]
            return ok(None, 201)
        return ok({}, 404)


def test_crear_cuenta_y_guardar(cloud_app):
    app, pg = cloud_app, cloud_app.pg
    sb = FakeSupabase(pg)
    app.fresh()
    app.click('[data-act=acct-open]', 500)
    pg.fill('#acc-email', USER['email'])
    pg.dispatch_event('#acc-email', 'input')
    pg.check('#acc-cons')
    app.click('[data-act=acc-send]', 600)
    assert any(c[1].startswith('/auth/v1/otp') and c[2]['email'] == USER['email'] for c in sb.calls), 'No pide el código'
    pg.fill('#acc-code', '123456')
    app.click('[data-act=acc-verify]', 1200)
    # Perfil vacío (recién registrado): la app debe pedir «Tus datos».
    assert pg.locator('[data-af="name"]').count() == 1, 'Con el perfil vacío debería pedir tus datos'
    pg.fill('[data-af="name"]', 'Ignacio')
    pg.fill('[data-af="birth"]', '1985')
    pg.fill('[data-af="weight"]', '80')
    pg.fill('[data-af="height"]', '178')
    pg.click('[data-act="acc-sex"][data-v="m"]')
    pg.click('#acc-save')
    pg.wait_for_timeout(4000)  # la app sube el estado a los 2,5 s
    perfil = sb.profiles[0]
    assert perfil['id'] == USER['id'] and perfil['name'] == 'Ignacio'
    assert perfil['birth_year'] == 1985 and perfil['sex'] == 'm' and perfil['weight_kg'] == 80
    assert sb.state and sb.state[0]['user_id'] == USER['id'], 'No sube el estado a la nube'
    assert app.errors == []


def test_entrar_en_otro_movil_recupera_datos(cloud_app):
    app, pg = cloud_app, cloud_app.pg
    sb = FakeSupabase(pg)
    sb.profiles = [{'id': USER['id'], 'name': 'Ignacio', 'birth_year': 1985, 'sex': 'm',
                    'weight_kg': 80, 'belt': 'azul', 'stripes': 2, 'niggles': []}]
    app.fresh()
    # Un móvil con la app ya usada: guardamos su estado y lo devolvemos como «nube».
    app.onboarding()
    estado = json.loads(pg.evaluate("localStorage.getItem('rendai-v17')"))
    sb.state = [{'state': estado, 'updated_at': '2030-01-01T00:00:00Z'}]
    # Móvil nuevo: sin datos locales.
    app.fresh()
    app.click('[data-act=acct-open]', 500)
    pg.fill('#acc-email', USER['email'])
    pg.check('#acc-cons')
    app.click('[data-act=acc-send]', 600)
    pg.fill('#acc-code', '123456')
    app.click('[data-act=acc-verify]', 1500)
    assert app.ev('S.phaseApp') is True, 'No recupera el plan guardado en la nube'
    assert app.ev('S.a.belt') == 'azul'
    assert app.errors == []
