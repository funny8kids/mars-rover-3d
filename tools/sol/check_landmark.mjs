import assert from 'node:assert/strict';
import {testPage} from './browser.mjs';

await testPage(async (p) => {
  await p.click('#start-btn');
  await p.waitForSelector('#hud:visible', {timeout:45000});
  await p.evaluate(() => {
    const g = __RSB;
    g.place(126, -126, 0);
    for (let i = 0; i < 45; i++) g.frame(1 / 30);
    g.filmRender();
  });
  const before = await p.evaluate(() => ({text: document.body.innerText, mask: localStorage.getItem('rsb.landmarks.v1'), phys: __RSB.phys(), field: __RSB.field()}));
  await p.keyboard.press('e');
  await p.evaluate(() => { for (let i = 0; i < 8; i++) __RSB.frame(1 / 30); __RSB.filmRender(); });
  const after = await p.evaluate(() => ({text: document.body.innerText, mask: localStorage.getItem('rsb.landmarks.v1'), faults: __RSB.state.faults}));
  console.log({before, after});
  assert(before.text.includes('轨道观测台'));
  assert(after.text.includes('轨道观测台') && after.text.includes('已记录'));
  assert.equal(after.mask, '2');
  assert.equal(after.faults, 0);
}, {width:1280, height:720, query:'?field', menu:true});
