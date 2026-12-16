#!/usr/bin/env python3
from pathlib import Path
import sys

repo = Path(__file__).resolve().parents[2]
root = Path(sys.argv[1]) if len(sys.argv) > 1 else repo / "ClipForge_AI_Android"
www = root / "app/src/main/assets/www"
app = www / "app.js"
html = www / "index.html"
css = www / "styles.css"
manifest = root / "app/src/main/AndroidManifest.xml"
engine_src = repo / "clipforge-ai-studio/packs/wedding-fx-engine.js"
engine_dst = www / "wedding-fx-engine.js"

for path in (app, html, css, manifest, engine_src):
    if not path.is_file():
        raise SystemExit("Required Wedding FX input is missing: " + str(path))

engine_dst.write_text(engine_src.read_text(encoding="utf-8"), encoding="utf-8")
page = html.read_text(encoding="utf-8")

preview_old = '<div class="timeline-preview-screen"><video id="timelinePreview" controls playsinline preload="metadata"></video></div>'
preview_new = '<div class="timeline-preview-screen"><video id="timelinePreview" controls playsinline preload="metadata"></video><canvas id="weddingFxPreview" class="wedding-fx-preview" aria-label="معاينة مؤثرات قالب الأعراس"></canvas></div>'
if preview_old not in page:
    raise SystemExit("Timeline preview insertion point not found")
page = page.replace(preview_old, preview_new, 1)

panel_marker = '      <section class="panel settings-panel">'
panel = """      <section class="panel wedding-fx-panel" id="weddingFxPanel" hidden>
        <div class="section-heading">
          <div><span class="step">WEDDING FX</span><h2>استوديو مؤثرات الأعراس</h2></div>
          <span class="muted" id="wfxPackCount">الحزمة غير مثبتة</span>
        </div>
        <p class="wfx-description">معالجة لونية وإضاءة وملمس سينمائي وانتقالات قابلة للمعاينة. يمكنك دمج حتى أربعة مؤثرات في اللقطة الواحدة.</p>
        <div class="wfx-download-row">
          <div><b>Wedding Cinema Pro</b><small id="wfxPackStatus">516 خياراً: مؤثرات وانتقالات وعناوين وخواتيم سينمائية.</small></div>
          <button type="button" class="wfx-download-button" id="wfxDownloadPack">تنزيل الحزمة</button>
        </div>
        <div class="wfx-select-grid">
          <label><span>نمط عنوان البداية</span><select id="wfxTitleStyle" disabled><option value="">نزّل الحزمة أولاً</option></select></label>
          <label><span>الخاتمة السينمائية</span><select id="wfxOutroStyle" disabled><option value="">نزّل الحزمة أولاً</option></select></label>
          <label><span>انتقال اللقطات</span><select id="wfxTransition" disabled><option value="">نزّل الحزمة أولاً</option></select></label>
        </div>
        <label class="wfx-search-label" for="wfxSearch">ابحث في المؤثرات</label>
        <input id="wfxSearch" class="wfx-search" type="search" placeholder="مثال: ذهبي، بوكيه، وهج، غبار..." disabled>
        <div class="wfx-selected-row"><b>المؤثرات المختارة</b><span id="wfxSelectedCount">0 / 4</span></div>
        <div id="wfxEffectsGrid" class="wfx-effects-grid"><p class="wfx-empty">نزّل الحزمة لفتح مكتبة المؤثرات.</p></div>
        <div class="wfx-disclaimer">تُحمّل الحزمة من المستودع إلى مساحة التطبيق المحلية. لا يتم إرسال فيديوهاتك أو مشاريعك أو ملفاتك الشخصية إلى الخادم.</div>
      </section>

"""
if panel_marker not in page:
    raise SystemExit("Wedding FX panel insertion point not found")
if 'id="weddingFxPanel"' not in page:
    page = page.replace(panel_marker, panel + panel_marker, 1)

