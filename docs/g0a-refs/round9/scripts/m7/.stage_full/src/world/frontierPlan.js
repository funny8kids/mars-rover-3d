// Stations are referenced from the drive line. Building entrances face the city.
export const RING=175;
export const LANES=[-30,30];
export const SITES=[
  {id:'N',x:0,z:-RING,name:['深空天文台','Observatory']},
  {id:'E',x:RING,z:0,name:['风力发电站','Wind farm']},
  {id:'S',x:0,z:RING,name:['深井矿场','Mine lift']},
  {id:'W',x:-RING,z:0,name:['救援机库','Rescue hangar']},
];
export const PODS=[[154,-154],[154,154],[-154,154],[-154,-154]].map(([x,z],i)=>({x,z,id:i+1}));
// Remote structures give the outer road a silhouette between the four service stations.
// They remain outside the task pads so they can read as destinations without stealing station prompts.
export const LANDMARKS=[
  {id:'WX',x:-126,z:-126,name:['风暴观测阵列','Weather array'],asset:'comm_dish',scale:1.08,heading:.62,r:6,top:16},
  {id:'OR',x:126,z:-126,name:['轨道观测台','Orbital observatory'],asset:'telescope',scale:.72,heading:-.18,r:7,top:13},
  {id:'CR',x:126,z:126,name:['货运吊装场','Cargo gantry'],asset:'overhead_crane',scale:.56,heading:-.78,r:8,top:15},
];
