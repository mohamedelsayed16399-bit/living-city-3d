/* hero3d — مشهد بداية 3D حقيقي بأصول GLB من مكتبات CC0 (Kenney / Quaternius).
   محمّل GLB خفيف للمجسمات الثابتة (عقد/خامات/صور مضمنة أو خارجية) يعمل مع THREE العام
   في كل لعبة، ويختفي أثناء اللعب فلا يلمس محرك اللعبة الأصلي ولا شخصياتها. */
(function(){'use strict';
var CT={5120:Int8Array,5121:Uint8Array,5122:Int16Array,5123:Uint16Array,5125:Uint32Array,5126:Float32Array};
var NC={SCALAR:1,VEC2:2,VEC3:3,VEC4:4,MAT4:16};
function loadGLB(THREE,url){
 return fetch(url).then(function(r){if(!r.ok)throw new Error(url+' '+r.status);return r.arrayBuffer()}).then(function(buf){
  var dv=new DataView(buf);
  if(dv.getUint32(0,true)!==0x46546C67)throw new Error('not glb '+url);
  var jlen=dv.getUint32(12,true),json=JSON.parse(new TextDecoder().decode(new Uint8Array(buf,20,jlen)));
  var bin=null,off=20+jlen;
  if(off<buf.byteLength){var blen=dv.getUint32(off,true);bin=new Uint8Array(buf,off+8,blen)}
  function accData(i){
   var a=json.accessors[i],bv=json.bufferViews[a.bufferView],n=NC[a.type],TA=CT[a.componentType];
   var stride=bv.byteStride||TA.BYTES_PER_ELEMENT*n,start=(bv.byteOffset||0)+(a.byteOffset||0);
   var out=new TA(a.count*n);
   for(var k=0;k<a.count;k++){var src=new TA(bin.buffer,bin.byteOffset+start+k*stride,n);out.set(src,k*n)}
   return {arr:out,n:n,normalized:!!a.normalized};
  }
  var texCache={};
  function texture(idx){
   if(texCache[idx])return texCache[idx];
   var img=json.images[json.textures[idx].source],tex;
   if(img.bufferView!==undefined){
    var bv=json.bufferViews[img.bufferView];
    var blob=new Blob([bin.subarray(bv.byteOffset||0,(bv.byteOffset||0)+bv.byteLength)],{type:img.mimeType||'image/png'});
    tex=new THREE.TextureLoader().load(URL.createObjectURL(blob));
   }else{
    tex=new THREE.TextureLoader().load(new URL(img.uri,new URL(url,location.href)).href);
   }
   tex.flipY=false;tex.wrapS=tex.wrapT=THREE.RepeatWrapping;
   if(THREE.SRGBColorSpace!==undefined)tex.colorSpace=THREE.SRGBColorSpace;
   else if(THREE.sRGBEncoding!==undefined)tex.encoding=THREE.sRGBEncoding;
   texCache[idx]=tex;return tex;
  }
  function material(mi,hasColor){
   var m=(json.materials&&json.materials[mi])||{},p=m.pbrMetallicRoughness||{};
   var opt={roughness:p.roughnessFactor==null?.85:p.roughnessFactor,metalness:0,vertexColors:!!hasColor};
   if(p.baseColorFactor)opt.color=new THREE.Color(p.baseColorFactor[0],p.baseColorFactor[1],p.baseColorFactor[2]);
   if(p.baseColorTexture)opt.map=texture(p.baseColorTexture.index);
   if(m.doubleSided)opt.side=THREE.DoubleSide;
   if(m.alphaMode==='BLEND'){opt.transparent=true;if(p.baseColorFactor)opt.opacity=p.baseColorFactor[3]}
   if(m.alphaMode==='MASK')opt.alphaTest=m.alphaCutoff==null?.5:m.alphaCutoff;
   if(m.emissiveFactor)opt.emissive=new THREE.Color(m.emissiveFactor[0],m.emissiveFactor[1],m.emissiveFactor[2]);
   return new THREE.MeshStandardMaterial(opt);
  }
  function buildNode(i){
   var nd=json.nodes[i],g=new THREE.Group();
   if(nd.matrix){var m=new THREE.Matrix4();m.fromArray(nd.matrix);m.decompose(g.position,g.quaternion,g.scale)}
   else{
    if(nd.translation)g.position.fromArray(nd.translation);
    if(nd.rotation)g.quaternion.fromArray(nd.rotation);
    if(nd.scale)g.scale.fromArray(nd.scale);
   }
   if(nd.mesh!==undefined){
    json.meshes[nd.mesh].primitives.forEach(function(prim){
     var geo=new THREE.BufferGeometry();
     var pos=accData(prim.attributes.POSITION);
     geo.setAttribute('position',new THREE.BufferAttribute(pos.arr,3));
     if(prim.attributes.NORMAL!==undefined)geo.setAttribute('normal',new THREE.BufferAttribute(accData(prim.attributes.NORMAL).arr,3));
     if(prim.attributes.TEXCOORD_0!==undefined)geo.setAttribute('uv',new THREE.BufferAttribute(accData(prim.attributes.TEXCOORD_0).arr,2));
     var hasColor=prim.attributes.COLOR_0!==undefined;
     if(hasColor){var c=accData(prim.attributes.COLOR_0);geo.setAttribute('color',new THREE.BufferAttribute(c.arr,c.n,c.normalized))}
     if(prim.indices!==undefined)geo.setIndex(new THREE.BufferAttribute(accData(prim.indices).arr,1));
     if(prim.attributes.NORMAL===undefined)geo.computeVertexNormals();
     var mesh=new THREE.Mesh(geo,material(prim.material,hasColor));
     mesh.castShadow=true;mesh.receiveShadow=true;g.add(mesh);
    });
   }
   (nd.children||[]).forEach(function(c){g.add(buildNode(c))});
   return g;
  }
  var root=new THREE.Group();
  json.scenes[json.scene||0].nodes.forEach(function(i){root.add(buildNode(i))});
  return root;
 });
}
window.Hero3D=function(cfg){
 function start(THREE){
  var KEY='hero3d-'+cfg.id,on=localStorage.getItem(KEY)!=='0';
  var btn=document.createElement('button');btn.id='btn-hero3d';btn.textContent='🧊 3D';
  btn.setAttribute('aria-label','تشغيل أو إيقاف مشهد الأصول ثلاثي الأبعاد');
  btn.style.cssText='position:fixed;z-index:99990;top:calc(64px + env(safe-area-inset-top));inset-inline-start:10px;min-width:56px;min-height:44px;border-radius:14px;border:2px solid rgba(255,255,255,.55);background:rgba(20,26,38,.9);color:#ffd98a;font-weight:900;font-size:15px;padding:6px 10px';
  document.body.appendChild(btn);
  var credit=document.createElement('div');credit.id='hero3d-credit';credit.textContent=cfg.credit;
  credit.style.cssText='position:fixed;z-index:99989;bottom:calc(6px + env(safe-area-inset-bottom));inset-inline-start:8px;max-width:70vw;background:rgba(10,14,22,.55);color:#fff;font:600 11px system-ui;padding:3px 8px;border-radius:8px;pointer-events:none';
  document.body.appendChild(credit);
  var renderer=new THREE.WebGLRenderer({antialias:true});
  renderer.domElement.id='hero3d-gl';
  renderer.domElement.style.cssText='position:fixed;inset:0;width:100%;height:100%;z-index:1;pointer-events:none';
  document.body.appendChild(renderer.domElement);
  renderer.setPixelRatio(Math.min(devicePixelRatio||1,1.5));
  renderer.shadowMap.enabled=true;renderer.shadowMap.type=THREE.PCFSoftShadowMap;
  if(THREE.ACESFilmicToneMapping!==undefined){renderer.toneMapping=THREE.ACESFilmicToneMapping;renderer.toneMappingExposure=1.15}
  if(THREE.SRGBColorSpace!==undefined&&renderer.outputColorSpace!==undefined)renderer.outputColorSpace=THREE.SRGBColorSpace;
  else if(THREE.sRGBEncoding!==undefined)renderer.outputEncoding=THREE.sRGBEncoding;
  var scene=new THREE.Scene();scene.background=new THREE.Color(cfg.sky);
  scene.fog=new THREE.Fog(cfg.fog||cfg.sky,38,110);
  var camera=new THREE.PerspectiveCamera(55,innerWidth/innerHeight,.1,240);
  scene.add(new THREE.HemisphereLight(0xfff2d8,0x7a6248,1.15));
  var sun=new THREE.DirectionalLight(0xffe3ae,2.4);sun.position.set(18,30,14);sun.castShadow=true;
  sun.shadow.mapSize.set(512,512);
  sun.shadow.camera.left=-34;sun.shadow.camera.right=34;sun.shadow.camera.top=34;sun.shadow.camera.bottom=-34;
  scene.add(sun);
  function flat(w,d,c,x,z,y){
   var o=new THREE.Mesh(new THREE.PlaneGeometry(w,d),new THREE.MeshStandardMaterial({color:c,roughness:.95,metalness:0}));
   o.rotation.x=-Math.PI/2;o.position.set(x||0,y||0,z||0);o.receiveShadow=true;scene.add(o);return o;
  }
  flat(160,160,cfg.ground,0,-30,0);
  (cfg.strips||[]).forEach(function(s){flat(s.w,s.d,s.c,s.x,s.z,s.y||.02)});
  (cfg.discs||[]).forEach(function(s){
   var o=new THREE.Mesh(new THREE.CylinderGeometry(s.r,s.r*1.08,.5,28),new THREE.MeshStandardMaterial({color:s.c,roughness:.95}));
   o.position.set(s.x,.12,s.z);o.receiveShadow=true;scene.add(o);
  });
  var movers=[],loaded=0,errors=[];
  function loadModels(){cfg.models.forEach(function(spec){
   loadGLB(THREE,spec.u).then(function(obj){
    var box=new THREE.Box3().setFromObject(obj),size=new THREE.Vector3();box.getSize(size);
    var s=spec.h/Math.max(size.y,.001);obj.scale.setScalar(s);
    box=new THREE.Box3().setFromObject(obj);
    var wrap=new THREE.Group();
    obj.position.x-=(box.min.x+box.max.x)/2;obj.position.z-=(box.min.z+box.max.z)/2;obj.position.y-=box.min.y;
    wrap.add(obj);wrap.position.set(spec.x,spec.y||0,spec.z);wrap.rotation.y=spec.ry||0;
    wrap.userData={spec:spec,baseY:spec.y||0,ph:Math.random()*6.28};
    scene.add(wrap);movers.push(wrap);loaded++;
   }).catch(function(e){errors.push(String(e&&e.message||e))});
  });
  }
  if(cfg.deferUntilId){var dn=0,div=setInterval(function(){dn++;var el=document.getElementById(cfg.deferUntilId);
    if(!el||getComputedStyle(el).display==='none'||el.classList.contains('hidden')||dn>300){clearInterval(div);loadModels()}},300)}
  else loadModels();
  var menuEl=cfg.menuId?document.getElementById(cfg.menuId):null;
  if(menuEl){var mz=parseInt(getComputedStyle(menuEl).zIndex,10);if(!(mz>=4))menuEl.style.zIndex='4'}
  var origBg=menuEl?menuEl.style.background:'';
  function menuVisible(){
   if(!menuEl)return true;
   var cs=getComputedStyle(menuEl);
   return cs.display!=='none'&&cs.visibility!=='hidden'&&!menuEl.classList.contains('hidden');
  }
  function apply(){
   btn.style.opacity=on?'1':'.55';if(!on){renderer.domElement.style.display='none';credit.style.display='none'}
   if(menuEl&&cfg.lightenMenu)menuEl.style.background=on?'linear-gradient(180deg,rgba(8,10,20,.18),rgba(8,10,20,.42))':origBg;
  }
  btn.addEventListener('click',function(){on=!on;localStorage.setItem(KEY,on?'1':'0');apply()});
  apply();
  function resize(){renderer.setSize(innerWidth,innerHeight);camera.aspect=innerWidth/innerHeight;camera.fov=camera.aspect<1?70:55;camera.updateProjectionMatrix()}
  addEventListener('resize',resize);resize();
  var frames=0,t0=performance.now();
  function loop(now){
   requestAnimationFrame(loop);
   var hideEl=cfg.hideWhenId?document.getElementById(cfg.hideWhenId):null;
   var hideVis=hideEl&&getComputedStyle(hideEl).display!=='none'&&!hideEl.classList.contains('hidden');
   var show=on&&menuVisible()&&!hideVis&&!document.hidden;
   renderer.domElement.style.display=show?'block':'none';
   credit.style.display=show?'block':'none';
   btn.style.display=menuVisible()?'block':'none';
   if(!show)return;
   frames++;var t=(now-t0)/1000;
   movers.forEach(function(w){
    var sp=w.userData.spec;
    if(sp.move){w.position.z+=sp.move*0.016;if(w.position.z>24)w.position.z=-64;if(w.position.z<-68)w.position.z=22}
    if(sp.bob){w.position.y=w.userData.baseY+Math.sin(t*1.4+w.userData.ph)*.14;w.rotation.z=Math.sin(t*.9+w.userData.ph)*.025}
    if(sp.spin)w.rotation.y+=sp.spin*.016;
   });
   var cx=Math.sin(t*.13)*(cfg.camSwing==null?4.2:cfg.camSwing);
   camera.position.set(cx,cfg.camY||6.4,(cfg.camZ||20.5));
   camera.lookAt(0,cfg.lookY||2.4,-14);
   renderer.render(scene,camera);
  }
  requestAnimationFrame(loop);
  window.__hero3d={get frames(){return frames},get loaded(){return loaded},get errors(){return errors},get on(){return on},total:cfg.models.length};
 }
 if(cfg.moduleThree){
  import(cfg.moduleThree).then(function(m){start(m)}).catch(function(e){window.__hero3d={frames:0,loaded:0,errors:[String(e)],total:cfg.models.length}});
 }else if(window.THREE){start(window.THREE)}
 else{var n=0,iv=setInterval(function(){n++;if(window.THREE){clearInterval(iv);start(window.THREE)}
  else if(n>100){clearInterval(iv);window.__hero3d={frames:0,loaded:0,errors:['THREE missing'],total:cfg.models.length}}},100)}
};
})();
