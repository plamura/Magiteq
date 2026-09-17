// Dependency-free state/render checks. This is not a browser or layout test.
const fs=require('node:fs'),vm=require('node:vm'),assert=require('node:assert/strict');
const html=fs.readFileSync(__dirname+'/index.html','utf8');
const source=html.match(/<script>([\s\S]*?)<\/script>/)[1];
function boot(){
 const nodes=new Map();
 const node=key=>{if(!nodes.has(key))nodes.set(key,{innerHTML:'',textContent:'',hidden:false,value:'',handlers:{},setAttribute(){},addEventListener(k,f){this.handlers[k]=f},querySelector(){return null}});return nodes.get(key)};
 const root=node('root');root.querySelector=node;
 const sandbox={document:{getElementById:()=>root}};
 const exposed=source.replace('render();\n})();','render();\nglobalThis.inspect={state,locales,act,render,story};\n})();');
 vm.runInNewContext(exposed,sandbox);
 return {...sandbox.inspect,nodes};
}
let paths=0;const endings=new Set();
for(const lang of ['it','en'])for(const hero of ['fox','owl'])for(const place of ['forest','sea','sky'])for(const challenge of ['light','sound'])for(const discovery of ['listen','look'])for(const solution of ['bridge','help']){
 const app=boot(),{state,act,render,nodes}=app;
 assert.deepEqual(Object.keys(app.locales.it).sort(),Object.keys(app.locales.en).sort());
 state.lang=lang;render();act('next');act('next');
 for(const [action,value]of [['hero',hero],['place',place],['challenge',challenge],['discovery',discovery],['solution',solution]]){
  act(action,value);
  const snapshot=JSON.stringify({...state,lang:null});
  state.lang=lang==='it'?'en':'it';render();
  assert.equal(JSON.stringify({...state,lang:null}),snapshot);
  assert.ok(!/undefined|\{hero|\{place/.test(nodes.get('#content').innerHTML));
  state.lang=lang;render();
 }
 assert.equal(state.step,'end');endings.add(app.story(challenge+(solution==='bridge'?'Bridge':'Help')));
 act('pause');assert.equal(state.step,'paused');act('resume');assert.equal(state.step,'end');
 act('reset');assert.equal(state.step,'meet');assert.equal(state.hero,null);assert.equal(state.place,null);
 paths++;
}
assert.equal(paths,96);assert.equal(endings.size,16);
const app=boot();app.act('next');app.act('next');app.act('hero','fox');app.act('place','sea');app.act('challenge','sound');
const before=app.story('soundOpen');app.act('back');app.act('challenge','light');assert.notEqual(app.story('lightOpen'),before);
assert.equal(boot().state.step,'intro');
assert.ok(!/\b(fetch|XMLHttpRequest|WebSocket|localStorage|sessionStorage|getUserMedia)\b/.test(source));
console.log(JSON.stringify({storyPaths:paths,distinctEndings:endings.size,localeParity:true,languageStatePreserved:true,pauseResetBack:true,browserLayoutTested:false}));