script_marker = '  <script src="editor-core.js"></script>'
script_new = '  <script src="editor-core.js"></script>\n  <script src="wedding-fx-engine.js"></script>'
if script_marker not in page:
    raise SystemExit("Script insertion point not found")
if 'wedding-fx-engine.js' not in page:
    page = page.replace(script_marker, script_new, 1)
html.write_text(page, encoding="utf-8")

manifest_text = manifest.read_text(encoding="utf-8")
if 'android.permission.INTERNET' not in manifest_text:
    app_marker = '<application'
    if app_marker not in manifest_text:
        raise SystemExit("Manifest application marker not found")
    manifest_text = manifest_text.replace(app_marker, '    <uses-permission android:name="android.permission.INTERNET" />\n\n    ' + app_marker, 1)
manifest.write_text(manifest_text, encoding="utf-8")

# Permit INTERNET only for the fixed, user-initiated effects-pack fetch; keep all project media local.
validator = root / "scripts/validate-release.py"
validator_text = validator.read_text(encoding="utf-8")
old_network_check = """require(manifest.find("uses-permission[@android:name='android.permission.INTERNET']", {"android": ANDROID}) is None, "The local-first build must not request INTERNET")"""
new_network_check = """internet_permission = manifest.find("uses-permission[@android:name='android.permission.INTERNET']", {"android": ANDROID})
if internet_permission is not None:
    fx_engine = (WEB / "wedding-fx-engine.js").read_text(encoding="utf-8")
    fixed_pack_url = "https://raw.githubusercontent.com/diyardirbas12-source/Manga-video/clipforge-ai-studio/clipforge-ai-studio/packs/wedding-cinema-pro-v1.json"
    external_fetches = re.findall(r"fetch\\(\\s*([A-Za-z_$][\\w$]*)", fx_engine)
    require(fixed_pack_url in fx_engine and external_fetches == ["url"], "INTERNET must be limited to the fixed, user-initiated Wedding Cinema Pro pack download")
    require("credentials:'omit'" in fx_engine and "redirect:'error'" in fx_engine, "Wedding pack download must omit credentials and reject redirects")
    require("state.videos" not in fx_engine and "state.music" not in fx_engine, "Downloaded pack engine must not access project media")
"""
if old_network_check not in validator_text:
    raise SystemExit("Local-first INTERNET release check not found")
validator.write_text(validator_text.replace(old_network_check, new_network_check, 1), encoding="utf-8")

