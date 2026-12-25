// Coastal launch site for the standalone terrestrial replay.
// The armature, mount, engines and flight bodies are shared with the expedition.
import * as T from 'three';
import {mergeGeometries} from 'three/addons/utils/BufferGeometryUtils.js';
import {RoundedBoxGeometry} from 'three/addons/geometries/RoundedBoxGeometry.js';

export function createShore(scene,pad){
 const port=new T.Group();port.name='Gulf coast • integration site';
 port.position.copy(pad);scene.add(port);
 const ground=new T.Mesh(new T.PlaneGeometry(12800,12800),new T.ShaderMaterial({
  vertexShader:`varying vec2 p;
    void main(){p=position.xy;gl_Position=projectionMatrix*modelViewMatrix*vec4(position,1.);}`,
  fragmentShader:`varying vec2 p;
    float rand(vec2 a){vec3 t=fract(a.xyx*.1031);t+=dot(t,t.yzx+33.3);return fract((t.x+t.y)*t.z);}
    float n(vec2 a){
      vec2 i=floor(a),u=fract(a);u=u*u*(3.-2.*u);
      return mix(mix(rand(i),rand(i+vec2(1,0)),u.x),mix(rand(i+vec2(0,1)),rand(i+1.),u.x),u.y);
    }
    float grit(vec2 a){return .56*n(a)+.26*n(a*2.42)+.13*n(a*5.1)+.05*n(a*11.);}
    void main(){
      float coast=p.y-234.+p.x*.28+106.*grit(p*.018);
      float basin=grit(p*.0036+78.);
      float bank=grit(p*.037);
      float waves=grit(p*vec2(.029,.14)+grit(p*.013)*2.);
      coast+=18.*(bank-.5)+6.*(waves-.5);
      float shoal=basin+.117*(bank-.5)+.037*(waves-.5);
      float salt=smoothstep(.48,.74,shoal)*smoothstep(175.,380.,length(p));
      float f=grit(p*.32);
      float r=length(p);
      vec3 soil=mix(vec3(.046,.091,.044),vec3(.36,.315,.16),bank*.62+.35*f);
      soil*=.22+.56*basin+.54*bank+.29*f;
      soil=mix(soil,vec3(.24,.144,.072)*(.65+bank),smoothstep(.5,.64,shoal)*salt);
      soil=mix(soil,vec3(.022,.107,.126)*(.64+f),smoothstep(.37,.85,salt));
      soil=mix(soil,vec3(.69,.53,.32)*(.5+f),smoothstep(-30.,-5.,coast));
      float road=abs(p.x+58.+.21*p.y)+max(0.,p.y-87.);
      vec2 seams=abs(fract(p*.0833)-.5)*12.;
      float joints=1.-smoothstep(.02,.13,min(seams.x,seams.y));
      vec3 slab=mix(vec3(.14,.151,.155),vec3(.55,.529,.47),f);
      slab*=.9+.19*rand(floor(p*.0833))-.25*joints;
      slab*=.28+.72*smoothstep(1.,24.,r);
      slab*=.52+.48*smoothstep(0.,9.,abs(p.x+11.));
      slab+=.09*smoothstep(.976,1.,cos(r*1.66))*(1.-smoothstep(25.,35.,r));
      soil=mix(soil,vec3(.29,.25,.21),1.-smoothstep(9.,12.,road+f));
      soil=mix(soil,vec3(.085,.093,.094),1.-smoothstep(7.,8.,road));
      soil+=vec3(.3,.22,.12)*(1.-smoothstep(.0,.25,road))*step(.53,fract(p.y*.094));
      soil=mix(soil,slab,1.-smoothstep(69.,72.,r));
      float deep=smoothstep(0.,254.,coast);
      vec3 water=mix(vec3(.036,.298,.264),vec3(.014,.077,.156),deep);
      water*=.44+.75*waves+.42*bank+.19*f;
      float foam=exp(-abs(coast)*.06)+.35*exp(-abs(coast-15.-bank*8.)*.22);
      water+=vec3(.68,.79,.81)*foam*smoothstep(.28,.66,waves);
      soil=mix(soil,water,smoothstep(-3.,1.8,coast));
      float shade=grit(p*.0022+vec2(413.,167.));
      soil*=.85+.28*smoothstep(.33,.57,shade);
      float haze=1.-exp(-r*.00031);
      vec3 color=mix(soil,vec3(.68,.917,1.18),haze*haze);
      gl_FragColor=vec4(color,1.);
      #include <tonemapping_fragment>
      #include <colorspace_fragment>
    }`
 }));
 ground.rotation.x=-Math.PI/2;ground.position.y=-.08;port.add(ground);
 const parts=[];
 const add=(shape,c,x,y,z)=>{
   const geo=shape.index?shape.toNonIndexed():shape;
   const rgb=new T.Color(c),col=new Float32Array(geo.attributes.position.count*3);
   for(let j=0;j<col.length;j+=3)rgb.toArray(col,j);
   geo.setAttribute('color',new T.BufferAttribute(col,3));geo.translate(x,y,z);parts.push(geo);
 };
 const box=(x,y,z,w,h,d,c)=>{
   const edge=Math.min(.14,Math.min(w,h,d)*.16);
   add(new RoundedBoxGeometry(w,h,d,edge,2),c,x,y,z);
 };
 const tube=(x,y,z,r,h,c)=>add(new T.CylinderGeometry(r,r,h,32),c,x,y,z);
 const snow=0xb5bcca,coal=0x384557;
 const tank=(x,z,h,r)=>{
   tube(x,h/2,z,r,h,snow);
   tube(x,.62,z,r+.28,1.3,coal);
   add(new T.SphereGeometry(r,32,8,0,Math.PI*2,0,Math.PI/2).scale(1,.29,1),0xd5dee0,x,h,z);
   tube(x,h+r*.34,z,r*.15,.84,coal);
   for(let k=1;k<9;k++)tube(x,h*k/9,z,r+.04,.115,0x747f89);
   for(let k=0;k<2;k++)box(x+.74*k,h*.5,z+r+.06,.09,h+.83,.12,coal);
   for(let k=0;k<h;k+=.8)box(x+.37,k,z+r+.06,.73,.05,.08,coal);
   box(x-r*.56,h*.5,z+r*.86,.21,h,.21,0xe1dfd7);
   for(let k=0;k<24;k++){
     const a=k/24*Math.PI*2;
     box(x+Math.cos(a)*r,h+.52,z+Math.sin(a)*r,.064,1.1,.063,coal);
   }
   add(new T.TorusGeometry(r,.06,5,36).rotateX(Math.PI/2),0xd69c46,x,h+1,z);
 };
 for(let j=0;j<7;j++)tank(36+11*j,-45-(j%2)*10,16+(j%3)*2,4.7);
 for(let j=0;j<5;j++)tank(-64-j*9,-22-j*10,8+j*1.83,4.3);
 for(const side of [-1,1]){
   for(let j=0;j<6;j++){
     const z=-25+j*.48;
     box(side*40,1.95,z,60,.28,.31,j%2?coal:snow);
     box(side*(10+j*.48),1.95,z/2,.28,.31,-z,snow);
     box(side*(10+j*.48),1.11,0,.28,2.1,.31,coal);
     box(side*(19+j*9),1,-24,.5,2,4.1,coal);
   }
   for(let j=0;j<12;j++)box(side*(17+j*3.6),.59,-11,3.55,1.2,1.25,j%2?0x707782:0x949597);
 }
 for(let j=0;j<4;j++){
   const x=[-34,-91,51,103][j],z=[-55,-23,-77,-41][j];
   tube(x,16,z,.22,32,0x475660);
   for(let k=0;k<4;k++){
     box(x+1.16*k-1.7,32,z,1.11,.68,.48,coal);
     box(x+1.16*k-1.7,32,z+.25,.98,.61,.04,0xece0b1);
   }
 }
 // Concrete bunkers, service sheds and catwalks along the storage park.
 for(const side of [-1,1]){
   for(let i=0;i<11;i++){
     const x=(25+8*i)*side, z=-58-19*side;
     box(x,2.65,z,7.8,5.3,10,i%4?0x898989:0x5c6265);
     box(x,5.38,z,8,.24,10.2,0xccccbf);
     box(x,5.81,z,2.3,.6,2.26,coal);
     box(x,1.89,z+5.03,4.2,3.8,.14,coal);
     box(x+3.2,2.1,z+5.06,.24,4.2,.12,0xd3934e);
     for(let j=0;j<9;j++)box(x-3.6+.86*j,5.58,z,.09,.2,10,0x8b949a);
   }
   for(let j=0;j<17;j++){
     const x=side*(24+j*5);
     box(x,.54,-35,4.89,1.05,1.24,0x89898b);
     box(x,2.37,-34,.36,4.74,.45,0x454952);
   }
   for(let j=0;j<4;j++)box(side*64,3.3+j*.48,-34,82,.39,.45,j===1?0x976b4e:snow);
 }
 box(-75,1.2,-86,17,2.4,10,coal);
 box(-75,2.68,-86,18,.56,11,snow);
 box(-68,.23,-84,23,.46,20,0x878377);
 const yard=new T.Mesh(mergeGeometries(parts),new T.MeshStandardMaterial({vertexColors:true,metalness:.27,roughness:.53}));
 for(const part of parts)part.dispose();
 yard.receiveShadow=yard.castShadow=true;
 port.add(yard);port.visible=false;
 return port;
}
