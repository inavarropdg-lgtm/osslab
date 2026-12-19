/* OSSLAB · MODO DEMO (solo en /demo/)
   Todo ocurre en este navegador: un Supabase simulado (auth con email + base de datos) y una bandeja de correo de prueba.
   No se conecta a la base de datos real ni envía correos de verdad. Cada pestaña es «un móvil» distinto;
   la base de datos de la demo es común a todas las pestañas de este navegador. */
(function(){'use strict';
window.OSS_DEMO=1;
var DBK='osslab-demo-db-v1',PFX='demo:',realLS=window.localStorage,realSS=window.sessionStorage;

/* ---- almacenamiento de la app: separado de la app real y por pestaña ---- */
function shim(back){return {getItem:function(k){return back.getItem(PFX+k)},setItem:function(k,v){back.setItem(PFX+k,String(v))},removeItem:function(k){back.removeItem(PFX+k)},
 key:function(i){var ks=[];for(var j=0;j<back.length;j++){var x=back.key(j);if(x&&x.indexOf(PFX)===0)ks.push(x.slice(PFX.length))}return ks[i]===undefined?null:ks[i]},
 get length(){var n=0;for(var j=0;j<back.length;j++){var x=back.key(j);if(x&&x.indexOf(PFX)===0)n++}return n},
 clear:function(){for(var j=back.length-1;j>=0;j--){var x=back.key(j);if(x&&x.indexOf(PFX)===0)back.removeItem(x)}}}}
try{Object.defineProperty(window,'localStorage',{configurable:true,get:function(){return LSHIM}})}catch(e){}
var LSHIM=shim(realSS);

/* ---- base de datos simulada (compartida entre pestañas) ---- */
var PK={profiles:['id'],app_state:['user_id'],academy_state:['academy_id'],academy_pub:['academy_id'],member_pub:['academy_id','profile_id'],att_claims:['academy_id','profile_id','key'],task_claims:['academy_id','profile_id','task_id'],join_requests:['id'],feedback:['id']};
function uuid(){return 'xxxxxxxx-xxxx-4xxx-yxxx-xxxxxxxxxxxx'.replace(/[xy]/g,function(c){var r=Math.random()*16|0;return (c==='x'?r:(r&3|8)).toString(16)})}
function nowIso(){return new Date().toISOString()}
function blank(){var t={};for(var k in PK)t[k]=[];t.academies=[];t.academy_staff=[];return {users:{},t:t,mails:[],seeded:0}}
function load(){try{var d=JSON.parse(realLS.getItem(DBK)||'null');if(d&&d.t)return d}catch(e){}return blank()}
function save(db){try{realLS.setItem(DBK,JSON.stringify(db))}catch(e){console.warn('[demo] no se pudo guardar',e)}}
function addUser(db,email,pw,name,confirmed){var id=uuid();db.users[email]={id:id,email:email,password:pw,confirmed:confirmed!==false,meta:{}};
 db.t.profiles.push({id:id,name:name||null,full_name:name||null,email:email,belt:'blanco',stripes:0,niggles:[],phone:null,role:'athlete',created_at:nowIso()});return id}
function addAcademy(db,uid,name,city,code){var id=uuid();db.t.academies.push({id:id,name:name,city:city||'',code:code,created_at:nowIso()});db.t.academy_staff.push({academy_id:id,user_id:uid,role:'owner'});return id}
function seed(db){if(db.seeded&&!db.demoStu&&!db.users['alumno@demo.osslab']){db.demoStu=addUser(db,'alumno@demo.osslab','demo1234','Marta García',true);db.stateSeeded=0;db.t.academy_state=db.t.academy_state.filter(function(r){return r.academy_id!==db.demoAid})}seedState(db);if(db.seeded)return;db.seeded=1;var uid=addUser(db,'profe@demo.osslab','demo1234','Profe Demo',true);var sid=addUser(db,'alumno@demo.osslab','demo1234','Marta García',true);db.demoStu=sid;var aid=addAcademy(db,uid,'Guardia Electi · Demo','El Campello','OSS-DEMO');db.demoAid=aid;db.t.academy_pub.push({academy_id:aid,code:'OSS-DEMO',name:'Guardia Electi · Demo',city:'El Campello',classes:[],team:[],events:[],info:{},updated_at:nowIso()});seedState(db)}

/* escuela de ejemplo completa, con una alumna de ejemplo ya aceptada (cuando la app ya ha cargado) */
function seedState(db){var X=window.OSSX;if(!db.demoAid||db.stateSeeded||!X)return;
 try{var sd=X.seed();sd.school.code='OSS-DEMO';sd.school.name='Guardia Electi · Demo';sd.cfg.done=true;
  var m=sd.members.find(function(x){return x.status==='activo'})||sd.members[0],rid=uuid(),day=new Date().toISOString().slice(0,10);
  if(m&&db.demoStu){m.name='Marta García';m.email='alumno@demo.osslab';m.link={pid:db.demoStu,rid:rid,at:day,share:true,left:null};
   sd.joinReq=sd.joinReq||[];sd.joinReq.unshift({id:rid,pid:db.demoStu,mid:m.id,name:'Marta García',email:'alumno@demo.osslab',belt:m.belt,stripes:m.stripes,share:true,status:'aceptada',sent:'aceptada',cloud:1,at:nowIso()});
   db.t.join_requests.push({id:rid,academy_id:db.demoAid,profile_id:db.demoStu,code_used:'OSS-DEMO',display_name:'Marta García',email:'alumno@demo.osslab',belt:m.belt,stripes:m.stripes,share_progress:true,status:'aceptada',membership_id:m.id,created_at:nowIso()});
   db.t.member_pub.push({academy_id:db.demoAid,profile_id:db.demoStu,data:X.memberData(sd,m),updated_at:nowIso()});
   var pr=db.t.profiles.find(function(x){return x.id===db.demoStu});if(pr){pr.belt=m.belt;pr.stripes=m.stripes}}
  db.t.academy_state=db.t.academy_state.filter(function(r){return r.academy_id!==db.demoAid});db.t.academy_state.push({academy_id:db.demoAid,state:sd,updated_at:nowIso()});
  var ex=X.pub(sd);
  db.t.academy_pub=db.t.academy_pub.filter(function(r){return r.academy_id!==db.demoAid});
  db.t.academy_pub.push({academy_id:db.demoAid,code:'OSS-DEMO',name:sd.school.name,city:sd.school.city||'',classes:(sd.classes||[]).map(function(c){return {id:c.id,name:c.name,dow:c.dow,time:c.time,dur:c.dur||60,grp:c.grp||'mix',mod:c.mod||null}}),team:ex.team||[],events:ex.events||[],info:ex.info||{},updated_at:nowIso()});
  db.stateSeeded=1}catch(e){console.warn('[demo] escuela de ejemplo',e)}}
function isStaff(db,uid,aid){return db.t.academy_staff.some(function(s){return s.academy_id===aid&&s.user_id===uid})}
function canRead(db,t,r,uid){if(t==='profiles')return r.id===uid;if(t==='app_state')return r.user_id===uid;if(t==='academy_state')return isStaff(db,uid,r.academy_id);
 if(t==='academy_pub')return !!uid;if(t==='member_pub'||t==='att_claims'||t==='join_requests'||t==='task_claims')return r.profile_id===uid||isStaff(db,uid,r.academy_id);if(t==='academy_staff')return r.user_id===uid;return false}
function inPub(db,aid,uid){return db.t.member_pub.some(function(m){return m.academy_id===aid&&m.profile_id===uid})}
function canWrite(db,t,r,uid){if(t==='profiles')return r.id===uid;if(t==='app_state')return r.user_id===uid;if(t==='academy_state'||t==='academy_pub'||t==='member_pub')return isStaff(db,uid,r.academy_id);
 if(t==='att_claims'||t==='task_claims')return r.profile_id===uid&&inPub(db,r.academy_id,uid);if(t==='join_requests')return isStaff(db,uid,r.academy_id)||(r.profile_id===uid);if(t==='feedback')return r.user_id===uid;return false}

/* ---- bandeja de correo de la demo ---- */
function mail(db,to,kind,link){db.mails.unshift({id:uuid(),to:to,kind:kind,link:link,at:nowIso(),read:false});setTimeout(function(){ui.newMail(kind,to)},450)}

/* ---- el «servidor» ---- */
function handle(url,init){var db=load();seed(db);var u=new URL(url),path=u.pathname,q=u.searchParams,method=(init&&init.method)||'GET',h=(init&&init.headers)||{};
 var auth=h.Authorization||h.authorization||'',uid=auth.indexOf('Bearer tok-')===0?auth.slice(11):null,body=null;try{body=init&&init.body?JSON.parse(init.body):null}catch(e){}
 function out(data,status){save(db);return {status:status||200,body:data===undefined||data===null?'':JSON.stringify(data)}}
 function err(status,msg,code){return out(code?{msg:msg,error_code:code}:{message:msg},status)}
 function sess(us){return {access_token:'tok-'+us.id,refresh_token:'ref-'+us.id,expires_in:3600,token_type:'bearer',user:{id:us.id,email:us.email,user_metadata:us.meta||{}}}}
 var back=q.get('redirect_to')||(location.origin+location.pathname);
 /* auth */
 if(path==='/auth/v1/token'){var gt=q.get('grant_type');
  if(gt==='password'){var em=String((body||{}).email||'').trim().toLowerCase(),us=db.users[em];if(!us||us.password!==body.password)return err(400,'Invalid login credentials','invalid_credentials');if(!us.confirmed)return err(400,'Email not confirmed','email_not_confirmed');if(em==='alumno@demo.osslab')setTimeout(function(){var X=window.OSSX;if(X&&X.demoStudent)X.demoStudent()},2500);return out(sess(us))}
  if(gt==='refresh_token'){var rid=String((body||{}).refresh_token||'').slice(4),ur=null;for(var k in db.users)if(db.users[k].id===rid)ur=db.users[k];if(!ur)return err(400,'Invalid Refresh Token');return out(sess(ur))}
  return err(400,'unsupported_grant_type')}
 if(path==='/auth/v1/signup'){var b=body||{},em2=String(b.email||'').trim().toLowerCase();if(!/^[^@\s]+@[^@\s]+\.[^@\s]+$/.test(em2))return err(400,'Unable to validate email address: invalid format','validation_failed');
  if(String(b.password||'').length<6)return err(422,'Password should be at least 6 characters','weak_password');
  if(db.users[em2])return out({id:uuid(),email:em2,identities:[]});
  var meta=b.data||{},nid=addUser(db,em2,b.password,meta.full_name||null,false),us2=db.users[em2];us2.meta=meta;
  var pr=db.t.profiles.find(function(x){return x.id===nid});pr.full_name=meta.full_name||null;pr.phone=String(meta.phone||'').replace(/[^\d+]/g,'')||null;
  mail(db,em2,'signup',back);return out({id:nid,email:em2,identities:[{provider:'email'}],user_metadata:meta})}
 if(path==='/auth/v1/resend'){var em3=String((body||{}).email||'').toLowerCase();if(db.users[em3])mail(db,em3,'signup',back);return out({})}
 if(path==='/auth/v1/recover'){var em4=String((body||{}).email||'').toLowerCase();if(db.users[em4])mail(db,em4,'recovery',back);return out({})}
 if(path==='/auth/v1/otp'||path==='/auth/v1/verify')return err(400,'En la demo se entra con email y contraseña');
 if(path==='/auth/v1/logout')return out(null,204);
 if(path==='/auth/v1/user'){var me=null;for(var k2 in db.users)if(db.users[k2].id===uid)me=db.users[k2];if(!me)return err(401,'invalid JWT');
  if(method==='PUT'){var bb=body||{};if(bb.data)Object.assign(me.meta,bb.data);if(bb.password){if(String(bb.password).length<6)return err(422,'Password should be at least 6 characters');me.password=bb.password}}
  return out({id:me.id,email:me.email,user_metadata:me.meta||{}})}
 /* rpc */
 if(path.indexOf('/rest/v1/rpc/')===0){var fn=path.split('/').pop(),B=body||{};
  if(fn==='academy_code_exists'){var c=String(B.p_code||'').replace(/\s+/g,'').toUpperCase();return out(db.t.academies.some(function(a){return a.code===c}))}
  if(fn==='signup_account')return err(400,'no_disponible');
  if(!uid)return err(401,'no_autenticado');
  if(fn==='request_join'){var code=String(B.p_code||'').trim().toUpperCase(),ac=db.t.academies.find(function(a){return a.code===code});if(!ac)return err(400,'codigo_no_valido');
   var ex=db.t.join_requests.find(function(r){return r.academy_id===ac.id&&r.profile_id===uid&&r.status==='pendiente'});if(ex){ex.display_name=B.p_name;return out(ex.id)}
   var p=db.t.profiles.find(function(x){return x.id===uid})||{};var r={id:uuid(),academy_id:ac.id,profile_id:uid,code_used:code,display_name:B.p_name,email:p.email,phone:p.phone||null,belt:p.belt||'blanco',stripes:p.stripes||0,share_progress:!!B.p_share,status:'pendiente',created_at:nowIso()};
   db.t.join_requests.push(r);return out(r.id)}
  if(fn==='create_academy'){var nm=String(B.p_name||'').trim();if(nm.length<3)return err(400,'nombre_corto');
   var mine=db.t.academy_staff.filter(function(s){return s.user_id===uid}).map(function(s){return s.academy_id});
   if(db.t.academies.some(function(a){return mine.indexOf(a.id)>=0&&a.name.trim().toLowerCase()===nm.toLowerCase()}))return err(400,'nombre_repetido');
   var cc=String(B.p_code||'').trim().toUpperCase();if(db.t.academies.some(function(a){return a.code===cc}))return err(409,'duplicate key value violates unique constraint "academies_code_key"');
   return out(addAcademy(db,uid,nm,B.p_city,cc))}
  if(fn==='leave_academy'){var aid=B.p_academy;db.t.member_pub=db.t.member_pub.filter(function(m){return !(m.academy_id===aid&&m.profile_id===uid)});db.t.att_claims=db.t.att_claims.filter(function(m){return !(m.academy_id===aid&&m.profile_id===uid)});
   db.t.join_requests.forEach(function(r){if(r.academy_id===aid&&r.profile_id===uid&&(r.status==='pendiente'||r.status==='aceptada'))r.status='cancelada'});return out(null,204)}
  if(fn==='delete_me'){var em5=null;for(var k3 in db.users)if(db.users[k3].id===uid)em5=k3;if(em5)delete db.users[em5];for(var tt in db.t)db.t[tt]=db.t[tt].filter(function(r){return r.user_id!==uid&&r.profile_id!==uid&&r.id!==uid});return out(null,204)}
  return out(null,204)}
 /* tablas */
 var table=path.slice('/rest/v1/'.length),filters=[];q.forEach(function(v,k){if(['select','order','on_conflict','limit'].indexOf(k)<0)filters.push([k,v])});
 function match(r){return filters.every(function(f){var i=f[1].indexOf('.'),op=f[1].slice(0,i),val=decodeURIComponent(f[1].slice(i+1));if(op==='eq')return String(r[f[0]])===val;if(op==='gte')return String(r[f[0]]||'')>=val;if(op==='in'){var l=val.replace(/^\(|\)$/g,'').split(',');return l.indexOf(String(r[f[0]]))>=0}return true})}
 if(table==='academy_staff'&&method==='GET')return out(db.t.academy_staff.filter(function(s){return match(s)&&canRead(db,table,s,uid)}).map(function(s){var a=db.t.academies.find(function(x){return x.id===s.academy_id})||{};return Object.assign({},s,{academies:{name:a.name,city:a.city,code:a.code}})}));
 if(!db.t[table]){return method==='GET'?out([]):out(null,204)}
 if(method==='GET'){var rows=db.t[table].filter(function(r){return match(r)&&canRead(db,table,r,uid)});var od=q.get('order');if(od){var col=od.split('.')[0],desc=/\.desc/.test(od);rows=rows.slice().sort(function(a,b){var x=String(a[col]||''),y=String(b[col]||'');return desc?(y>x?1:y<x?-1:0):(x>y?1:x<y?-1:0)})}
  var lim=q.get('limit');if(lim)rows=rows.slice(0,+lim);return out(rows)}
 if(method==='POST'){var list=Array.isArray(body)?body:[body],keys=PK[table]||['id'];
  if(list.length>1){var seen={};for(var i=0;i<list.length;i++){var kk=keys.map(function(k){return list[i][k]}).join('|');if(seen[kk])return err(500,'ON CONFLICT DO UPDATE command cannot affect row a second time');seen[kk]=1}}
  for(var j=0;j<list.length;j++)if(!canWrite(db,table,list[j],uid))return err(403,'new row violates row-level security policy for table "'+table+'"');
  list.forEach(function(r){if(table==='feedback')r=Object.assign({},r,{id:db.t.feedback.length+1});var ex2=db.t[table].find(function(x){return keys.every(function(k){return x[k]===r[k]})});if(ex2)Object.assign(ex2,r);else db.t[table].push(Object.assign({},r))});
  return out(null,201)}
 if(method==='PATCH'){var hit=db.t[table].filter(match);for(var m=0;m<hit.length;m++)if(!canWrite(db,table,hit[m],uid))return err(403,'rls');hit.forEach(function(r){Object.assign(r,body)});return out(null,204)}
 if(method==='DELETE'){db.t[table]=db.t[table].filter(function(r){return !(match(r)&&canWrite(db,table,r,uid))});return out(null,204)}
 return err(405,'method')}

/* ---- interceptar las llamadas a Supabase ---- */
var realFetch=window.fetch.bind(window);
window.fetch=function(input,init){var url=typeof input==='string'?input:(input&&input.url)||'';
 if(/\.supabase\.co\//.test(url)){return new Promise(function(ok){setTimeout(function(){var r;try{r=handle(url,init||{})}catch(e){console.error('[demo]',e);r={status:500,body:JSON.stringify({message:String(e&&e.message||e)})}}
  ok(new Response(r.body||null,{status:r.status,headers:{'Content-Type':'application/json'}}))},180+Math.random()*220)})}
 return realFetch(input,init)};