styles = css.read_text(encoding="utf-8")
styles += """

/* Wedding Cinema Pro FX panel */
.wedding-fx-panel { border-color: rgba(215,177,116,.26); }
.wfx-description,.wfx-disclaimer { color: var(--muted,#9295a5); font-size: .84rem; line-height: 1.65; }
.wfx-download-row { display:flex; align-items:center; justify-content:space-between; gap:12px; padding:14px; margin:12px 0 16px; border:1px solid rgba(220,184,126,.23); border-radius:16px; background:linear-gradient(125deg,rgba(161,117,65,.14),rgba(31,35,48,.65)); }
.wfx-download-row b,.wfx-download-row small { display:block; }
.wfx-download-row b { color:#f0d7a9; font-size:.95rem; }
.wfx-download-row small { margin-top:5px; color:var(--muted,#9295a5); font-size:.75rem; }
.wfx-download-button { border:1px solid rgba(226,193,137,.55); border-radius:12px; padding:10px 13px; color:#f3dfb9; background:rgba(143,102,51,.24); font:inherit; font-size:.82rem; font-weight:700; white-space:nowrap; }
.wfx-download-button:disabled { opacity:.55; }
.wfx-select-grid { display:grid; grid-template-columns:repeat(2,minmax(0,1fr)); gap:10px; margin:12px 0 16px; }
.wfx-select-grid label { display:grid; gap:7px; color:var(--muted,#9295a5); font-size:.78rem; }
.wfx-select-grid label:last-child { grid-column:1 / -1; }
.wfx-select-grid select,.wfx-search { min-width:0; width:100%; box-sizing:border-box; border:1px solid var(--line,#303344); border-radius:11px; background:#171a25; color:#f2eee7; padding:11px; font:inherit; font-size:.82rem; }
.wfx-search-label { display:block; margin-bottom:7px; color:var(--muted,#9295a5); font-size:.8rem; }
.wfx-selected-row { display:flex; align-items:center; justify-content:space-between; margin:14px 0 9px; font-size:.82rem; }
.wfx-selected-row span { color:#e4c48a; font-variant-numeric:tabular-nums; }
.wfx-effects-grid { display:grid; grid-template-columns:repeat(2,minmax(0,1fr)); gap:8px; max-height:430px; overflow:auto; padding:2px; }
.wfx-effect { min-width:0; display:flex; flex-direction:column; gap:5px; align-items:flex-start; text-align:right; border:1px solid var(--line,#303344); border-radius:12px; padding:10px; background:#171a25; color:#ece8e1; font:inherit; }
.wfx-effect strong { font-size:.78rem; line-height:1.35; }
.wfx-effect small { color:var(--muted,#9295a5); font-size:.68rem; }
.wfx-effect.is-selected { border-color:#c49b62; background:linear-gradient(135deg,rgba(173,129,69,.22),rgba(37,34,43,.96)); box-shadow:inset 0 0 0 1px rgba(205,166,107,.18); }
.wfx-empty { grid-column:1/-1; color:var(--muted,#9295a5); font-size:.8rem; text-align:center; padding:20px; }
.wfx-disclaimer { margin-top:13px; padding:11px; border-radius:11px; background:rgba(35,119,103,.08); }
.timeline-preview-screen { position:relative; overflow:hidden; }
.wedding-fx-preview { display:none; position:absolute; inset:0; width:100%; height:100%; object-fit:contain; pointer-events:none; }
.timeline-preview-screen.wfx-active video { opacity:.015; }
@media (max-width:390px) { .wfx-select-grid { grid-template-columns:1fr; } .wfx-select-grid label:last-child { grid-column:auto; } .wfx-download-row { align-items:flex-start; } }
"""
css.write_text(styles, encoding="utf-8")

js = app.read_text(encoding="utf-8")
state_old = "const state = { videos: [], music: null, template: 'cinematic', outputBlob: null, outputUrl: null, faceDetector: null, selected: [], suggestedTimeline: [], analysisReady: false, nativeExportInProgress: false, busy: false, cancelRequested: false, addingMedia: false, previewClipEnd: null, previewClipIndex: -1 };"
state_new = "const state = { videos: [], music: null, template: 'cinematic', outputBlob: null, outputUrl: null, faceDetector: null, selected: [], suggestedTimeline: [], analysisReady: false, nativeExportInProgress: false, busy: false, cancelRequested: false, addingMedia: false, previewClipEnd: null, previewClipIndex: -1, weddingFx: { selected: [], transitionId: 'crossfade-02', titleId: 'gold-serif', outroId: 'golden-fade', outroEnabled: true }, weddingFxPack: window.ClipForgeWeddingFX.getPack() };"
if state_old not in js:
    raise SystemExit("App state insertion point not found")
js = js.replace(state_old, state_new, 1)

# Restore the selected wedding styles with the ordinary local project settings.
settings_load_marker = "      if(templates[saved.template])state.template=saved.template;"
settings_load_new = settings_load_marker + "\n      if(saved.weddingFx&&typeof saved.weddingFx==='object')state.weddingFx={...state.weddingFx,...saved.weddingFx,selected:Array.isArray(saved.weddingFx.selected)?saved.weddingFx.selected.slice(0,4):[]};"
if settings_load_marker not in js:
    raise SystemExit("Project settings restore marker not found")
