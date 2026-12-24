import fs from 'node:fs';
import {testPage} from './browser.mjs';
import {createHash} from 'node:crypto';
const preview=!process.argv.includes('--master'),folder=preview?'shots/board':'shots/frames';
const only=process.env.RETAKE?.split(',').map(Number);
fs.mkdirSync(folder,{recursive:true});
const cuts=[0,75,120,180,210,255,480,525,600,675,735,780,885,960,1080];
process.env.RSB_URL||='http://127.0.0.1:5189/';
const width=preview?960:1920,height=width*9/16;
const words=JSON.parse(fs.readFileSync('shots/wordmark.json'));
const id=fs.readdirSync('.film/assets').find(f=>f.endsWith('.js'));
const log=fs.createWriteStream(folder+'/takes.ndjson',{flags:only?'a':'w'});
const hash=createHash('sha256').update(fs.readFileSync('.film/assets/'+id)).digest('hex');
await testPage(async p=>{
 await p.evaluate(async({words,cuts})=>{
   await document.fonts.ready;
   const g=window.__RSB,T=g.THREE,cam=g.camera(),driver=g.input(),v=g.phys();
   const title=new T.Group();
   const side=new T.MeshStandardMaterial({color:0x193440,metalness:.4});
   for(const text of ['RED','STARBASE']){
     let x=0;const top=text==='RED';
     const face=new T.MeshBasicMaterial({color:top?0xff5a16:0xffedc8});
     for(const char of text){
       const [w,path]=words[char];
       const spl=new T.ShapePath();
       for(const [op,...p] of path)if(op!=='closePath')spl[op](...p);
       const geo=new T.ExtrudeGeometry(spl.toShapes(false),{depth:210,bevelSize:7,bevelThickness:7,bevelSegments:2,curveSegments:18});
       geo.applyMatrix4(new T.Matrix4().makeShear(0,0,.14,0,0,0));
       const mesh=new T.Mesh(geo,[face,side]);mesh.position.set(x+(top?260:0),top?1710:0,0);
       title.add(mesh);x+=w-18;
     }
   }
   g.scene().add(title);title.visible=false;
   const logo=new T.Box3().setFromObject(title).getSize(new T.Vector3());
   const setCam=(x,y,z,X,Y,Z,fov=46,roll=0)=>{
     cam.position.set(x,y,z);cam.fov=fov;
     cam.lookAt(X,Y,Z);cam.rotateZ(roll);cam.updateProjectionMatrix();cam.updateMatrixWorld();
   };
   const keys=str=>{driver.keys.clear();for(const k of str.split(' '))if(k)driver.keys.add(k==='B'?'ShiftLeft':k==='H'?'Space':'Key'+k);};
   const place=(x,z,yaw,time)=>{
     if(g.sol().race.active)g.leaveTrial();
     g.unpinStorm();g.clearSky();g.setDay(time);g.place(x,z,yaw);
     keys('');driver.steer=driver.gas=driver.drift=driver.brake=0;
     for(let k=0;k<9;k++)g.frame(1/30);
   };
   const drive=(str,n=1)=>{keys(str);for(let i=0;i<n;i++)g.frame(1/30);};
   window.take=(i,n,render)=>{
     const u=n/(cuts[i+1]-cuts[i]),t=n/30;
     if(!n){
       title.visible=false;
       switch(i){
         case 0:place(-33,-22,0,.332);drive('W',26);break;
         case 1:
           g.trial(6);dispatchEvent(new KeyboardEvent('keydown',{code:'Digit1'}));
           dispatchEvent(new KeyboardEvent('keyup',{code:'Digit1'}));
           drive('W',13);break;
         // The outer-ring reveal now establishes the authored weather array between the service sites.
         case 2:place(-118,-126,.8,.324);break;
         case 3:place(0,30,Math.PI/2,.32);drive('',Math.max(0,Math.round(30*(30.60-g.sol().elapsed))));break;
         case 4:g.vehicle();place(175,-13,0,.707);g.paint(0);drive('W',17);break;
         case 5:g.vehicle(false);place(-22,-33.6,-Math.PI/2,.318);g.paint(0);break;
         case 6:place(-70,30,Math.PI/2,.35);g.pinStorm('front',34,Math.PI);drive('W',17);break;
         case 7:g.unpinStorm();g.clearSky();g.trial(7);g.place(149,-155,1.5);
           dispatchEvent(new KeyboardEvent('keydown',{code:'KeyE'}));dispatchEvent(new KeyboardEvent('keyup',{code:'KeyE'}));drive('H',31);break;
         case 8:g.trial(2);g.paint(3);drive('',87);drive('W',7);break;
         case 9:g.trial(0);g.paint(0);drive('',87);drive('W',107);break;
         case 10:g.leaveTrial();place(-32,-24,1.2,.745);g.setDay(.746);drive('',84);break;
         case 11:case 12:break;
         case 13:g.endFilm();place(30,4,-.74,.742);g.paint(0);break;
       }
     }
     if(i===0)drive('W');
     if(i===1)drive(n<15?'W B':n<36?'W D':'W');
     if(i===2||i===3)drive('');
     if(i===4)drive('W');
     if(i===5){
       const tc=g.sol().tuneClock;
       drive(n>=187?'W A':n<98?'W':tc>=1.49&&g.state.gridOnline===0?'H E':'H');
     }
     if(i===6)drive('W');
     if(i===7)drive(n<22?'H':'W');
     if(i===8)drive('W B');
     if(i===9)drive(n<9?'W':n<28?'W A H':'W B');
     if(i===10)g.filmAt(5.5+t,false,false);
     if(i===11)g.filmAt(t<1.12?7+t*1.45:14.16+(t-1.12)*1.73,false,false);
     if(i===12)g.filmAt(45.28+t*1.55,false);
     if(i===13)drive('');
     const hud=[1,5,8].includes(i);
     if(!render)return;
     const x=v.x,y=g.roverRoot().position.y,z=v.z;
     if(i===0)setCam(x+4.25-2.3*u,y+1.65-.88*u,z+4.6+u*.8,x,y+1.18,z,40,.022);
     if(i===2)setCam(-104-20*u,5.1+u,-155+20*u,-126,5.4,-126,74,-.027);
     if(i===3)setCam(2.2+7*u,4.4+2*u,32.2,30,8.6,31,50);
     if(i===4)setCam(x-4.6,y+1.9,z+5.7-6.3*u,x-.24,y+.95,z,55);
     if(i===6)setCam(x-6,y+3.3,z+3.4-3*u,x+4,y+1.8,z,52);
     if(i===7)setCam(x+7.5,y+2.35,z-4.3+1.9*u,x+1.3,y+1.62,z+1.9,55,-.021);
     if(i===9)setCam(x+3.9-u*6,y+1.84,z-5.5,x,y+1.13,z,46,.04);
     if(i===13){
       setCam(x+.4-u*.65,y+1.98+.16*u,z+6.75+u*.3,x-1.84,y+1.25,z,40);
       if(!n){
         const point=new T.Vector3(-.89,-.245,.5).unproject(cam).sub(cam.position).normalize();
         const forward=cam.getWorldDirection(new T.Vector3());
         const scale=5.8*Math.tan(cam.fov*Math.PI/360)*cam.aspect*.79/logo.x;
         title.position.copy(cam.position).addScaledVector(point,5.8/point.dot(forward));
         title.quaternion.copy(cam.quaternion);title.scale.setScalar(scale);
       }
       title.visible=true;
     }
     if(!hud)g.clean();
     document.querySelector('#toast').style.visibility=i===5 && g.state.gridOnline===1?'visible':'hidden';
     if(i===5 && g.state.gridOnline===1)document.querySelector('#toast').classList.add('show');
     g.filmRender();
     return {elapsed:g.sol().elapsed,vehicle:[x,y,z],camera:cam.position.toArray(),hud,speed:v.speed,grid:g.state.gridOnline,day:g.env().dayT,
       alt:g.launchRef.flight?.alt,phase:g.storm().phase,gate:g.sol().race.idx};
   };
   document.querySelector('#toast').style.transition='none';
   document.querySelector('#jet i').style.transition='none';
   document.querySelector('.taskbar i').style.transition='none';
   document.querySelector('#toast').classList.remove('show');
   document.body.classList.add('still');
 },{words,cuts});
 const end=only?Math.max(...only):cuts.length-2;
 for(let i=0;i<=end;i++){
   const frames=cuts[i+1]-cuts[i];
   const wanted=(!only||only.includes(i));
   console.log('take',i,frames,wanted,new Date().toISOString());
   if(!wanted){
     await p.evaluate(({i,frames})=>{for(let n=0;n<frames;n++)take(i,n,i===13&&n===0);},{i,frames});
     continue;
   }
   for(let n=0;n<frames;n++){
     const frame=cuts[i]+n,render=!preview||[0,Math.floor(frames/2),frames-1].includes(n);
     const status=await p.evaluate(({i,n,render})=>take(i,n,render),{i,n,render});
     if(!render)continue;
     const file=folder+'/'+String(frame).padStart(4,'0')+'.jpg';
     if(status.hud)await p.screenshot({path:file,type:'jpeg',quality:97});
     else {
       const data=await p.evaluate(()=>document.querySelector('#scene').toDataURL('image/jpeg',.975).split(',')[1]);
       fs.writeFileSync(file,Buffer.from(data,'base64'));
     }
     log.write(JSON.stringify({frame,i,hash,...status})+'\n');
   }
 }
 log.end();
},{width,height});
