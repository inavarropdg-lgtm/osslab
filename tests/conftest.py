"""Utilidades comunes para los tests de OSSLAB (Playwright + pytest).

Los tests abren una copia de index.html con un "gancho" de pruebas
(window.__ossEval) insertado dentro del script principal, para poder leer
y preparar el estado interno de la app (S, SC, matRaw()...).
El index.html del repositorio no se modifica.
"""
import os
import re
import tempfile

import pytest
from playwright.sync_api import sync_playwright

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
APP = os.path.join(ROOT, 'index.html')
ANCHOR = 'if(window.claude&&window.claude.hot&&window.claude.hot.snapshot)'
HOOK = 'window.__ossEval=c=>eval(c);'
SUPA_RE = re.compile(r"const SUPA=\{url:'[^']*',key:'[^']*'\};")
CLEAN = "document.querySelectorAll('.tipov,#tiplayer,.xpfly,.lvlup').forEach(e=>e.remove())"

PERFIL = dict(modal='gi', belt='azul', anim='lobo', lose='montada',
              bjj=[0, 2, 4], gym=[1, 3], city='Alicante')


def _test_copy(cloud):
    html = open(APP, encoding='utf8').read()
    assert html.count(ANCHOR) == 1, 'No se encuentra el punto de inserción del gancho de pruebas'
    html = html.replace(ANCHOR, HOOK + ANCHOR, 1)
    assert len(SUPA_RE.findall(html)) == 1, 'No se encuentra la configuración de Supabase (const SUPA)'
    if not cloud:
        # Sin nube: la app funciona solo en el navegador, como sin conexión.
        html = SUPA_RE.sub("const SUPA={url:'',key:''};", html)
    d = tempfile.mkdtemp(prefix='osslab_test_')
    path = os.path.join(d, 'index.html')
    open(path, 'w', encoding='utf8').write(html)
    return 'file://' + path


@pytest.fixture(scope='session')
def app_url():
    return _test_copy(cloud=False)


@pytest.fixture(scope='session')
def cloud_url():
    """Copia con Supabase activado (las llamadas se simulan en cada test)."""
    return _test_copy(cloud=True)


@pytest.fixture(scope='session')
def browser():
    with sync_playwright() as p:
        b = p.chromium.launch()
        yield b
        b.close()


class App:
    """Página de la app con utilidades."""

    def __init__(self, page, url):
        self.pg = page
        self.url = url
        self.errors = []
        page.on('pageerror', lambda e: self.errors.append(str(e)[:400]))
        # Las tarjetas de novedades (v37) se prueban aparte: aquí no deben tapar nada.
        page.add_init_script('window.__ossNoFlash=1')
        # Las fuentes de Google no son necesarias para probar.
        page.route('**/fonts.g*/**', lambda r: r.abort())

    def ev(self, code):
        return self.pg.evaluate('c=>__ossEval(c)', code)

    def click(self, sel, wait=350):
        self.pg.evaluate(f"document.querySelector('{sel}').click()")
        self.pg.wait_for_timeout(wait)

    def clean(self):
        self.pg.evaluate(CLEAN)

    def fresh(self):
        self.pg.goto(self.url)
        self.pg.evaluate('localStorage.clear();sessionStorage.clear()')
        self.pg.reload()
        self.pg.wait_for_timeout(400)

    def onboarding(self, P=PERFIL, join=False):
        """Recorre el alta del atleta hasta entrar en la app."""
        pg = self.pg
        if not join:
            self.fresh()
            pg.click('.cv49-go')
            pg.wait_for_timeout(300)
            pg.click(f'[data-act="o1"][data-k="modal"][data-v="{P["modal"]}"]')
        pg.click(f'[data-act="o1"][data-k="belt"][data-v="{P["belt"]}"]')
        if not pg.locator('[data-act="o1ge"]').count() and not pg.locator('[data-act="o1bjj"]').count():
            pg.click('[data-act="o1ge-off"]')  # sin academia: «Entreno por mi cuenta»
            pg.wait_for_timeout(150)
        for d in P['bjj']:
            if pg.locator('[data-act="o1ge"]').count():
                pg.evaluate("d=>{const b=[...document.querySelectorAll('[data-act=o1ge]')]"
                            ".find(e=>e.dataset.v.startsWith('g0'+d));b&&b.click()}", d)
                pg.wait_for_timeout(120)
            else:
                pg.click(f'[data-act="o1bjj"][data-v="{d}"]')
        for d in P['gym']:
            pg.click(f'[data-act="o1fis"][data-v="{d}"]')
        pg.click('[data-act="o1durp"][data-v="30"]')
        pg.click('[data-act="o1"][data-k="place"][data-v="ambas"]')
        self.click('[data-act=o-next]')
        self.click(f'[data-act=o-anim][data-v={P["anim"]}]')
        self.click('[data-act=o-next]')
        L = P['lose']
        self.click(f'[data-act=o3s][data-v={L}]')
        self.click(f'[data-act=o3w][data-s={L}][data-v=tec]')
        if pg.locator('[data-act="o3p"][data-v="ninguna"]').count():
            self.click('[data-act=o3p][data-v=ninguna]')
        self.click('[data-act=o-next]', 900)
        self.click('[data-act=o-start]')
        if pg.locator('[data-af="name"]').count():
            pg.fill('[data-af="name"]', 'Ana')
            pg.fill('[data-af="birth"]', '1985')
            pg.fill('[data-af="weight"]', '62')
            pg.fill('[data-af="height"]', '165')
            pg.fill('[data-af="city"]', P['city'])
            pg.click('[data-act="acc-sex"][data-v="f"]')
            pg.click('#acc-save')
            pg.wait_for_timeout(600)
        self.ev("(()=>{S.play&&(S.play.open=false);S.lvlUp=null;S.inst='later';save();render()})()")
        pg.wait_for_timeout(300)
        self.clean()


@pytest.fixture
def app(browser, app_url):
    page = browser.new_page(viewport={'width': 390, 'height': 844})
    a = App(page, app_url)
    yield a
    page.close()


@pytest.fixture
def cloud_app(browser, cloud_url):
    page = browser.new_page(viewport={'width': 390, 'height': 844})
    a = App(page, cloud_url)
    yield a
    page.close()