js = js.replace(settings_load_marker, settings_load_new, 1)

settings_save_marker = "introTitle:$('introTitle').checked,originalVolume:Number($('originalVolume').value),musicVolume:Number($('musicVolume').value),template:state.template"
if settings_save_marker not in js:
    raise SystemExit("Project settings save marker not found")
js = js.replace(settings_save_marker, "introTitle:$('introTitle').checked,originalVolume:Number($('originalVolume').value),musicVolume:Number($('musicVolume').value),template:state.template,weddingFx:state.weddingFx", 1)

snapshot_marker = "introTitle:$('introTitle').checked,template:state.template};"
if snapshot_marker not in js:
    raise SystemExit("Project snapshot settings marker not found")
js = js.replace(snapshot_marker, "introTitle:$('introTitle').checked,template:state.template,weddingFx:state.weddingFx};", 1)

restore_snapshot_marker = "if(templates[project.settings.template]){state.template=project.settings.template;$('templateGrid').querySelectorAll('.template-card').forEach(x=>x.classList.toggle('selected',x.dataset.template===state.template));}"
if restore_snapshot_marker not in js:
    raise SystemExit("Project snapshot restore marker not found")
js = js.replace(restore_snapshot_marker, restore_snapshot_marker + "\n        if(project.settings.weddingFx&&typeof project.settings.weddingFx==='object')state.weddingFx={...state.weddingFx,...project.settings.weddingFx,selected:Array.isArray(project.settings.weddingFx.selected)?project.settings.weddingFx.selected.slice(0,4):[]};", 1)

# Update the template panel when the wedding card is selected.
template_handler = "$('templateGrid').addEventListener('click',e=>{const b=e.target.closest('[data-template]');if(!b||!templates[b.dataset.template])return;state.template=b.dataset.template;$('templateGrid').querySelectorAll('.template-card').forEach(x=>x.classList.toggle('selected',x===b));saveProjectSettings();invalidateAnalysis();});"
template_replacement = "$('templateGrid').addEventListener('click',e=>{const b=e.target.closest('[data-template]');if(!b||!templates[b.dataset.template])return;state.template=b.dataset.template;$('templateGrid').querySelectorAll('.template-card').forEach(x=>x.classList.toggle('selected',x===b));saveProjectSettings();invalidateAnalysis();updateWeddingPanel();});"
if template_handler not in js:
    raise SystemExit("Template selection handler not found")
js = js.replace(template_handler, template_replacement, 1)

