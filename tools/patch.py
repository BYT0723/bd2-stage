"""就地给 bundle 打补丁（幂等），然后刷新 index.html 的缓存版本号。

用法: python3 tools/patch.py
"""
import pathlib, sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
BUNDLE = ROOT / "assets" / "index-Dsqno3tX.js"
# 首次打补丁前手工留一份 pristine（.orig），之后从这里出发，产物怎么改都不怕
ORIG = BUNDLE.with_name(BUNDLE.name + ".orig")

PATCHES = [
    # 所有角色按本地素材处理（缺失时 bundle 自身仍会回退在线）
    ("function T_(e){return w_.has(e)}", "function T_(e){return!0}", "本地素材"),
    # Logo 默认关闭
    ("logoVisible:!0", "logoVisible:!1", "关闭 Logo"),
    # 语音元素复用 + 不预加载：上游每次换人都 new 3 个 Audio 并 load()，
    # xwallpaper 的音频 shim 会强引用所有 detached 元素，长会话里换人越多
    # 留得越多（换壁纸时还要成批销毁 GStreamer pipeline）。这里固定复用 3 个
    # 元素、preload=none，点击时才加载；监听器改为属性赋值，避免复用时叠加。
    (
        "function Vn(){let e=Ln();if(e&&I?.key===e.key||(Bn(),!e))return;"
        "let t=e.urls.map(e=>{let t=new Audio;return t.preload=`auto`,t.src=e,"
        "t.volume=Wn(h.volume),t.addEventListener(`ended`,()=>{L===t&&(L=null)}),"
        "t.addEventListener(`error`,()=>{let n=t.error?t.error.code:`unknown`;"
        "console.warn(`[wallpaper] 语音加载失败（code=${n}）：${e}`)}),t.load(),t});"
        "I={key:e.key,clips:t}}",
        "var bd2AudioPool=[];function Vn(){let e=Ln();"
        "if(e&&I?.key===e.key||(Bn(),!e))return;"
        "let t=e.urls.map((e,i)=>{let t=bd2AudioPool[i]||(bd2AudioPool[i]=new Audio);"
        "return t.onended=()=>{L===t&&(L=null)},"
        "t.onerror=()=>{let n=t.error?t.error.code:`unknown`;"
        "console.warn(`[wallpaper] 语音加载失败（code=${n}）：${e}`)},"
        "t.preload=`none`,t.src=e,t.volume=Wn(h.volume),t});"
        "I={key:e.key,clips:t}}",
        "语音池/不预加载",
    ),
    # 背景单属性：background，图片视频都吃；前景单属性：foreground。
    # 属性下发走 bd2Apply(1)（force）：必须压过 localStorage 里的旧手选值。
    # ai 追踪上次解析出的图片值，避免值变更后旧值被当生人。
    # 直接怼原始 bundle（不再链式改写），这样每条补丁只认 pristine 指纹，幂等好判断。
    (
        "nb={bgImage:`customBackgroundImage`};function rb(e){",
        "nb={};"
        "var bd2Bg={img:``,ai:``};var bd2Fg={img:``};"
        "var BD2_BG_AUTO=`./backgrounds/bd2-starlit-vault-2560x1440.jpg`;"
        "function bd2Apply(force){if(!sb)return;"
        "var c=String(sb.customBackgroundImage||``),v=String(sb.customBackgroundVideo||``);"
        "if(!force&&c&&c!==BD2_BG_AUTO&&c!==bd2Bg.ai&&c!==bd2Bg.img)return;"
        "var w=bd2Bg.img||BD2_BG_AUTO;"
        "if(/\\.(webm|mp4)(\\?.*)?$/i.test(w)){"
        "if(v!==w)sb.customBackgroundVideo=w;"
        "if(c)sb.customBackgroundImage=``}"
        "else{bd2Bg.ai=w;if(w!==c)sb.customBackgroundImage=w;"
        "if(v)sb.customBackgroundVideo=``}"
        "try{ib()}catch(e){}}"
        "function bd2FgApply(){if(!sb)return;"
        "var w=bd2Fg.img||``;"
        "var c=String(sb.customForegroundImage||``),"
        "v=String(sb.customForegroundVideo||``);"
        "if(/\\.(webm|mp4)(\\?.*)?$/i.test(w)){"
        "if(v!==w)sb.customForegroundVideo=w;"
        "if(c)sb.customForegroundImage=``}"
        "else{if(w!==c)sb.customForegroundImage=w;"
        "if(v)sb.customForegroundVideo=``}"
        "try{ib()}catch(e){}}"
        "function rb(e){",
        "背景/前景槽位",
    ),
    (
        "if(nb[n]){e[nb[n]]=rb(String(t??``));continue}",
        "if(n==`background`||n==`foreground`){"
        "if(n==`foreground`){"
        "bd2Fg.img=rb(String(t??``)),"
        "window.__bd2BgLive=!0,bd2FgApply()}else{"
        "bd2Bg.img=rb(String(t??``)),"
        "window.__bd2BgLive=!0,bd2Apply(1)}continue}",
        "背景/前景属性",
    ),
    # 独立状态位 customBackgroundVideo（不复用图片位，避免 <img>
    # 误加载 webm 触发 onerror 把背景自清）。前景同理走 customForegroundVideo。
    (
        "customBackgroundImage:null,layerNames:[]",
        "customBackgroundImage:null,customBackgroundVideo:null,layerNames:[]",
        "视频背景状态位",
    ),
    (
        "}catch{}}var ab={",
        "}catch{}}function bd2Video(r,a){var m=r.querySelector(`video`),"
        "ok=/\\.(webm|mp4)(\\?.*)?$/i.test(a);"
        "if(!ok){if(m){try{m.pause()}catch(e){}m.remove()}return}"
        "if(!m){m=document.createElement(`video`);m.muted=!0;m.loop=!0;m.autoplay=!0;"
        "m.setAttribute(`playsinline`,``);"
        "m.onerror=function(){try{m.remove()}catch(e){}};"
        "m.style.cssText=`position:absolute;inset:0;width:100%;height:100%;"
        "object-fit:cover;pointer-events:none`;r.appendChild(m)}"
        "if(m.getAttribute(`src`)!==a){m.setAttribute(`src`,a);"
        "try{var p=m.play();p&&p.catch&&p.catch(function(){"
        "try{m.remove()}catch(e){}})}catch(e){}}}"
        "var ab={",
        "视频背景元素",
    ),
    (
        "let a=String(e.customBackgroundImage??``);",
        "let a=String(e.customBackgroundImage??``),"
        "v=String(e.customBackgroundVideo??``);bd2Video(r,v);",
        "视频背景应用",
    ),
    (
        "customBackgroundImage:null,customBackgroundVideo:null,layerNames:[]",
        "customBackgroundImage:null,customBackgroundVideo:null,"
        "customForegroundImage:null,customForegroundVideo:null,"
        "shadowOffsetX:0,shadowOffsetY:0,shadowScale:100,foregroundOpacity:.45,layerNames:[]",
        "前景状态位",
    ),
    # 接地影的位移滑块：走 tb 映射（!1 = 原值，不做 /100）；
    # 灯光强度走 volume 同款 !0（0-100 → 0-1），store 里直接是 opacity 值
    (
        "panelOpacity:[`panelOpacity`,!0]},nb={}",
        "panelOpacity:[`panelOpacity`,!0],"
        "shadowOffsetX:[`shadowOffsetX`,!1],"
        "shadowOffsetY:[`shadowOffsetY`,!1],"
        "shadowScale:[`shadowScale`,!1],"
        "foregroundOpacity:[`foregroundOpacity`,!0]},nb={}",
        "接地影位移属性",
    ),
    (
        "}catch(e){}}}var ab={",
        "}catch(e){}}}function bd2LightOp(){"
        "try{var l=document.querySelector(`.bd2-fg-light`);"
        "if(!l)return;var v=sb&&sb.foregroundOpacity;"
        "v=Number(v);if(!Number.isFinite(v))v=.45;"
        "v=Math.max(0,Math.min(1,v));l.style.opacity=v.toFixed(2)}catch(e){}}"
        "function bd2Light(h,img,vid){"
        "if(!h)return;"
        "var o=h.querySelector(`.bd2-fg-light`);"
        "if(!img&&!vid){if(o){try{var q=o.querySelector(`video`);q&&q.pause()}"
        "catch(e){}o.remove()}return}"
        "if(!o){o=document.createElement(`div`);o.className=`bd2-fg-light`;"
        "o.style.cssText=`position:absolute;inset:0;z-index:20;pointer-events:none;"
        "mix-blend-mode:screen;opacity:.45;overflow:hidden`;h.appendChild(o)}"
        "bd2LightOp();"
        "bd2Video(o,vid);"
        "var cur=o.getAttribute(`data-img`)||``;"
        "if((img||``)!==cur){if(img){"
        "o.style.backgroundImage=`url(\"${img}\")`;"
        "o.style.backgroundSize=`cover`;o.style.backgroundPosition=`center`;"
        "o.setAttribute(`data-img`,img)}"
        "else{o.style.backgroundImage=`none`;o.removeAttribute(`data-img`)}}}"
        "var ab={",
        "前景灯光元素",
    ),
    (
        "v=String(e.customBackgroundVideo??``);bd2Video(r,v);",
        "v=String(e.customBackgroundVideo??``);bd2Video(r,v);"
        "try{var _h=r.parentElement||r.parentNode,"
        "_fi=String(e.customForegroundImage??``),"
        "_fv=String(e.customForegroundVideo??``);bd2Light(_h,_fi,_fv);"
        "bd2Shadow()}"
        "catch(_e){}",
        "前景应用",
    ),
    # 接地影：地面层，压在背景之上、人物之下（z-index:5，角色是 z-10）。
    # 灯光层是 screen 加亮、盖在最上面，会把影子洗掉——所以同时在同一位置
    # 给灯光层挖一个 mask 洞，等于“影子挡住了地面光”，物理上也对。
    # 几何：
    #   X 跟人物走（实测：缩放绕画面中心，0.02*scale 是人物中心的漂移）
    #   Y 锚地面线 0.945（背景光池那条线），不跟人物脚底走——
    #     不同角色脚高差很多（站姿 0.92、飘浮姿势更低），按脚估必然偏
    #   shadowOffsetX/Y 是属性面板里的相对微调，单位是画面百分比
    # offset 的符号与直觉相反：正的 roleOffsetX 让画面左移、正的 roleOffsetY 让画面下移。
    (
        "}catch(e){}}function bd2Light(",
        "}catch(e){}}function bd2Shadow(){"
        "var bg=document.querySelector(`.bd2-bg-layer`);if(!bg)return;"
        "var h=bg.parentElement;if(!h)return;"
        "var st=sb||{},s=Number(st.roleScale);"
        "if(!Number.isFinite(s)||s<=0)s=1;"
        "var dx=Number(st.roleOffsetX)||0,dy=Number(st.roleOffsetY)||0,"
        "sx=Number(st.shadowOffsetX)||0,sy=Number(st.shadowOffsetY)||0;"
        "var sc=Number(st.shadowScale);if(!Number.isFinite(sc))sc=100;"
        "sc=Math.max(0,Math.min(2,sc/100));"
        "var o=h.querySelector(`.bd2-fg-shadow`);"
        "if(!o){o=document.createElement(`div`);o.className=`bd2-fg-shadow`;"
        "o.style.cssText=`position:absolute;z-index:5;pointer-events:none;"
        "background:radial-gradient(closest-side,rgba(0,0,0,.75),"
        "rgba(0,0,0,.40) 40%,rgba(0,0,0,0) 86%)`;h.appendChild(o)}"
        "var cx=(0.5+0.02*s-dx/100+sx/100)*100,"
        "cy=(0.945+sy/100)*100,"
        "bw=0.235*s*sc*100,bh=0.062*s*sc*100;"
        "o.style.left=(cx-bw/2)+`%`;o.style.top=(cy-bh/2)+`%`;"
        "o.style.width=bw+`%`;o.style.height=bh+`%`;"
        "var l=h.querySelector(`.bd2-fg-light`);"
        "if(l){var m=`radial-gradient(ellipse `+(bw*1.0)+`% `+(bh*1.0)+`% at `"
        "+cx+`% `+cy+`%,rgba(0,0,0,0) 0%,rgba(0,0,0,.40) 40%,#000 86%)`;"
        "l.style.maskImage=m;l.style.webkitMaskImage=m}}"
        "function bd2Light(",
        "接地影",
    ),
    # 面板里拖缩放/位置不走属性下发，得挂在同一个 watcher 上；灯光强度同理实时调 opacity
    (
        "Oi(()=>[h.roleScale,h.roleOffsetX,h.roleOffsetY],()=>{h.wallpaperMode&&(lr(),fr())})",
        "Oi(()=>[h.roleScale,h.roleOffsetX,h.roleOffsetY,"
        "h.shadowOffsetX,h.shadowOffsetY,h.shadowScale,h.foregroundOpacity],()=>{"
        "h.wallpaperMode&&(lr(),fr()),bd2Shadow(),bd2LightOp()})",
        "接地影跟随缩放",
    ),
    # 控制面板语音切换：setup 里取 settingsStore（bd2vs），音量行下方插入
    # 日本語/한국어 seg（复用 wc-seg 主题高亮），点击走 bd2Voice → setAudioLanguage。
    # 复用同一 store + 现有 watcher（Oi(()=>g.audioLanguage,Vn)）重载语音，
    # SettingsModal 与面板自动同步；默认 JP 不动（Bs 不改）。
    # seg 自带 bd2-voice-seg 标记：外挂 curLang 若按全局 .wc-seg__btn 索引判语言，
    # 不排除该组会错位（语音 KR→误判 UI 日语），见 custom/bd2-fav-random.js。
    (
        "}}}var Us=Ss(",
        "}}}function bd2Voice(l){try{Us().setAudioLanguage(l)}catch(e){}}var Us=Ss(",
        "语音切换 helper",
    ),
    (
        "setup(e){let t=Es(),n=`full`",
        "setup(e){let t=Es(),bd2vs=Us(),n=`full`",
        "面板取语音 store",
    ),
    (
        "]])]),V(t).loadError?(H(),U(`div`,ty,",
        "]])]),W(`div`,{class:`wc-row`},[W(`div`,{class:`wc-row__label`},"
        "[W(`span`,null,`语音 (Voice)`,1)]),W(`div`,{class:`wc-seg bd2-voice-seg`,role:`group`,"
        "\"aria-label\":`voice language`},[(H(!0),U(Wi,null,Cr([{v:`JP`,l:`日本語`},"
        "{v:`KR`,l:`한국어`}],e=>(H(),U(`button`,{key:e.v,type:`button`,"
        "class:me([`wc-seg__btn`,{\"wc-seg__btn--active\":V(bd2vs).audioLanguage===e.v}]),"
        "onClick:()=>bd2Voice(e.v)},Se(e.l),11,oy))),128))])]),"
        "V(t).loadError?(H(),U(`div`,ty,",
        "面板语音行",
    ),
    # WE 属性语音语言：fb() 里归一化下发值（JP/0→JP，KR/1→KR，大小写不敏感，
    # 非法值忽略），复用 bd2Voice() 写同一 store，与面板双入口同步。
    # WE 每次加载会下发它记住的值（WE-wins on load，与音量等现有属性一致）。
    (
        "for(let[n,r]of Object.entries(t)){let t=r&&typeof r==`object`&&`value`in r?r.value:r;if(tb[n])",
        "for(let[n,r]of Object.entries(t)){let t=r&&typeof r==`object`&&`value`in r?r.value:r;"
        "if(n==`audioLanguage`){var _l=String(t??``).toUpperCase();"
        "if(_l===`JP`||_l===`0`)bd2Voice(`JP`);"
        "else if(_l===`KR`||_l===`1`)bd2Voice(`KR`);continue}if(tb[n])",
        "WE 语音属性接线",
    ),
    # 换人转盘：bundle 换人时先 dispose 旧 player、清空容器，旧画面留不下来。
    # 在 watcher 最开头（旧 player 还在）和 Spine success（新骨架已就绪）各挂一个钩子，
    # 交给 custom/bd2-carousel.js 做“定格快照反向转出 + 新人反向转入”。
    # 钩子必须 try/catch：外挂异常不能拖垮换人本身。
    (
        "Oi(()=>h.selectedCharacterId,()=>{ze&&(fe=!0),Ze(),"
        "h.animationCategory=`character`,An()})",
        "Oi(()=>h.selectedCharacterId,()=>{"
        "try{window.__bd2CarouselSwap&&window.__bd2CarouselSwap()}catch(e){}"
        "ze&&(fe=!0),Ze(),h.animationCategory=`character`,An()})",
        "换人转盘出场钩子",
    ),
    (
        "success:e=>{let t=e.skeleton??null;",
        "success:e=>{"
        "try{window.__bd2CarouselEnter&&window.__bd2CarouselEnter()}catch(e){}"
        "let t=e.skeleton??null;",
        "换人转盘入场钩子",
    ),
    # 换人时旧 player 的 WebGL context 不释放：bundle 的 dispose() 只清
    # renderer/loadingScreen/assetManager，然后直接把 DOM 摘掉，从不销毁 context。
    # 实测（780M 核显，nvtop gpu_mem_bytes_alloc）：每个 SpinePlayer 新建的
    # 2560x1440 context（preserveDrawingBuffer + 默认 MSAA）稳定占 4 个
    # dmabuf ≈ 60MB，且 WEBGL_lose_context.loseContext() + canvas 缩 0 都
    # 不会让 WebKit 立刻归还——要等 context 对象被 GC 销毁，实际只有整页销毁
    # 才会收回。启动阶段 bundle 自己就重建 6 次（+360MB），叠加 5 分钟定时
    # 轮播，一晚 190 次换人即 3.5GB+。
    # 所以不要每次换人都建新 context：把 canvas 缓存在 window 上，新的
    # SpinePlayer 复用同一个 canvas（getContext 拿回同一个 context），
    # 旧 player 的 dispose 在活着的 context 上才能真正 deleteTexture 归还显存。
    (
        "this.canvas=Sp(t,`spine-player-canvas`),"
        "this.context=new kf(this.canvas,{alpha:e.alpha,"
        "preserveDrawingBuffer:e.preserveDrawingBuffer})",
        "this.canvas=(function(_c){try{var _g=window.__bd2SpineCanvas;"
        "if(_g&&_g!==_c){_c.parentNode&&_c.parentNode.replaceChild(_g,_c);return _g}"
        "if(!_g)window.__bd2SpineCanvas=_c;return _c}catch(_e){return _c}})"
        "(Sp(t,`spine-player-canvas`)),"
        "this.context=new kf(this.canvas,{alpha:e.alpha,"
        "preserveDrawingBuffer:e.preserveDrawingBuffer})",
        "复用 WebGL context",
    ),
    # 2D Spine 渲染不需要深度缓冲（bundle 里没有任何 DEPTH_TEST / depthFunc，
    # clear 里的 DEPTH_BUFFER_BIT 对无深度附件的帧缓冲是空操作），也不需要 MSAA：
    # 人物剪影是贴图 alpha 边缘，不是几何多边形边缘，4x MSAA 只给三角形边界
    # 做平滑，对最终画面几乎无可见差异（截图 2x 对比确认），却要为 2560x1297
    # 的默认帧缓冲额外分配 4x 颜色 + 4x 深度。实测（780M 核显，GTT）：
    # 关掉 antialias 省 ~77MB，关掉 depth 再省 ~44MB，合计 ~120MB。
    (
        "this.context=new kf(this.canvas,{alpha:e.alpha,"
        "preserveDrawingBuffer:e.preserveDrawingBuffer})",
        "this.context=new kf(this.canvas,{alpha:e.alpha,"
        "preserveDrawingBuffer:e.preserveDrawingBuffer,"
        "antialias:!1,depth:!1})",
        "关闭无用 MSAA/深度缓冲",
    ),
    # xwallpaper 首次设壁纸人物很小、刷新才好：webkit 窗口先小后大，
    # Spine success 时按小画布算出 _e/viewport，之后 resize 只调了 hit 层，
    # 相机基准一直是旧的，人物就按 vh0/vh1 缩小了。每次 lr() 都按当前
    # 画布 + 角色包围盒重算 _e，并把 he.viewport 同步到最新；resize 时也调 lr()。
    (
        "function lr(){if(!he||!z?.canvas)return;let e=z.canvas;he.zoom=_e/h.roleScale,he.update();",
        "function lr(){if(!he||!z?.canvas)return;"
        "try{var _sc=z.sceneRenderer&&z.sceneRenderer.camera;"
        "if(_sc&&_sc.viewportWidth>0&&_sc.viewportHeight>0)"
        "{he.viewportWidth=_sc.viewportWidth;he.viewportHeight=_sc.viewportHeight}"
        "var _p=Math.max(Oe.x,1),_m=Math.max(Oe.y+100,1),"
        "_g=z.canvas,_gw=_g.width||1,_gh=_g.height||1;"
        "if(_gw>0&&_gh>0){var _a=_gh/_gw,_v=_m/_p;_e=_a>_v?_p/_gw:_m/_gh}}"
        "catch(_lrE){}"
        "var _rs=Number(h.roleScale);"
        "if(!Number.isFinite(_rs)||_rs<=0)_rs=1;"
        "let e=z.canvas;he.zoom=_e/_rs,he.update();",
        "相机基准跟随窗口重算",
    ),
    (
        "window.addEventListener(`resize`,fr),document.addEventListener(`visibilitychange`,Un)",
        "window.addEventListener(`resize`,()=>{try{lr()}catch(_lrE){}fr()}),"
        "document.addEventListener(`visibilitychange`,Un)",
        "窗口变化时重算相机",
    ),
    # 图层高亮用的 2D overlay canvas 在壁纸模式下完全是摆设：er() 每帧都会
    # 把整屏画布按窗口尺寸 resize 一次（2560x1297 RGBA ≈ 13MB）并 clearRect。
    # 没有 selectedLayerName 时它 clear 完立刻 return，既占显存/内存又白扫
    # 一遍全屏像素（60fps 下约 800MB/s 带宽），还多一层合成图层。
    # 把“有没有选中图层”提到最前面：没选中就把画布缩到 0（立刻还缓冲区），
    # 选中时才恢复原来的 resize + clear + 描边流程。
    (
        "function er(){let e=l.value;if(!e||!i.value||!z)return;",
        "function er(){var _r=h.selectedLayerName;"
        "if(!_r||!h.layerSelectionEnabled){var _c=l.value;"
        "if(_c&&(_c.width||_c.height)){_c.width=0;_c.height=0}return}"
        "let e=l.value;if(!e||!i.value||!z)return;",
        "图层高亮画布按需创建",
    ),
    # 偏移滑块存 raw percent（几何直接 /100），但通用数字输入 ae() 按 fraction 存且
    # 显示 ie(x) 再乘 100：WE 默认 5 会显示成 500%，手输 5 又会存成 0.05。
    # 显示与数字输入统一走“raw percent ↔ 显示百分数”的 bd2Pct。
    (
        "function ie(e){let t=Math.round(Number(e)*1e3)/10;"
        "return Number.isInteger(t)?String(t):t.toFixed(1)}",
        "function ie(e){let t=Math.round(Number(e)*1e3)/10;"
        "return Number.isInteger(t)?String(t):t.toFixed(1)}"
        "function bd2Pct(e,t,n,r,i){var a=e,o=n.target,"
        "c=parseFloat(String(o.value||'').replace(/[^0-9.-]/g,''));"
        "if(!isFinite(c)){o.value=ie((Number(a[t])||0)/100);return}"
        "var l=Math.max(r,Math.min(i,c));a[t]=l,o.value=ie(l/100)}",
        "偏移百分比输入 helper",
    ),
    (
        "value:ie(V(t).roleOffsetX),onChange:i[3]||=e=>ae(V(t),`roleOffsetX`,e,-50,50)",
        "value:ie(V(t).roleOffsetX/100),"
        "onChange:i[3]||=e=>bd2Pct(V(t),`roleOffsetX`,e,-50,50)",
        "水平偏移显示/输入",
    ),
    (
        "value:ie(V(t).roleOffsetY),onChange:i[5]||=e=>ae(V(t),`roleOffsetY`,e,-50,50)",
        "value:ie(V(t).roleOffsetY/100),"
        "onChange:i[5]||=e=>bd2Pct(V(t),`roleOffsetY`,e,-50,50)",
        "垂直偏移显示/输入",
    ),
    # 自动缩进时球只露 8px，像屏幕缺口而不是入口；停靠保留 24px 月牙、悬停 34px。
    ("Ky=8,qy=70", "Ky=24,qy=70", "悬浮球停靠可见宽度"),
    (
        "r=G(()=>M_(t.nameLang)),i=Uy/3,a=B(!1)",
        "r=G(()=>M_(t.nameLang)),i=34,a=B(!1)",
        "悬浮球悬停展开宽度",
    ),
]

