const test=require('node:test');const assert=require('node:assert/strict');
const fs=require('node:fs');const vm=require('node:vm');
const source=fs.readFileSync(require('node:path').join(__dirname,'../packs/scene-intelligence.js'),'utf8');
const sandbox={window:{}};vm.runInNewContext(source,sandbox);
function frame(kind){
 const w=48,h=32,data=new Uint8ClampedArray(w*h*4);
 for(let i=0;i<w*h;i++){let c=kind==='green'?[65,145,55]:kind==='mono'?[90,90,90]:kind==='warm'?[190,112,55]:[220,220,220];data.set([...c,255],i*4);}
 return {data,width:w,height:h};
}
test('scene intelligence detects garden-like green scenes',()=>{const f=frame('green');assert.equal(sandbox.window.ClipForgeSceneIntelligence.analyze(f,f.width,f.height).type,'outdoor');});
test('scene intelligence detects monochrome archival scenes',()=>{const f=frame('mono');assert.equal(sandbox.window.ClipForgeSceneIntelligence.analyze(f,f.width,f.height).type,'archive');});
test('scene intelligence emits interpretable tags and bounded confidence',()=>{const f=frame('warm');const r=sandbox.window.ClipForgeSceneIntelligence.analyze(f,f.width,f.height,{face:true});assert.ok(r.tags.includes('وجوه مرصودة'));assert.ok(r.confidence>=0&&r.confidence<=1);});
test('empty frames fail safely',()=>{assert.equal(sandbox.window.ClipForgeSceneIntelligence.analyze(null,0,0).type,'unknown');});