
// Optional GPU acceleration for transition compositing. Canvas fallback on failure.
(function(root){
'use strict';
const base=root.ClipForgeTransitions;if(!base)return;
let gl,canvas,program,buf,tex=[],failed=false;
const supported=new Set(['crossfade','wipe-left','wipe-right','wipe-up','wipe-down','diagonal','iris','circle-open','dip-black','dip-white']);
function init(){
 canvas=document.createElement('canvas');
 gl=canvas.getContext('webgl',{alpha:false,preserveDrawingBuffer:true,premultipliedAlpha:false});
 if(!gl)throw Error('WebGL unavailable');
 const shader=(type,src)=>{const s=gl.createShader(type);gl.shaderSource(s,src);gl.compileShader(s);if(!gl.getShaderParameter(s,gl.COMPILE_STATUS))throw Error(gl.getShaderInfoLog(s));return s;};
 const v=shader(gl.VERTEX_SHADER,'attribute vec2 a; varying vec2 uv; void main(){uv=a*.5+.5;gl_Position=vec4(a,0.,1.);}');
 const f=shader(gl.FRAGMENT_SHADER,`precision mediump float;
 varying vec2 uv; uniform sampler2D oldFrame,newFrame; uniform float p; uniform int mode;
 void main(){
 vec2 u=vec2(uv.x,1.-uv.y);
 vec4 a=texture2D(oldFrame,u),b=texture2D(newFrame,u);
 float e=p*p*(3.-2.*p), k=e;
 if(mode==1)k=step(1.-p,u.x);
 if(mode==2)k=step(u.x,p);
 if(mode==3)k=step(u.y,p);
 if(mode==4)k=step(1.-u.y,p);
 if(mode==5)k=step((u.x+u.y)*.5,p);
 if(mode==6)k=step(length(u-.5),p*.7072);
 if(mode==7)k=step(p*.7072,length(u-.5));
 if(mode==8||mode==9){vec3 c=mode==8?vec3(0.):vec3(1.);gl_FragColor=vec4(p<.5?mix(a.rgb,c,p*2.):mix(c,b.rgb,p*2.-1.),1.);return;}
 gl_FragColor=mix(a,b,k);
 }`);
 program=gl.createProgram();gl.attachShader(program,v);gl.attachShader(program,f);gl.linkProgram(program);gl.deleteShader(v);gl.deleteShader(f);
 if(!gl.getProgramParameter(program,gl.LINK_STATUS))throw Error(gl.getProgramInfoLog(program));
 gl.useProgram(program);buf=gl.createBuffer();gl.bindBuffer(gl.ARRAY_BUFFER,buf);gl.bufferData(gl.ARRAY_BUFFER,new Float32Array([-1,-1,1,-1,-1,1,1,1]),gl.STATIC_DRAW);
 const a=gl.getAttribLocation(program,'a');gl.enableVertexAttribArray(a);gl.vertexAttribPointer(a,2,gl.FLOAT,false,0,0);
 for(let i=0;i<2;i++){let t=gl.createTexture();tex.push(t);gl.activeTexture(gl.TEXTURE0+i);gl.bindTexture(gl.TEXTURE_2D,t);gl.texParameteri(gl.TEXTURE_2D,gl.TEXTURE_MIN_FILTER,gl.LINEAR);gl.texParameteri(gl.TEXTURE_2D,gl.TEXTURE_MAG_FILTER,gl.LINEAR);gl.texParameteri(gl.TEXTURE_2D,gl.TEXTURE_WRAP_S,gl.CLAMP_TO_EDGE);gl.texParameteri(gl.TEXTURE_2D,gl.TEXTURE_WRAP_T,gl.CLAMP_TO_EDGE);}
 gl.uniform1i(gl.getUniformLocation(program,'oldFrame'),0);gl.uniform1i(gl.getUniformLocation(program,'newFrame'),1);
 canvas.addEventListener('webglcontextlost',()=>{failed=true;});
}
function draw(ctx,previous,id,progress,w,h){
 if(!supported.has(id)||failed||!previous||!w||!h)return base.draw(ctx,previous,id,progress,w,h);
 try{
  if(!gl)init();
  if(gl.isContextLost())throw Error('context lost');
  if(canvas.width!==w||canvas.height!==h){canvas.width=w;canvas.height=h;}
  gl.viewport(0,0,w,h);gl.useProgram(program);
  for(let i=0;i<2;i++){gl.activeTexture(gl.TEXTURE0+i);gl.bindTexture(gl.TEXTURE_2D,tex[i]);gl.texImage2D(gl.TEXTURE_2D,0,gl.RGBA,gl.RGBA,gl.UNSIGNED_BYTE,i?ctx.canvas:previous);}
  const ids=['crossfade','wipe-left','wipe-right','wipe-up','wipe-down','diagonal','iris','circle-open','dip-black','dip-white'];
  gl.uniform1i(gl.getUniformLocation(program,'mode'),ids.indexOf(id));
  gl.uniform1f(gl.getUniformLocation(program,'p'),Math.max(0,Math.min(1,Number(progress)||0)));
  gl.drawArrays(gl.TRIANGLE_STRIP,0,4);
  if(gl.getError()!==gl.NO_ERROR)throw Error('GPU render error');
  ctx.save();ctx.globalAlpha=1;ctx.globalCompositeOperation='copy';ctx.drawImage(canvas,0,0,w,h);ctx.restore();
 }catch(e){failed=true;console.warn('GPU transition fallback',e);base.draw(ctx,previous,id,progress,w,h);}
}
root.ClipForgeTransitions=Object.freeze({...base,draw,gpuSupported:supported});
})(typeof window!=='undefined'?window:globalThis);
