import {testPage} from './browser.mjs';

await testPage(async (p) => {
  await p.click('#start-btn');
  await p.waitForSelector('#hud:visible', {timeout:45000});
  await p.evaluate(() => {
    __RSB.direct();
    localStorage.setItem('rsb.landmarks.v1', '7');
    for (let i = 0; i < 6; i++) __RSB.frame(1 / 30);
  });
  await p.keyboard.press('m');
  await p.keyboard.press('Tab');
  await p.waitForTimeout(250);
  await p.screenshot({path:'shots/frontier/map-landmarks-native.jpg', type:'jpeg', quality:97});
}, {width:1920, height:1080, query:'?field', menu:true});