/* ---- interfaz de la demo: franja, bandeja y reinicio ---- */
var ui={};
function esc(s){return String(s==null?'':s).replace(/[&<>"]/g,function(c){return {'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;'}[c]})}
function mailLink(m){var db=load(),us=db.users[m.to];if(!us)return m.link;var tok='access_token=tok-'+us.id+'&refresh_token=ref-'+us.id+'&expires_in=3600&token_type=bearer&type='+(m.kind==='recovery'?'recovery':'signup');return m.link.split('#')[0]+'#'+tok}
function confirmMail(id){var db=load(),m=db.mails.find(function(x){return x.id===id});if(!m)return;m.read=true;var us=db.users[m.to];if(us&&m.kind==='signup')us.confirmed=true;save(db);
 var dest=mailLink(m),cur=location.href.split('#')[0];closeBox();if(dest.split('#')[0]===cur){location.hash=dest.split('#')[1]}else location.href=dest}
function boxHtml(){var db=load(),ms=db.mails;var open=ui.open&&ms.find(function(x){return x.id===ui.open});
 if(open){var sub=open.kind==='recovery'?'Restablece tu contraseña':'Confirma tu email en OSSLAB',txt=open.kind==='recovery'?'Has pedido cambiar la contraseña de tu cuenta. Pulsa el botón para elegir una nueva.':'¡Ya casi está! Pulsa el botón para confirmar tu email y entrar en OSSLAB.',btn=open.kind==='recovery'?'Elegir contraseña nueva':'Confirmar mi email';
  return '<div class="dm-mh"><button class="dm-back" data-dm="list">‹ Bandeja</button><button class="dm-x" data-dm="close" aria-label="Cerrar">✕</button></div><div class="dm-mail"><p class="dm-from"><b>OSSLAB</b> &lt;no-reply@osslab.app&gt; · para '+esc(open.to)+'</p><h3>'+esc(sub)+'</h3><div class="dm-card"><p class="dm-logo">OSSLAB</p><p>'+esc(txt)+'</p><button class="dm-cta" data-dm="go" data-v="'+open.id+'">'+esc(btn)+'</button><p class="dm-fine">Si no has sido tú, ignora este correo.</p></div></div>'}
 return '<div class="dm-mh"><b>📥 Bandeja de prueba</b><button class="dm-x" data-dm="close" aria-label="Cerrar">✕</button></div><p class="dm-note">Aquí llegan los correos de la demo (confirmación y contraseña). En la app real llegan a tu email.</p>'+
  (ms.length?ms.map(function(m){return '<button class="dm-it'+(m.read?'':' unread')+'" data-dm="open" data-v="'+m.id+'"><span><b>OSSLAB</b> · '+(m.kind==='recovery'?'Restablece tu contraseña':'Confirma tu email')+'</span><small>para '+esc(m.to)+' · '+new Date(m.at).toLocaleTimeString('es-ES',{hour:'2-digit',minute:'2-digit'})+'</small></button>'}).join(''):'<p class="dm-empty">Todavía no hay correos. Regístrate y aparecerá aquí el de confirmación.</p>')}
function unread(){return load().mails.filter(function(m){return !m.read}).length}
function paintBar(){var b=document.getElementById('dm-bar');if(!b)return;var n=unread();b.querySelector('.dm-n').textContent=n;b.querySelector('.dm-n').style.display=n?'':'none'}
function openBox(id){ui.open=id||null;var el=document.getElementById('dm-box');if(!el){el=document.createElement('div');el.id='dm-box';el.setAttribute('role','dialog');el.setAttribute('aria-label','Bandeja de prueba');document.body.appendChild(el)}el.innerHTML=boxHtml();el.classList.add('on');if(id){var db=load(),m=db.mails.find(function(x){return x.id===id});if(m&&!m.read){m.read=true;save(db)}}paintBar()}
function closeBox(){var el=document.getElementById('dm-box');if(el)el.remove();ui.open=null;paintBar()}
ui.newMail=function(kind,to){paintBar();var t=document.createElement('button');t.className='dm-toast';t.innerHTML='📩 <span><b>Nuevo correo de OSSLAB</b><small>'+(kind==='recovery'?'Restablece tu contraseña':'Confirma tu email')+' · '+esc(to)+'</small></span><em>Abrir</em>';
 t.onclick=function(){var db=load();t.remove();openBox(db.mails[0]&&db.mails[0].id)};document.body.appendChild(t);setTimeout(function(){t.remove()},9000)};
function reset(){if(!confirmReset())return;realLS.removeItem(DBK);LSHIM.clear();location.href=location.pathname}
function confirmReset(){var el=document.getElementById('dm-rs');if(el){el.remove();return true}var c=document.createElement('div');c.id='dm-rs';c.innerHTML='<p>¿Borrar todos los datos de la demo (cuentas, escuelas y alumnos de prueba)?</p><div><button data-dm="rs-no">Cancelar</button><button data-dm="rs-yes" class="pri">Sí, empezar de cero</button></div>';document.body.appendChild(c);return false}
document.addEventListener('click',function(e){var b=e.target.closest&&e.target.closest('[data-dm]');if(!b)return;var a=b.getAttribute('data-dm'),v=b.getAttribute('data-v');e.preventDefault();e.stopPropagation();
 if(a==='inbox')openBox();else if(a==='close')closeBox();else if(a==='list')openBox();else if(a==='open')openBox(v);else if(a==='go')confirmMail(v);
 else if(a==='reset')reset();else if(a==='rs-no'){var r=document.getElementById('dm-rs');if(r)r.remove()}else if(a==='rs-yes'){var r2=document.getElementById('dm-rs');if(r2)r2.remove();realLS.removeItem(DBK);LSHIM.clear();location.href=location.pathname}
 else if(a==='help'){var hb=document.getElementById('dm-help');if(hb)hb.remove();else{hb=document.createElement('div');hb.id='dm-help';hb.innerHTML='<b>Cómo usar la demo</b><ol><li>Registra una <b>escuela</b> (Dirijo una academia) con un email inventado: el correo de confirmación llega a la <b>Bandeja</b>.</li><li>Abre <b>otra pestaña</b> con este mismo enlace: es otro móvil. Regístrate como <b>alumno</b> y pon el código de tu escuela.</li><li>Vuelve a la pestaña de la escuela: aparece la solicitud y la aceptas.</li></ol><p>Ya creadas para probar: escuela <b>OSS-DEMO</b> · profe@demo.osslab / demo1234 · alumna: alumno@demo.osslab / demo1234</p><button data-dm="help">Entendido</button>';document.body.appendChild(hb)}}},true);
window.addEventListener('storage',function(e){if(e.key===DBK)paintBar()});
function mount(){if(document.getElementById('dm-bar'))return;var b=document.createElement('div');b.id='dm-bar';b.innerHTML='<span class="dm-tag">DEMO</span><span class="dm-t">Datos de prueba</span><button data-dm="help" aria-label="Cómo funciona">?</button><button data-dm="inbox" class="dm-ib" aria-label="Bandeja de correo de prueba">📥<span class="dm-bl"> Bandeja</span> <i class="dm-n">0</i></button><button data-dm="reset" aria-label="Reiniciar la demo">↺</button>';document.body.appendChild(b);paintBar()}
var css='#dm-bar{position:fixed;left:50%;transform:translateX(-50%);top:calc(8px + env(safe-area-inset-top));z-index:2147483000;display:flex;align-items:center;gap:6px;padding:6px 6px 6px 10px;border-radius:99px;background:rgb(12 16 20 / .94);color:rgb(236 239 241);font:600 12px/1 Inter,system-ui,sans-serif;box-shadow:0 8px 30px rgb(0 0 0 / .45),0 0 0 1px rgb(34 193 241 / .5);max-width:calc(100vw - 16px)}'+
 '#dm-bar .dm-tag{background:rgb(240 140 40);color:rgb(20 12 4);padding:4px 7px;border-radius:99px;font-weight:800;letter-spacing:.04em}#dm-bar .dm-t{opacity:.8;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}@media(max-width:560px){#dm-bar .dm-t{display:none}#dm-bar{padding:3px 3px 3px 6px;gap:3px;font-size:11px}#dm-bar button{height:28px;min-width:28px;padding:0 8px}}'+
 '@media(max-width:560px){#dm-bar .dm-bl{display:none}}#dm-bar button{border:0;border-radius:99px;min-width:32px;height:32px;padding:0 10px;background:rgb(255 255 255 / .1);color:inherit;font:inherit;cursor:pointer;display:inline-flex;align-items:center;gap:6px}#dm-bar .dm-ib{background:rgb(34 193 241);color:rgb(6 20 28)}#dm-bar .dm-n{font-style:normal;background:rgb(230 60 50);color:rgb(255 255 255);border-radius:99px;padding:2px 6px;font-size:11px}'+
 '#dm-box{position:fixed;inset:0;z-index:2147483001;background:rgb(6 8 11 / .6);display:flex;align-items:flex-end;justify-content:center}#dm-box>*{max-width:520px;width:100%}#dm-box{flex-direction:column;justify-content:flex-end;align-items:center}'+
 '#dm-box .dm-mh,#dm-box .dm-note,#dm-box .dm-it,#dm-box .dm-empty,#dm-box .dm-mail{background:rgb(248 249 250);color:rgb(20 24 28);font:14px/1.45 Inter,system-ui,sans-serif;box-sizing:border-box}'+
 '#dm-box .dm-mh{display:flex;justify-content:space-between;align-items:center;padding:14px 16px;border-radius:18px 18px 0 0;font-size:16px}#dm-box .dm-x,#dm-box .dm-back{border:0;background:rgb(0 0 0 / .06);border-radius:10px;height:34px;min-width:34px;padding:0 10px;cursor:pointer;font:600 14px Inter,sans-serif}'+
 '#dm-box .dm-note{margin:0;padding:0 16px 10px;font-size:12.5px;color:rgb(90 100 110)}#dm-box .dm-empty{margin:0;padding:24px 16px 40px;text-align:center;color:rgb(90 100 110)}'+
 '#dm-box .dm-it{display:grid;gap:2px;text-align:left;border:0;border-top:1px solid rgb(0 0 0 / .08);padding:12px 16px;cursor:pointer}#dm-box .dm-it:last-child{padding-bottom:28px}#dm-box .dm-it.unread b{color:rgb(10 120 170)}#dm-box .dm-it.unread span{font-weight:700}#dm-box .dm-it small{color:rgb(100 110 120)}'+
 '#dm-box .dm-mail{padding:6px 16px 30px;max-height:80vh;overflow:auto}#dm-box .dm-from{font-size:12.5px;color:rgb(90 100 110);margin:0}#dm-box h3{margin:6px 0 12px;font:800 20px Inter,sans-serif}'+
 '#dm-box .dm-card{border:1px solid rgb(0 0 0 / .1);border-radius:14px;padding:22px;text-align:center;background:rgb(255 255 255)}#dm-box .dm-logo{font:900 22px Outfit,Inter,sans-serif;letter-spacing:.02em;margin:0 0 10px}#dm-box .dm-cta{margin:14px 0 8px;border:0;border-radius:12px;padding:14px 22px;background:rgb(10 120 170);color:rgb(255 255 255);font:700 16px Inter,sans-serif;cursor:pointer}#dm-box .dm-fine{font-size:12px;color:rgb(120 130 140);margin:8px 0 0}'+
 '.dm-toast{position:fixed;left:50%;transform:translateX(-50%);top:calc(52px + env(safe-area-inset-top));z-index:2147483002;display:flex;align-items:center;gap:10px;max-width:calc(100vw - 20px);width:420px;padding:12px 14px;border:0;border-radius:16px;background:rgb(255 255 255);color:rgb(20 24 28);box-shadow:0 12px 40px rgb(0 0 0 / .35);font:14px Inter,system-ui,sans-serif;text-align:left;cursor:pointer;animation:dmIn .35s cubic-bezier(.2,.9,.3,1.2)}.dm-toast span{display:grid;flex:1}.dm-toast small{color:rgb(100 110 120)}.dm-toast em{font-style:normal;font-weight:700;color:rgb(10 120 170)}@keyframes dmIn{from{transform:translate(-50%,-30px);opacity:0}}'+
 '#dm-rs,#dm-help{position:fixed;left:50%;transform:translateX(-50%);top:calc(52px + env(safe-area-inset-top));z-index:2147483002;width:min(420px,calc(100vw - 20px));box-sizing:border-box;padding:16px;border-radius:16px;background:rgb(255 255 255);color:rgb(20 24 28);box-shadow:0 12px 40px rgb(0 0 0 / .4);font:14px/1.45 Inter,system-ui,sans-serif}#dm-rs div{display:flex;gap:8px;justify-content:flex-end}#dm-rs button,#dm-help button{border:0;border-radius:10px;padding:10px 14px;font:600 14px Inter,sans-serif;cursor:pointer;background:rgb(0 0 0 / .07)}#dm-rs .pri{background:rgb(200 60 50);color:rgb(255 255 255)}#dm-help ol{padding-left:18px;margin:8px 0}#dm-help button{background:rgb(10 120 170);color:rgb(255 255 255)}';
var st=document.createElement('style');st.textContent=css;(document.head||document.documentElement).appendChild(st);
if(document.readyState==='loading')document.addEventListener('DOMContentLoaded',mount);else mount();
window.OSS_DEMO_API={db:load,reset:function(){realLS.removeItem(DBK);LSHIM.clear()},openBox:openBox,unread:unread};
})();