# Insert the download manager, selector population, effect picker, and project persistence.
ui_marker = "  $('videoDrop').addEventListener('dragover'"
ui_code = r"""
  const WeddingFX = window.ClipForgeWeddingFX;
  function updateWeddingPanel(){
    const active=state.template==='wedding',panel=$('weddingFxPanel'),screen=$('timelinePreview')?.closest('.timeline-preview-screen'),canvas=$('weddingFxPreview');
    if(panel)panel.hidden=!active;
    if(screen)screen.classList.toggle('wfx-active',active);
    if(canvas)canvas.style.display=active?'block':'none';
    renderWeddingFxControls();
  }
  function fillWeddingSelect(id,items,selectedId){
    const select=$(id);if(!select)return;
    const valid=items.some(x=>x.id===selectedId)?selectedId:(items[0]?.id||'');
    select.innerHTML=items.map(x=>'<option value="'+x.id+'">'+String(x.name).replace(/[&<>"]/g,'')+'</option>').join('');
    select.value=valid;select.disabled=!items.length;
  }
  function renderWeddingFxControls(){
    const pack=WeddingFX.getPack();state.weddingFxPack=pack;
    const ready=pack.effects.length>0;
    $('wfxPackCount').textContent=ready?(pack.effects.length+' مؤثر · '+pack.transitions.length+' انتقال'):'الحزمة غير مثبتة';
    $('wfxPackStatus').textContent=ready?'الحزمة مثبتة محلياً؛ تعمل المكتبة دون اتصال بعد التنزيل.':'516 خياراً جاهزاً للتنزيل: مؤثرات وانتقالات وعناوين وخواتيم سينمائية.';
    $('wfxDownloadPack').textContent=ready?'تحديث الحزمة':'تنزيل الحزمة';
    $('wfxDownloadPack').disabled=false;
    $('wfxSearch').disabled=!ready;
    fillWeddingSelect('wfxTitleStyle',pack.titles,state.weddingFx.titleId);
    fillWeddingSelect('wfxOutroStyle',pack.outros,state.weddingFx.outroId);
    fillWeddingSelect('wfxTransition',pack.transitions,state.weddingFx.transitionId);
    $('wfxTitleStyle').disabled=!ready;$('wfxOutroStyle').disabled=!ready;$('wfxTransition').disabled=!ready;
    $('wfxEffectsGrid').innerHTML=ready?WeddingFX.renderEffectCards(pack,state.weddingFx.selected,$('wfxSearch').value):'<p class="wfx-empty">نزّل الحزمة لفتح مكتبة المؤثرات.</p>';
    $('wfxSelectedCount').textContent=state.weddingFx.selected.length+' / '+WeddingFX.EFFECT_LIMIT;
  }
  async function downloadWeddingPack(){
    const button=$('wfxDownloadPack');button.disabled=true;
    try{
      const result=await WeddingFX.downloadPack(status=>{$('wfxPackStatus').textContent=status;});
      state.weddingFxPack=WeddingFX.getPack();
      renderWeddingFxControls();
      $('wfxPackStatus').textContent='تم التثبيت: '+result.effects+' مؤثراً و'+result.transitions+' انتقالاً و'+(result.titles.length+result.outros.length)+' نمط عنوان وختام.';
      toast('تم تنزيل حزمة الأعراس وحفظها محلياً.');
      saveProjectSettings();
    }catch(error){$('wfxPackStatus').textContent=error.message||'تعذر تنزيل الحزمة.';toast(error.message||'تعذر تنزيل الحزمة.');}
    finally{button.disabled=false;}
  }
  $('wfxDownloadPack').addEventListener('click',downloadWeddingPack);
  $('wfxSearch').addEventListener('input',renderWeddingFxControls);
  $('wfxEffectsGrid').addEventListener('click',e=>{
    const button=e.target.closest('[data-wfx-effect]');if(!button)return;
    const id=button.dataset.wfxEffect,items=state.weddingFx.selected.slice(),at=items.indexOf(id);
    if(at>=0)items.splice(at,1);
    else if(items.length<WeddingFX.EFFECT_LIMIT)items.push(id);
    else {toast('يمكن دمج أربعة مؤثرات كحد أقصى للحفاظ على سرعة المعاينة والتصدير.');return;}
    state.weddingFx.selected=items;renderWeddingFxControls();resetResult();saveProjectSettings();
  });
  [['wfxTitleStyle','titleId'],['wfxOutroStyle','outroId'],['wfxTransition','transitionId']].forEach(([id,key])=>{
    $(id).addEventListener('change',()=>{state.weddingFx[key]=$(id).value;resetResult();saveProjectSettings();});
  });
  updateWeddingPanel();

"""
if ui_marker not in js:
    raise SystemExit("Wedding FX UI insertion point not found")
if "const WeddingFX = window.ClipForgeWeddingFX;" not in js:
    js = js.replace(ui_marker, ui_code + ui_marker, 1)

# The wedding title is drawn by the selected title style, not the generic template overlay.
paint_marker = "if(index===0&&introEnabled&&title&&progress<.9){"
if paint_marker not in js:
    raise SystemExit("Title overlay marker not found")
js = js.replace(paint_marker, "if(index===0&&introEnabled&&title&&progress<.9&&!template.wedding){", 1)

