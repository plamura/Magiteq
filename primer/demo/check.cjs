// Requires Playwright and its Chromium browser. No npm package is needed by the demo.
const {chromium}=require('playwright');
const assert=require('node:assert/strict');
const path=require('node:path');
const {pathToFileURL}=require('node:url');
(async()=>{
 const browser=await chromium.launch({headless:true});
 const page=await browser.newPage({viewport:{width:1024,height:1000}});
 const errors=[],outgoing=[];
 page.on('pageerror',e=>errors.push(e.message));
 page.on('request',r=>{if(/^https?:/.test(r.url()))outgoing.push(r.url())});
 const url=pathToFileURL(path.join(__dirname,'index.html')).href;
 const click=async(a,v)=>page.locator(`[data-action="${a}"]${v?`[data-value="${v}"]`:''}`).click();
 let routes=0; const endings=new Set();
 for(const lang of ['it','en'])for(const hero of ['fox','owl'])for(const place of ['forest','sea','sky'])for(const challenge of ['light','sound'])for(const discovery of ['listen','look'])for(const solution of ['bridge','help']){
  await page.goto(url);await page.selectOption('#language',lang);
  await click('next');await click('next');await click('hero',hero);await click('place',place);await click('challenge',challenge);
  assert.match(await page.locator('.story').innerText(),lang==='en'?/stone/:/pietra/);
  await click('discovery',discovery);await click('solution',solution);
  endings.add(await page.locator('.story').innerText());
  await click('pause');assert.equal(await page.locator('[data-action="resume"]').count(),1);
  await page.selectOption('#language',lang==='it'?'en':'it');await click('resume');
  assert.equal(await page.locator('.story').count(),1);
  assert.equal(await page.locator('[data-action="reset"]').count(),1);
  await click('reset');assert.equal(await page.locator('[data-action="next"]').count(),1);
  routes++;
 }
 assert.equal(routes,96);assert.ok(endings.size>=16);
 for(const width of [320,390,768,1024]){
  await page.setViewportSize({width,height:1100});await page.goto(url);
  for(const lang of ['it','en']){
   await page.selectOption('#language',lang);
   await page.locator('#about').click();
   assert.equal(await page.locator('#adult-info').isVisible(),true);
   assert.ok(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth));
   await page.locator('#about').click();
  }
  await click('next');await click('next');await click('hero','fox');
  assert.ok(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth));
 }
 // Switch on every stage and confirm identical actions/selections remain available.
 await page.goto(url);
 const sequence=[['next'],['next'],['hero','owl'],['place','sea'],['challenge','sound'],['discovery','look'],['solution','help']];
 for(const step of sequence){
  const before=await page.locator('#content button').evaluateAll(bs=>bs.map(b=>[b.dataset.action,b.dataset.value]));
  await page.selectOption('#language','en');
  assert.deepEqual(await page.locator('#content button').evaluateAll(bs=>bs.map(b=>[b.dataset.action,b.dataset.value])),before);
  await page.selectOption('#language','it');await click(...step);
 }
 await page.reload();assert.equal(await page.locator('[data-action="next"]').count(),1);
 assert.equal(await page.evaluate(()=>localStorage.length),0);
 await page.setViewportSize({width:1024,height:900});
 await page.screenshot({path:path.join(__dirname,'preview-desktop.png'),fullPage:true});
 await click('next');await click('next');await click('hero','fox');await click('place','forest');await click('challenge','light');
 await page.setViewportSize({width:390,height:1000});
 await page.screenshot({path:path.join(__dirname,'preview-phone.png'),fullPage:true});
 assert.deepEqual(errors,[]);assert.deepEqual(outgoing,[]);
 console.log(JSON.stringify({routes,distinctEndings:endings.size,widths:[320,390,768,1024],runtimeErrors:errors,outgoingRequests:outgoing}));
 await browser.close();
})().catch(e=>{console.error(e);process.exit(1)});