def normalize(js):
    """先把本脚本打过的补丁按反序撤回，得到 pristine。

    bundle 是 gitignore 的构建产物，没有 pristine 副本可拿；如果不先归一化，
    链式补丁在“已打过补丁”的文件上会因为中间态被后续补丁改写而认不出指纹。
    撤回是幂等的：没打过就跳过。
    """
    # 兼容旧版补丁（无 shadowScale）：先把旧 new 片段迁移成当前 new，
    # 再走正常归一化。旧工作区 bundle 是已打过旧补丁的，没有这步会 FAIL。
    migrations = [
        (
            "shadowOffsetX:0,shadowOffsetY:0,foregroundOpacity:.45,layerNames:[]",
            "shadowOffsetX:0,shadowOffsetY:0,shadowScale:100,foregroundOpacity:.45,layerNames:[]",
        ),
        (
            "shadowOffsetY:[`shadowOffsetY`,!1],foregroundOpacity:[`foregroundOpacity`,!0]}",
            "shadowOffsetY:[`shadowOffsetY`,!1],shadowScale:[`shadowScale`,!1],"
            "foregroundOpacity:[`foregroundOpacity`,!0]}",
        ),
        (
            "sx=Number(st.shadowOffsetX)||0,sy=Number(st.shadowOffsetY)||0;var o=",
            "sx=Number(st.shadowOffsetX)||0,sy=Number(st.shadowOffsetY)||0;"
            "var sc=Number(st.shadowScale);if(!Number.isFinite(sc))sc=100;"
            "sc=Math.max(0,Math.min(2,sc/100));var o=",
        ),
        (
            "bw=0.235*s*100,bh=0.062*s*100;",
            "bw=0.235*s*sc*100,bh=0.062*s*sc*100;",
        ),
        (
            "h.shadowOffsetX,h.shadowOffsetY,h.foregroundOpacity",
            "h.shadowOffsetX,h.shadowOffsetY,h.shadowScale,h.foregroundOpacity",
        ),
        (
            "window.addEventListener(`resize`,()=>{try{lr()}catch(_e){}fr()}),",
            "window.addEventListener(`resize`,()=>{try{lr()}catch(_lrE){}fr()}),",
        ),
    ]
    for legacy, current in migrations:
        if legacy in js and current not in js:
            js = js.replace(legacy, current)
    for old, new, _label in reversed(PATCHES):
        if js.count(new) == 1:
            js = js.replace(new, old)
    return js


def main():
    js = (ORIG if ORIG.exists() else BUNDLE).read_text()
    js = normalize(js)
    changed = []
    for old, new, label in PATCHES:
        if old in js:
            js = js.replace(old, new)
            changed.append(label)
        elif new not in js:
            print(f"FAIL bundle 指纹变化（{label}），停下人工复核补丁点")
            return 1
    if changed:
        BUNDLE.write_text(js)
        print("patched: " + ", ".join(changed))
    else:
        print("already patched")

    import stamp
    stamp.main()
    return 0

if __name__ == "__main__":
    sys.exit(main())
