'use strict';
(()=>{
 const words={it:{title:'Costruiamo qualcosa insieme',hint:'Scegli un materiale, poi tocca una casella. Seleziona un oggetto per spostarlo o annaffiarlo.',block:'Blocco',plant:'Pianta',stone:'Pietra',blue:'Blu',amber:'Ambra',green:'Verde',purple:'Viola',gray:'Grigio',fresh:'Nuovo oggetto',water:'Annaffia',selected:'Selezionato'},en:{title:'Let’s build something together',hint:'Choose a material, then tap a square. Select an object to move or water it.',block:'Block',plant:'Plant',stone:'Stone',blue:'Blue',amber:'Amber',green:'Green',purple:'Purple',gray:'Gray',fresh:'New object',water:'Water',selected:'Selected'}};
 let selected=null,piece='block',color='blue';
 const root=el('section',undefined,'play-panel');root.id='play-panel';$('scene').after(root);
 function renderPlay(){
  root.hidden=state.room!=='garden'||!state.data?.accessible;root.replaceChildren();if(root.hidden)return;
  const w=words[state.lang],editable=state.view==='child';
  const objects=state.data.objects.filter(o=>o.piece);if(!objects.some(o=>o.id===selected))selected=null;
  root.append(el('h2',w.title),el('p',w.hint,'small'));
  const controls=el('div',undefined,'play-controls');
  for(const [label,values,current,change] of [['Material',['block','plant','stone'],piece,v=>piece=v],['Color',['blue','amber','green','purple','gray'],color,v=>color=v]]){
   const select=el('select');select.setAttribute('aria-label',state.lang==='it'?(label==='Material'?'Materiale':'Colore'):label);
   values.forEach(v=>select.append(new Option(w[v],v)));select.value=current;select.disabled=!editable;select.onchange=()=>{change(select.value);selected=null;renderPlay();};controls.append(select);
  }
  const fresh=button(w.fresh,()=>{selected=null;renderPlay();});fresh.disabled=!editable;controls.append(fresh);
  const chosen=objects.find(o=>o.id===selected);
  if(chosen){controls.append(el('span',w.selected+': '+chosen.name));if(chosen.piece==='plant'){const water=button(w.water,()=>command('water',{id:selected}));water.disabled=!editable||chosen.owner!=='child';controls.append(water);}}
  root.append(controls);
  const grid=el('div',undefined,'play-grid');grid.setAttribute('aria-label',w.title);
  for(let y=0;y<5;y++)for(let x=0;x<8;x++){
   const cell=el('div',undefined,'play-cell');const at=objects.filter(o=>o.x===x&&o.y===y);
   const target=button('+',()=>chosen?command('position',{id:chosen.id,x,y}):command('place_piece',{room:'garden',name:w[piece]+' '+(x+1)+','+(y+1),piece,color,x,y}));
   target.className='cell-target';target.setAttribute('aria-label',(chosen?(state.lang==='it'?'Sposta':'Move'):(state.lang==='it'?'Aggiungi':'Add'))+' '+(x+1)+', '+(y+1));target.disabled=!editable||!!chosen&&chosen.owner!=='child';cell.append(target);
   for(const o of at){const b=button(o.piece==='plant'?['🌱','🌿','🌷','🌻'][o.growth||0]:o.piece==='stone'?'⬤':'■',()=>{selected=o.id;renderPlay();});b.className='piece piece-'+o.color+(selected===o.id?' selected':'');b.setAttribute('aria-label',o.name+' · '+actorName(o.owner));b.title=o.name+' · '+actorName(o.owner);cell.append(b);}grid.append(cell);
  }root.append(grid);
 }
 window.PrimerPlay={render:renderPlay};renderPlay();
})();
