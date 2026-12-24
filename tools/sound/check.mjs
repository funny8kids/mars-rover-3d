// node tools/sound/check.mjs http://127.0.0.1:5178/ [game]
// The default mode isolates the real engine on the same development origin.
// "game" enters through the front door and taps the output without replacing it.
import { chromium } from 'playwright-core';
import { mkdirSync, writeFileSync } from 'node:fs';
import { resolve } from 'node:path';

const root = process.argv[2] || 'http://127.0.0.1:5178/';
const full = process.argv[3] === 'game';
const browser = await chromium.launch({
  executablePath: process.env.CHROME_PATH || undefined,
  args: ['--autoplay-policy=user-gesture-required', '--enable-gpu', '--use-angle=d3d11', '--ignore-gpu-blocklist']
});
try {
  const page = await browser.newPage({ viewport: { width: 1280, height: 720 }, locale: 'zh-CN' });
  const failures = [];
  const clips = [];
  page.on('pageerror', e => failures.push(e.message));
  page.on('console', m => { if (m.type() === 'error') failures.push(m.text()); });
  page.on('response', r => { if (r.url().includes('/audio/') && !r.ok()) failures.push([r.url(), r.status()]); });
  await page.exposeFunction('pushClip', b64 => clips.push(Buffer.from(b64,'base64')));
  await page.addInitScript(() => {
    window.meter = async function(output) {
      const ctx = output.context;
      const code = "class Capture extends AudioWorkletProcessor {\n" +
      " constructor() {super();this.data=new Float32Array(8192);this.i=0;}\n" +
      " process(inputs) {const [l,r=l]=inputs[0]; if(!l)return true;\n" +
      " for(let n=0;n<l.length;n++){this.data[this.i++]=l[n];this.data[this.i++]=r[n]}\n" +
      " if(this.i>=this.data.length){this.port.postMessage(this.data);this.i=0}return true;}}\n" +
      "registerProcessor('measure',Capture)";
      const url = URL.createObjectURL(new Blob([code], { type: 'text/javascript' }));
      await ctx.audioWorklet.addModule(url); URL.revokeObjectURL(url);
      const tap = new AudioWorkletNode(ctx, 'measure', {channelCount:2,channelCountMode:'explicit'});
      const zero = ctx.createGain(); zero.gain.value = 0;
      output.connect(tap).connect(zero).connect(ctx.destination);
      tap.port.onmessage = ({data}) => window.pushClip(btoa(String.fromCharCode(...new Uint8Array(data.buffer))));
      window.measured = true;
    };
  });
  if (full) {
    // Record the final master node even when the game does not expose a debug API.
    await page.addInitScript(() => {
      const connect = AudioNode.prototype.connect;
      AudioNode.prototype.connect = function (out, ...args) {
        if (out === this.context.destination && this instanceof WaveShaperNode) {
          window.mixNode = this;
          window.meter(this);
        }
        return connect.call(this, out,...args);
      };
    });
    await page.goto(root);
    await page.click('#start-btn', {timeout:60000});
    await page.waitForSelector('#hud:visible', {timeout:60000});
  } else {
    await page.route(root+'sound-run.html', r => r.fulfill({
      contentType:'text/html', body:'<button id="go">Audio</button><script type="module">import {GameAudio} from "./src/audio/audio.js";window.g=new GameAudio;go.onclick=()=>{g.cue("select");window.meter(g.output)}</script>'
    }));
    await page.goto(root+'sound-run.html');
    await page.click('#go');
  }
  await page.waitForFunction(() => window.measured);
  const slices = [];
  async function segment(label, length, action=null) {
    if (action) await page.evaluate(action);
    const first = clips.length;
    await page.waitForTimeout(length);
    slices.push([label,first,clips.length]);
  }
  if (full) {
    await segment('idle', 2600);
    await page.keyboard.down('w');
    await segment('drive', 900);
    await page.keyboard.down('Shift');
    await segment('boost', 1300);
    await page.keyboard.up('Shift');
    await page.keyboard.up('w');
    await segment('coast', 900);
    await page.keyboard.press('Escape');
    await segment('pause', 1550);
  } else {
    await page.evaluate(async () => {
      const pos = {x:1,y:1,z:1};
      const data = {camPos:pos,camFwd:{x:0,y:0,z:1},padPos:pos,speed01:0,power:0,nightF:0,stormF:0};
      window.step = update => g.update(1/60, {...data,...update});
      await g.bank;
      await g.init();
      if(g.ctx.state!=='running'||Object.keys(g.buffers).length!==4) throw Error('decoder or audio unlock failed');
      for (const [key,buf] of Object.entries(g.buffers)) {
        const lead=buf.getChannelData(0).findIndex(v=>Math.abs(v)>=.01)/buf.sampleRate;
        if(lead<0||lead>.004) throw Error('late sample: '+key+' '+lead);
      }
      step({});
    });
    await segment('music', 1200, () => g.setMix(1,0));
    await segment('silenced', 800, () => g.setMix(0,0));
    await segment('select', 370, () => {g.setMix(0,1);g.cue('select');g.cue(.18);});
    await segment('radio', 580, () => g.radio('good'));
    await segment('miss', 550, () => g.cue('miss'));
    await segment('sync', 790, () => g.cue('sync'));
    await segment('checkpoint', 510, () => g.cue('checkpoint'));
    await segment('drive', 1200, () => {g.setMix(.72,.85);step({power:1,speed01:.54,rpm:1})});
    await segment('boost', 1080, () => {g.cue('boost');step({power:1,boost:1,speed01:1,rpm:1})});
    await segment('contact', 720, () => step({impact:18, surfaceType:'rock'}));
    await segment('storm', 1650, () => step({stormF:1,windLoad:1,windGust:1,blast:1}));
    await segment('race', 2090, () => step({race:true,speed01:.8,power:1,drift:true}));
    await segment('gate', 620, () => g.cue('checkpoint'));
    await segment('win', 1460, () => {g.cue('win');step({});});
    await segment('flight', 1810, () => {g.launchEvent('liftoff');step({launchIntensity:1,launchThrust:1});});
    await segment('pause', 1400, () => g.setPaused(true));
    await segment('muted', 1020, () => {g.setPaused(false);g.setMuted(true);});
    const streams = await page.evaluate(() => [g.explore,g.rally].map(({media}) => [media.currentTime,media.duration,media.error?.message]));
    console.log('streams',streams);
    if (!streams.every(([t,d,e])=>t>1&&d>40&&!e)) failures.push('Stream stopped');
  }
  const rate = await page.evaluate(() => window.mixNode?.context.sampleRate || window.g.ctx.sampleRate);
  const output = Buffer.concat(clips);
  const header = Buffer.alloc(44);
  header.write('RIFF'); header.writeUInt32LE(output.length+36,4); header.write('WAVEfmt ',8);
  header.writeUInt32LE(16,16);header.writeUInt16LE(3,20);header.writeUInt16LE(2,22);
  header.writeUInt32LE(rate,24);header.writeUInt32LE(rate*8,28);header.writeUInt16LE(8,32);
  header.writeUInt16LE(32,34);header.write('data',36);header.writeUInt32LE(output.length,40);
  mkdirSync(resolve('shots'), {recursive:true});
  writeFileSync(resolve('shots',full?'sound-player.wav':'sound-engine.wav'),Buffer.concat([header,output]));
  for(const [name,i,j] of slices) {
    const silent = ['muted','silenced'].includes(name);
    const buf = Buffer.concat(clips.slice(silent ? Math.round(i+(j-i)*.65) : i,j));
    let energy = 0, peak = 0;
    for(let k=0;k<buf.length;k+=4){
      const v=buf.readFloatLE(k);energy+=v*v; peak=Math.max(peak,Math.abs(v));
    }
    const rms = 10*Math.log10(energy/(buf.length/4));
    console.log(name, ((j-i)*4096/rate).toFixed(2)+'s', rms.toFixed(2),'dBFS, peak',(20*Math.log10(peak)).toFixed(2));
    if (!buf.length || !(peak<.8) || (silent ? !(rms < -66) : !(rms > -55))) failures.push(name);
  }
  if(failures.length) throw Error(JSON.stringify(failures));
} finally {
  await browser.close();
}

