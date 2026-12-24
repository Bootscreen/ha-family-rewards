{
const esc=v=>String(v).replaceAll('&','&amp;').replaceAll('<','&lt;').replaceAll('"','&quot;')
const btn=(a,t,id='')=>'<button type="button" data-a="'+a+'" data-id="'+id+'">'+esc(t)+'</button>'
const interval='Alle X Tage'
const cycleText=i=>i.cycle===interval?(i.days===1?'Jeden Tag':'Alle '+i.days+' Tage'):i.cycle
const tabs=['Übersicht','Aufgaben','Belohnungen','Anfragen','Verlauf','Einstellungen']
class Rewards extends HTMLElement{
 constructor(){
  super();this.attachShadow({mode:'open'});this.tab=0
  this.shadowRoot.addEventListener('change',e=>{
   if(e.target.name==='cycle'){
    const days=e.target.form.elements.days
    days.disabled=e.target.value!==interval
    days.parentElement.style.display=days.disabled?'none':'inline-block'
   }
   if(e.target.name==='kids')e.target.form.elements.all_people.checked=false
   if(e.target.name==='all_people')for(const box of e.target.form.querySelectorAll('[name=kids]'))box.checked=e.target.checked
  })
  this.shadowRoot.addEventListener('click',e=>{let b=e.target.closest('button');if(b)this.handleAction(b.dataset.a,b.dataset.id)})
  this.shadowRoot.addEventListener('submit',e=>{
   e.preventDefault()
   let f=new FormData(e.target),p=Object.fromEntries(f)
   if(p.op==='settings'){
    p={op:'settings',kids:Object.fromEntries(this.names.map(k=>[k,f.get(k)])),phones:f.getAll('phones')}
   }else if(p.op==='filter'){this.filter=p;this.render();return}
   else{p.points=Number(p.points);if(p.op==='save'){if(p.cycle===interval)p.days=Number(p.days);p.all_people=f.has('all_people');p.kids=p.all_people?this.names:f.getAll('kids');p.shared=f.has('shared')}}
   this.run(p)
  })
 }
 set hass(h){this.h=h;if(!this.d&&!this.busy)this.run()}
 connectedCallback(){this.timer=setInterval(()=>{if(this.h&&!this.edit&&[0,3].includes(this.tab))this.run()},10000)}
 disconnectedCallback(){clearInterval(this.timer)}
 async run(p={op:'read'}){
  if(this.busy)return
  this.busy=true
  try{
   let d=await this.h.callWS({type:'family_rewards/api',payload:{...p,admin:true,rev:this.d?.rev,day:this.d?.day}})
   if(p.op==='read'&&this.d&&this.d.rev===d.rev&&this.d.day===d.day&&JSON.stringify(this.d.profiles)===JSON.stringify(d.profiles))return
   this.d=d;this.names=d.order;this.edit=null;this.render()
  }catch(e){if(!this.d)this.shadowRoot.textContent=e.message;else if(p.op!=='read'){alert(e.message);this.edit=null;this.busy=false;return this.run()}}
  finally{this.busy=false}
 }
 handleAction(a,id){
  if(a==='menu'){this.dispatchEvent(new CustomEvent('hass-toggle-menu',{bubbles:true,composed:true}));return}
  if(!a||this.busy)return
  this.edit=null
  if(a==='tab'){this.tab=+id;this.run()}
  else if(a==='edit')this.edit=id||'new'
  else if(a!=='cancel'){if(confirm({delete:'Eintrag löschen?',undo:'Buchung rückgängig machen?',approve:'Anfrage genehmigen?',reject:'Anfrage ablehnen?'}[a]))this.run({op:a,id});return}
  this.render()
 }
 render(){
  let d=this.d,n=this.names,t=this.tab,html='',kind=t===1?'task':'reward'
  const name=k=>esc(d.profiles[k]?.name||('Inaktiv · '+k.slice(-6)))
  const photo=k=>{let src=d.profiles[k]?.picture;return src&&/^([/][^/]|https:[/][/])/i.test(src)?'<img width="42" height="42" style="border-radius:50%;object-fit:cover;vertical-align:middle" src="'+esc(src)+'"> ':''}
  const row=(s,b='')=>'<section><div>'+s+'</div><div>'+b+'</div></section>'
  const hidden=(k,v)=>'<input type=hidden name="'+k+'" value="'+v+'">'
  const check=(k,v,on)=>'<label><input type=checkbox name="'+k+'" value="'+esc(v)+'" '+(on?'checked':'')+'>'+(k==='kids'?name(v):esc(v))+'</label>'
  const options=(xs,v)=>xs.map(x=>'<option value="'+esc(x)+'" '+(x===v?'selected':'')+'>'+(n.includes(x)?name(x):esc(x))+'</option>').join('')
  const form=(op,s)=>'<form>'+hidden('op',op)+s+'<div><button>'+(op==='filter'?'Filtern':'Speichern')+'</button>'+(this.edit?btn('cancel','Abbrechen'):'')+'</div></form>'
  if(t===0){
   html='<div class="grid">'+n.map(k=>'<article style="border-top:5px solid '+d.kids[k]+'">'+photo(k)+name(k)+'<h2>'+d.balance[k]+' ★</h2>'+d.free[k]+' verfügbar</article>').join('')+'</div><h3>Offene Anfragen</h3>'
  }
  if(t===3||!t){
   html+=Object.entries(d.requests).reverse().filter(([id,r])=>t||r.state==='Offen').map(([id,r])=>row(name(r.kid)+' · '+esc(r.title)+' · '+r.points+' ★<br><small>'+esc(r.at.slice(0,16).replace('T',' '))+'</small>',r.state==='Offen'?btn('approve','Genehmigen',id)+btn('reject','Ablehnen',id):r.state)).join('')||'Keine Anfragen'
   if(!t)html+='<h3>Aufgaben im aktuellen Zeitraum</h3>'+Object.entries(d.items).filter(([id,i])=>i.kind==='task').map(([id,i])=>row(esc(i.title)+' · '+cycleText(i),i.kids.filter(k=>n.includes(k)).map(k=>name(k)+(d.done[id]?.[k]?' ✓':' –')).join(' · '))).join('')
  }
  if(t===1||t===2){
   let i=d.items[this.edit]||{title:'',points:1,kids:n,all_people:true,cycle:'Tag'}
   html=this.edit?form('save',hidden('kind',kind)+hidden('id',this.edit==='new'?'':this.edit)+'Titel<input required maxlength=100 name=title value="'+esc(i.title)+'"> '+(t===1?'Punkte':'Kosten')+'<input required type=number min=1 max=100000 name=points value="'+i.points+'"><div>'+check('all_people','Alle (auch künftig hinzugefügte Personen)',i.all_people)+'<br>'+n.map(k=>check('kids',k,i.kids.includes(k))).join('')+'</div>'+(t===1?'<select name=cycle>'+options(['Tag','Woche',interval,'Einmal'],i.cycle)+'</select><label style="display:'+(i.cycle===interval?'inline-block':'none')+'">Tage ab Erledigung <input type=number name=days min=1 step=1 required value="'+(i.days??2)+'" '+(i.cycle===interval?'':'disabled')+'></label>'+check('shared','Nur einmal für alle zusammen',i.shared):hidden('cycle','Tag'))):btn('edit',t===1?'+ Aufgabe':'+ Belohnung')+Object.entries(d.items).filter(([id,x])=>x.kind===kind).map(([id,x])=>row(esc(x.title)+' · '+x.points+' ★<br><small>'+(x.all_people?'Alle':x.kids.map(name).join(', '))+(t===1?' · '+cycleText(x)+(x.shared?' · gemeinsam':''):'')+'</small>',btn('edit','Bearbeiten',id)+btn('delete','Löschen',id))).join('')
  }
  if(t===4){
   let f=this.filter||{}
   html='<h3>Punkteanpassung</h3>'+form('adjust','<select name=kid>'+options(n)+'</select><input name=points type=number required placeholder="Punkte (+/−)"><input required maxlength=100 name=title placeholder="Begründung">')+form('filter','<select name=kid>'+options(['Alle',...n],f.kid)+'</select> Von <input name=start type=date value="'+(f.start||'')+'"> bis <input type=date name=end value="'+(f.end||'')+'">')+d.log.slice().reverse().filter(e=>(!f.kid||f.kid==='Alle'||f.kid===e.kid)&&(!f.start||e.at>=f.start)&&(!f.end||e.at.slice(0,10)<=f.end)).map(e=>row(e.at.slice(0,16).replace('T',' ')+' · '+name(e.kid)+' · '+esc(e.title)+' · '+(e.delta>0?'+':'')+e.delta+' ★',e.void?'Korrigiert':e.op==='undo'?'':btn('undo','Rückgängig',e.id))).join('')
  }
  if(t===5)html=form('settings','<h3>Farben</h3>'+n.map(k=>name(k)+' <input type=color name="'+k+'" value="'+d.kids[k]+'">').join(' ')+'<h3>Benachrichtigungen an Admins</h3>'+d.targets.map(x=>check('phones',x,d.phones.includes(x))).join(''))
  this.shadowRoot.innerHTML='<style>:host{display:block;height:100%;overflow:auto;background:var(--primary-background-color);color:var(--primary-text-color)}main{max-width:1000px;margin:auto;padding:16px}article,section,form{padding:16px;background:var(--card-background-color);border-radius:14px;margin:10px 0;overflow-wrap:anywhere}section{display:flex;align-items:center;justify-content:space-between;flex-wrap:wrap;gap:8px}.grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(180px,1fr));gap:8px}article{padding:10px}button,input,select,label{font:inherit;margin:4px;padding:9px;border-radius:10px;border:1px solid var(--divider-color);color:inherit;background:var(--card-background-color);max-width:95%}label{display:inline-block}button{cursor:pointer;color:var(--primary-color);min-height:44px}nav button:nth-child('+(t+1)+'),form button:first-child{color:var(--text-primary-color);background:var(--primary-color)}small{color:var(--secondary-text-color)}input[type=color]{padding:1px}</style><main><h2>'+btn('menu','☰')+' Punktekonto</h2><nav>'+tabs.map((x,j)=>btn('tab',x,j)).join('')+'</nav>'+html+'</main>'
 }
}
if(!customElements.get('family-rewards-admin'))customElements.define('family-rewards-admin',Rewards)
}
