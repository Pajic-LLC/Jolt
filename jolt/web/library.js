"use strict";
window.mountJoltLibrary=function(root,page,device,demo,api){
 const make=(tag,txt,cls)=>{const e=document.createElement(tag);if(txt!==undefined)e.textContent=txt;if(cls)e.className=cls;return e;};
 const media=page==="Files"||page==="Media",backup=page==="Backups";
 const intro=media?"Browse the media directory exposed by Apple File Conduit.":backup?"Discover existing local Apple device backups without changing them.":"Look up firmware releases for your connected device.";
 root.replaceChildren(make("h1",page),make("p",intro));
 const panel=make("section",undefined,"panel library-panel");root.append(panel);
 const status=make("p","", "status");status.setAttribute("role","status");
 const results=make("div",undefined,"library-results");
 let path=null,button=make("button",media?"List directory":backup?"Find local backups":"Check firmware catalogue","primary");
 if(media){
  const label=make("label","Media directory");path=make("input");path.value=page==="Media"?"/DCIM":"/";path.placeholder="/";label.append(path);panel.append(label);
  panel.append(make("p","Read-only listing from the provider. Full filesystem access, transfers and thumbnails are not implemented."));
 }else if(backup){
  panel.append(make("p","Checks standard MobileSync folders. Does not read personal backup contents, decrypt, create or restore backups."));
 }else{
  panel.append(make("p","Only the selected device's model identifier is sent to the IPSW.me catalogue. Signing status is informational and can change. No firmware is installed."));
 }
 panel.append(button,status,results);
 if(demo||(!backup&&(!device||device.status!=="ready"))){button.disabled=true;status.textContent=demo?"Demo mode: no live requests.":"Connect and trust a device first.";}
 else status.textContent="Ready.";
 const item=(name,detail)=>{const r=make("div",undefined,"library-row");r.append(make("strong",name),make("small",detail));results.append(r);};
 async function load(){
  if(button.disabled)return;button.disabled=true;status.textContent="Loading…";results.replaceChildren();
  try{
   let q="/api/library/"+(media?"media":backup?"backups":"firmware");
   if(!backup){q+="?device="+encodeURIComponent(device.id);if(media)q+="&path="+encodeURIComponent(path.value);}
   const data=await api(q);
   if(media){results.append(make("pre",data.listing||"Empty directory."));status.textContent=data.path+(data.truncated?" · Output truncated":" · Listing received");}
   else if(backup){for(const b of data.backups)item(b.name,[b.model,b.os,b.date||"Date unavailable",b.encrypted===true?"Encrypted":b.encrypted===false?"Not encrypted":"Encryption unknown",b.status].filter(Boolean).join(" · "));status.textContent=!data.supported?"Standard backup discovery is not supported on this OS.":data.backups.length+" local backups found."+(data.errors?" Some folders could not be read.":"");}
   else{for(const f of data.firmwares)item(f.version+" · "+f.build,[f.signed===true?"Reported signed":f.signed===false?"Reported unsigned":"Signing unknown",f.bytes?(f.bytes/1e9).toFixed(2)+" GB":"Size unavailable",f.release.slice(0,10)].filter(Boolean).join(" · "));status.textContent=data.firmwares.length+" releases for "+data.model+" · Source: IPSW.me";}
  }catch(e){status.textContent=e.message;}finally{button.disabled=false;}
 }
 button.onclick=load;if(path)path.addEventListener("keydown",e=>{if(e.key==="Enter"){e.preventDefault();load();}});
};
