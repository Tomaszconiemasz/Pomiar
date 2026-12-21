let reading
function select3D(i){
 if(sel)sel.material.emissive.set(0)
 sel=objects[i];partNote=false;quickPick.value=wallFor(i)>=0?String(i):""
 sel.material.emissive.set(0x176f6f)
 const [n,c,x,y,z,w,h,d,note,k]=data[i]
 const measurable=wallFor(i)>=0
 if(measurable&&reading?.i!==i)measure(i,false)
 if(measurable)bindGallery(foto3D,i)
 controls3D.hidden=!measurable
 info.textContent=names[k]+' / '+titleOf(i)+(measurable?' · '+walls[wallFor(i)][0].split(' · ')[1]:' · '+mm(Math.max(w,d))+' długości · '+mm(h)+' wysokości')+(note?' · '+note:'')
 draw()
}
function placeFromList(i){
 const k=data[i][9]
 if(zone!==k||low||!objects[i].visible)show(k)
 const axis=walls[wallFor(i)][1]
 a=({2:.22,'-2':3.36,4:-1.32,'-4':1.32})[axis]
 e=.35

 select3D(i)
 focus3D()
}
function focus3D(){
 if(!sel)return
 center=sel.position.clone()
 const [,axis,,width,height]=walls[wallFor(sel.userData.i)]
 const ratio=stage.clientWidth/stage.clientHeight
 zoom=Math.max(size.y,size.x/ratio)/Math.max(height*1.35,width*1.4/ratio)
 draw()
}
function setButtons(){
 for(const [button,box] of [[posBtn,positionOn],[sizeBtn,sizeOn]]){
  button.classList.toggle('active',box.checked)
  button.setAttribute('aria-pressed',box.checked)
 }
 mode3D.selectedIndex=modePick.selectedIndex
 mode3D.disabled=!positionOn.checked
}
function overlay(){
 marks.replaceChildren()
 if(!sel||!sel.visible||reading?.i!==sel.userData.i)return
 const {i,axis,W,H,x,y,w,h,dim,enabled,number,ref,dist}=reading
 const sw=stage.clientWidth,sh=stage.clientHeight
 const p=sel.position,front=axis===2?[0,1]:axis===-2?[0,-1]:axis===4?[-1,0]:[1,0]
 function project(u,v,depth=0){
  const du=u-x-w/2
  const pt=new T.Vector3(p.x+front[1]*du+front[0]*depth,v,p.z-front[0]*du+front[1]*depth).project(cam)
  return [(pt.x+1)*sw/2,(1-pt.y)*sh/2]
 }
 const X=x+w/2,Y=y+h/2,[cx,cy]=project(X,Y)
 if(cx<0||cy<0||cx>sw||cy>sh)return
 const teal='#00665e',orange='#a64113'
 let lines='',tags=''
 const used=[[cx-12,cy-12,cx+12,cy+12]]
 const stroke=([u,v],[j,k],color,dash='')=>{lines+=`<line x1="${u}" y1="${v}" x2="${j}" y2="${k}" stroke="${color}" stroke-width="1.6" stroke-dasharray="${dash}"/>`}
 function tag(text,anchor,dx,dy,color){
  const half=Math.min(sw/2-5,text.length*3.65+9)
  const u=Math.max(half+4,Math.min(sw-half-4,anchor[0]+dx))
  let v
  for(let n=0;n<40;n++){
   v=Math.max(14,Math.min(sh-14,anchor[1]+dy+Math.ceil(n/2)*(n%2?28:-28)))
   if(!used.some(([l,t,r,b])=>u+half+4>l&&u-half-4<r&&v+13>t&&v-13<b))break
  }
  used.push([u-half,v-12,u+half,v+12])
  stroke(anchor,[u,v],color)
  tags+=`<rect x="${u-half}" y="${v-11}" width="${half*2}" height="22" rx="5" fill="${color}" stroke="white"/><text x="${u}" y="${v+4}" text-anchor="middle" fill="white" font-size="12" font-weight="600">${text}</text>`
 }
 function dimension(from,to,name,color=teal){
  stroke(from,to,color,'5 3')
  for(const [u,v] of [from,to])lines+=`<circle cx="${u}" cy="${v}" r="3" fill="${color}" stroke="white"/>`
  const dx=to[0]-from[0],dy=to[1]-from[1],f=Math.min(.55,Math.abs(dx)>1?(dx>0?sw-cx:cx)*.8/Math.abs(dx):1,Math.abs(dy)>1?(dy>0?sh-cy:cy)*.8/Math.abs(dy):1)
  const anchor=[from[0]+dx*f,from[1]+dy*f]
  tag(name,anchor,Math.abs(dx)>Math.abs(dy)?Math.sign(dx)*45:0,Math.abs(dx)>Math.abs(dy)?-15:Math.sign(dy)*27,color)
 }
 const [l,r,b,t]=dim
 const ends=[[l,Y,0,Y],[W-r,Y,W,Y],[X,b,X,0],[X,H-t,X,H]]
 ends.forEach(([u,v,j,k],n)=>{if(enabled(n))dimension(project(u,v),project(j,k),['Lewa','Prawa','Podłoga','Sufit'][n]+' '+number(n))})
 if(ref){
  const [horizontal,q]=ref,distance=horizontal?dist(x,w,q):dist(y,h,q)
  const start=q+Math.sign((horizontal?X:Y)-q||1)*distance
  dimension(horizontal?project(start,Y):project(X,start),horizontal?project(q,Y):project(X,q),'Krawędź '+mm(distance),'#6b408e')
 }
 const dims=[4,5,6].filter(enabled).map(n=>['Szer.','Wys.','Gł.'][n-4]+' '+number(n))
 if(dims.length){
  const D=dim[6]/2
  if(enabled(4))stroke(project(x,y+h,D),project(x+w,y+h,D),orange)
  if(enabled(5))stroke(project(x+w,y,D),project(x+w,y+h,D),orange)
  if(enabled(6))stroke(project(x+w,y+h,-D),project(x+w,y+h,D),orange)
  tag(dims.join(' · ').replaceAll(' mm','')+' mm',project(X,Y,D),0,cy>sh/2?-64:64,orange)
 }
 marks.innerHTML=lines+tags
}
for(const [button,box] of [[posBtn,positionOn],[sizeBtn,sizeOn]])button.onclick=()=>{
 box.checked=!box.checked
 const group=box===positionOn?checks.slice(0,4):checks.slice(4)
 if(box.checked&&!group.some(c=>c.checked))group.forEach(c=>c.checked=true)
 saveView()
}
mode3D.onchange=()=>{modePick.selectedIndex=mode3D.selectedIndex;saveView()}
meter.onclose=()=>{if(reading&&sel?.userData.i!==reading.i)placeFromList(reading.i)}

let faded=[]
function reveal(){
 for(const m of faded){
  m.material.transparent=false;m.material.needsUpdate=true;m.material.opacity=1;m.material.depthWrite=true
  m.children[0].material.opacity=.18
 }
 faded=[]
 if(!sel||reading?.i!==sel.userData.i)return
 cam.updateMatrixWorld()
 s.updateMatrixWorld()
 const direction=cam.getWorldDirection(new T.Vector3())
 const ray=new T.Raycaster(sel.position.clone().addScaledVector(direction,-50000),direction,0,50000)
 for(const hit of ray.intersectObjects(objects.filter(o=>o.visible&&o!==sel&&wallFor(o.userData.i)<0),false)){
  const m=hit.object
  if(faded.includes(m))continue
  faded.push(m)
  m.material.transparent=true;m.material.needsUpdate=true;m.material.opacity=.09;m.material.depthWrite=false
  m.children[0].material.opacity=.12
 }
}
