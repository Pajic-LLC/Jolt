"use strict";
const $=q=>document.querySelector(q), token=$('meta[name=jolt-token]').content;
const discoveryOnly=$('meta[name=jolt-mode]').content==="discovery-only";
const routes=discoveryOnly?["Overview","Diagnostics"]:["Virtual location","Overview","Diagnostics","Files","Media","Backups","Firmware"]; const navIcons={"Virtual location":"location","Overview":"device","Diagnostics":"activity","Files":"folder","Media":"image","Backups":"backup","Firmware":"download"}; const paths={location:"M12 22s7-7 7-13a7 7 0 0 0-14 0c0 6 7 13 7 13Z M12 6a3 3 0 1 0 0 6 3 3 0 0 0 0-6",device:"M7 2h10a2 2 0 0 1 2 2v16a2 2 0 0 1-2 2H7a2 2 0 0 1-2-2V4a2 2 0 0 1 2-2Z M10 18h4",activity:"M3 12h4l3-7 4 14 3-7h4",folder:"M3 7V5h7l3 3h8v12H3Z",image:"M3 4h18v16H3Z M3 17l6-6 4 4 3-3 5 5",backup:"M4 7a9 9 0 1 1-1 10 M4 2v5h5 M12 7v6l4 2",download:"M12 3v12m-5-5 5 5 5-5 M4 17v4h16v-4"}; function navIcon(name){return '<svg viewBox="0 0 24 24" width="19" height="19" fill="none" stroke="currentColor" stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="'+paths[navIcons[name]]+'"/></svg>';}
const sample={id:"demo",name:"iPhone 17 Pro Max (demo)",model:"Sample model",os:"27.2",build:"Sample",kind:"iPhone",status:"ready",battery:84,charging:false,total:256e9,free:158e9};
let devices=[], selected="", demo=false, page=routes[0], loading=false, writing=false, session={}, draft={lat:"",lon:"",ack:false};
function esc(x){return String(x??"Unavailable").replace(/[&<>"']/g,c=>({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;","'":"&#39;"}[c]));}
async function api(path,data){const options={headers:{"X-Jolt-Token":token}};if(data!==undefined){options.method="POST";options.headers["Content-Type"]="application/json";options.body=JSON.stringify(data);}const r=await fetch(path,options);const j=await r.json();if(!r.ok)throw Error(j.error||"Request failed");return j;}
function current(){return demo?sample:devices.find(d=>d.id===selected);}
function metric(n,v){return '<article class="panel metric"><span class="label">'+esc(n)+'</span><strong>'+esc(v)+'</strong></article>';}
function bytes(n){return typeof n==="number"?(n/1e9).toFixed(1)+" GB":"Unavailable";}
function row(k,v){return '<div class="row"><span>'+esc(k)+'</span><b>'+esc(v)+'</b></div>';}
function heading(t,s){return '<h1>'+esc(t)+'</h1><p>'+esc(s)+'</p>';}
function render(){
 $("#nav").innerHTML=routes.map(r=>'<a href="#'+encodeURIComponent(r)+'" '+(r===page?'aria-current="page"':'')+'>'+navIcon(r)+'<span>'+esc(r)+'</span></a>').join("");
 const list=demo?[sample]:devices;
 $("#device").innerHTML=list.length?list.map(d=>'<option value="'+esc(d.id)+'" '+(d.id===selected?'selected':'')+'>'+esc(d.name)+'</option>').join(""):'<option>No device</option>';
 $("#device").disabled=demo||loading||writing||!list.length;$("#refresh").disabled=loading||demo||writing;$("#demo").hidden=discoveryOnly;$("#demo").disabled=discoveryOnly||loading||writing;$("#demo").setAttribute("aria-pressed",String(demo));$("#demo").textContent=demo?"Exit demo":"Demo";
 const d=current(), view=$("#view");
 if(page==="Overview"){
 view.innerHTML=heading("Overview",discoveryOnly?"Discovery-only mode. No pairing handshake, location, setup or external lookups.":"Your connected devices, at a glance.")+'<section class="panel hero"><div><small>'+esc(discoveryOnly?(d?.status==="detected"?(d.transport==="network"?"Wi-Fi detected":"USB detected"):"No detected device"):d?.status==="ready"?(demo?"Sample data":d.transport==="network"?"Wi-Fi connected":"USB connected"):"No ready device")+'</small><h2>'+esc(d?.name??"Connect your device")+'</h2><p>'+esc(d?.model??"Connect and trust your iPhone or iPad.")+'</p></div><div class="phone" aria-hidden="true"></div></section><div class="grid">'+metric("Battery",d?.battery!=null?d.battery+"%":"Unavailable")+metric("Available storage",bytes(d?.free))+metric("iOS",d?.os)+metric("Build",d?.build)+'</div>';
 }else if(page==="Diagnostics"){
 view.innerHTML=heading("Diagnostics",discoveryOnly?"Discovery-only mode. Read-only information reported without a pairing handshake; protected values may be unavailable.":"Read-only information reported by the device.")+'<section class="panel">'+row("Battery level",d?.battery!=null?d.battery+"%":"Unavailable")+row("Charging",d?.charging==null?"Unavailable":d.charging?"Yes":"No")+row("Data capacity",bytes(d?.total))+row("Available data storage",bytes(d?.free))+row("Model identifier",d?.model)+row("Build",d?.build)+row("Battery cycle count",d?.cycles)+row("Maximum capacity",d?.battery_max==null?"Unavailable":d.battery_max+"%")+row("External power",d?.external_power==null?"Unavailable":d.external_power?"Connected":"Disconnected")+row("Fully charged",d?.fully_charged==null?"Unavailable":d.fully_charged?"Yes":"No")+row("Hardware model",d?.hardware_model)+row("Model number",d?.model_number)+row("Region",d?.region)+row("Replacement part verification","Not implemented")+'</section>';
 }else if(page==="Virtual location"){
 const blocked=demo||loading||writing||!d||d.status!=="ready"||!session.enabled||!session.provider;
 const other=session.device&&session.device!==d?.id;
 view.innerHTML=heading("Virtual location","Choose a test location for your connected device.")+'<div class="location-layout"><section class="panel map-panel" id="map-workspace"></section><div class="location-controls"><section class="panel"><h2>Set location</h2><p>Choose a point on the map or enter coordinates.</p><form id="loc"><div class="fields"><label>Latitude<input name="lat" type="number" step="any" min="-90" max="90" required value="'+esc(draft.lat)+'"></label><label>Longitude<input name="lon" type="number" step="any" min="-180" max="180" required value="'+esc(draft.lon)+'"></label></div><label class="check"><input type="checkbox" name="ack" '+(draft.ack?'checked':'')+'>I own or am authorized to test this device.</label><div class="actions"><button class="primary" type="submit" '+(blocked||other||session.device?'disabled':'')+'>Set test location</button><button type="button" id="clear" '+(blocked||other?'disabled':'')+'>Clear location</button><button type="button" id="gpx">Export GPX</button></div></form><div id="loc-message" role="status" class="status">'+esc(demo?"Demo only. No device requests.":session.message||"Session not checked.")+'</div></section><section class="panel"><h2>Session details</h2>'+row("Provider",session.provider?"Detected":"Not installed")+row("Experimental access",session.enabled?"Enabled":"Disabled")+'<div class="row"><span>Session</span><b id="loc-state">'+esc(session.state)+'</b></div><div class="row"><span>Provider mode</span><b id="loc-mode">'+esc(session.mode)+'</b></div><div class="row"><span>Request transport</span><b id="loc-transport">'+esc(session.transport)+'</b></div>'+row("Untethered operation","Not verified")+'<p>Wi-Fi mode requires a trusted, previously paired device and a reachable computer. For deliberate persistence tests follow the hardware protocol, then reconnect and clear. A provider response is not evidence of actual GPS.</p></section></div></div><section class="panel mobile-handoff"><div><small>Jolt for iPhone</small><h2>Continue on iPhone</h2><p>Install Jolt on your iPhone once. The iPhone app manages its own location session; no separate verifier app is required.</p><details><summary>Setup and handoff</summary><ol><li>Choose Set up iPhone below. In Xcode select your Apple Developer team and connected iPhone, then Run.</li><li>Complete the companion’s trusted-device setup and establish its initial connection on Wi-Fi.</li><li>Export the selected waypoint as GPX and share it with your iPhone through Files or AirDrop.</li><li>Open the waypoint in Jolt on your iPhone, or choose a location directly there.</li></ol><p>GPX contains only the selected test coordinates. Pairing records and signing credentials are not transferred by this screen.</p></details></div><div class="mobile-actions"><button type="button" class="primary" id="mobile-setup" disabled>Set up iPhone</button><button type="button" id="mobile-gpx">Export waypoint (optional)</button><small id="mobile-status" role="status"></small></div></section>';
 const form=$("#loc");window.mountJoltMap($("#map-workspace"),token,(lat,lon)=>{draft.lat=String(lat);draft.lon=String(lon);form.elements.lat.value=draft.lat;form.elements.lon.value=draft.lon;});form.addEventListener("input",()=>{const f=new FormData(form);draft={lat:String(f.get("lat")??""),lon:String(f.get("lon")??""),ack:f.has("ack")};});
 form.addEventListener("submit",e=>{e.preventDefault();mutate("set");});$("#clear").onclick=()=>mutate("clear");$("#gpx").onclick=exportGPX;$("#mobile-gpx").onclick=exportGPX; mountMobileSetup();
 }else if(["Files","Media","Backups","Firmware"].includes(page)){
 window.mountJoltLibrary(view,page,d,demo,api);
 }else{
 view.innerHTML=heading(page,"This workspace is planned for a future engineering milestone.")+'<section class="panel"><h2>Not implemented yet</h2><p>No operations are available in this module.</p></section>';
 }
}
function coords(){const lat=Number(draft.lat),lon=Number(draft.lon);if(!draft.lat.trim()||!draft.lon.trim()||!Number.isFinite(lat)||!Number.isFinite(lon)||Math.abs(lat)>90||Math.abs(lon)>180)throw Error("Enter valid latitude and longitude.");return {lat,lon};}
function exportGPX(){try{const {lat,lon}=coords(),xml='<?xml version="1.0" encoding="UTF-8"?><gpx version="1.1" creator="Jolt" xmlns="http://www.topografix.com/GPX/1/1"><wpt lat="'+lat+'" lon="'+lon+'"><name>Jolt test location</name></wpt></gpx>';const u=URL.createObjectURL(new Blob([xml],{type:"application/gpx+xml"}));const a=document.createElement("a");a.href=u;a.download="jolt-location.gpx";a.click();setTimeout(()=>URL.revokeObjectURL(u),1000);}catch(e){$("#loc-message").textContent=e.message;}}
async function mutate(action){if(discoveryOnly||demo||loading||writing||!current())return;try{if(!draft.ack)throw Error("Acknowledge authorized testing first.");const payload={device:current().id,ack:true,...(action==="set"?coords():{})};writing=true;render();$("#loc-message").textContent="Sending request…";session=await api("/api/location/"+action,payload);}catch(e){session={...session,message:e.message};}finally{writing=false;try{const s=await api("/api/location");session={...s,message:s.state==="unknown"?s.message:(session.message||s.message)};}catch{}render();}}
async function refresh(){if(loading||demo||writing)return;loading=true;render();$("#notice").textContent="Checking connected devices…";try{const r=await api("/api/devices");devices=r.devices;if(!discoveryOnly)session=await api("/api/location");if(!devices.some(x=>x.id===selected)){selected=devices[0]?.id||"";draft.ack=false;}$("#notice").textContent=r.message;}catch(e){devices=[];selected="";$("#notice").textContent=e.message;}finally{loading=false;render();}}
function setTheme(t){document.body.classList.toggle("light",t==="light"||(t==="system"&&matchMedia("(prefers-color-scheme: light)").matches));try{localStorage.setItem("jolt-theme",t);}catch{}}
$("#theme").onchange=e=>setTheme(e.target.value);try{$("#theme").value=localStorage.getItem("jolt-theme")||"system";}catch{}setTheme($("#theme").value);matchMedia("(prefers-color-scheme: light)").addEventListener("change",()=>setTheme($("#theme").value));
$("#device").onchange=e=>{selected=e.target.value;draft.ack=false;render();};$("#refresh").onclick=refresh;$("#demo").onclick=()=>{if(discoveryOnly)return;demo=!demo;draft.ack=false;$("#notice").textContent=demo?"Demo mode — sample values only.":"";render();if(!demo)refresh();};
function navigate(){try{const v=decodeURIComponent(location.hash.slice(1));page=routes.includes(v)?v:routes[0];}catch{page=routes[0];}render();}
$("#settings-link").onclick=()=>{$("#preferences").open=!$("#preferences").open;};
window.addEventListener("hashchange",navigate);navigate();refresh();
setInterval(()=>{if($("#auto").checked&&!document.hidden&&["Overview","Diagnostics","Virtual location"].includes(page)&&page!=="Virtual location"&&!document.activeElement?.matches("input,select,button"))refresh();},12000);

