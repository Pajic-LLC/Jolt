"use strict";
// Optional raster map: only loads on explicit activation. Canvas has no third-party JS.
(()=>{
const state={lat:25.7617,lon:-80.1918,z:11,active:false,chosen:null};
const limit=85.05112878;
const clamp=(x,a,b)=>Math.max(a,Math.min(b,x));
function project(lat,lon,z){const n=256*2**z,s=Math.sin(clamp(lat,-limit,limit)*Math.PI/180);return [(lon+180)/360*n,(.5-Math.log((1+s)/(1-s))/(4*Math.PI))*n];}
function inverse(x,y,z){const n=256*2**z;return [Math.atan(Math.sinh(Math.PI*(1-2*clamp(y,0,n)/n)))*180/Math.PI,((x/n*360)%360+360)%360-180];}
const cache=new Map();
if(typeof module!=="undefined"&&module.exports){module.exports={project,inverse};return;}
async function image(url,token){
 if(cache.has(url))return cache.get(url);
 const promise=(async()=>{const r=await fetch(url,{headers:{"X-Jolt-Token":token}});if(!r.ok)throw Error("Map tile unavailable");return createImageBitmap(await r.blob());})();
 cache.set(url,promise);try{const img=await promise;if(cache.size>64){const first=cache.keys().next().value;cache.delete(first);}return img;}catch(e){cache.delete(url);throw e;}
}
window.mountJoltMap=function(root,token,choose){
 root.innerHTML='<div class="map-head"><div><h2>Location map</h2><small>Choose a point or search an address.</small></div><button type="button" id="map-enable">Enable online map</button></div><div class="map-search"><input id="map-query" type="search" placeholder="Search a place or address" aria-label="Search address"><button id="map-find" type="button">Search</button></div><div id="map-results" role="status"></div><div class="map-wrap"><canvas tabindex="0" aria-label="Map. Use arrow keys to pan, plus or minus to zoom, Enter to select center."></canvas><div class="map-controls"><button id="map-plus" aria-label="Zoom in">+</button><button id="map-minus" aria-label="Zoom out">−</button><button id="map-center">Select center</button></div></div><small id="map-status" role="status"></small><small>Map data: © MapTiler · © OpenStreetMap contributors. Online mode sends viewed tile coordinates and submitted searches to MapTiler.</small>';
 const $=s=>root.querySelector(s), c=$("canvas"), ctx=c.getContext("2d"), status=$("#map-status");
 let configured=false, generation=0, dragging=null, searching=false;
 function selection(lat,lon){state.chosen=[+lat.toFixed(6),+lon.toFixed(6)];choose(...state.chosen);draw();}
 function move(dx,dy){const [x,y]=project(state.lat,state.lon,state.z);[state.lat,state.lon]=inverse(x+dx,y+dy,state.z);draw();}
 function zoom(d){state.z=clamp(state.z+d,1,18);draw();}
 function controls(){ $("#map-enable").disabled=!configured;$("#map-enable").textContent=state.active?"Disable online map":"Enable online map";$("#map-find").disabled=!state.active||searching;$("#map-query").disabled=!state.active; }
 async function draw(){
   if(!root.isConnected)return;
   const g=++generation,w=Math.max(1,Math.round(c.clientWidth)),h=Math.max(1,Math.round(c.clientHeight));
   c.width=w;c.height=h;
   ctx.fillStyle="#172334";ctx.fillRect(0,0,w,h);
   const [cx,cy]=project(state.lat,state.lon,state.z), left=cx-w/2,top=cy-h/2,n=2**state.z;
   if(state.active){
     status.textContent="Loading map…";
     const work=[];
     for(let y=Math.floor(top/256);y<=Math.floor((top+h)/256);y++)for(let x=Math.floor(left/256);x<=Math.floor((left+w)/256);x++){
       if(y<0||y>=n)continue;
       const tx=(x%n+n)%n;
       work.push(image("/api/maps/tile/"+state.z+"/"+tx+"/"+y,token).then(img=>{if(g===generation&&root.isConnected)ctx.drawImage(img,x*256-left,y*256-top,256,256);}));
     }
     const r=await Promise.allSettled(work);
     if(g!==generation||!root.isConnected)return;
     status.textContent=r.some(v=>v.status==="rejected")?"Some tiles unavailable. Check key and network.":"Zoom "+state.z+" · Click to select a point";
   }else{
     ctx.strokeStyle="#304258";ctx.lineWidth=1;for(let x=0;x<w;x+=32){ctx.beginPath();ctx.moveTo(x,0);ctx.lineTo(x,h);ctx.stroke();}for(let y=0;y<h;y+=32){ctx.beginPath();ctx.moveTo(0,y);ctx.lineTo(w,y);ctx.stroke();}
     status.textContent=configured?"Offline coordinate grid. Enable the online map for geography.":"Offline coordinate grid. Set JOLT_MAPTILER_KEY for street maps and address search.";
   }
   ctx.strokeStyle="#fff";ctx.beginPath();ctx.moveTo(w/2-8,h/2);ctx.lineTo(w/2+8,h/2);ctx.moveTo(w/2,h/2-8);ctx.lineTo(w/2,h/2+8);ctx.stroke();
   if(state.chosen){const [x,y]=project(...state.chosen,state.z);let dx=x-cx;const world=256*n;if(dx>world/2)dx-=world;if(dx<-world/2)dx+=world;ctx.fillStyle="#ff2d95";ctx.strokeStyle="white";ctx.lineWidth=2;ctx.beginPath();ctx.arc(w/2+dx,h/2+y-cy,8,0,Math.PI*2);ctx.fill();ctx.stroke();}
 }
 c.addEventListener("pointerdown",e=>{dragging={x:e.offsetX,y:e.offsetY};c.setPointerCapture(e.pointerId);});
 c.addEventListener("pointerup",e=>{if(!dragging)return;const dx=e.offsetX-dragging.x,dy=e.offsetY-dragging.y;dragging=null;if(Math.hypot(dx,dy)>6)move(-dx,-dy);else{const [x,y]=project(state.lat,state.lon,state.z);selection(...inverse(x+e.offsetX-c.width/2,y+e.offsetY-c.height/2,state.z));}});
 c.addEventListener("pointercancel",()=>{dragging=null;});
 c.addEventListener("keydown",e=>{const a={"ArrowLeft":()=>move(-80,0),"ArrowRight":()=>move(80,0),"ArrowUp":()=>move(0,-80),"ArrowDown":()=>move(0,80),"+":()=>zoom(1),"-":()=>zoom(-1),"Enter":()=>selection(state.lat,state.lon)}[e.key];if(a){e.preventDefault();a();}});
 $("#map-plus").onclick=()=>zoom(1);$("#map-minus").onclick=()=>zoom(-1);$("#map-center").onclick=()=>selection(state.lat,state.lon);
 $("#map-enable").onclick=()=>{state.active=!state.active;controls();draw();};
 async function search(){if(!state.active||searching)return;const query=$("#map-query").value.trim();if(query.length<2){$("#map-results").textContent="Enter a place or address.";return;}searching=true;controls();$("#map-results").textContent="Searching…";try{const r=await fetch("/api/maps/search?q="+encodeURIComponent(query),{headers:{"X-Jolt-Token":token}});const data=await r.json();if(!r.ok)throw Error(data.error);$("#map-results").replaceChildren();for(const p of data.places){const b=document.createElement("button");b.type="button";b.textContent=p.name;b.onclick=()=>{state.lat=p.lat;state.lon=p.lon;state.z=14;selection(p.lat,p.lon);$("#map-results").replaceChildren();};$("#map-results").append(b);}if(!data.places.length)$("#map-results").textContent="No matches found.";}catch(e){$("#map-results").textContent=e.message;}finally{searching=false;controls();}}
 $("#map-find").onclick=search;$("#map-query").addEventListener("keydown",e=>{if(e.key==="Enter"){e.preventDefault();search();}});
 controls();draw();fetch("/api/maps/config",{headers:{"X-Jolt-Token":token}}).then(r=>r.json()).then(d=>{configured=!!d.configured;if(!configured)state.active=false;controls();draw();}).catch(()=>{state.active=false;controls();draw();});
 const observer=new ResizeObserver(()=>draw());observer.observe(c);
 const cleanup=new MutationObserver(()=>{if(!root.isConnected){observer.disconnect();cleanup.disconnect();}});cleanup.observe(document.body,{childList:true,subtree:true});
};
})();
