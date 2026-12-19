// Optional UI regression tests for the standalone export. Run after --offline --export.
const assert=require('node:assert/strict');
const {chromium}=require('playwright');
const fs=require('node:fs');
(async()=>{
  const browser=await chromium.launch({executablePath:process.env.SPOFFEE_CHROMIUM||undefined});
  try{
    const page=await browser.newPage({viewport:{width:1280,height:621},reducedMotion:'no-preference'});
    const errors=[];
    page.on('pageerror',e=>errors.push(e.message));
    page.setDefaultTimeout(4500);
    await page.setContent(fs.readFileSync(__dirname+'/Spoffee.html','utf8'));
    const click=selector=>page.locator(selector).first().click();
    const view=name=>click('nav [data-view='+name+']');
    const text=selector=>page.locator(selector).innerText();
    const count=sel=>page.locator(sel).count();
    const escape=()=>page.keyboard.press('Escape');
    assert.equal(await count('.pin:visible'),42);
    assert.equal(await count('polygon'),42);
    assert.doesNotMatch(await text('.readout'),/Groundwater outlook/);
    assert.equal(await text('.demo'),'Simulated farms');
    assert.equal(await page.locator('.demo').evaluate(el=>getComputedStyle(el,'::before').content),'none');
    const aligned=()=>page.evaluate(()=>{
      const image=document.querySelector('#world img:last-of-type').getBoundingClientRect();
      const overlay=document.querySelector('#parcels').getBoundingClientRect();
      return ['x','y','width','height'].every(k=>Math.abs(image[k]-overlay[k])<0.05);
    });
    assert.ok(await aligned());
    assert.equal(await text('.readout h1 span'),'5.25M');
    const bounds=selector=>page.locator(selector).boundingBox();
    const overviewMap=await bounds('#map'),outlook=await bounds('.readout');
    assert.ok(outlook.y+outlook.height<Math.min(overviewMap.y,(await bounds('.needs')).y));
    await click('.info');
    assert.ok(await page.locator('.sheetScroll').evaluate(body=>{
      const modal=body.closest('dialog'),head=modal.querySelector('.sheetHead');
      const outer=modal.getBoundingClientRect(),inner=body.getBoundingClientRect();
      const y=head.getBoundingClientRect().top;
      body.scrollTop=body.scrollHeight;
      return body.scrollTop>0 && modal.scrollTop===0 && head.getBoundingClientRect().top===y
        && inner.right<outer.right && inner.bottom<outer.bottom && inner.top>y;
    }));
    await escape();
    // Sample the animation deterministically, independent of the machine's frame rate.
    const midHeight=await page.evaluate(()=>{
      document.querySelector('nav [data-view=farms]').click();
      const map=document.querySelector('#map'),animation=map.getAnimations()[0];
      animation.pause();
      animation.currentTime=animation.effect.getTiming().duration/4;
      const height=map.getBoundingClientRect().height;
      animation.finish();
      return height;
    });
    await page.waitForSelector('#map:not(.resizing)');
    assert.ok(overviewMap.height<midHeight && midHeight<(await bounds('#map')).height);
    await view('overview');
    await page.waitForSelector('#map:not(.resizing)');
    await click('[data-action=breakdown]');
    assert.match(await text('dialog'),/5,248,630/);
    await click('[data-action=opportunities]');
    assert.equal(await count('.farmRow'),36);
    await click('[data-value="All farms"]');
    await page.fill('#search','024');
    assert.equal(await count('.farmRow'),1);
    await click('.farmRow');
    await click('[data-value=Irrigation]');
    assert.equal(await count('.pump>div'),7);
    await click('[data-value=History]');
    assert.equal(await count('.history circle'),9);
    assert.equal(await count('.calendar i'),56);
    await click('[data-action=locate]');
    await page.waitForSelector('#map.expanded.closeup');
    assert.ok(await aligned());
    await click('[data-action=fit]');
    await page.waitForSelector('#map.expanded:not(.closeup)');
    await escape();
    await page.fill('#search','');
    await click('[data-action=filters]');
    await page.selectOption('select[name=risk]','critical');
    await click('.solid');
    assert.equal(await count('.farmRow'),6);
    await click('[data-clear=risk]');
    assert.equal(await count('.farmRow'),42);
    await click('.pin[aria-label^=LW-024]');
    await click('[data-action=next]');
    assert.match(await text('#sheetTitle'),/025/);
    await escape();
    await view('overview');
    await click('#legend [data-risk=critical]');
    assert.equal(await count('.pin:visible'),6);
    await view('insights');
    await click('[data-value=Salinity]');
    assert.equal(await page.locator('#plot polygon').evaluate(p=>getComputedStyle(p).opacity),'1');
    await page.selectOption('#method','drip');
    assert.match(await text('#hoverValue'),/dS/);
    await click('[data-value=Engagement]');
    assert.match(await text('#hoverValue'),/confirmed/);
    await click('[data-drill=reason]');
    assert.equal(await page.getAttribute('body','data-page'),'farms');
    await view('impact');
    const adherence=page.locator('[name=adherence]');
    await adherence.press('Home');
    assert.equal(await text('#projected'),'0');
    await adherence.press('End');
    await page.locator('[name=reach]').press('End');
    assert.equal(await text('#projected'),'624.84M');
    await click('[data-action=assumptions]');
    await escape();
    await page.emulateMedia({reducedMotion:'reduce'});
    for(const [width,height] of [[1440,900],[1280,720],[1280,621],[1024,768],[390,844],[360,780]]){
      await page.setViewportSize({width,height});
      for(const v of ['overview','farms','insights','impact']){
        await view(v);
        const box=await page.evaluate(()=>[document.documentElement.scrollWidth,document.documentElement.scrollHeight]);
        assert.ok(box[0]<=width,v+' overflow '+box);
        if(width>=1024)assert.ok(box[1]<=height,v+' overflow '+box);
      }
    }
    assert.deepEqual(errors,[]);
    console.log('Passed export, animated map, directory, filters, modal scrolling, insights, projections and 24 viewport checks.');
  }finally{await browser.close()}
})().catch(e=>{console.error(e);process.exitCode=1});