let pollingLocation=false;
async function pollLocation(){
 if(page!=="Virtual location"||demo||loading||writing||document.hidden||pollingLocation)return;
 pollingLocation=true;
 try{
  const next=await api("/api/location");
  if(page!=="Virtual location"||demo||loading||writing)return;
  const changed=next.state!==session.state||next.message!==session.message||next.device!==session.device;
  session=next;
  for(const [id,value] of [["#loc-state",session.state],["#loc-mode",session.mode],["#loc-transport",session.transport]]){
   const e=$(id);if(e)e.textContent=value??"Unavailable";
  }
  if((changed||$("#loc-message")?.textContent==="Connection to Jolt lost. Device location state is unknown.")&&$("#loc-message"))$("#loc-message").textContent=session.message;
  const d=current(),blocked=!d||d.status!=="ready"||!session.enabled||!session.provider,other=session.device&&session.device!==d?.id;
  const set=$("#loc button[type=submit]"),clear=$("#clear");
  if(set)set.disabled=!!(blocked||other||session.device);
  if(clear)clear.disabled=!!(blocked||other);
 }catch{
  if(page==="Virtual location"&&!demo&&!writing&&$("#loc-message")){
   $("#loc-message").textContent="Connection to Jolt lost. Device location state is unknown.";
   const set=$("#loc button[type=submit]"),clear=$("#clear");
   if(set)set.disabled=true;
   if(clear)clear.disabled=true;
  }
 }finally{pollingLocation=false;}
}
setInterval(pollLocation,2500);

function mountMobileSetup(){
 const button=$("#mobile-setup"), notice=$("#mobile-status");
 api("/api/mobile/setup").then(r=>{
   if(!button.isConnected)return;
   button.disabled=demo||!r.available;
   notice.textContent=r.available?"Opens the bundled project in Xcode for local signing.":"Bundled setup is available in the Mac preview.";
 }).catch(()=>{if(button.isConnected)notice.textContent="Setup status unavailable.";});
 button.onclick=async()=>{
   if(demo||button.disabled)return;
   button.disabled=true;notice.textContent="Preparing the local iPhone project…";
   try{const r=await api("/api/mobile/setup",{});notice.textContent=r.message;}
   catch(e){notice.textContent=e.message;}
   finally{button.disabled=false;}
 };
}
