// P19 local in-memory adapter to the frozen Three.js module. Only invoked
// when the trusted CPU wrapper requests a measurement at the real RGB render
// call. Exact P7 view-Z pack shader and restoration; no scene or camera edits.
(() => {
  const states = new WeakMap();
  globalThis.__P19CaptureDepth = (renderer, scene, camera) => {
    if (globalThis.__P19InsideDepth || !globalThis.__P19DepthEnabled || !scene.isScene || !camera.isCamera) return;
    if (renderer.getRenderTarget() !== null) return;
    let s=states.get(renderer);
    if(!s){
      const target=new WebGLRenderTarget(832,480,{format:RGBAFormat,type:UnsignedByteType,depthBuffer:true,stencilBuffer:false,minFilter:NearestFilter,magFilter:NearestFilter});
      target.texture.colorSpace=NoColorSpace;
      const material=new ShaderMaterial({
        uniforms:{farClip:{value:4000}},side:DoubleSide,depthTest:true,depthWrite:true,transparent:false,toneMapped:false,blending:NoBlending,
        vertexShader:`varying highp float viewZ; void main(){vec4 p=modelViewMatrix*vec4(position,1.0);viewZ=-p.z;gl_Position=projectionMatrix*p;}`,
        fragmentShader:`uniform highp float farClip; varying highp float viewZ; void main(){highp float q=floor(clamp(viewZ/farClip,0.0,1.0)*16777214.0+0.5); highp float r=floor(q/65536.0);highp float g=floor(mod(q,65536.0)/256.0);highp float b=mod(q,256.0);gl_FragColor=vec4(r,g,b,255.0)/255.0;}`
      });
      const canvas=document.createElement("canvas");canvas.width=832;canvas.height=480;
      s={target,material,canvas};states.set(renderer,s);
    }
    const oldBG=scene.background,oldOver=scene.overrideMaterial,oldClear=renderer.getClearColor(new Color()),oldAlpha=renderer.getClearAlpha(),oldRT=renderer.getRenderTarget(),oldShadow=renderer.shadowMap.enabled;
    const oldAuto=renderer.autoClear;
    const far=camera.far;if(!Number.isFinite(far)||far<=0)throw new Error("invalid frozen camera far");
    s.material.uniforms.farClip.value=far;
    let buf=new Uint8Array(832*480*4);globalThis.__P19InsideDepth=true;
    try{
      scene.background=null;scene.overrideMaterial=s.material;renderer.shadowMap.enabled=false;renderer.autoClear=true;
      renderer.setRenderTarget(s.target);renderer.setClearColor(0,0);renderer.clear(true,true,true);renderer.render(scene,camera);
      renderer.readRenderTargetPixels(s.target,0,0,832,480,buf);
    }finally{
      scene.background=oldBG;scene.overrideMaterial=oldOver;renderer.setRenderTarget(oldRT);renderer.setClearColor(oldClear,oldAlpha);renderer.shadowMap.enabled=oldShadow;renderer.autoClear=oldAuto;globalThis.__P19InsideDepth=false;
    }
    const flipped=new Uint8ClampedArray(buf.length);
    for(let y=0;y<480;y++)flipped.set(buf.subarray((479-y)*832*4,(480-y)*832*4),y*832*4);
    s.canvas.getContext("2d").putImageData(new ImageData(flipped,832,480),0,0);
    globalThis.__P19DepthLast={png:s.canvas.toDataURL("image/png").split(",")[1],far,cameraMatrix:camera.matrixWorld.elements.slice(),projection:camera.projectionMatrix.elements.slice(),sceneType:scene.type};
    globalThis.__P19DepthCount=(globalThis.__P19DepthCount||0)+1;
  };
})();
