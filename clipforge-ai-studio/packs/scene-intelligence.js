(() => {
  'use strict';
  const clamp=(v,a=0,b=1)=>Math.max(a,Math.min(b,v));
  function analyze(imageData,width,height,meta={}) {
    const d=imageData?.data||imageData;
    if(!d||d.length<width*height*4) return {type:'unknown',label:'غير مصنّف',tags:[],confidence:0,sequence:99,features:{}};
    let green=0,white=0,warm=0,gray=0,skin=0,bright=0,dark=0,n=0;
    const step=Math.max(1,Math.floor(Math.sqrt(width*height/1800)));
    for(let y=0;y<height;y+=step) for(let x=0;x<width;x+=step){
      const i=(y*width+x)*4,r=d[i],g=d[i+1],b=d[i+2];
      const max=Math.max(r,g,b),min=Math.min(r,g,b),sat=max?((max-min)/max):0;
      const lum=.2126*r+.7152*g+.0722*b;
      if(g>r*1.08&&g>b*1.08&&g>48)green++;
      if(lum>190&&sat<.22)white++;
      if(r>g*1.10&&g>b*1.10&&r>90)warm++;
      if(sat<.10)gray++;
      if(r>75&&r>g*1.08&&g>b*1.03&&r<245&&g<220)skin++;
      if(lum>205)bright++; if(lum<35)dark++; n++;
    }
    const f={green:green/n,white:white/n,warm:warm/n,gray:gray/n,skin:skin/n,bright:bright/n,dark:dark/n};
    const tags=[];
    if(f.green>.12)tags.push('مساحة خارجية وخضرة');
    if(f.white>.12)tags.push('ملابس أو عناصر بيضاء بارزة');
    if(f.warm>.18)tags.push('إضاءة دافئة');
    if(f.gray>.72)tags.push('أبيض وأسود / أرشيف');
    if(meta.face)tags.push('وجوه مرصودة');
    if(meta.wide)tags.push('تكوين واسع');
    let type='general',label='مشهد عام',sequence=20,confidence=.48;
    if(f.gray>.72){type='archive';label='لقطة أرشيفية أحادية اللون';sequence=30;confidence=clamp(f.gray);}
    else if(f.green>.12){type='outdoor';label='مشهد خارجي / حديقة';sequence=10;confidence=clamp(.45+f.green);}
    else if(meta.wide&&f.skin<.05){type='venue';label='لقطة مكان واسعة / قاعة محتملة';sequence=40;confidence=.58;}
    else if(meta.face||f.skin>.045){type='portrait';label='لقطة أشخاص / بورتريه';sequence=20;confidence=clamp(.48+f.skin*2);}
    else if(f.white>.12){type='bright-detail';label='تفاصيل فاتحة / ملابس بيضاء';sequence=22;confidence=clamp(.45+f.white);}
    else if(f.warm>.18){type='warm-interior';label='مشهد بإضاءة داخلية دافئة';sequence=35;confidence=clamp(.42+f.warm);}
    return {type,label,tags,confidence,sequence,features:Object.fromEntries(Object.entries(f).map(([k,v])=>[k,Math.round(v*1000)/1000]))};
  }
  function compare(a,b){return (Number(a?.sequence)||99)-(Number(b?.sequence)||99);}
  window.ClipForgeSceneIntelligence=Object.freeze({analyze,compare,version:'1.0.0'});
})();