frame_marker = "paintOverlay(ctx,w,h,template,progress,index,total,title,$('introTitle').checked);\n    const fade="
frame_code = """if(template.wedding&&window.ClipForgeWeddingFX){
      const pack=state.weddingFxPack||WeddingFX.getPack();
      WeddingFX.drawEffects(ctx,w,h,pack,state.weddingFx.selected,progress,index,video.currentTime||0);
    }
    paintOverlay(ctx,w,h,template,progress,index,total,title,$('introTitle').checked);
    if(template.wedding&&window.ClipForgeWeddingFX){
      const pack=state.weddingFxPack||WeddingFX.getPack();
      if(index===0&&$('introTitle').checked){
        const titleStyle=pack.titles.find(x=>x.id===state.weddingFx.titleId)||pack.titles[0];
        if(titleStyle)WeddingFX.drawTitle(ctx,w,h,title,titleStyle,Math.min(1,progress/.68));
      }
      if(index===total-1&&state.weddingFx.outroEnabled){
        const outro=pack.outros.find(x=>x.id===state.weddingFx.outroId)||pack.outros[0];
        const span=Math.min(.9,2.5/Math.max(.7,segment.duration||3));
        if(outro&&progress>=1-span)WeddingFX.drawOutro(ctx,w,h,title,outro,(progress-(1-span))/span,video.currentTime||0);
      }
    }
    const fade="""
if frame_marker not in js:
    raise SystemExit("drawFrame effect insertion point not found")
js = js.replace(frame_marker, frame_code, 1)

# Route weddings through the canvas renderer so transitions and visual effects are present in the encoded frames.
native_marker = "const canUseNative=!!(window.AndroidBridge&&typeof window.AndroidBridge.startNativeExport==='function'"
if native_marker not in js:
    raise SystemExit("Native export decision marker not found")
js = js.replace(native_marker, "const canUseNative=state.template!=='wedding'&&!!(window.AndroidBridge&&typeof window.AndroidBridge.startNativeExport==='function'", 1)

# Add a previous-frame transition buffer to the actual rendered video stream.
canvas_marker = "const video=document.createElement('video');video.preload='auto';video.playsInline=true;video.crossOrigin='anonymous';video.style.position='fixed';video.style.left='-10000px';video.style.top='0';video.muted=false;document.body.appendChild(video);const faceCanvas=document.createElement('canvas');faceCanvas.width=112;faceCanvas.height=64;const faceCtx=faceCanvas.getContext('2d');"
canvas_new = canvas_marker + "\n    const previousFrameCanvas=document.createElement('canvas');previousFrameCanvas.width=w;previousFrameCanvas.height=h;const previousFrameCtx=previousFrameCanvas.getContext('2d');let hasPreviousFrame=false;"
if canvas_marker not in js:
    raise SystemExit("Render canvas initialization marker not found")
js = js.replace(canvas_marker, canvas_new, 1)

draw_marker = "drawFrame(ctx,video,w,h,template,seg,i,timeline.length,local,title,focus,$('smartFrame').checked);\n          if($('smartFrame').checked"
draw_new = """drawFrame(ctx,video,w,h,template,seg,i,timeline.length,local,title,focus,$('smartFrame').checked);
          if(template.wedding&&i>0&&hasPreviousFrame){
            const pack=state.weddingFxPack||WeddingFX.getPack();
            const transition=pack.transitions.find(x=>x.id===state.weddingFx.transitionId)||pack.transitions[0];
            const transitionDuration=Math.min(Number(transition?.duration)||.48,seg.duration*.42);
            const intoClip=Math.max(0,video.currentTime-videoStart);
            if(transition&&transitionDuration>.1&&intoClip<transitionDuration)WeddingFX.drawTransition(ctx,previousFrameCanvas,transition,intoClip/transitionDuration,w,h);
          }
          if($('smartFrame').checked"""
