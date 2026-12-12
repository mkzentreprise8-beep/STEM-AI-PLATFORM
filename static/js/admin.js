(() => {
  const $ = (id) => document.getElementById(id);
  const message = (text, error=false) => { $('adminMessage').textContent=text; $('adminMessage').classList.toggle('error',error); };
  const safe = (value) => String(value ?? '—');
  const date = (value) => { if(!value) return '—'; const d=new Date(value); return Number.isNaN(d.getTime())?safe(value):d.toLocaleDateString('fr-FR'); };
  async function api(url, options={}) {
    const response=await fetch(url,{credentials:'same-origin',headers:{'Content-Type':'application/json',...(options.headers||{})},...options});
    const data=await response.json().catch(()=>({}));
    if(!response.ok) throw new Error(data.detail || 'Opération impossible.');
    return data;
  }
  function cell(text){const td=document.createElement('td');td.textContent=text;return td;}
  function action(label,fn,danger=false){const b=document.createElement('button');b.type='button';b.className='admin-action'+(danger?' danger':'');b.textContent=label;b.addEventListener('click',fn);return b;}
  function render(users){const body=$('adminUsers');body.replaceChildren();if(!users.length){const tr=document.createElement('tr');const td=cell('Aucun utilisateur trouvé.');td.colSpan=6;tr.append(td);body.append(tr);return;}
    users.forEach(u=>{const tr=document.createElement('tr');const id=cell(`#${u.id} · ${u.whatsapp_id||'—'}`);const who=cell(u.display_name||'Sans nom');const email=document.createElement('small');email.textContent=u.email||'Aucun e-mail';who.append(email);const plan=cell(`${u.plan||'FREE'} · ${u.subscription_status||'active'}`);const status=document.createElement('td');const pill=document.createElement('span');pill.className='admin-pill '+(u.status==='active'?'active':'suspended');pill.textContent=u.status==='active'?'Actif':'Suspendu';status.append(pill);const created=cell(date(u.created_at));const actions=document.createElement('td');actions.className='admin-actions';
      actions.append(action('Modifier',()=>edit(u)));actions.append(action(u.status==='active'?'Suspendre':'Réactiver',()=>changeStatus(u),u.status==='active'));
      actions.append(action('Abonnement',()=>changePlan(u)));actions.append(action('Mot de passe',()=>resetPassword(u)));actions.append(action('Déconnecter',()=>revoke(u),true));
      tr.append(id,who,plan,status,created,actions);body.append(tr);
    });
  }
  async function load(){message('Chargement des comptes…');try{const [overview,list]=await Promise.all([api('/web/admin/overview'),api('/web/admin/users?q='+encodeURIComponent($('adminSearch').value.trim()))]);const s=overview.statistics||{};$('statTotal').textContent=s.total_users??'—';$('statActive').textContent=s.active_users??'—';$('statSuspended').textContent=s.suspended_users??'—';render(list.users||[]);message(`${list.total||0} compte(s) affiché(s).`);}catch(e){message(e.message,true);}}
  async function edit(u){const name=prompt('Nom du compte :',u.display_name||'');if(name===null)return;const email=prompt('Adresse e-mail :',u.email||'');if(email===null)return;try{await api(`/web/admin/users/${u.id}`,{method:'PATCH',body:JSON.stringify({name,email})});message('Compte mis à jour.');load();}catch(e){message(e.message,true);}}
  async function changeStatus(u){const status=u.status==='active'?'suspended':'active';if(!confirm(`Confirmer ${status==='active'?'la réactivation':'la suspension'} de ${u.email||u.whatsapp_id} ?`))return;try{await api(`/web/admin/users/${u.id}`,{method:'PATCH',body:JSON.stringify({status})});message('Statut mis à jour.');load();}catch(e){message(e.message,true);}}
  async function changePlan(u){const plan=prompt('Formule : FREE, PLUS, PREMIUM ou PRO',u.plan||'FREE');if(plan===null)return;const currency=prompt('Devise : USD, CDF ou EUR','USD');if(currency===null)return;const days=plan.toUpperCase()==='PLUS'?Number(prompt('Durée PLUS : 7 ou 14 jours','7')):plan.toUpperCase()==='FREE'?0:30;if(![0,7,14,30].includes(days)){message('Durée invalide.',true);return;}try{await api(`/web/admin/users/${u.id}`,{method:'PATCH',body:JSON.stringify({plan:plan.toUpperCase(),currency:currency.toUpperCase(),duration_days:days})});message('Abonnement mis à jour.');load();}catch(e){message(e.message,true);}}
  async function resetPassword(u){const password=prompt('Nouveau mot de passe temporaire (12 caractères minimum). Il ne sera pas affiché ensuite :');if(password===null)return;if(password.length<12){message('12 caractères minimum.',true);return;}if(!confirm('Confirmer la réinitialisation ? Toutes les sessions de cet utilisateur seront révoquées.'))return;try{await api(`/web/admin/users/${u.id}/reset-password`,{method:'POST',body:JSON.stringify({password})});message('Mot de passe réinitialisé et sessions révoquées. Transmets le nouveau mot de passe de façon sécurisée.');}catch(e){message(e.message,true);}}
  async function revoke(u){if(!confirm('Déconnecter cet utilisateur de tous ses appareils ?'))return;try{await api(`/web/admin/users/${u.id}/revoke-sessions`,{method:'POST',body:'{}'});message('Toutes les sessions ont été révoquées.');}catch(e){message(e.message,true);}}
  let timer; $('adminSearch').addEventListener('input',()=>{clearTimeout(timer);timer=setTimeout(load,300);});$('adminRefresh').addEventListener('click',load);load();
})();
