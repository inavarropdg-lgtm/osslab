"""Supabase simulado en memoria para los tests (auth con contraseña + REST + RPC).

Imita lo justo de PostgREST: filtros eq./gte., upsert con Prefer: resolution=merge-duplicates,
PATCH por id y las funciones request_join y leave_academy, con las mismas reglas de acceso
básicas que la base de datos real (quién puede leer o escribir cada tabla).
Varias páginas (profesor y alumno) pueden compartir el mismo servidor.
"""
import json
import uuid
from datetime import datetime, timezone
from urllib.parse import urlparse, parse_qsl, unquote

PK = {
    'profiles': ['id'], 'app_state': ['user_id'], 'academy_state': ['academy_id'],
    'academy_pub': ['academy_id'], 'member_pub': ['academy_id', 'profile_id'],
    'att_claims': ['academy_id', 'profile_id', 'key'], 'task_claims': ['academy_id', 'profile_id', 'task_id'], 'join_requests': ['id'], 'feedback': ['id'],
}


def now():
    return datetime.now(timezone.utc).isoformat()


class FakeSupabase:
    def __init__(self):
        self.users = {}      # email -> {id, email, password}
        self.t = {k: [] for k in PK}
        self.t['academies'] = []
        self.t['academy_staff'] = []
        self.calls = []
        self.mails = []      # correos de confirmación enviados: (email, redirect_to)
        self.autoconfirm = False

    def confirm(self, email):
        """El usuario pulsa el enlace del correo: queda confirmado y vuelve a la app con tokens en el fragmento."""
        us = self.users[email]
        us['confirmed'] = True
        back = next(r for e, r in reversed(self.mails) if e == email)
        return f"{back}#access_token=tok-{us['id']}&refresh_token=ref-{us['id']}&expires_in=3600&token_type=bearer&type=signup"

    # ---------- datos de partida ----------
    def add_user(self, email, password, name):
        uid = str(uuid.uuid4())
        self.users[email] = {'id': uid, 'email': email, 'password': password, 'confirmed': True, 'meta': {}}
        self.t['profiles'].append({'id': uid, 'name': name, 'email': email, 'belt': 'blanco', 'stripes': 0, 'niggles': []})
        return uid

    def add_academy(self, owner_uid, name, city, code):
        aid = str(uuid.uuid4())
        self.t['academies'].append({'id': aid, 'name': name, 'city': city, 'code': code})
        self.t['academy_staff'].append({'academy_id': aid, 'user_id': owner_uid, 'role': 'owner'})
        return aid

    def is_staff(self, uid, aid):
        return any(s['academy_id'] == aid and s['user_id'] == uid for s in self.t['academy_staff'])

    # ---------- reglas de acceso (como RLS) ----------
    def can_read(self, table, row, uid):
        if table in ('profiles',):
            return row['id'] == uid
        if table == 'app_state':
            return row['user_id'] == uid
        if table == 'academy_state':
            return self.is_staff(uid, row['academy_id'])
        if table == 'academy_pub':
            return uid is not None
        if table in ('member_pub', 'att_claims', 'join_requests', 'task_claims'):
            return row['profile_id'] == uid or self.is_staff(uid, row['academy_id'])
        if table == 'academy_staff':
            return row['user_id'] == uid
        return False

    def can_write(self, table, row, uid):
        if table == 'profiles':
            return row.get('id') == uid
        if table == 'app_state':
            return row.get('user_id') == uid
        if table in ('academy_state', 'academy_pub', 'member_pub'):
            return self.is_staff(uid, row.get('academy_id'))
        if table == 'att_claims':
            return row.get('profile_id') == uid and any(
                m['academy_id'] == row.get('academy_id') and m['profile_id'] == uid for m in self.t['member_pub'])
        if table == 'task_claims':
            return row.get('profile_id') == uid and any(
                m['academy_id'] == row.get('academy_id') and m['profile_id'] == uid for m in self.t['member_pub'])
        if table == 'join_requests':
            return self.is_staff(uid, row.get('academy_id'))
        if table == 'feedback':
            return row.get('user_id') == uid
        return False

    # ---------- servidor ----------
    def attach(self, page):
        page.route('**/*.supabase.co/**', self.handle)

    def handle(self, route):
        req = route.request
        u = urlparse(req.url)
        path = u.path
        q = parse_qsl(u.query, keep_blank_values=True)
        auth = req.headers.get('authorization', '')
        uid = auth[len('Bearer tok-'):] if auth.startswith('Bearer tok-') else None
        body = None
        if req.post_data:
            try:
                body = json.loads(req.post_data)
            except Exception:
                body = None
        self.calls.append((req.method, path, dict(q), body, uid))

        def send(data, status=200):
            route.fulfill(status=status, content_type='application/json',
                          body='' if data is None else json.dumps(data))

        def err(status, msg):
            send({'message': msg}, status)

        # --- auth ---
        if path == '/auth/v1/token':
            gt = dict(q).get('grant_type')
            if gt == 'password':
                us = self.users.get((body or {}).get('email'))
                if not us or us['password'] != body.get('password'):
                    return err(400, 'Invalid login credentials')
                if not us.get('confirmed', True):
                    return send({'error_code': 'email_not_confirmed', 'msg': 'Email not confirmed'}, 400)
                return send({'access_token': 'tok-' + us['id'], 'refresh_token': 'ref-' + us['id'],
                             'expires_in': 3600, 'user': {'id': us['id'], 'email': us['email']}})
            if gt == 'refresh_token':
                rid = (body or {}).get('refresh_token', '')[4:]
                us = next((x for x in self.users.values() if x['id'] == rid), None)
                if not us:
                    return err(400, 'bad refresh')
                return send({'access_token': 'tok-' + rid, 'refresh_token': 'ref-' + rid, 'expires_in': 3600,
                             'user': {'id': rid, 'email': us['email']}})
        if path == '/auth/v1/signup':
            b = body or {}
            em = (b.get('email') or '').strip().lower()
            back = dict(q).get('redirect_to')
            if len(b.get('password') or '') < 6:
                return err(422, 'Password should be at least 6 characters')
            if em in self.users:  # Supabase no revela que existe: usuario sin identidades
                return send({'id': str(uuid.uuid4()), 'email': em, 'identities': []})
            meta = b.get('data') or {}
            nid = self.add_user(em, b['password'], None)
            us = self.users[em]
            us['meta'] = dict(meta)
            us['confirmed'] = self.autoconfirm
            pr = next(x for x in self.t['profiles'] if x['id'] == nid)
            pr['name'] = None
            pr['full_name'] = meta.get('full_name')
            pr['phone'] = ''.join(ch for ch in (meta.get('phone') or '') if ch.isdigit() or ch == '+') or None
            if self.autoconfirm:
                return send({'access_token': 'tok-' + nid, 'refresh_token': 'ref-' + nid, 'expires_in': 3600,
                             'user': {'id': nid, 'email': em, 'identities': [{}], 'user_metadata': us['meta']}})
            self.mails.append((em, back))
            return send({'id': nid, 'email': em, 'identities': [{'provider': 'email'}], 'user_metadata': us['meta']})
        if path == '/auth/v1/resend':
            em = ((body or {}).get('email') or '').lower()
            if em in self.users:
                self.mails.append((em, dict(q).get('redirect_to')))
            return send({})
        if path == '/auth/v1/recover':
            em = ((body or {}).get('email') or '').lower()
            if em in self.users:
                self.mails.append((em, dict(q).get('redirect_to'), 'recovery'))
            return send({})
        if path == '/auth/v1/user':
            us = next((x for x in self.users.values() if x['id'] == uid), None)
            if not us:
                return err(401, 'no session')
            if req.method == 'PUT':
                us['meta'].update((body or {}).get('data') or {})
                if (body or {}).get('password'):
                    us['password'] = body['password']
            return send({'id': uid, 'email': us['email'], 'user_metadata': us.get('meta', {})})

        # --- rpc ---
        if path.startswith('/rest/v1/rpc/'):
            fn = path.rsplit('/', 1)[1]
            if fn == 'academy_code_exists':
                code = ''.join((body or {}).get('p_code', '').split()).upper()
                return send(any(a['code'] == code for a in self.t['academies']))
            if fn == 'signup_account':  # alta directa: cuenta ya confirmada, sin email
                b = body or {}
                em = (b.get('p_email') or '').strip().lower()
                code = (b.get('p_code') or '').replace(' ', '').upper()
                tel = ''.join(ch for ch in (b.get('p_phone') or '') if ch.isdigit() or ch == '+') or None
                if len(b.get('p_password') or '') < 8:
                    return err(400, 'contrasena_corta')
                if code and not any(a['code'] == code for a in self.t['academies']):
                    return err(400, 'codigo_no_valido')
                if em in self.users:
                    return err(400, 'email_registrado')
                nid = self.add_user(em, b['p_password'], None)
                pr = next(x for x in self.t['profiles'] if x['id'] == nid)
                pr['full_name'] = b.get('p_name')
                pr['phone'] = tel
                return send(nid)
            if not uid:
                return err(401, 'no_autenticado')
            if fn == 'request_join':
                code = body['p_code'].strip().upper()
                ac = next((a for a in self.t['academies'] if a['code'] == code), None)
                if not ac:
                    return err(400, 'codigo_no_valido')
                ex = next((r for r in self.t['join_requests'] if r['academy_id'] == ac['id'] and r['profile_id'] == uid and r['status'] == 'pendiente'), None)
                if ex:
                    ex['display_name'] = body['p_name']
                    return send(ex['id'])
                pr = next(p for p in self.t['profiles'] if p['id'] == uid)
                r = {'id': str(uuid.uuid4()), 'academy_id': ac['id'], 'profile_id': uid, 'display_name': body['p_name'],
                     'email': pr.get('email'), 'phone': pr.get('phone'), 'belt': pr.get('belt', 'blanco'), 'stripes': pr.get('stripes', 0),
                     'share_progress': bool(body['p_share']), 'status': 'pendiente', 'created_at': now()}
                self.t['join_requests'].append(r)
                return send(r['id'])
            if fn == 'create_academy':
                nm = (body.get('p_name') or '').strip().lower()
                mine = {s['academy_id'] for s in self.t['academy_staff'] if s['user_id'] == uid}
                if any(a['id'] in mine and a['name'].strip().lower() == nm for a in self.t['academies']):
                    return err(400, 'nombre_repetido')
                aid = self.add_academy(uid, body['p_name'], body.get('p_city'), body['p_code'].strip().upper())
                return send(aid)
            if fn == 'leave_academy':
                aid = body['p_academy']
                self.t['member_pub'] = [m for m in self.t['member_pub'] if not (m['academy_id'] == aid and m['profile_id'] == uid)]
                self.t['att_claims'] = [m for m in self.t['att_claims'] if not (m['academy_id'] == aid and m['profile_id'] == uid)]
                for r in self.t['join_requests']:
                    if r['academy_id'] == aid and r['profile_id'] == uid and r['status'] in ('pendiente', 'aceptada'):
                        r['status'] = 'cancelada'
                return send(None, 204)
            return err(404, 'rpc')

        # --- tablas ---
        table = path[len('/rest/v1/'):]
        filters = [(k, v) for k, v in q if k not in ('select', 'order', 'on_conflict', 'limit')]

        def match(row):
            for k, v in filters:
                op, _, val = v.partition('.')
                val = unquote(val)
                if op == 'eq' and str(row.get(k)) != val:
                    return False
                if op == 'gte' and not (str(row.get(k) or '') >= val):
                    return False
            return True

        if table == 'academy_staff' and req.method == 'GET':
            rows = [dict(s) for s in self.t['academy_staff'] if match(s) and self.can_read(table, s, uid)]
            for s in rows:
                a = next(a for a in self.t['academies'] if a['id'] == s['academy_id'])
                s['academies'] = {'name': a['name'], 'city': a['city'], 'code': a['code']}
            return send(rows)
        if table not in self.t:
            return err(404, 'tabla ' + table)
        if req.method == 'GET':
            out = [r for r in self.t[table] if match(r) and self.can_read(table, r, uid)]
            od = dict(q).get('order')
            if od:
                col, _, dr = od.partition('.')
                out = sorted(out, key=lambda r: str(r.get(col) or ''), reverse=(dr == 'desc'))
            lim = dict(q).get('limit')
            if lim:
                out = out[:int(lim)]
            return send(out)
        if req.method == 'POST':
            rows = body if isinstance(body, list) else [body]
            if len(rows) > 1 and table in PK:
                ks = [tuple(r.get(k) for k in PK[table]) for r in rows]
                if len(set(ks)) < len(ks):
                    return err(500, 'ON CONFLICT DO UPDATE command cannot affect row a second time')
            for r in rows:
                if not self.can_write(table, r, uid):
                    return err(403, f'new row violates row-level security policy for table "{table}"')
            for r in rows:
                if table == 'feedback':
                    r = dict(r, id=len(self.t['feedback']) + 1)
                keys = PK[table]
                ex = next((x for x in self.t[table] if all(x.get(k) == r.get(k) for k in keys)), None)
                if ex:
                    ex.update(r)
                else:
                    self.t[table].append(dict(r))
            return send(None, 201)
        if req.method == 'PATCH':
            hit = [r for r in self.t[table] if match(r)]
            for r in hit:
                if not self.can_write(table, r, uid):
                    return err(403, 'rls')
                r.update(body)
            return send(None, 204)
        if req.method == 'DELETE':
            self.t[table] = [r for r in self.t[table] if not (match(r) and self.can_write(table, r, uid))]
            return send(None, 204)
        return err(405, 'método')
