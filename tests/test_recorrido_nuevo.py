"""Recorrido completo de un usuario nuevo: intro → Comenzar → cuestionario en tarjetas → animal → plan → Tus datos → presentación del plan → app."""
import json
SH=[]
def snap(pg,n):
    SH.append(n)
def test_recorrido_usuario_nuevo(browser, app_url):
    pg=browser.new_page(viewport={'width':390,'height':844}); errs=[]
    pg.on('pageerror',lambda e:errs.append(str(e))); pg.on('console',lambda m: errs.append('C:'+m.text) if m.type=='error' else None)
    pg.route('**/fonts.g*/**',lambda r:r.abort())
    pg.goto(app_url); pg.wait_for_timeout(1500); snap(pg,'intro')
    pg.click('#in67 .pl66-x'); pg.wait_for_timeout(700); snap(pg,'intro_fin')
    pg.click('#in67 [data-i73=new]'); pg.wait_for_timeout(1200); snap(pg,'p1_modal')
    pg.click('[data-act="o1"][data-k="modal"][data-v="gi"]'); pg.wait_for_timeout(900)
    pg.click('[data-act="o1"][data-k="belt"][data-v="blanco"]'); pg.wait_for_timeout(900); snap(pg,'p1_grados')
    pg.click('.dk65-card:not([hidden]) [data-act=dk-next]'); pg.wait_for_timeout(700); snap(pg,'p1_clases')
    pg.click('.dk65-card:not([hidden]) [data-act="o1ge-off"]'); pg.wait_for_timeout(500); snap(pg,'p1_dias')
    pg.click('.dk65-card:not([hidden]) [data-act="o1bjj"][data-v="1"]'); pg.click('.dk65-card:not([hidden]) [data-act="o1bjj"][data-v="3"]'); pg.wait_for_timeout(300)
    pg.click('.dk65-card:not([hidden]) [data-act=dk-next]'); pg.wait_for_timeout(700); snap(pg,'p1_fis')
    pg.click('.dk65-card:not([hidden]) [data-act="o1fis"][data-v="2"]'); pg.click('.dk65-card:not([hidden]) [data-act=dk-next]'); pg.wait_for_timeout(700); snap(pg,'p1_dur')
    pg.click('.dk65-card:not([hidden]) [data-act="o1durp"][data-v="30"]'); pg.wait_for_timeout(900); snap(pg,'p1_lugar')
    pg.click('.dk65-card:not([hidden]) [data-act="o1"][data-k="place"][data-v="ambas"]'); pg.wait_for_timeout(500)
    pg.click('#obnext'); pg.wait_for_timeout(1000); snap(pg,'p2')
    pg.click('[data-act=o-anim][data-v=lobo]'); pg.wait_for_timeout(1300); snap(pg,'animal_card')
    pg.click('#an66 .an66-pick'); pg.wait_for_timeout(600); pg.click('#obnext'); pg.wait_for_timeout(1000); snap(pg,'paso3')
    for k in range(8):
        st=pg.evaluate("__ossEval('S.ob&&S.ob.step')")
        if st not in ('p2','p3','p4'): break
        if st=='p2':
            if pg.locator('.dk65-card:not([hidden])').count():
                c=pg.locator('.dk65-card:not([hidden]) [data-act=o2goal]')
                if c.count(): c.first.click(); pg.wait_for_timeout(300)
        if st=='p3' and not pg.locator('.dk65-card').count():
            pg.locator('[data-act=o3s]').first.click(); pg.wait_for_timeout(500)
            pg.locator('[data-act=o3w]').first.click(); pg.wait_for_timeout(300)
            if pg.locator('[data-act=o3p][data-v=ninguna]').count(): pg.click('[data-act=o3p][data-v=ninguna]'); pg.wait_for_timeout(300)
        snap(pg,'s_'+st)
        # responde lo visible y avanza tarjetas
        for j in range(8):
            if not pg.locator('.dk65-card:not([hidden])').count(): break
            card=pg.locator('.dk65-card:not([hidden])')
            if card.get_attribute('data-ans')=='0' and card.get_attribute('data-opt')=='0':
                btn=card.locator('[data-act]:not([data-act^=dk-]):not([data-act=join-open])').first
                if btn.count(): btn.click(); pg.wait_for_timeout(700)
            if pg.locator('#obnext').is_visible(): break
            nx=pg.locator('.dk65-card:not([hidden]) [data-act=dk-next]')
            if nx.count(): nx.click(); pg.wait_for_timeout(600)
        snap(pg,'fin_'+st)
        if pg.locator('#obnext').count() and pg.locator('#obnext').is_visible(): pg.click('#obnext'); pg.wait_for_timeout(1000)
        elif pg.locator('[data-act=o-start]').count(): break
    snap(pg,'antes_start')
    assert pg.evaluate("__ossEval('S.ob&&S.ob.step')") == 'p4'
    if pg.locator('[data-act=o-start]').count():
        pg.click('[data-act=o-start]'); pg.wait_for_timeout(1500); snap(pg,'tras_start')
        if pg.locator('[data-af="name"]').count():
            pg.fill('[data-af="name"]','Nacho'); pg.fill('[data-af="birth"]','1985'); pg.fill('[data-af="weight"]','80'); pg.fill('[data-af="height"]','178')
            pg.click('[data-act="acc-sex"][data-v="m"]'); pg.click('#acc-save'); pg.wait_for_timeout(1500); snap(pg,'tras_datos')
        assert pg.locator('#pl66').count() == 1, 'Tras «Tus datos» se presenta el plan'
        if pg.locator('#pl66').count():
            pg.click('#pl66 .c68-next'); pg.wait_for_timeout(700); snap(pg,'carrusel2'); pg.click('#pl66 .pl66-x'); pg.wait_for_timeout(800)
        for j in range(3):
            pg.wait_for_timeout(1800); snap(pg,'app_%d'%j)
        assert pg.evaluate("__ossEval('S.phaseApp')") is True
    assert not [e for e in errs if not e.startswith('C:Failed to load resource')], errs
    pg.close()
