(() => {
  'use strict';
  const PACK_KEY = 'clipforge.wedding.pack.v1';
  const EFFECT_LIMIT = 4;
  const clamp = (n, min=0, max=1) => Math.max(min, Math.min(max, Number(n)||0));
  const ease = t => { t=clamp(t); return t*t*(3-2*t); };
  const rgba = (r,g,b,a) => 'rgba('+r+','+g+','+b+','+clamp(a)+')';
  const EFFECT_TYPES = new Set(['warm-grade','golden-hour','golden-veil','candlelight','soft-glow','bloom','halation','vignette','film-grain','dust','bokeh','sparkles','petals','mist','light-leak','lens-flare','pastel','matte','shadow-lift','highlight-rolloff','skin-tone','soft-focus','edge-glow','color-wash','chromatic','rose-haze','velvet-black','silver-glow','prism','anamorphic','film-frame','lens-distortion','chroma-glow','soft-vignette','sun-rays','sparkle-trail','wedding-grain','warm-split-tone']);
  const TRANSITION_TYPES = new Set(['crossfade','black-fade','white-flash','warm-flash','film-burn','light-sweep','zoom-in','zoom-out','push-left','push-right','slide-up','slide-down','wipe-left','wipe-right','radial-iris','soft-blur','bokeh-dissolve','curtain','film-strip','petal-wipe','cross-zoom','spin-blur','vertical-wipe','diagonal-wipe','shutter','flash-zoom','lens-iris','film-gate','light-leak-wipe','soft-luma']);
  const emptyPack = Object.freeze({schemaVersion:1,packId:'builtin-wedding-fx',version:'0.0.1',effects:[],transitions:[],titles:[],outros:[]});

  function validatePack(pack) {
    if (!pack || pack.schemaVersion!==1 || pack.packId!=='wedding-cinema-pro-v1') throw new Error('ملف الحزمة غير معروف أو غير متوافق.');
    ['effects','transitions','titles','outros'].forEach(k=>{if(!Array.isArray(pack[k]))throw new Error('بنية مكتبة المؤثرات غير صالحة.');});
    if(pack.effects.length<250||pack.transitions.length<180||pack.outros.length<6)throw new Error('الحزمة ناقصة؛ لم يتم تثبيتها.');
    const ids=new Set();
    pack.effects.forEach(e=>{
      if(!e||typeof e.id!=='string'||typeof e.name!=='string'||!EFFECT_TYPES.has(e.type)||!Number.isFinite(Number(e.intensity))||Number(e.intensity)<0||Number(e.intensity)>1)throw new Error('يوجد مؤثر غير صالح داخل الحزمة.');
      if(ids.has(e.id))throw new Error('معرّفات المؤثرات مكررة.');ids.add(e.id);
    });
    ids.clear();
    pack.transitions.forEach(t=>{
      if(!t||typeof t.id!=='string'||typeof t.name!=='string'||!TRANSITION_TYPES.has(t.type)||!Number.isFinite(Number(t.duration))||Number(t.duration)<.2||Number(t.duration)>1.2)throw new Error('يوجد انتقال غير صالح داخل الحزمة.');
      if(ids.has(t.id))throw new Error('معرّفات الانتقالات مكررة.');ids.add(t.id);
    });
    const outroStyles=['gold','black','ivory','rose','credits','particles','curtain','bokeh','dissolve','silver','vignette','spotlight'];
    pack.outros.forEach(o=>{if(!o||typeof o.id!=='string'||typeof o.name!=='string'||!outroStyles.includes(o.style))throw new Error('الحزمة تحتوي على خاتمة غير سينمائية أو غير صالحة.');});
    return Object.freeze(pack);
  }
  function getPack(){try{const raw=localStorage.getItem(PACK_KEY);return raw?validatePack(JSON.parse(raw)):emptyPack;}catch(_){return emptyPack;}}
  function installPack(pack){const valid=validatePack(pack),raw=JSON.stringify(valid);if(raw.length>700000)throw new Error('حجم الحزمة أكبر من الحد المسموح.');localStorage.setItem(PACK_KEY,raw);return valid;}
  async function downloadPack(onStatus){
    const url='https://raw.githubusercontent.com/diyardirbas12-source/Manga-video/clipforge-ai-studio/clipforge-ai-studio/packs/wedding-cinema-pro-v1.json';
    if(typeof fetch!=='function')throw new Error('التنزيل غير مدعوم في بيئة التشغيل الحالية.');
    if(onStatus)onStatus('جار الاتصال بمستودع الحزم...');
    const response=await fetch(url,{cache:'no-store',credentials:'omit',redirect:'error'});
    if(!response.ok)throw new Error('تعذر تنزيل الحزمة (HTTP '+response.status+').');
    const pack=await response.json();if(onStatus)onStatus('جار فحص سلامة الحزمة...');
    const valid=installPack(pack);
    return {effects:valid.effects.length,transitions:valid.transitions.length,titles:valid.titles.length,outros:valid.outros.length};
  }
  function selected(pack,ids){const wanted=new Set(Array.isArray(ids)?ids.slice(0,EFFECT_LIMIT):[]);return pack.effects.filter(e=>wanted.has(e.id));}
  function radial(ctx,w,h,x,y,r,color,a){
    const g=ctx.createRadialGradient(x,y,Math.max(0,r*.02),x,y,r);
    g.addColorStop(0,rgba(color[0],color[1],color[2],a));g.addColorStop(.5,rgba(color[0],color[1],color[2],a*.45));g.addColorStop(1,rgba(color[0],color[1],color[2],0));
    ctx.fillStyle=g;ctx.fillRect(0,0,w,h);
  }
  function drawEffects(ctx,w,h,pack,ids,progress,index,frameTime){
    const active=selected(pack,ids);if(!active.length)return;const t=Math.max(0,Number(frameTime)||0);
    active.forEach(effect=>{
      const k=clamp(effect.intensity),phase=t*(.45+(Number(effect.level)||4)*.025)+index*.71;ctx.save();
      switch(effect.type){
        case 'warm-grade':case 'golden-hour':case 'golden-veil':case 'candlelight':{
          ctx.globalCompositeOperation='soft-light';ctx.fillStyle=rgba(255,174,88,k*.20);ctx.fillRect(0,0,w,h);
          const g=ctx.createLinearGradient(0,0,w,h);g.addColorStop(0,rgba(255,220,165,k*.17));g.addColorStop(.52,rgba(245,165,100,k*.04));g.addColorStop(1,rgba(112,53,35,k*.16));ctx.fillStyle=g;ctx.fillRect(0,0,w,h);
          if(effect.type==='candlelight')radial(ctx,w,h,w*(.78+.04*Math.sin(phase)),h*.18,Math.max(w,h)*.42,[255,194,112],k*.26);break;
        }
        case 'soft-glow':case 'bloom':case 'halation':case 'silver-glow':
          ctx.globalCompositeOperation='screen';radial(ctx,w,h,w*.5,h*.45,Math.max(w,h)*(.66+k*.15),effect.type==='silver-glow'?[210,224,255]:[255,226,185],k*(effect.type==='halation'?.24:.19));
          if(effect.type==='halation')radial(ctx,w,h,w*.5,h*.5,Math.max(w,h)*.8,[255,130,92],k*.09);break;
        case 'vignette':case 'velvet-black':{
          const g=ctx.createRadialGradient(w*.5,h*.46,Math.min(w,h)*.12,w*.5,h*.5,Math.max(w,h)*.66);g.addColorStop(.28,'rgba(0,0,0,0)');g.addColorStop(.72,rgba(8,4,12,k*.18));g.addColorStop(1,rgba(0,0,0,k*.62));ctx.fillStyle=g;ctx.fillRect(0,0,w,h);break;
        }
        case 'film-grain':
          ctx.globalAlpha=k*.20;ctx.fillStyle='#fff';for(let n=0;n<115;n++){const x=((n*157+index*83+Math.floor(t*23)*41)%997)/997*w;const y=((n*311+index*47+Math.floor(t*19)*17)%991)/991*h;const s=1+(n%3);ctx.fillRect(x,y,s,s);}break;
        case 'dust':
          ctx.globalCompositeOperation='screen';ctx.fillStyle='rgba(255,232,193,.8)';for(let n=0;n<26;n++){const x=((n*137+index*79)%997)/997*w;const y=((n*193+t*13+n*7)%991)/991*h;const r=1+(n%3)*k*1.3;ctx.globalAlpha=k*(.17+.12*Math.sin(phase+n));ctx.beginPath();ctx.arc(x,y,r,0,Math.PI*2);ctx.fill();}break;
        case 'bokeh':case 'rose-haze':
          ctx.globalCompositeOperation='screen';for(let n=0;n<11;n++){const x=((n*173+index*97)%997)/997*w;const y=((n*239+t*4)%991)/991*h;const r=(8+(n%5)*8)*k+3;radial(ctx,w,h,x,y,r,effect.type==='rose-haze'?[255,150,178]:[255,226,184],k*.20);}break;
        case 'sparkles':
          ctx.globalCompositeOperation='screen';ctx.strokeStyle=rgba(255,241,207,k*.66);ctx.lineWidth=Math.max(1,w*.0014);
          for(let n=0;n<7;n++){const x=((n*151+index*61)%997)/997*w;const y=((n*227+t*8)%991)/991*h;const pulse=.45+.55*Math.sin(phase+n*1.7);const r=(5+(n%4)*4)*k*pulse;ctx.globalAlpha=pulse*k*.65;ctx.beginPath();ctx.moveTo(x-r*2,y);ctx.lineTo(x+r*2,y);ctx.moveTo(x,y-r*2);ctx.lineTo(x,y+r*2);ctx.stroke();}break;
        case 'petals':
          ctx.globalCompositeOperation='screen';ctx.fillStyle=rgba(246,192,198,k*.52);for(let n=0;n<13;n++){const x=((n*113+index*47+t*(9+n%3))%997)/997*w;const y=((n*197+t*(12+n%4))%1100)/1100*h;ctx.save();ctx.translate(x,y);ctx.rotate(Math.sin(phase+n)*.8);ctx.beginPath();ctx.ellipse(0,0,3+k*4,7+k*7,0,0,Math.PI*2);ctx.fill();ctx.restore();}break;
        case 'mist':
          ctx.globalCompositeOperation='screen';for(let n=0;n<3;n++){const y=h*(.56+n*.16)+Math.sin(phase+n)*h*.025;const g=ctx.createLinearGradient(0,y-h*.09,0,y+h*.09);g.addColorStop(0,'rgba(255,255,255,0)');g.addColorStop(.5,rgba(255,239,225,k*.08));g.addColorStop(1,'rgba(255,255,255,0)');ctx.fillStyle=g;ctx.fillRect(0,y-h*.1,w,h*.2);}break;
        case 'light-leak':case 'lens-flare':case 'edge-glow':case 'color-wash':
          ctx.globalCompositeOperation='screen';
          if(effect.type==='light-leak'){const x=phase%2<1?-.2+phase%1*1.4:1.2-(phase%1)*1.4;const g=ctx.createLinearGradient(x*w,0,(x+.42)*w,h);g.addColorStop(0,'rgba(255,170,75,0)');g.addColorStop(.5,rgba(255,178,98,k*.22));g.addColorStop(1,'rgba(255,170,75,0)');ctx.fillStyle=g;ctx.fillRect(0,0,w,h);}
          else if(effect.type==='lens-flare'){radial(ctx,w,h,w*(.22+.56*(.5+.5*Math.sin(phase))),h*.27,Math.max(w,h)*.38,[255,225,172],k*.24);ctx.fillStyle=rgba(255,238,204,k*.18);ctx.fillRect(0,h*.27,w,Math.max(1,h*.002));}
          else if(effect.type==='edge-glow'){ctx.strokeStyle=rgba(255,218,156,k*.48);ctx.lineWidth=Math.max(2,w*.004);ctx.strokeRect(w*.012,h*.012,w*.976,h*.976);}
          else {const g=ctx.createLinearGradient(0,0,w,h);g.addColorStop(0,rgba(251,187,172,k*.15));g.addColorStop(1,rgba(242,211,162,k*.12));ctx.fillStyle=g;ctx.fillRect(0,0,w,h);}break;
        case 'prism':{
          ctx.globalCompositeOperation='screen';for(let n=0;n<6;n++){const x=w*(n/6)+Math.sin(phase+n)*w*.025;const g=ctx.createLinearGradient(x,0,x+w*.12,h);g.addColorStop(0,'rgba(255,255,255,0)');g.addColorStop(.5,rgba([255,90,120,255,110,190][n],[90,190,220,210,160,225][n],[150,255,160,240,255,245][n],k*.11));g.addColorStop(1,'rgba(255,255,255,0)');ctx.fillStyle=g;ctx.fillRect(x,0,w*.12,h);}break;
        }
        case 'anamorphic':{
          ctx.globalCompositeOperation='screen';const x=w*(.5+.18*Math.sin(phase));radial(ctx,w,h,x,h*.43,Math.max(w,h)*.28,[255,224,174],k*.18);const g=ctx.createLinearGradient(0,0,w,0);g.addColorStop(0,'rgba(255,255,255,0)');g.addColorStop(.5,rgba(255,226,179,k*.35));g.addColorStop(1,'rgba(255,255,255,0)');ctx.fillStyle=g;ctx.fillRect(0,h*.43,w,Math.max(1,h*.003));break;
        }
        case 'film-frame':{
          ctx.fillStyle=rgba(8,7,9,k*.32);ctx.fillRect(0,0,w,h*.045);ctx.fillRect(0,h*.955,w,h*.045);ctx.fillStyle=rgba(240,222,190,k*.28);for(let n=0;n<12;n++){const x=(n+.5)*w/12;ctx.fillRect(x,h*.012,w*.018,h*.02);ctx.fillRect(x,h*.968,w*.018,h*.02);}break;
        }
        case 'lens-distortion':{
          const g=ctx.createRadialGradient(w*.5,h*.5,Math.min(w,h)*.2,w*.5,h*.5,Math.max(w,h)*.7);g.addColorStop(0,'rgba(255,255,255,0)');g.addColorStop(.72,rgba(255,232,198,k*.035));g.addColorStop(1,rgba(12,9,16,k*.22));ctx.fillStyle=g;ctx.fillRect(0,0,w,h);break;
        }
        case 'chroma-glow':{
          ctx.globalCompositeOperation='screen';radial(ctx,w,h,w*.24,h*.35,Math.max(w,h)*.36,[255,115,157],k*.13);radial(ctx,w,h,w*.76,h*.63,Math.max(w,h)*.34,[115,194,255],k*.12);break;
        }
        case 'soft-vignette':{
          const g=ctx.createRadialGradient(w*.5,h*.5,Math.min(w,h)*.25,w*.5,h*.5,Math.max(w,h)*.72);g.addColorStop(.4,'rgba(0,0,0,0)');g.addColorStop(1,rgba(28,16,24,k*.28));ctx.fillStyle=g;ctx.fillRect(0,0,w,h);break;
        }
        case 'sun-rays':{
          ctx.globalCompositeOperation='screen';const sx=w*.72,sy=h*.12;ctx.strokeStyle=rgba(255,220,164,k*.12);ctx.lineWidth=Math.max(2,w*.002);for(let n=0;n<9;n++){const a=(n/9-.5)*1.25;ctx.beginPath();ctx.moveTo(sx,sy);ctx.lineTo(sx+Math.sin(a)*w*.8,sy+Math.cos(a)*h*.9);ctx.stroke();}radial(ctx,w,h,sx,sy,Math.max(w,h)*.22,[255,220,165],k*.14);break;
        }
        case 'sparkle-trail':{
          ctx.globalCompositeOperation='screen';ctx.strokeStyle=rgba(255,232,185,k*.35);ctx.lineWidth=Math.max(1,w*.0015);ctx.beginPath();for(let n=0;n<8;n++){const x=((n*137+t*22)%997)/997*w,y=((n*193+t*13)%991)/991*h;if(n===0)ctx.moveTo(x,y);else ctx.lineTo(x,y);}ctx.stroke();for(let n=0;n<12;n++){const x=((n*113+t*18)%997)/997*w,y=((n*179+t*9)%991)/991*h;ctx.fillStyle=rgba(255,238,205,k*.42);ctx.fillRect(x,y,2+k*2,2+k*2);}break;
        }
        case 'wedding-grain':{
          ctx.globalAlpha=k*.16;ctx.fillStyle='#fff';for(let n=0;n<180;n++){const x=((n*97+index*61+Math.floor(t*17)*31)%997)/997*w,y=((n*211+index*23+Math.floor(t*11)*19)%991)/991*h;ctx.fillRect(x,y,1+(n%2),1+(n%2));}break;
        }
        case 'warm-split-tone':{
          ctx.globalCompositeOperation='soft-light';const g=ctx.createLinearGradient(0,0,0,h);g.addColorStop(0,rgba(255,186,128,k*.22));g.addColorStop(.52,rgba(246,196,157,k*.06));g.addColorStop(1,rgba(92,112,154,k*.18));ctx.fillStyle=g;ctx.fillRect(0,0,w,h);break;
        }
        case 'pastel':case 'matte':case 'shadow-lift':case 'highlight-rolloff':case 'skin-tone':case 'soft-focus':case 'chromatic':
          if(effect.type==='pastel'){ctx.globalCompositeOperation='screen';ctx.fillStyle=rgba(255,229,224,k*.13);ctx.fillRect(0,0,w,h);}
          if(effect.type==='matte'){ctx.globalCompositeOperation='soft-light';ctx.fillStyle=rgba(224,195,166,k*.12);ctx.fillRect(0,0,w,h);}
          if(effect.type==='shadow-lift'){ctx.globalCompositeOperation='screen';ctx.fillStyle=rgba(132,105,82,k*.10);ctx.fillRect(0,h*.48,w,h*.52);}
          if(effect.type==='highlight-rolloff'){ctx.globalCompositeOperation='multiply';const g=ctx.createLinearGradient(0,0,0,h*.55);g.addColorStop(0,rgba(255,255,255,k*.07));g.addColorStop(1,'rgba(255,255,255,0)');ctx.fillStyle=g;ctx.fillRect(0,0,w,h*.6);}
          if(effect.type==='skin-tone'){ctx.globalCompositeOperation='soft-light';ctx.fillStyle=rgba(235,166,135,k*.12);ctx.fillRect(0,0,w,h);}
          if(effect.type==='soft-focus'){ctx.globalCompositeOperation='screen';radial(ctx,w,h,w*.5,h*.42,Math.max(w,h)*.75,[255,241,228],k*.10);}
          if(effect.type==='chromatic'){ctx.globalAlpha=k*.10;ctx.fillStyle='#f33';ctx.fillRect(0,0,Math.max(2,w*.003),h);ctx.fillStyle='#39f';ctx.fillRect(w-Math.max(2,w*.003),0,Math.max(2,w*.003),h);}break;
      }
      ctx.restore();
    });
  }
  function drawTransition(ctx,previous,transition,progress,w,h){
    if(!previous||!transition)return;const p=ease(progress),alpha=1-p,type=transition.type;ctx.save();
    if(type==='vertical-wipe'){
      ctx.beginPath();ctx.rect(0,0,w,h*(1-p));ctx.clip();ctx.drawImage(previous,0,0,w,h);
    }else if(type==='diagonal-wipe'){
      ctx.beginPath();ctx.moveTo(0,0);ctx.lineTo(w*(1-p),0);ctx.lineTo(w*(1-p)-h*.7,h);ctx.lineTo(0,h);ctx.closePath();ctx.clip();ctx.drawImage(previous,0,0,w,h);
    }else if(type==='shutter'){
      for(let n=0;n<8;n++){const y=n*h/8;ctx.save();ctx.beginPath();ctx.rect(0,y,w,h/8*(1-p));ctx.clip();ctx.drawImage(previous,0,0,w,h);ctx.restore();}
    }else if(type==='cross-zoom'||type==='flash-zoom'){
      const scale=1+.22*p;ctx.globalAlpha=alpha;ctx.translate(w/2,h/2);ctx.scale(scale,scale);ctx.drawImage(previous,-w/2,-h/2,w,h);
    }else if(type==='spin-blur'){
      ctx.globalAlpha=alpha;ctx.translate(w/2,h/2);ctx.rotate((1-p)*.12);ctx.scale(1+.12*(1-p),1+.12*(1-p));ctx.drawImage(previous,-w/2,-h/2,w,h);
    }else if(type==='lens-iris'){
      ctx.beginPath();ctx.arc(w/2,h/2,Math.max(w,h)*(.76*(1-p)),0,Math.PI*2);ctx.clip();ctx.drawImage(previous,0,0,w,h);
    }else if(type==='film-gate'){
      ctx.globalAlpha=alpha;ctx.drawImage(previous,0,0,w,h);ctx.fillStyle='rgba(0,0,0,.38)';ctx.fillRect(0,0,w,h*.06);ctx.fillRect(0,h*.94,w,h*.06);
    }else if(type==='light-leak-wipe'){
      ctx.globalAlpha=alpha;ctx.drawImage(previous,0,0,w,h);const gx=(p*1.5-.25)*w,g=ctx.createLinearGradient(gx-w*.25,0,gx+w*.25,h);g.addColorStop(0,'rgba(255,255,255,0)');g.addColorStop(.5,rgba(255,199,130,(1-p)*.38));g.addColorStop(1,'rgba(255,255,255,0)');ctx.globalCompositeOperation='screen';ctx.fillStyle=g;ctx.fillRect(0,0,w,h);
    }else if(type==='soft-luma'){
      ctx.globalAlpha=alpha;ctx.drawImage(previous,0,0,w,h);const g=ctx.createLinearGradient(0,0,w,0);g.addColorStop(0,'rgba(255,255,255,0)');g.addColorStop(p,rgba(255,255,255,(1-p)*.22));g.addColorStop(1,'rgba(255,255,255,0)');ctx.fillStyle=g;ctx.fillRect(0,0,w,h);
    }else if(type==='wipe-left'||type==='wipe-right'||type==='slide-up'||type==='slide-down'){
      ctx.beginPath();if(type==='wipe-left')ctx.rect(0,0,w*(1-p),h);else if(type==='wipe-right')ctx.rect(w*p,0,w*(1-p),h);else if(type==='slide-up')ctx.rect(0,0,w,h*(1-p));else ctx.rect(0,h*p,w,h*(1-p));ctx.clip();ctx.drawImage(previous,0,0,w,h);
    }else if(type==='push-left'||type==='push-right'){const x=(type==='push-left'?-1:1)*p*w;ctx.drawImage(previous,x,0,w,h);}
    else if(type==='zoom-in'||type==='zoom-out'){const scale=type==='zoom-in'?1+.16*p:1.16-.16*p;ctx.globalAlpha=alpha;ctx.translate(w/2,h/2);ctx.scale(scale,scale);ctx.drawImage(previous,-w/2,-h/2,w,h);}
    else if(type==='radial-iris'){ctx.beginPath();ctx.arc(w/2,h/2,Math.max(w,h)*(.72*(1-p)),0,Math.PI*2);ctx.clip();ctx.drawImage(previous,0,0,w,h);}
    else if(type==='soft-blur'){ctx.globalAlpha=alpha;ctx.filter='blur('+Math.max(0,18*(1-p))+'px)';ctx.drawImage(previous,0,0,w,h);}
    else {ctx.globalAlpha=alpha;ctx.drawImage(previous,0,0,w,h);}ctx.restore();
    ctx.save();
    if(type==='white-flash'||type==='warm-flash'||type==='flash-zoom'){const peak=Math.max(0,1-Math.abs(p-.42)*2.1)*.52;ctx.fillStyle=type==='white-flash'?rgba(255,255,255,peak):rgba(255,213,154,peak);ctx.fillRect(0,0,w,h);}
    else if(type==='film-burn'||type==='light-sweep'||type==='curtain'||type==='film-strip'||type==='petal-wipe'){
      const x=(p*1.5-.25)*w,g=ctx.createLinearGradient(x-w*.25,0,x+w*.25,h);g.addColorStop(0,'rgba(255,255,255,0)');g.addColorStop(.48,rgba(255,205,136,(1-p)*.28));g.addColorStop(.56,rgba(255,245,220,(1-p)*.16));g.addColorStop(1,'rgba(255,255,255,0)');ctx.globalCompositeOperation='screen';ctx.fillStyle=g;ctx.fillRect(0,0,w,h);if(type==='film-strip'){ctx.fillStyle='rgba(0,0,0,.4)';ctx.fillRect(0,0,w,h*.035);ctx.fillRect(0,h*.965,w,h*.035);}
    }else if(type==='black-fade'){const a=p<.5?p*1.5:(1-p)*1.5;ctx.fillStyle=rgba(0,0,0,a*.48);ctx.fillRect(0,0,w,h);}
    else if(type==='bokeh-dissolve'){ctx.globalCompositeOperation='screen';for(let n=0;n<18;n++){const x=((n*139+p*211)%997)/997*w,y=((n*251+p*157)%991)/991*h,r=(5+(n%6)*5)*(1-p);radial(ctx,w,h,x,y,r,[255,224,183],.25*(1-p));}}
    ctx.restore();
  }
  function drawTitle(ctx,w,h,title,style,progress){
    if(!title||!style)return;const p=clamp(progress),opacity=Math.min(1,p*5,(1-p)*3.2);ctx.save();ctx.globalAlpha=Math.max(0,opacity);ctx.textAlign='center';ctx.direction='rtl';ctx.textBaseline='middle';
    const y=h*.78+(1-ease(p))*h*.035;ctx.shadowColor='rgba(0,0,0,.7)';ctx.shadowBlur=Math.max(8,w*.014);ctx.fillStyle=style.color||'#fff1d2';ctx.font='600 '+Math.round(w*.052)+'px '+(style.font||'Georgia')+',serif';ctx.fillText(String(title).slice(0,48),w*.5,y);ctx.shadowBlur=0;ctx.fillStyle='rgba(255,224,170,.92)';ctx.fillRect(w*.34,y+h*.044,w*.32,Math.max(1,h*.0017));ctx.restore();
  }
  function drawOutro(ctx,w,h,title,outro,progress,time){
    if(!outro)return;const p=clamp(progress),alpha=Math.min(ease(p/.22),ease((1-p)/.2));ctx.save();ctx.globalAlpha=alpha;ctx.fillStyle='rgba(8,7,10,.88)';ctx.fillRect(0,0,w,h);
    const gold=['gold','particles','curtain','credits','spotlight'].includes(outro.style),tint=outro.style==='rose'?'rgba(181,104,121,.34)':outro.style==='silver'?'rgba(184,198,219,.32)':gold?'rgba(183,139,70,.30)':'rgba(224,211,188,.18)';
    const bg=ctx.createRadialGradient(w*.5,h*.48,0,w*.5,h*.5,Math.max(w,h)*.72);bg.addColorStop(0,tint);bg.addColorStop(1,'rgba(0,0,0,0)');ctx.fillStyle=bg;ctx.fillRect(0,0,w,h);
    if(['particles','curtain','spotlight'].includes(outro.style)){ctx.globalCompositeOperation='screen';for(let n=0;n<34;n++){const x=((n*83+time*11)%997)/997*w,y=((n*127+time*7)%991)/991*h;ctx.fillStyle=rgba(245,210,151,.45*alpha);ctx.beginPath();ctx.arc(x,y,1+(n%4)*1.1,0,Math.PI*2);ctx.fill();}}
    ctx.globalAlpha=alpha*clamp((p-.12)*5);ctx.textAlign='center';ctx.direction='rtl';ctx.textBaseline='middle';ctx.fillStyle=outro.style==='silver'?'#e1e8f4':outro.style==='rose'?'#f0cbd2':'#f3d9a1';ctx.shadowColor='rgba(240,198,117,.32)';ctx.shadowBlur=w*.028;ctx.font='600 '+Math.round(w*.047)+'px Georgia,serif';ctx.fillText(String(title||'بداية حكاية لا تنتهي').slice(0,48),w/2,h*.49);ctx.shadowBlur=0;ctx.fillStyle='rgba(245,220,174,.85)';ctx.fillRect(w*.39,h*.55,w*.22,Math.max(1,h*.0014));ctx.font='400 '+Math.round(w*.016)+'px Arial,sans-serif';ctx.fillStyle='rgba(255,244,226,.78)';ctx.fillText('قصة حب • ذكرى تدوم',w/2,h*.595);ctx.restore();
  }
  const CATEGORY_LABELS = Object.freeze({
    'warm-grade':'تدرج ذهبي','golden-hour':'ضوء الغروب','golden-veil':'ستارة ذهبية','candlelight':'ضوء الشموع',
    'soft-glow':'توهج ناعم','bloom':'انتشار الضوء','halation':'هالة الفيلم','vignette':'تظليل سينمائي',
    'film-grain':'حبيبات الفيلم','dust':'غبار ضوئي','bokeh':'بوكيه','sparkles':'بريق','petals':'بتلات',
    'mist':'ضباب','light-leak':'تسرب ضوئي','lens-flare':'وهج العدسة','pastel':'ألوان باستيل','matte':'ملمس مطفي',
    'shadow-lift':'رفع الظلال','highlight-rolloff':'تنعيم الإضاءات','skin-tone':'ألوان البشرة','soft-focus':'تركيز ناعم',
    'edge-glow':'توهج الحواف','color-wash':'غسل لوني','chromatic':'انحراف لوني','rose-haze':'ضباب وردي',
    'velvet-black':'سواد مخملي','silver-glow':'توهج فضي','prism':'انكسار منشوري','anamorphic':'وهج أنامورفي',
    'film-frame':'إطار فيلم','lens-distortion':'تشوه العدسة','chroma-glow':'توهج طيفي','soft-vignette':'تظليل ناعم',
    'sun-rays':'أشعة الشمس','sparkle-trail':'مسار البريق','wedding-grain':'تحبب سينمائي','warm-split-tone':'تقسيم لوني دافئ'
  });
  function renderEffectCards(pack,selectedIds,search){
    const q=String(search||'').trim().toLowerCase();
    return pack.effects.filter(e=>!q||(e.name+' '+e.type+' '+(CATEGORY_LABELS[e.type]||'')).toLowerCase().includes(q)).map(e=>{
      const on=selectedIds.includes(e.id);
      const category=CATEGORY_LABELS[e.type]||'مؤثر سينمائي';
      return '<button type="button" class="wfx-effect '+(on?'is-selected':'')+'" data-wfx-effect="'+e.id+'" aria-pressed="'+on+'"><strong>'+String(e.name).replace(/[&<>"]/g,'')+'</strong><small>'+category+' · المستوى '+Number(e.level||1)+'/10</small></button>';
    }).join('');
  }
  window.ClipForgeWeddingFX=Object.freeze({PACK_KEY,EFFECT_LIMIT,getPack,validatePack,installPack,downloadPack,selected,drawEffects,drawTransition,drawTitle,drawOutro,renderEffectCards});
})();
