// Appended only in our trusted, isolated CPU renderer; frozen original unchanged.
// Encode metric camera-space Z in RGB24, with zero as no-hit sentinel.
let p7Target=null,p7DepthMat=null,p7Canvas=null;
function p7DepthSetup(w,h){
  if(p7Target&&p7Target.width===w&&p7Target.height===h)return;
  if(p7Target)p7Target.dispose();
  p7Target=new THREE.WebGLRenderTarget(w,h,{format:THREE.RGBAFormat,type:THREE.UnsignedByteType,depthBuffer:true,stencilBuffer:false,minFilter:THREE.NearestFilter,magFilter:THREE.NearestFilter});
  p7Target.texture.colorSpace=THREE.NoColorSpace;
  p7DepthMat=new THREE.ShaderMaterial({
    uniforms:{farClip:{value:4000}},side:THREE.DoubleSide,depthTest:true,depthWrite:true,transparent:false,toneMapped:false,blending:THREE.NoBlending,
    vertexShader:`varying highp float viewZ; void main(){vec4 p=modelViewMatrix*vec4(position,1.0);viewZ=-p.z;gl_Position=projectionMatrix*p;}`,
    fragmentShader:`uniform highp float farClip; varying highp float viewZ; void main(){highp float q=floor(clamp(viewZ/farClip,0.0,1.0)*16777214.0+0.5); highp float r=floor(q/65536.0);highp float g=floor(mod(q,65536.0)/256.0);highp float b=mod(q,256.0);gl_FragColor=vec4(r,g,b,255.0)/255.0;}`
  });
  p7Canvas=document.createElement("canvas");p7Canvas.width=w;p7Canvas.height=h;
}
function p7DepthFrame(t,w,h){
  const s=instance;if(!s)throw Error("compile IR first");p7DepthSetup(w,h);
  s.pose(t);s.scene.updateMatrixWorld(true);
  const oldBG=s.scene.background,oldOver=s.scene.overrideMaterial,oldClear=s.renderer.getClearColor(new THREE.Color()),oldAlpha=s.renderer.getClearAlpha(),oldRT=s.renderer.getRenderTarget();
  const far=s.camera.far;p7DepthMat.uniforms.farClip.value=far;
  let buf=new Uint8Array(w*h*4);
  try{
    s.scene.background=null;s.scene.overrideMaterial=p7DepthMat;
    s.renderer.setRenderTarget(p7Target);s.renderer.setClearColor(0,0);s.renderer.clear(true,true,true);s.renderer.render(s.scene,s.camera);
    s.renderer.readRenderTargetPixels(p7Target,0,0,w,h,buf);
  }finally{
    s.scene.background=oldBG;s.scene.overrideMaterial=oldOver;s.renderer.setRenderTarget(oldRT);s.renderer.setClearColor(oldClear,oldAlpha);
  }
  const flipped=new Uint8ClampedArray(buf.length);
  for(let y=0;y<h;y++)flipped.set(buf.subarray((h-1-y)*w*4,(h-y)*w*4),y*w*4);
  p7Canvas.getContext("2d").putImageData(new ImageData(flipped,w,h),0,0);
  return {png:p7Canvas.toDataURL("image/png").split(",")[1],far:far,t:t};
}
window.P7Depth={init(){instance.initializeEvents();return true;},frame:p7DepthFrame};