if draw_marker not in js:
    raise SystemExit("Rendered frame insertion marker not found")
js = js.replace(draw_marker, draw_new, 1)

end_marker = "        video.pause();elapsed+=seg.duration;"
end_new = """        if(template.wedding){
          drawFrame(ctx,video,w,h,template,seg,i,timeline.length,1,title,focus,$('smartFrame').checked);
          previousFrameCtx.clearRect(0,0,w,h);previousFrameCtx.drawImage(canvas,0,0,w,h);hasPreviousFrame=true;
        }
        video.pause();elapsed+=seg.duration;"""
if end_marker not in js:
    raise SystemExit("Per-clip render end marker not found")
js = js.replace(end_marker, end_new, 1)

# Paint a real-effects overlay on the timeline player's frame while it is playing.
preview_marker = "$('timelinePreview').addEventListener('ended',()=>{state.previewClipEnd=null;});"
preview_code = preview_marker + r"""
  let weddingPreviewFrame=0;
  function renderWeddingPreviewFrame(){
    const player=$('timelinePreview'),canvas=$('weddingFxPreview');
    if(!canvas||state.template!=='wedding'||!player||player.readyState<2||!player.videoWidth)return;
    if(canvas.width!==640||canvas.height!==360){canvas.width=640;canvas.height=360;}
    const clip=state.selected[state.previewClipIndex]||{start:player.currentTime,duration:Math.max(.7,player.duration||3),focus:{x:.5,y:.5}};
    const local=Math.max(0,Math.min(1,(player.currentTime-(Number(clip.start)||0))/Math.max(.7,Number(clip.duration)||.7)));
    const ctx=canvas.getContext('2d');drawFrame(ctx,player,canvas.width,canvas.height,templates.wedding,clip,Math.max(0,state.previewClipIndex),Math.max(1,state.selected.length),local,$('videoTitle').value.trim(),clip.focus||{x:.5,y:.5},$('smartFrame').checked);
  }
  function weddingPreviewLoop(){
    renderWeddingPreviewFrame();
    const player=$('timelinePreview');
    if(state.template==='wedding'&&player&&!player.paused&&!player.ended)weddingPreviewFrame=requestAnimationFrame(weddingPreviewLoop);
  }
  $('timelinePreview').addEventListener('play',()=>{if(state.template==='wedding'){cancelAnimationFrame(weddingPreviewFrame);weddingPreviewLoop();}});
  $('timelinePreview').addEventListener('pause',()=>{cancelAnimationFrame(weddingPreviewFrame);renderWeddingPreviewFrame();});
  $('timelinePreview').addEventListener('timeupdate',renderWeddingPreviewFrame);
"""
if preview_marker not in js:
    raise SystemExit("Preview frame event insertion point not found")
if "function renderWeddingPreviewFrame()" not in js:
    js = js.replace(preview_marker, preview_code, 1)


# Mark the wedding template so the renderer and export routing only apply to weddings.
template_marker = "wedding: { name:'أعراس', ratio:'16:9', base:3.7"
if template_marker not in js:
    raise SystemExit("Wedding template definition not found")
js = js.replace(template_marker, "wedding: { name:'أعراس', wedding:true, ratio:'16:9', base:3.7", 1)

# Restore the selected wedding panel after reading project settings.
bind_sync_marker = """  bindProjectSettings();
  $('templateGrid').querySelectorAll('.template-card').forEach(x=>x.classList.toggle('selected',x.dataset.template===state.template));"""
if bind_sync_marker not in js:
    raise SystemExit("Post-settings template sync marker not found")
js = js.replace(bind_sync_marker, bind_sync_marker + "\n  updateWeddingPanel();", 1)

app.write_text(js, encoding="utf-8")

print("Wedding FX patch applied: download UI, 516-option pack, canvas effects, transitions, title styles, cinematic outros, and wedding preview/export path.")
