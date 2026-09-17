// Logic/render regression checks with a small DOM stub, not browser/layout verification.
const fs=require('node:fs'),vm=require('node:vm'),assert=require('node:assert/strict');
const source=fs.readFileSync(__dirname+'/static/app.js','utf8');
const html=fs.readFileSync(__dirname+'/static/index.html','utf8');
class Element{
 constructor(tag='div'){this.tag=tag;this.children=[];this.dataset={};this.attrs={};this.listeners={};this.hidden=false;this._text='';this.value='';}
 set textContent(v){this._text=String(v);this.children=[];}
 get textContent(){return this._text+this.children.map(c=>c.textContent||'').join('');}
 append(...children){this.children.push(...children);}
 replaceChildren(...children){this._text='';this.children=children;}
 setAttribute(k,v){this.attrs[k]=v;}
 addEventListener(k,v){this.listeners[k]=v;}
}
const ids=new Map([...html.matchAll(/id="([^"]+)"/g)].map(m=>[m[1],new Element()]));
const localized=[...html.matchAll(/data-i18n="([^"]+)"/g)].map(m=>{const n=new Element();n.dataset.i18n=m[1];return n;});
const rooms=['garden','child_house','lumi_house'].map(room=>{const n=new Element('button');n.dataset.room=room;return n;});
let fetches=0,timer;
const sandbox={console,URLSearchParams,location:{hash:''},crypto:require('node:crypto'),Date,
 document:{documentElement:{},hidden:false,createElement:tag=>new Element(tag),getElementById:id=>{assert.ok(ids.has(id),'Missing DOM id '+id);return ids.get(id);},querySelectorAll:s=>s==='[data-i18n]'?localized:s==='[data-room]'?rooms:[...ids.values()],addEventListener(){}},
 window:{addEventListener(){}},Option:function(label,value){const n=new Element('option');n.textContent=label;n.value=value;return n;},
 confirm:()=>true,setTimeout:fn=>{timer=fn;return 1;},clearTimeout(){},setInterval(){},fetch:async()=>{fetches++;throw Error('network failure');}};
const context=vm.createContext(sandbox);
vm.runInContext(source,context);
const run=code=>vm.runInContext(code,context);
async function main(){
 assert.equal(run('JSON.stringify(Object.keys(texts.it).sort())'),run('JSON.stringify(Object.keys(texts.en).sort())'));
 for(const n of localized)assert.equal(run(`Object.hasOwn(texts.it,${JSON.stringify(n.dataset.i18n)})`),true);
 const data={revision:1,accessible:true,room:'child_house',view:'child',guests:[],expires_at:Date.now()/1000+10,
 objects:[{id:'a',name:'Private object',owner:'child',room:'child_house',private:true,protected:false}],memories:[{id:'m',owner:'child',text:'Private note'}]};
 run(`state.room='child_house';state.data=${JSON.stringify(data)};render();`);
 assert.ok(ids.get('objects').textContent.includes('Private object'));
 assert.ok(ids.get('memories').textContent.includes('Private note'));
 run("state.view='lumi';state.data=null;render();");
 assert.equal(ids.get('objects').textContent,'');assert.equal(ids.get('memories').textContent,'');
 // Fetch failure clears previously displayed objects as well as the current data object.
 run(`state.data=${JSON.stringify(data)};render();`);
 await run('load().catch(()=>{})');
 assert.equal(run('state.data'),null);assert.equal(ids.get('memories').textContent,'');
 // A retry cannot mutate while viewing as another character.
 run("state.busy=false;state.pending={action:'place'};paintStatus();");
 const before=fetches;await run('send(state.pending)');assert.equal(fetches,before);
 assert.equal(ids.get('status').children.filter(n=>n.tag==='button').length,0);
 // Server expiry actively removes the currently displayed data.
 sandbox.fetch=async()=>({ok:true,json:async()=>data});
 run("state.view='child';");await run('load()');assert.ok(ids.get('objects').textContent);
 timer();assert.equal(ids.get('objects').textContent,'');assert.equal(run('state.data'),null);
 console.log('PASS: locale parity, referenced DOM IDs, privacy clearing, failed refresh, read-only retry and expiry clearing. Browser layout not tested.');
}
main().catch(e=>{console.error(e);process.exitCode=1;});
