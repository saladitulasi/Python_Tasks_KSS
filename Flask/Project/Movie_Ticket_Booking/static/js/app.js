const $=s=>document.querySelector(s),dlg=$('#dlg');
const esc=s=>String(s??'').replace(/[&<>"']/g,c=>`&#${c.charCodeAt(0)};`);
let user,movies=[],timer;
const say=(t,bad)=>{const m=$('#msg');m.textContent=t;m.className=bad?'bad':'';m.hidden=false;(dlg.open?dlg:document.body).append(m);clearTimeout(say.t);say.t=setTimeout(()=>m.hidden=true,4000)};
const today=new Date().toLocaleDateString('en-CA'),soon=m=>m.release_date>today;
const art=m=>m.poster?`<img class="poster" src="${esc(m.poster)}" alt="${esc(m.title)} poster">`:`<div class="poster">${esc(m.title)}</div>`;
const card=m=>`<article class="card">${art(m)}<strong>${esc(m.title)}</strong><small>${esc(m.genre)}, ${esc(m.language)}${m.rating?', ★ '+m.rating:''}<br>${m.release_date?'Release: '+esc(m.release_date):''}</small>${soon(m)?'<button disabled>Coming soon</button>':`<button class="go" data-book="${m.id}">Book tickets</button>`}</article>`;
// Lucide icons (https://lucide.dev, ISC licence), stored here so they work offline
const ICONS={'eye':'<path d="M2.062 12.348a1 1 0 0 1 0-.696 10.75 10.75 0 0 1 19.876 0 1 1 0 0 1 0 .696 10.75 10.75 0 0 1-19.876 0" /> <circle cx="12" cy="12" r="3" />','pencil':'<path d="M21.174 6.812a1 1 0 0 0-3.986-3.987L3.842 16.174a2 2 0 0 0-.5.83l-1.321 4.352a.5.5 0 0 0 .623.622l4.353-1.32a2 2 0 0 0 .83-.497z" /> <path d="m15 5 4 4" />','trash-2':'<path d="M10 11v6" /> <path d="M14 11v6" /> <path d="M19 6v14a2 2 0 0 1-2 2H7a2 2 0 0 1-2-2V6" /> <path d="M3 6h18" /> <path d="M8 6V4a2 2 0 0 1 2-2h4a2 2 0 0 1 2 2v2" />','download':'<path d="M12 15V3" /> <path d="M21 15v4a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2v-4" /> <path d="m7 10 5 5 5-5" />','printer':'<path d="M6 18H4a2 2 0 0 1-2-2v-5a2 2 0 0 1 2-2h16a2 2 0 0 1 2 2v5a2 2 0 0 1-2 2h-2" /> <path d="M6 9V3a1 1 0 0 1 1-1h10a1 1 0 0 1 1 1v6" /> <rect x="6" y="14" width="12" height="8" rx="1" />','image':'<rect width="18" height="18" x="3" y="3" rx="2" ry="2" /> <circle cx="9" cy="9" r="2" /> <path d="m21 15-3.086-3.086a2 2 0 0 0-2.828 0L6 21" />','key-round':'<path d="M2.586 17.414A2 2 0 0 0 2 18.828V21a1 1 0 0 0 1 1h3a1 1 0 0 0 1-1v-1a1 1 0 0 1 1-1h1a1 1 0 0 0 1-1v-1a1 1 0 0 1 1-1h.172a2 2 0 0 0 1.414-.586l.814-.814a6.5 6.5 0 1 0-4-4z" /> <circle cx="16.5" cy="7.5" r=".5" fill="currentColor" />','ban':'<circle cx="12" cy="12" r="10" /> <path d="M4.929 4.929 19.07 19.071" />'};
const btn=(action,id,tip,icon,off)=>`<button class="ic ic-${icon}" data-${action}="${id}" data-tip="${tip}" aria-label="${tip}" ${off?'disabled':''}><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">${ICONS[icon]}</svg></button>`;
// A table whose cells carry their column name, so phones can stack them
const table=(head,rows)=>`<table><thead><tr>${head.map(h=>`<th>${h}</th>`).join('')}</tr></thead><tbody>${rows.map(r=>`<tr>${r.map((c,i)=>`<td data-label="${head[i]}">${c}</td>`).join('')}</tr>`).join('')}</tbody></table>`;
const rupees=n=>'₹'+Number(n).toLocaleString('en-IN');
const badge=s=>`<span class="badge ${s}">${s}</span>`;
let myBookings=[];
async function api(path,method='GET',body){
  const r=await fetch('/api/'+path,{method,headers:{'Content-Type':'application/json'},body:method=='GET'?undefined:JSON.stringify(body||{})});
  const d=await r.json().catch(()=>({error:'Server error'}));
  if(!r.ok){if(r.status==401&&path!='login'){show(null);auth()};say(d.error,true);throw d}
  return d;
}
function show(u){
  user=u;dlg.close();$('#login').hidden=!!u;$('#app').hidden=!u;$('#adm').hidden=!u?.admin;
  $('#af').reset();$('#err').textContent='';
  if(u){view('home');scrollTo(0,0)}else{$('#detail')?.replaceChildren();$('#mine').replaceChildren()}
}
async function view(v){
  if(v!='home'&&!user)return auth();
  for(const x of ['home','mine','admin'])$('#'+x).hidden=x!=v;
  if(v=='mine')return bookings();
  movies=await api('movies');
  const l=$('#lang').value,now=movies.filter(m=>!soon(m)),top=now[0];
  $('#lang').innerHTML='<option value="">All languages</option>'+[...new Set(movies.map(m=>m.language))].map(x=>`<option>${esc(x)}</option>`).join('');
  $('#lang').value=l;grid();
  $('#add').hidden=!user?.admin;
  $('#hero').innerHTML=`<div><h1>Discover Movies. Experience Magic.</h1><p>Book your favourite movies and enjoy unforgettable moments.</p><div class="row"><button class="go" data-go="all">Explore Movies</button>${top?`<button data-book="${top.id}" class="go">Browse Now: ${esc(top.title)}</button>`:''}</div></div>${top?art(top):''}`;
  $('#rail').innerHTML=now.slice(0,12).map(card).join('');
  $('#soonbox').hidden=!movies.some(soon);
  $('#soon').innerHTML=movies.filter(soon).map(card).join('')||'<p>No upcoming movies announced yet.</p>';
  if(v=='admin')dashboard();
}
async function dashboard(){
  const d=await api('admin/stats'),o=d.overview;
  const stat=(k,v,c='')=>`<div class="card stat ${c}"><span>${k}</span><b>${v}</b></div>`;
  $('#stats').innerHTML=`<div class="stats">${stat('Movies',d.totals.Movies)}${stat('Users',d.totals.Users)}${stat('Confirmed revenue',rupees(d.totals.Revenue))}</div>
  <h2>Bookings overview</h2><div class="stats">${stat('Total bookings',o.total)}${stat('Confirmed',o.confirmed,'Confirmed')}${stat('Cancelled',o.cancelled,'Cancelled')}</div>
  <h2>Popular movies</h2><div class="grid">${d.popular.map(m=>`<article class="card">${art({title:m.label,poster:m.poster})}<strong>${esc(m.label)}</strong><small>${m.value} booking${m.value==1?'':'s'}, ${m.rating?'★ '+m.rating:'not rated'}</small></article>`).join('')||'<p>No bookings yet.</p>'}</div>`;
  $('#table').innerHTML=table(['ID','Poster','Title','Genre','Language','Duration','Release date','Status','Actions'],movies.map(m=>[m.id,m.poster?`<img src="${esc(m.poster)}" alt="">`:'<span class="thumb"></span>',esc(m.title),esc(m.genre),esc(m.language),m.minutes?m.minutes+' min':'-',esc(m.release_date)||'-',soon(m)?'Upcoming':'Now showing',
    `<div class="acts">${btn('info',m.id,'View movie','eye')}${btn('edit',m.id,'Edit movie','pencil')}${btn('pic',m.id,'Change poster','image')}${btn('del',m.id,'Delete movie','trash-2')}</div>`]));
  $('#users').innerHTML=table(['Name','User ID','Role','Actions'],d.users.map(u=>[esc(u.name),esc(u.username),u.admin?'Admin':'Customer',btn('reset',u.id,'Reset password','key-round')]));
}
const auth=()=>show(null);
$('#af').onsubmit=async e=>{
  e.preventDefault();
  try{const u=await api('login','POST',Object.fromEntries(new FormData(e.target)));show(u);say('Welcome, '+u.name)}
  catch(x){$('#err').textContent=x.error}
};
// Login card extras
$('#peek').onclick=()=>{
  const show=$('#pw').type=='password';$('#pw').type=show?'text':'password';
  $('#peek').classList.toggle('shown',show);$('#peek').setAttribute('aria-label',show?'Hide password':'Show password');
};
function grid(){
  const t=$('#find').value.toLowerCase(),l=$('#lang').value;
  $('#grid').innerHTML=movies.filter(m=>(!l||m.language==l)&&`${m.title} ${m.genre} ${m.language}`.toLowerCase().includes(t)).map(card).join('')||'<p>No movies match. Try another search.</p>';
}
const open_=html=>{dlg.innerHTML=html+'<p><button data-close>Close</button></p>';if(!dlg.open)dlg.showModal()};
async function book(id){
  if(!user)return auth();
  const m=movies.find(x=>x.id==id),list=await api('shows/'+id);
  open_(`<h2>${esc(m.title)}</h2><p>${esc(m.about)}</p><small>${esc(m.cast_names)}</small><select id="show"><option value="">Choose a show</option>${list.map(s=>`<option value="${s.id}" data-p="${s.price}">${esc(s.starts)}, ${esc(s.theatre)}, ₹${s.price}</option>`).join('')}</select><div id="hall"></div>`);
  $('#show').onchange=e=>hall(e.target);
}
async function hall(sel){
  const id=+sel.value,box=$('#hall');box.innerHTML='';if(!id)return;
  const price=+sel.selectedOptions[0].dataset.p,taken=await api('seats/'+id),picked=new Set;
  if(+sel.value!=id)return;
  box.innerHTML='<div class="screen">Screen</div><div class="seats">'+[...'ABCDEF'].flatMap(r=>[...Array(10)].map((_,i)=>{const s=r+(i+1);return`<button class="${'EF'.includes(r)?'p':''}" data-s="${s}" ${taken.includes(s)?'disabled':''}>${s}</button>`})).join('')+'</div><p>Rows E and F cost ₹80 more. Each seat has a ₹30 fee.</p><div class="row"><select id="pay"><option>UPI</option><option>Debit Card</option><option>Credit Card</option><option>Net Banking</option></select><button class="go" id="buy" disabled>Pick seats</button></div>';
  box.querySelector('.seats').onclick=e=>{
    const s=e.target.dataset.s;if(!s)return;
    if(picked.has(s))picked.delete(s);else if(picked.size<8)picked.add(s);else return say('8 seats at most');
    e.target.classList.toggle('on',picked.has(s));
    const total=[...picked].reduce((a,x)=>a+price+30+('EF'.includes(x[0])?80:0),0);
    $('#buy').disabled=!picked.size;$('#buy').textContent=picked.size?`Book for ₹${total}`:'Pick seats';
  };
  $('#buy').onclick=async()=>{
    $('#buy').disabled=true;
    try{const d=await api('book','POST',{show_id:id,seats:[...picked],method:$('#pay').value});dlg.close();say('Booked '+d.id);view('mine')}
    catch{hall(sel)}
  };
}
async function bookings(){
  myBookings=await api('bookings');
  $('#mine').innerHTML='<h2>My bookings</h2>'+(myBookings.length?`<div class="wrap bk">${table(['Booking ID','Customer name','Movie name','Theatre name','Location','Booking date','Show date and time','Tickets','Total amount','Status','Actions'],
    myBookings.map(b=>[b.id,esc(b.customer_name),esc(b.movie),esc(b.theatre_name),esc(b.location),b.booked_at||'Not recorded',b.starts,b.tickets,rupees(b.total),badge(b.status),
    `<div class="acts">${btn('view',b.id,'View details','eye')}${btn('download',b.id,'Download ticket','download',b.status=='Cancelled')}${btn('print',b.id,'Print ticket','printer',b.status=='Cancelled')}${btn('cancel',b.id,'Cancel booking','ban',!b.qr)}</div>`]))}</div><div id="detail"></div>`:'<p>No bookings yet. Pick a movie to book one.</p>');
}
// Shared by the details panel, the printout and the downloaded file
function ticket(b){
  const row=(k,v)=>`<div><small>${k}</small><br><strong>${esc(v)}</strong></div>`;
  return `<article class="card ticket"><h3>${esc(b.movie)}</h3><div class="info">${row('Theatre',b.theatre_name)}${row('Location',b.location)}${row('Booking ID',b.id)}${row('Customer',b.customer_name)}${row('Booked on',b.booked_at||'Not recorded')}${row('Show',b.starts)}${row('Seats',b.seats)}${row('Tickets',b.tickets)}${row('Total paid',rupees(b.total))}${row('Payment',b.method)}${row('Status',b.status)}</div><div class="codes"><div class="code">${b.barcode}</div>${b.qr?`<div class="qr">${b.qr}</div>`:''}</div></article>`;
}
function download(b){
  const css='body{font-family:sans-serif;max-width:600px;margin:24px auto}.info{display:grid;grid-template-columns:1fr 1fr;gap:12px}.codes{display:flex;gap:20px;align-items:center;margin-top:20px}.qr svg{width:110px;height:110px}';
  const a=document.createElement('a');
  a.href=URL.createObjectURL(new Blob([`<!doctype html><meta charset="utf-8"><title>Ticket ${b.id}</title><style>${css}</style>${ticket(b)}`],{type:'text/html'}));
  a.download=`CineWave-${b.id}.html`;a.click();setTimeout(()=>URL.revokeObjectURL(a.href),1000);
}
function form(m={}){
  const f=(n,l,x='')=>`<input name="${n}" placeholder="${l}" aria-label="${l}" value="${esc(m[n])}" ${x}>`;
  open_(`<h2>${m.id?'Edit':'Add'} movie</h2><form id="mf">${f('title','Title','required')}${f('genre','Genre','required')}${f('language','Language','required')}${f('minutes','Length in minutes','type="number" min="1" required')}${f('rating','Rating out of 10','type="number" min="0" max="10" step="0.1" required')}${f('release_date','Release date','type="date"')}${f('cast_names','Cast')}<textarea name="about" placeholder="Story">${esc(m.about)}</textarea><label>Poster <input type="file" id="pic" accept="image/*"></label><img id="prev" alt="Poster preview" style="max-width:140px" ${m.poster?`src="${esc(m.poster)}"`:'hidden'}><button class="go">Save movie</button></form>`);
  $('#pic').onchange=e=>{const f=e.target.files[0];if(f){$('#prev').src=URL.createObjectURL(f);$('#prev').hidden=false}};
  $('#mf').onsubmit=async e=>{
    e.preventDefault();
    const d=Object.fromEntries(new FormData(e.target)),file=$('#pic').files[0];
    const r=await api(m.id?'movies/'+m.id:'movies',m.id?'PUT':'POST',d);
    if(file){
      const img=await createImageBitmap(file),c=document.createElement('canvas');
      c.width=500;c.height=img.height*500/img.width;c.getContext('2d').drawImage(img,0,0,c.width,c.height);
      await api(`movies/${m.id||r.id}/poster`,'POST',{poster:c.toDataURL('image/jpeg',.8)});
    }
    dlg.close();say('Movie saved');view('admin');
  };
}
document.onclick=async e=>{
  const b=e.target.closest('button');if(!b)return;const d=b.dataset,movie=id=>movies.find(m=>m.id==id);
  if('close'in d)dlg.close();
  else if(d.v)view(d.v);
  else if(d.go){await view('home');$('#'+d.go).scrollIntoView()}
  else if(d.slide)$('#rail').scrollBy({left:d.slide*430,behavior:'smooth'});
  else if(d.book)book(d.book);
  else if(d.edit)form(movie(d.edit));
  else if(d.pic){form(movie(d.pic));$('#pic').click()}
  else if(b.id=='add')form();
  else if(d.info){const m=movie(d.info);open_(`<h2>${esc(m.title)}</h2>${art(m)}<p>${esc(m.genre)}, ${esc(m.language)}</p><p>${esc(m.about)}</p><p class="muted">${esc(m.cast_names)}</p>`)}
  else if(d.view){$('#detail').innerHTML='<h2>Booking details</h2>'+ticket(myBookings.find(x=>x.id==d.view));$('#detail').scrollIntoView()}
  else if(d.download)download(myBookings.find(x=>x.id==d.download));
  else if(d.print){$('#printarea').innerHTML=ticket(myBookings.find(x=>x.id==d.print));window.print()}
  else if(b.id=='out'){await api('logout','POST');show(null)}
  else if(d.del&&confirm('Are you sure you want to delete this movie?')){await api('movies/'+d.del,'DELETE');say('Movie deleted');view('admin')}
  else if(d.reset&&confirm('Reset this password?')){const r=await api('admin/reset/'+d.reset,'POST');open_(`<h2>Temporary password</h2><p>${esc(r.password)}</p>`)}
  else if(d.cancel&&confirm('Cancel this booking?')){await api('cancel/'+d.cancel,'POST');say('Booking cancelled');bookings()}
};
$('#find').oninput=()=>{clearTimeout(timer);timer=setTimeout(grid,300)};
$('#lang').onchange=grid;
fetch('/api/me').then(r=>r.ok?r.json():null).then(show);
