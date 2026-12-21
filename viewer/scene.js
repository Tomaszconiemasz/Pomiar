// Model z teksturami i światłem wypalonym w Blenderze. Bryły pomiaru zostają pod spodem do wskazywania i miarki.
let textured=!!scene
const parts=[],cutPlane=new T.Plane(new T.Vector3(0,-1,0),760)
if(scene){
 const bytes=text=>Uint8Array.from(atob(text),c=>c.charCodeAt(0)).buffer
 const loader=new T.TextureLoader()
 const load=(uri,channel)=>{
  const tex=loader.load(uri,()=>draw())
  tex.colorSpace=T.SRGBColorSpace;tex.anisotropy=8;tex.channel=channel
  return tex
 }
 const light=load(scene.light,1),maps={}
 for(const name in scene.textures)maps[name]=load(scene.textures[name],0)
 for(const p of scene.parts){
  const g=new T.BufferGeometry()
  g.setAttribute('position',new T.BufferAttribute(new Float32Array(bytes(p.pos)),3))
  if(p.uv)g.setAttribute('uv',new T.BufferAttribute(new Float32Array(bytes(p.uv)),2))
  if(p.light)g.setAttribute('uv1',new T.BufferAttribute(new Float32Array(bytes(p.light)),2))
  g.setIndex(new T.BufferAttribute(new Uint32Array(bytes(p.index)),1))
  // Boki ścian nie mają wypalonego światła, dostają jednolity kolor przekroju.
  const m=new T.Mesh(g,new T.MeshBasicMaterial({
   map:p.tex?maps[p.tex]:null,color:p.light?0xffffff:0xe6e1d6,side:T.DoubleSide,
   lightMap:p.light?light:null,lightMapIntensity:Math.PI*scene.lightMax,toneMapped:!!p.light
  }))
  if(p.color)m.material.color.setRGB(...p.color.map(v=>v/255),T.SRGBColorSpace)
  m.userData=p;s.add(m);parts.push(m)
 }
 r.toneMapping=T.AgXToneMapping;r.toneMappingExposure=1.25
 for(const m of objects){m.material.toneMapped=false;m.children[0].material.toneMapped=false}
 for(const m of [ground,shade])m.material.toneMapped=false
}
const partVisible=p=>!p.normal||e>1.5||Math.sin(a)*p.normal[0]+Math.cos(a)*p.normal[1]>.02
function dressScene(){
 if(!scene)return
 for(const m of parts){
  m.visible=textured&&partVisible(m.userData)
  m.material.clippingPlanes=low?[cutPlane]:null
 }
 r.localClippingEnabled=true
 for(const m of objects){
  const mat=m.material,mark=textured&&m===sel
  mat.visible=!textured||mark
  m.children[0].material.visible=!textured||mark
  m.renderOrder=mark?5:0
  if(faded.includes(m))continue
  mat.transparent=mark;mat.opacity=mark?.45:1;mat.depthTest=mat.depthWrite=!mark
 }
}
// Element na ukrytej ścianie nie może przechwytywać kliknięcia.
const inward={2:[0,1],'-2':[0,-1],4:[-1,0],'-4':[1,0]}
const canPick=o=>!textured||wallFor(o.userData.i)>=0&&partVisible({normal:inward[walls[wallFor(o.userData.i)][1]]})
function pickPart(ray){
 if(!textured)return null
 const hit=ray.intersectObjects(parts.filter(m=>m.visible),false).find(h=>!low||h.point.y<=760)
 return hit&&{name:hit.object.userData.name,estimated:hit.object.userData.estimated,distance:hit.distance}
}
function partInfo(part){
 const item=objects.findIndex((o,i)=>o.visible&&wallFor(i)>=0&&titleOf(i).startsWith(part.name))
 if(item>=0){select3D(item);return}
 clearSelection()
 info.textContent=part.name.replace(/ \d+$/,'')+(part.estimated?' · kształt i położenie oszacowane ze zdjęć, nie z miarki':' · bez osobnego wymiaru w miarce')
 partNote=true;draw()
}
let partNote=false
skinBtn.hidden=!scene
function setSkin(on){textured=on;skinBtn.lastChild.textContent=on?'Schemat':'Tekstury';draw()}
skinBtn.onclick=()=>setSkin(!textured)
