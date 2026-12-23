/* bd2-fav-random.js v13 — 收藏❤ 独立列表 + 随机🎲（DOM 外挂，不碰 bundle）。
 * 收藏是独立列表（自建 UI+分页），与属性平级；点心只收藏不选中。 */
(function () {
  'use strict';
  var LS_FAVS = 'bd2-wallpaper-favs';
  var LS_FAVONLY = 'bd2-wallpaper-favonly';
  var ELEMS = ['fire', 'water', 'wind', 'light', 'dark', 'none'];
  var LANGS = ['zh', 'ja', 'en'];
  var TAGS = ['（本地）', '（ローカル）', ' (local)'];
  /* 新增控件文案：跟面板语言（中/日/英）走，zh 缺键时回退 */
  var I18N = {
    zh: {
      timerOff: '⏱ 定时随机', timerWait: '⏱ 面板关闭后计时', timerCount: '⏱ {n} 秒后换',
      durSec: '{n} 秒', durMin: '{n} 分', durHour: '1 小时', durMinSec: '{m} 分 {s} 秒',
      favEmpty: '还没有收藏，给喜欢的角色点颗❤吧',
      pageInfo: '第 {a}/{b} 页 · 共 {n} 个', pageShort: '第 {a}/{b} 页', lp: '（', rp: '）',
      emptyFav: '收藏夹是空的', emptyList: '当前列表是空的',
      picked: '随机：', locateFail: '定位失败',
      panelTitle: '舞台设置', closeLabel: '关闭设置', randomLabel: '随机选一个角色',
      secsAria: '切换随机间隔（当前 {s}）', favTab: '收藏夹', favAria: '收藏 {name}',
      groupStage: '舞台', groupSound: '声音与帧率', groupPanel: '面板',
      expandLabel: '展开{group}', collapseLabel: '折叠{group}',
      langGroup: '角色名语言', elemGroup: '属性筛选',
      prevLabel: '上一页', nextLabel: '下一页', numLabel: '{label} 数值'
    },
    ja: {
      timerOff: '⏱ 定期ランダム', timerWait: '⏱ パネルを閉じたら開始', timerCount: '⏱ あと{n}秒で切替',
      durSec: '{n} 秒', durMin: '{n} 分', durHour: '1 時間', durMinSec: '{m} 分 {s} 秒',
      favEmpty: 'お気に入りはまだありません、好きなキャラに❤をつけてね',
      pageInfo: '{a}/{b} ページ · 計 {n} 件', pageShort: '{a}/{b} ページ', lp: '（', rp: '）',
      emptyFav: 'お気に入りが空です', emptyList: 'このリストは空です',
      picked: 'ランダム：', locateFail: '移動に失敗',
      panelTitle: 'ステージ設定', closeLabel: '設定を閉じる', randomLabel: 'ランダムに1人選ぶ',
      secsAria: 'ランダム間隔を切り替え（現在 {s}）', favTab: 'お気に入り', favAria: '{name}をお気に入り',
      groupStage: 'ステージ', groupSound: 'サウンドとフレームレート', groupPanel: 'パネル',
      expandLabel: '{group}を展開', collapseLabel: '{group}を折りたたむ',
      langGroup: 'キャラクター名の言語', elemGroup: '属性フィルター',
      prevLabel: '前のページ', nextLabel: '次のページ', numLabel: '{label} の値'
    },
    en: {
      timerOff: '⏱ Auto shuffle', timerWait: '⏱ Starts when panel closed', timerCount: '⏱ Next in {n}s',
      durSec: '{n}s', durMin: '{n}m', durHour: '1h', durMinSec: '{m}m {s}s',
      favEmpty: 'No favorites yet — tap ❤ on characters you like',
      pageInfo: 'Page {a}/{b} · {n} total', pageShort: 'Page {a}/{b}', lp: '(', rp: ')',
      emptyFav: 'Favorites list is empty', emptyList: 'This list is empty',
      picked: 'Shuffled: ', locateFail: "Couldn't locate",
      panelTitle: 'Stage Settings', closeLabel: 'Close settings', randomLabel: 'Pick a random character',
      secsAria: 'Change shuffle interval (now {s})', favTab: 'Favorites', favAria: 'Favorite {name}',
      groupStage: 'Stage', groupSound: 'Sound & frame rate', groupPanel: 'Panel',
      expandLabel: 'Expand {group}', collapseLabel: 'Collapse {group}',
      langGroup: 'Character name language', elemGroup: 'Element filter',
      prevLabel: 'Previous page', nextLabel: 'Next page', numLabel: '{label} value'
    }
  };
  var ELEM_NAMES = {
    zh: ['火', '水', '风', '光', '暗', '无属性'],
    en: ['Fire', 'Water', 'Wind', 'Light', 'Dark', 'None'],
    ja: ['火', '水', '風', '光', '闇', '属性なし']
  };
  function t(key, vars) {
    var s = (I18N[curLang()] || I18N.zh)[key] || I18N.zh[key] || key;
    if (vars) Object.keys(vars).forEach(function (k) { s = s.split('{' + k + '}').join(vars[k]); });
    return s;
  }
  var PAGE = 6;
  var SEL = {
    panel: '.wc-panel', list: '.wc-list', item: '.wc-list__item',
    elem: '.wc-elem:not(.bd2-fav)',
    seg: '.wc-seg__btn',
    page: '.wc-listnav__page', navBtn: '.wc-listnav__btn'
  };
  var DB = null;
  var IDX = { zh: {}, ja: {}, en: {} };   // 名字→id，启动时建一次
  var favs = new Set();
  var favOnly = false;
  var pendingClear = false;
  var favPage = 1;
  var navigating = false;
  var lastFavKey = '';
  var bag = [], bagKey = '', lastPick = '';   // 随机洗牌袋：一轮内不重复
  var LS_TIMER = 'bd2-wallpaper-timer';
  var LS_SECS = 'bd2-wallpaper-timer-secs';
  var LS_GROUPS = 'bd2-wallpaper-groups';
  var GROUPS = [
    { id: 'stage', key: 'groupStage' },
    { id: 'sound', key: 'groupSound' },
    { id: 'panel', key: 'groupPanel' }
  ];
  var openGroups = { stage: false, sound: false, panel: false };
  var timerOn = false, timerSecs = 60, timerHandle = null, timerBusy = false;
  var timerNextAt = 0, timerUi = null;
  var TIMER_STEPS = [300, 900, 3600];   // 5 分 / 15 分 / 1 小时（秒）
  try {
    favs = new Set(JSON.parse(localStorage.getItem(LS_FAVS) || '[]'));
    favOnly = localStorage.getItem(LS_FAVONLY) === '1';
    timerOn = localStorage.getItem(LS_TIMER) === '1';
    var sec = parseInt(localStorage.getItem(LS_SECS) || '', 10);
    timerSecs = TIMER_STEPS.indexOf(sec) >= 0 ? sec : TIMER_STEPS[0];   // 旧值归一到档位
    var savedGroups = JSON.parse(localStorage.getItem(LS_GROUPS) || '{}');
    if (savedGroups && typeof savedGroups === 'object') {
      GROUPS.forEach(function (g) { openGroups[g.id] = savedGroups[g.id] === true; });
    }
  } catch (e) {}
  function save() {
    try {
      localStorage.setItem(LS_FAVS, JSON.stringify(Array.from(favs)));
      localStorage.setItem(LS_FAVONLY, favOnly ? '1' : '');
      localStorage.setItem(LS_TIMER, timerOn ? '1' : '');
      localStorage.setItem(LS_SECS, String(timerSecs));
    } catch (e) {}
  }
  function style() {
    if (document.getElementById('bd2-style')) return;
    var st = document.createElement('style');
    st.id = 'bd2-style';
    st.textContent = [
      '.bd2-heart{margin-left:auto;flex:0 0 auto;cursor:pointer;pointer-events:auto!important;',
      'position:relative;z-index:1;line-height:0;padding:2px 4px;',
      'background:none;border:none;color:inherit;opacity:.6}',
      '.bd2-heart:hover{opacity:1}',
      '.bd2-heart svg{width:15px;height:15px;display:block;fill:none;stroke:currentColor;stroke-width:2}',
      '.bd2-heart.on{opacity:1;color:#f43f5e}',
      '.bd2-heart.on svg{fill:#f43f5e;stroke:#9f1239}',
      '.wc-list__item>.wc-list__name{flex:1 1 auto;min-width:0}',
      '.bd2-fav{flex:1 1 0;min-width:0;aspect-ratio:1/1;padding:6px;cursor:pointer;',
      'display:flex;align-items:center;justify-content:center;',
      'background:#1c1710cc;border:1px solid #d9b26a61;border-radius:34%;color:#e6dcc4}',
      '.bd2-fav:hover{background:#3c301e}',
      '.bd2-fav.wc-elem--active,.bd2-fav.on{background:#d9b26a;border:2px solid #d9b26a;',
      'color:#1c1710;padding:5px}',
      '.bd2-fav svg{width:19px;height:19px;display:block;fill:none;stroke:currentColor;stroke-width:2}',
      '.bd2-fav.wc-elem--active svg,.bd2-fav.on svg{fill:#f43f5e;stroke:#9f1239}',
      '.bd2-fav.wc-elem{font-size:17px;line-height:1;color:inherit;cursor:pointer}',
      '.bd2-tools{display:flex;align-items:center;gap:6px;margin:0 0 8px}',
      '.bd2-tools .bd2-random{flex:0 0 auto;width:44px;cursor:pointer;',
      'border:1px solid #d9b26a66;border-radius:999px;background:#1c1710bf;',
      'color:#f2ead8;padding:8px 0;font-size:15px;line-height:1;white-space:nowrap}',
      '.bd2-tools .bd2-random:hover{background:#3c301e}',
      '.bd2-favlist{background:#1c171099;border:1px solid #d9b26a4d;border-radius:18px;color:#f2ead8;',
      'display:flex;flex-direction:column;gap:4px;margin-bottom:6px;padding:6px}',
      '.bd2-fitem{display:flex;align-items:center;gap:7px;width:100%;cursor:pointer;',
      'text-align:left;color:inherit;white-space:nowrap;overflow:hidden;',
      'background:0 0;border:1px solid transparent;border-radius:999px;padding:6px 9px;font-size:13px}',
      '.bd2-fitem:hover{background:#7f7f7f29}',
      '.bd2-fitem--active{background:#d9b26a;border-color:#d9b26a;color:#1c1710;font-weight:700}',
      '.bd2-fname{margin-left:2px;overflow:hidden;text-overflow:ellipsis}',
      '.bd2-fnav{display:flex;align-items:center;gap:6px;margin-bottom:6px}',
      '.bd2-fnav span{opacity:.75;font-size:11px;flex:none}',
      '.bd2-fnav button{cursor:pointer;flex:none;width:30px;height:30px;color:#f2ead8;',
      'display:flex;align-items:center;justify-content:center;',
      'background:#1c1710eb;border:1px solid #d9b26ae6;border-radius:50%;padding:0}',
      '.bd2-fnav button:hover{background:#3c301ef2}',
      '.bd2-fnav button:active{background:#d9b26a47}',
      '.bd2-tri{pointer-events:none;border-style:solid;width:0;height:0;display:block}',
      '.bd2-tri--left{border-width:6px 9px 6px 0;border-color:transparent #f2ead8 transparent transparent}',
      '.bd2-tri--right{border-width:6px 0 6px 9px;border-color:transparent transparent transparent #f2ead8}',
      '.bd2-empty{opacity:.7;font-size:12px;text-align:center;padding:8px 0}',
      '.wc-foldrow{display:none!important}',
      '.wp-logo{display:none!important}',
      '.bd2-tools .bd2-timer-toggle{flex:1 1 0;min-width:0;cursor:pointer;',
      'border:1px solid #d9b26a66;border-radius:999px;background:#1c1710bf;color:#f2ead8;',
      'padding:8px 6px;font-size:13px;white-space:nowrap}',
      '.bd2-tools .bd2-timer-toggle.on{border-color:#d9b26a;color:#1c1710;background:#d9b26a;font-weight:700}',
      '.bd2-tools .bd2-timer-toggle:hover{background:#3c301e}',
      '.bd2-tools .bd2-timer-toggle.on:hover{background:#d9b26a}',
      '.bd2-tools .bd2-timer-secs{flex:0 0 auto;cursor:pointer;white-space:nowrap;',
      'color:#f2ead8;background:#1c1710bf;border:1px solid #d9b26a80;border-radius:999px;',
      'padding:8px 10px;font-size:12px}',
      '.bd2-tools .bd2-timer-secs:hover{background:#3c301e}',
      '.bd2-toast{position:fixed;left:50%;bottom:24px;transform:translateX(-50%);z-index:3000;',
      'background:#1c1710f2;color:#f6e3b4;border:1px solid #d9b26a;padding:8px 16px;',
      'border-radius:999px;font-size:13px;pointer-events:none}',
      '.wc-pageslab{display:none!important}',
      '.wc-panel{display:flex!important;flex-direction:column;left:auto!important;right:76px!important;',
      'top:12px!important;width:clamp(304px,19vw,380px)!important;max-width:calc(100vw - 108px)!important;',
      'max-height:calc(100vh - 24px)!important;padding:0 14px 14px!important;',
      'background:var(--wc-panel-bg,rgba(18,16,11,.92))!important;color:var(--wc-panel-text,#f2ead8)!important;',
      'border:1px solid rgba(217,178,106,.34)!important;border-radius:18px!important;',
      'box-shadow:0 26px 72px rgba(0,0,0,.55),inset 0 1px 0 rgba(255,255,255,.06)!important;',
      'backdrop-filter:blur(18px) saturate(1.12);scrollbar-width:thin!important;',
      'scrollbar-color:rgba(217,178,106,.5) transparent!important}',
      '.wc-panel>*{flex:0 0 auto}',
      '.wc-panel::-webkit-scrollbar{width:6px!important;height:0!important;display:block!important}',
      '.wc-panel::-webkit-scrollbar-track{background:transparent!important}',
      '.wc-panel::-webkit-scrollbar-thumb{background:rgba(217,178,106,.42)!important;border-radius:999px!important}',
      '.wc-panel__header{position:sticky!important;top:0!important;z-index:30;margin:0 -14px 10px!important;',
      'padding:13px 14px 11px!important;border-radius:18px 18px 0 0;',
      'background:#12100b!important;background:linear-gradient(var(--wc-panel-bg,rgba(18,16,11,.96)),',
      'var(--wc-panel-bg,rgba(18,16,11,.96))),#12100b!important;border-bottom:1px solid rgba(217,178,106,.22);',
      'backdrop-filter:blur(14px);gap:8px;font-family:Georgia,"Noto Serif CJK SC","Songti SC",serif!important;',
      'font-size:17px!important;font-weight:600!important;letter-spacing:.1em;color:var(--wc-accent,#d9b26a)!important}',
      '.wc-panel__close{width:34px!important;height:34px!important;min-width:34px;font-size:18px!important;',
      'display:inline-flex;align-items:center;justify-content:center;transition:background .16s,transform .16s}',
      '.wc-panel__close:hover{background:rgba(217,178,106,.24)!important}',
      '.wc-panel button:focus-visible,.wc-panel input:focus-visible,.wc-panel [role=button]:focus-visible{',
      'outline:2px solid var(--wc-accent,#d9b26a)!important;outline-offset:2px!important;',
      'box-shadow:0 0 0 4px rgba(217,178,106,.18)!important}',
      '.wc-panel .wc-row{margin-bottom:8px!important;padding:0;border:0}',
      '.wc-panel .wc-row__label{margin-bottom:6px!important;font-size:12.5px!important;letter-spacing:.02em;',
      'align-items:center;gap:6px;color:var(--wc-panel-text,#f2ead8)}',
      '.wc-panel .wc-row.bd2-group-start{position:relative;margin-top:15px!important;padding-top:14px!important;',
      'border-top:1px solid rgba(217,178,106,.16)!important}',
      '.wc-row.bd2-group-start::before{content:attr(data-bd2-group);display:block;margin:0 0 9px;font-size:10px;',
      'line-height:1;font-weight:600;letter-spacing:.18em;color:rgba(217,178,106,.82);text-transform:uppercase}',
      '.wc-panel .wc-row.bd2-pick-row{margin:0 0 10px!important}',
      '.bd2-pick-row>.wc-row__label{margin:0 0 8px!important;justify-content:space-between;',
      'font-family:Georgia,"Noto Serif CJK SC","Songti SC",serif!important;font-size:15px!important;',
      'font-weight:600;letter-spacing:.06em;color:var(--wc-accent,#d9b26a)!important}',
      '.bd2-pick-row>.wc-row__label>em{font-style:normal!important;font-family:ui-sans-serif,system-ui,sans-serif!important;',
      'font-size:10px!important;font-weight:500!important;letter-spacing:.08em!important;padding:2px 7px!important;',
      'opacity:1!important;border:1px solid rgba(217,178,106,.32)!important;border-radius:999px!important;',
      'color:rgba(242,234,216,.78)!important}',
      '.wc-panel .wc-seg{min-height:36px!important;padding:3px!important;background:rgba(0,0,0,.24)!important;',
      'border:1px solid rgba(217,178,106,.16)!important;align-items:stretch!important}',
      '.wc-panel .wc-seg__btn{min-height:28px!important;padding:6px 4px!important;font-size:12.5px!important;',
      'border-radius:999px!important;transition:color .16s}',
      '.wc-panel .wc-seg__btn:hover{color:#fff6df!important}',
      '.wc-panel .wc-elems{display:flex!important;gap:6px!important;align-items:center;margin:6px 0 8px}',
      '.wc-panel .wc-elems .wc-elem{flex:1 1 0;min-width:0;height:36px!important;min-height:36px!important;',
      'aspect-ratio:auto!important;padding:6px!important;display:inline-flex;align-items:center;justify-content:center;',
      'background:rgba(255,255,255,.035)!important;border:1px solid rgba(217,178,106,.24)!important;',
      'transition:background .16s,border-color .16s}',
      '.wc-panel .wc-elems .wc-elem:hover{background:rgba(217,178,106,.16)!important;',
      'border-color:rgba(217,178,106,.6)!important}',
      '.wc-panel .wc-numwrap{gap:4px!important}',
      '.wc-panel .wc-num{width:54px!important;height:28px!important;padding:4px 6px!important;',
      'font-size:12px!important;font-variant-numeric:tabular-nums!important;background:rgba(0,0,0,.26)!important;',
      'color:var(--wc-panel-text,#f2ead8)!important;border:1px solid rgba(217,178,106,.4)!important}',
      '.wc-panel .wc-num__unit{font-size:11px!important;opacity:.62!important}',
      '.wc-panel .wc-row input[type=range]{accent-color:var(--wc-accent,#d9b26a)!important;',
      'height:36px!important;margin:-8px 0!important}',
      '.wc-panel .wc-list{padding:5px!important;background:rgba(0,0,0,.24)!important;',
      'border:1px solid rgba(217,178,106,.22)!important;border-radius:14px!important;margin:0 0 4px!important}',
      '.wc-panel .wc-list__item{min-height:38px;height:auto!important;padding:8px 10px!important;',
      'font-size:13px!important;gap:8px;border-radius:999px!important}',
      '.wc-panel .wc-list__item:hover{background:rgba(217,178,106,.1)!important}',
      '.wc-panel .wc-list__item .bd2-heart{align-self:center;padding:6px 6px 6px 4px!important;margin-right:-4px}',
      '.wc-panel .wc-listnav{display:grid!important;grid-template-columns:minmax(0,1fr) auto auto auto;',
      'gap:6px!important;align-items:center!important;margin:4px 0 2px!important}',
      '.wc-panel .wc-listnav .wc-hint{color:#b8ad94!important;opacity:1!important;',
      'white-space:nowrap!important;overflow:hidden!important;',
      'text-overflow:ellipsis!important;text-align:left!important}',
      '.wc-panel .wc-listnav button.wc-listnav__btn{width:34px!important;height:34px!important;',
      'min-width:34px;min-height:34px}',
      '.bd2-tools{gap:8px!important;margin:0 0 8px!important}',
      '.bd2-tools .bd2-random{flex:0 0 40px!important;width:40px!important;height:38px!important;',
      'padding:0!important;display:inline-flex!important;align-items:center;justify-content:center;',
      'background:rgba(0,0,0,.26)!important;border-color:rgba(217,178,106,.42)!important}',
      '.bd2-random svg{width:16px;height:16px;display:block;fill:none;stroke:currentColor;stroke-width:2;',
      'stroke-linecap:round;stroke-linejoin:round}',
      '.bd2-tools .bd2-timer-toggle{display:inline-flex!important;align-items:center;justify-content:center;',
      'gap:6px;min-height:38px!important;padding:8px 10px!important;line-height:1.1;',
      'background:rgba(0,0,0,.26)!important;border-color:rgba(217,178,106,.42)!important}',
      '.bd2-timer-icon{display:inline-flex;flex:none;align-items:center;justify-content:center}',
      '.bd2-timer-icon svg{width:15px;height:15px;display:block;fill:none;stroke:currentColor;stroke-width:2;',
      'stroke-linecap:round;stroke-linejoin:round}',
      '.bd2-tools .bd2-timer-secs{min-height:38px!important;background:rgba(0,0,0,.26)!important;',
      'border-color:rgba(217,178,106,.42)!important}',
      '.wc-btn:not(.wc-btn--open){box-shadow:0 8px 24px rgba(0,0,0,.42),0 0 0 1px rgba(217,178,106,.34)!important}',
      '.wc-panel .wc-row.bd2-group-start{position:relative;margin-top:0!important;padding-top:0!important;border-top:0!important}',
      '.wc-panel .wc-row.bd2-group-start::before{content:none!important;display:none!important}',
      '.wc-panel .bd2-group-toggle{display:flex!important;align-items:center;justify-content:space-between;',
      'gap:8px;width:100%;min-height:38px;margin:0!important;padding:10px 2px 6px!important;',
      'border:0!important;border-top:1px solid rgba(217,178,106,.22)!important;background:none!important;',
      'cursor:pointer;font-family:Georgia,"Noto Serif CJK SC","Songti SC",serif!important;font-size:12px!important;',
      'font-weight:600!important;letter-spacing:.16em!important;color:#e4c58e!important;text-align:left;',
      'transition:color .16s}',
      '.wc-panel .bd2-group-toggle:hover{color:#fff0cf!important}',
      '.wc-panel .bd2-group-toggle__label{display:inline-flex;align-items:center;gap:6px}',
      '.bd2-toggle-chevron{display:inline-flex;flex:none;color:rgba(217,178,106,.72);transition:transform .18s ease}',
      '.bd2-toggle-chevron svg{width:15px;height:15px;display:block;fill:none;stroke:currentColor;',
      'stroke-width:2;stroke-linecap:round;stroke-linejoin:round}',
      '.wc-panel .bd2-group-toggle[aria-expanded="true"] .bd2-toggle-chevron{transform:rotate(180deg)}',
      '.wc-panel .bd2-group-toggle[data-bd2-group-toggle="stage"][aria-expanded="false"] ~ [data-bd2-group-member="stage"]{display:none!important}',
      '.wc-panel .bd2-group-toggle[data-bd2-group-toggle="sound"][aria-expanded="false"] ~ [data-bd2-group-member="sound"]{display:none!important}',
      '.wc-panel .bd2-group-toggle[data-bd2-group-toggle="panel"][aria-expanded="false"] ~ [data-bd2-group-member="panel"]{display:none!important}',
      '@media(max-height:800px){',
      '.wc-panel .wc-panel__header{padding:9px 14px 8px!important;margin-bottom:8px!important}',
      '.wc-panel .wc-row.bd2-pick-row{margin-bottom:8px!important}',
      '.wc-panel .wc-seg{min-height:34px!important;margin-top:4px!important}',
      '.wc-panel .wc-elems{margin:4px 0 6px!important}',
      '.wc-panel .wc-elems .wc-elem{height:34px!important;min-height:34px!important}',
      '.wc-panel .bd2-tools{margin-bottom:6px!important}',
      '.wc-panel .bd2-tools .bd2-random,.wc-panel .bd2-tools .bd2-timer-toggle,',
      '.wc-panel .bd2-tools .bd2-timer-secs{min-height:36px!important;height:36px!important}',
      '.wc-panel .wc-list{padding:4px!important;margin-bottom:2px!important}',
      '.wc-panel .wc-list__item{min-height:34px!important;padding:5px 10px!important}',
      '.wc-panel .wc-list__item .bd2-heart{padding:3px 6px 3px 4px!important}',
      '.wc-panel .wc-listnav{margin:2px 0!important}',
      '.wc-panel .wc-listnav button.wc-listnav__btn{width:32px!important;height:32px!important;'
        + 'min-width:32px!important;min-height:32px!important}',
      '.wc-panel .bd2-group-toggle{min-height:34px!important;padding:7px 2px 5px!important}',
      '}'
    ].join('');
    document.head.appendChild(st);
  }
  function heartSvg(on) {
    var ns = 'http://www.w3.org/2000/svg';
    var svg = document.createElementNS(ns, 'svg');
    svg.setAttribute('viewBox', '0 0 24 24');
    svg.setAttribute('aria-hidden', 'true');
    if (on) svg.setAttribute('data-fill', '1');
    var path = document.createElementNS(ns, 'path');
    path.setAttribute('d', 'M12 20.4 4.6 13a4.6 4.6 0 0 1 6.5-6.5l.9.9.9-.9A4.6 4.6 0 0 1 19.4 13z');
    svg.appendChild(path);
    return svg;
  }
  function setHeart(el, on) {
    var has = el.querySelector('svg');
    if (!has) { el.appendChild(heartSvg(on)); return; }
    var filled = has.getAttribute('data-fill') === '1';
    if (filled !== on) {
      if (on) has.setAttribute('data-fill', '1'); else has.removeAttribute('data-fill');
    }
  }
  function syncAttr(node, name, value) {
    if (node && node.getAttribute(name) !== value) node.setAttribute(name, value);
  }
  function syncText(node, text) {
    if (node && node.textContent !== text) node.textContent = text;
  }
  function toggleClass(node, name, on) {
    if (!node) return;
    if (node.classList.contains(name) !== !!on) node.classList.toggle(name, !!on);
  }
  function strokeSvg(paths) {
    var ns = 'http://www.w3.org/2000/svg';
    var svg = document.createElementNS(ns, 'svg');
    svg.setAttribute('viewBox', '0 0 24 24');
    svg.setAttribute('aria-hidden', 'true');
    svg.setAttribute('focusable', 'false');
    paths.forEach(function (d) {
      var p = document.createElementNS(ns, 'path');
      p.setAttribute('d', d);
      svg.appendChild(p);
    });
    return svg;
  }
  function saveGroups() {
    try { localStorage.setItem(LS_GROUPS, JSON.stringify(openGroups)); } catch (e) {}
  }
  function groupLabel(id) {
    for (var i = 0; i < GROUPS.length; i++) if (GROUPS[i].id === id) return t(GROUPS[i].key);
    return id;
  }
  function syncGroupToggles() {
    var panel = document.querySelector(SEL.panel);
    if (!panel) return;
    for (var i = 0; i < panel.children.length; i++) {
      var btn = panel.children[i];
      if (!btn.classList || !btn.classList.contains('bd2-group-toggle')) continue;
      var id = btn.getAttribute('data-bd2-group-toggle');
      if (!id || typeof openGroups[id] !== 'boolean') continue;
      var open = openGroups[id];
      var label = groupLabel(id);
      syncAttr(btn, 'aria-expanded', open ? 'true' : 'false');
      syncAttr(btn, 'aria-label', t(open ? 'collapseLabel' : 'expandLabel', { group: label }));
      var text = btn.querySelector('.bd2-group-toggle__label');
      syncText(text, label);
    }
  }
  function toggleGroup(id) {
    if (!Object.prototype.hasOwnProperty.call(openGroups, id) ||
        typeof openGroups[id] !== 'boolean') return;
    openGroups[id] = !openGroups[id];
    saveGroups();
    syncGroupToggles();
  }
  function groupToggle(id) {
    var btn = document.createElement('button');
    btn.type = 'button';
    btn.className = 'bd2-group-toggle';
    btn.setAttribute('data-bd2-group-toggle', id);
    var label = document.createElement('span');
    label.className = 'bd2-group-toggle__label';
    var chevron = document.createElement('span');
    chevron.className = 'bd2-toggle-chevron';
    chevron.setAttribute('aria-hidden', 'true');
    chevron.appendChild(strokeSvg(['m6 9 6 6 6-6']));
    btn.appendChild(label);
    btn.appendChild(chevron);
    btn.addEventListener('click', function () { toggleGroup(id); });
    return btn;
  }
  function shuffleSvg() {
    return strokeSvg(['M16 3h5v5', 'M4 20 21 3', 'M21 16v5h-5', 'm15 15 6 6', 'm4 4 5 5']);
  }
  function clockSvg() {
    return strokeSvg(['M12 3a9 9 0 1 0 0 18 9 9 0 0 0 0-18Z', 'M12 7v5l3 2']);
  }
  /* 面板顺序与分组：把 Vue 渲染的整行“角色选择”移到标题后，用 class 标记分组与可访问性。 */
  function directRows(panel) {
    var out = [];
    for (var i = 0; i < panel.children.length; i++) {
      var el = panel.children[i];
      if (el.classList && el.classList.contains('wc-row')) out.push(el);
    }
    return out;
  }
  function decoratePanel() {
    var panel = document.querySelector(SEL.panel);
    if (!panel) return;
    var lang = curLang();
    if (document.documentElement) {
      syncAttr(document.documentElement, 'lang', lang === 'zh' ? 'zh-CN' : lang);
    }
    var header = null;
    for (var h = 0; h < panel.children.length; h++) {
      if (panel.children[h].classList.contains('wc-panel__header')) { header = panel.children[h]; break; }
    }
    var rows = directRows(panel);
    var pick = null;
    for (var i = 0; i < rows.length; i++) {
      if (rows[i].querySelector('.wc-list, .wc-elems, .wc-listnav')) { pick = rows[i]; break; }
    }
    if (pick) toggleClass(pick, 'bd2-pick-row', true);
    if (header && pick && pick.previousElementSibling !== header) {
      panel.insertBefore(pick, header.nextSibling);
    }
    if (header) {
      var titleNode = null;
      for (var s = 0; s < header.children.length; s++) {
        if (header.children[s].tagName === 'SPAN') { titleNode = header.children[s]; break; }
      }
      syncText(titleNode, t('panelTitle'));
      syncAttr(header.querySelector('.wc-panel__close'), 'aria-label', t('closeLabel'));
    }
    rows = directRows(panel);
    var pickIdx = rows.indexOf(pick);
    var stageRow = pickIdx >= 0 && rows[pickIdx + 1] ? rows[pickIdx + 1] : (pick ? null : rows[0]);
    var voiceSeg = panel.querySelector('.bd2-voice-seg');
    var voiceRow = voiceSeg && voiceSeg.parentNode && voiceSeg.parentNode.classList &&
      voiceSeg.parentNode.classList.contains('wc-row') ? voiceSeg.parentNode : null;
    var voiceIdx = rows.indexOf(voiceRow);
    var soundRow = voiceIdx > 0 ? rows[voiceIdx - 1] : null;
    var lastFps = -1;
    for (var f = 0; f < rows.length; f++) {
      if (rows[f].classList.contains('bd2-fps-row')) lastFps = f;
    }
    var panelRow = lastFps >= 0 && rows[lastFps + 1] ? rows[lastFps + 1] : null;
    for (var c = 0; c < rows.length; c++) {
      toggleClass(rows[c], 'bd2-group-start', false);
      if (rows[c].hasAttribute('data-bd2-group')) {
        rows[c].removeAttribute('data-bd2-group');
        if (rows[c].getAttribute('role') === 'group') {
          rows[c].removeAttribute('role');
          rows[c].removeAttribute('aria-label');
        }
      }
    }
    var mark = function (row, label) {
      if (!row) return;
      toggleClass(row, 'bd2-group-start', true);
      if (row.getAttribute('data-bd2-group') !== label) row.setAttribute('data-bd2-group', label);
      syncAttr(row, 'role', 'group');
      syncAttr(row, 'aria-label', label);
    };
    var startRows = { stage: stageRow, sound: soundRow, panel: panelRow };
    var defs = [];
    for (var gi = 0; gi < GROUPS.length; gi++) {
      var gdef = GROUPS[gi];
      var grow = startRows[gdef.id];
      if (grow && grow.parentNode === panel) {
        defs.push({ id: gdef.id, row: grow, label: t(gdef.key) });
      }
    }
    defs.sort(function (a, b) {
      return Array.prototype.indexOf.call(panel.children, a.row) -
        Array.prototype.indexOf.call(panel.children, b.row);
    });
    var panelKids = Array.prototype.slice.call(panel.children);
    for (var pk = 0; pk < panelKids.length; pk++) {
      var kid = panelKids[pk];
      if (kid.classList && kid.classList.contains('bd2-group-toggle')) {
        var kidId = kid.getAttribute('data-bd2-group-toggle');
        var still = false;
        for (var di = 0; di < defs.length; di++) if (defs[di].id === kidId) still = true;
        if (!still) panel.removeChild(kid);
      } else if (kid.hasAttribute && kid.hasAttribute('data-bd2-group-member')) {
        kid.removeAttribute('data-bd2-group-member');
      }
    }
    for (var gd = 0; gd < defs.length; gd++) {
      var def = defs[gd];
      mark(def.row, def.label);
      var toggle = null;
      for (var tc = 0; tc < panel.children.length; tc++) {
        var candidate = panel.children[tc];
        if (candidate.classList && candidate.classList.contains('bd2-group-toggle') &&
            candidate.getAttribute('data-bd2-group-toggle') === def.id) {
          toggle = candidate;
          break;
        }
      }
      if (!toggle) {
        toggle = groupToggle(def.id);
        panel.insertBefore(toggle, def.row);
      } else if (toggle.nextElementSibling !== def.row) {
        panel.insertBefore(toggle, def.row);
      }
      var stopRow = gd + 1 < defs.length ? defs[gd + 1].row : null;
      var node = def.row, controlled = [], mi = 0;
      while (node) {
        if (node === stopRow) break;
        if (node.nodeType === 1 && !node.classList.contains('bd2-group-toggle') &&
            !node.classList.contains('wc-pageslab')) {
          syncAttr(node, 'data-bd2-group-member', def.id);
          if (!node.id) node.id = 'bd2-group-' + def.id + '-' + mi;
          controlled.push(node.id);
          mi++;
        }
        node = node.nextElementSibling;
      }
      syncAttr(toggle, 'aria-controls', controlled.join(' '));
    }
    syncGroupToggles();

    for (var ir = 0; ir < rows.length; ir++) {
      var rowLabel = rows[ir].querySelector('.wc-row__label > span');
      var rowText = rowLabel ? String(rowLabel.textContent || '').trim() : '';
      if (!rowText) continue;
      var range = rows[ir].querySelector('input[type=range]');
      var num = rows[ir].querySelector('input.wc-num');
      if (range) syncAttr(range, 'aria-label', rowText);
      if (num) syncAttr(num, 'aria-label', t('numLabel', { label: rowText }));
    }
    var navButtons = panel.querySelectorAll('.wc-listnav__btn');
    if (navButtons[0]) syncAttr(navButtons[0], 'aria-label', t('prevLabel'));
    if (navButtons[1]) syncAttr(navButtons[1], 'aria-label', t('nextLabel'));

    var segs = panel.querySelectorAll('.wc-seg');
    for (var g = 0; g < segs.length; g++) {
      var seg = segs[g];
      if (!seg.getAttribute('role')) syncAttr(seg, 'role', 'group');
      var segBtns = seg.querySelectorAll('.wc-seg__btn');
      if (segBtns.length === 3 && !seg.classList.contains('bd2-voice-seg') &&
          !seg.classList.contains('bd2-fps-seg')) {
        syncAttr(seg, 'aria-label', t('langGroup'));
      }
      for (var b = 0; b < segBtns.length; b++) {
        syncAttr(segBtns[b], 'aria-pressed', segBtns[b].classList.contains('wc-seg__btn--active') ? 'true' : 'false');
      }
    }
    var elemBtns = panel.querySelectorAll('.wc-elem:not(.bd2-fav)');
    var elemNames = ELEM_NAMES[lang] || ELEM_NAMES.zh;
    for (var e = 0; e < elemBtns.length; e++) {
      var elem = elemBtns[e];
      var label = elemNames[e];
      if (!label) { var img = elem.querySelector('img'); label = img ? (img.getAttribute('alt') || '') : ''; }
      if (label) syncAttr(elem, 'aria-label', t('elemGroup') + ': ' + label);
      syncAttr(elem, 'aria-pressed', elem.classList.contains('wc-elem--active') ? 'true' : 'false');
    }
    var items = panel.querySelectorAll('.wc-list__item');
    for (var k = 0; k < items.length; k++) {
      var activeItem = items[k].classList.contains('wc-list__item--active') ||
        items[k].classList.contains('wc-list__item--selected');
      if (activeItem) syncAttr(items[k], 'aria-current', 'true');
      else if (items[k].hasAttribute('aria-current')) items[k].removeAttribute('aria-current');
    }
  }
  function toast(msg) {
    var t = document.createElement('div');
    t.className = 'bd2-toast'; t.textContent = msg;
    document.body.appendChild(t);
    setTimeout(function () { t.remove(); }, 1800);
  }
  function curLang() {
    // 角色名语言组恒为 3 段（中/日/英）；语音补丁新增的 2 段 JP/KR 组必须排除，
    // 帧率面板新增的 2×3 段组也必须排除，否则全局索引错位
    // （语音 KR→误判 UI 日语；帧率 60/跟随→误判语言）。按 3 段认组，兼容无标记的老 bundle。
    var groups = document.querySelectorAll('.wc-seg');
    var btns = null;
    for (var g = 0; g < groups.length; g++) {
      var box = groups[g];
      if (box.classList.contains('bd2-voice-seg')) continue;
      if (box.classList.contains('bd2-fps-seg')) continue;
      if (box.getAttribute('aria-label') === 'voice language') continue;
      var b = box.querySelectorAll('.wc-seg__btn');
      if (b.length === 3) { btns = b; break; }
    }
    if (!btns) btns = document.querySelectorAll('.wc-seg:not(.bd2-voice-seg):not(.bd2-fps-seg) .wc-seg__btn');
    btns = Array.prototype.slice.call(btns);
    var i = btns.findIndex(function (b) { return b.classList.contains('wc-seg__btn--active'); });
    return LANGS[i] || 'zh';
  }
  function cleanText(btn) {
    var t = (btn.textContent || '').replace(/[❤️♡]/g, '').trim();
    TAGS.forEach(function (tag) { if (t.endsWith(tag)) t = t.slice(0, -tag.length).trim(); });
    return t;
  }
  function buildIndex() {
    IDX = { zh: {}, ja: {}, en: {} };
    Object.keys(DB.names).forEach(function (id) {
      var n = DB.names[id];
      if (n.zh && !IDX.zh[n.zh]) IDX.zh[n.zh] = id;
      if (n.ja && !IDX.ja[n.ja]) IDX.ja[n.ja] = id;
      if (n.en && !IDX.en[n.en]) IDX.en[n.en] = id;
    });
  }
  function idFromButton(btn) {
    if (!DB) return null;
    var t = cleanText(btn);
    if (t) {
      var langs = [curLang(), 'zh', 'ja', 'en'];
      for (var k = 0; k < langs.length; k++) {
        var hit = IDX[langs[k]][t];
        if (hit) return hit;
      }
    }
    // 兜底：按行位置映射（文本改名/截断时仍可用）
    var row = pageButtons().indexOf(btn);
    if (row < 0) return null;
    var ids = listIds();
    return ids[(curPage() - 1) * PAGE + row] || null;
  }
  function activeElem() {
    var btns = Array.prototype.slice.call(document.querySelectorAll(SEL.elem));
    var i = btns.findIndex(function (b) { return b.classList.contains('wc-elem--active'); });
    return i < 0 ? null : ELEMS[i] || null;
  }
  /* 列表真实顺序＝store.characters（DB.order 与之不同：NPC 在最前） */
  function listIds() {
    if (!DB) return [];
    var ids = null;
    var st = piniaCharStore();
    if (st && st.characters && st.characters.length) {
      ids = st.characters.map(function (c) { return c.id; });
    }
    if (!ids || !ids.length) ids = DB.order.slice();
    var el = activeElem();
    return el ? ids.filter(function (id) { return DB.elem[id] === el; }) : ids;
  }
  function favIds() {
    if (!DB) return [];
    return DB.order.filter(function (id) { return favs.has(id); });
  }
  function candidates() { return favOnly ? favIds() : listIds(); }
  /* 页码文案随语言变（第 a/b 页 · a/b ページ · Page a of b），按两个数字取 */
  function pageNums() {
    var el = document.querySelector(SEL.page);
    var m = el && /(\d+)\D+(\d+)/.exec(el.textContent || '');
    return m ? { cur: Math.max(1, parseInt(m[1], 10)), total: Math.max(1, parseInt(m[2], 10)) }
             : { cur: 1, total: 1 };
  }
  function totalPages() { return pageNums().total; }
  function curPage() { return pageNums().cur; }
  function pageButtons() { return Array.prototype.slice.call(document.querySelectorAll(SEL.item)); }
  function curChar() {
    var m = /[?&]char=([^&]*)/.exec(location.search || '');
    return m ? decodeURIComponent(m[1]) : '';
  }
  function displayOf(id) {
    if (!DB || !DB.names[id]) return null;
    var L = curLang();
    return DB.names[id][L] || DB.names[id].en;
  }
  function waitUntil(pred, timeout) {
    return new Promise(function (resolve) {
      var t0 = Date.now();
      (function poll() {
        var ok = false;
        try { ok = !!pred(); } catch (e) {}
        if (ok) return resolve(true);
        if (Date.now() - t0 > (timeout || 600)) return resolve(false);
        setTimeout(poll, 16);
      })();
    });
  }
  function navBtns() { return Array.prototype.slice.call(document.querySelectorAll(SEL.navBtn)); }
  async function gotoPage(target) {
    if (curPage() === target) return true;
    var bs0 = navBtns();
    if (bs0.length < 2) return false;
    var total = totalPages();
    var cur0 = curPage();
    var fwd = ((target - cur0) % total + total) % total;
    var back = total - fwd;
    var n = Math.min(fwd, back);
    if (n > 200) return false;
    var btn = fwd <= back ? bs0[1] : bs0[0];
    for (var i = 0; i < n; i++) btn.click();          // 先试批量连点（一次渲染）
    if (await waitUntil(function () { return curPage() === target; }, 1500)) return true;
    // 兜底：一步一页，每步都等到页码真的变了再继续（慢机器也稳）
    for (var g = 0; g < total + 3; g++) {
      var cur = curPage();
      if (cur === target) return true;
      var bs = navBtns();
      if (bs.length < 2) return false;
      var f2 = ((target - cur) % total + total) % total;
      (f2 <= total - f2 ? bs[1] : bs[0]).click();
      var prev = cur;
      if (!(await waitUntil(function () { return curPage() !== prev; }, 2000))) return false;
    }
    return curPage() === target;
  }

  function pageHas(id) {
    var want = displayOf(id);
    if (!want) return false;
    var btns = pageButtons();
    for (var i = 0; i < btns.length; i++) if (cleanText(btns[i]) === want) return true;
    return false;
  }

  function piniaCharStore() {
    try {
      var app = document.querySelector('#app').__vue_app__;
      var p = app && app._context && app._context.provides;
      if (!p) return null;
      var syms = Object.getOwnPropertySymbols(p);
      for (var i = 0; i < syms.length; i++) {
        var v = p[syms[i]];
        if (v && v.state && v.state.value && v.state.value.characterStore) {
          return v.state.value.characterStore;
        }
      }
    } catch (e) {}
    return null;
  }
  /* 优先直接改 store（无需面板/翻页）；拿不到再退回点列表 */
  async function setCharacter(id) {
    var st = piniaCharStore();
    if (st) {
      try {
        if (st.selectedCharacterId !== id) {
          st.selectedCharacterId = id;
          st.animationCategory = 'character';
          st.selectedAnimation = 'idle';
          st.selectedSkin = 'default';
        }
        if (await waitUntil(function () { return st.selectedCharacterId === id; }, 1500)) return true;
      } catch (e) {}
    }
    return selectId(id);
  }
  /* 旧路径：清属性过滤 → 翻到该角色所在页 → 点命中项（面板打开时兜底） */
  async function selectId(id) {
    navigating = true;
    try {
      var act = document.querySelector('.wc-elem:not(.bd2-fav).wc-elem--active');
      if (act) {
        act.click();
        await waitUntil(function () { return !document.querySelector('.wc-elem:not(.bd2-fav).wc-elem--active'); }, 400);
      }
      var idx = listIds().indexOf(id);
      if (idx < 0) return false;
      await gotoPage(Math.floor(idx / PAGE) + 1);
      var want = displayOf(id);
      for (var tries = 0; tries <= totalPages(); tries++) {
        if (pageHas(id)) {
          var bs = pageButtons();
          for (var i = 0; i < bs.length; i++) {
            if (want && cleanText(bs[i]) === want) { bs[i].click(); return true; }
          }
        }
        var before = curPage();
        var nav = navBtns();
        if (nav.length < 2) return false;
        nav[1].click();
        if (!(await waitUntil(function () { return curPage() !== before; }, 2000))) return false;
      }
      return false;
    } finally {
      navigating = false;
      lastFavKey = '';
      schedule();
    }
  }
  /* 随机后把列表翻到该角色所在页，方便直接点❤（不改选中，只翻页） */
  async function syncListTo(id) {
    try {
      if (favOnly) {
        var fi = favIds().indexOf(id);
        if (fi < 0) return false;
        favPage = Math.floor(fi / PAGE) + 1;
        lastFavKey = '';
        renderFavList();
        return true;
      }
      if (!panelVisible() || !document.querySelector(SEL.list)) return false;
      var list = document.querySelector(SEL.list);
      if (list.style.display === 'none') return false;
      if (!pageHas(id)) {
        var idx = listIds().indexOf(id);       // 保留当前属性过滤，按列表真实顺序算页
        if (idx >= 0) {
          var target = Math.floor(idx / PAGE) + 1;
          if (curPage() !== target) await gotoPage(target);
        }
        // 兜底：顺序/过滤与本地判断不一致时逐页找（最多一圈）
        for (var g = 0; g < totalPages() && !pageHas(id); g++) {
          var before = curPage();
          var nav = navBtns();
          if (nav.length < 2) return false;
          nav[1].click();
          if (!(await waitUntil(function () { return curPage() !== before; }, 1500))) return false;
        }
      }
      if (!pageHas(id)) return false;
      paintHearts();
      if (list.scrollIntoView) list.scrollIntoView({ block: 'nearest' });
      schedule();
      return true;
    } catch (e) { return false; }
  }
  /* 原列表条目右侧心形 */
  function paintHearts() {
    pageButtons().forEach(function (btn) {
      var id = idFromButton(btn);
      var h = btn.querySelector(':scope > .bd2-heart');
      if (!id) { if (h) h.remove(); return; }
      if (!h) {
        h = document.createElement('span');
        h.className = 'bd2-heart'; h.setAttribute('role', 'button');
        h.addEventListener('pointerdown', function (e) { e.stopPropagation(); });
        h.addEventListener('click', function (e) {
          e.stopPropagation(); e.preventDefault();
          try {
            var cid = idFromButton(btn); if (!cid) return;
            if (favs.has(cid)) favs.delete(cid); else favs.add(cid);
            save(); lastFavKey = ''; paintHearts(); paintFavTab(); applyMode();
          } catch (err) {}
        });
        btn.appendChild(h);
      }
      var on = favs.has(id);
      setHeart(h, on);
      syncAttr(h, 'aria-label', t('favAria', { name: cleanText(btn) }));
      if (h.classList.contains('on') !== on) h.classList.toggle('on', on);
    });
  }
  /* 收藏独立列表（自建分页，不受原列表 39 页影响） */
  function renderFavList() {
    var host = document.querySelector(SEL.list);
    if (!host) return;
    var box = document.querySelector('.bd2-favlist');
    var nav = document.querySelector('.bd2-fnav');
    if (!favOnly) {
      if (box && box.style.display !== 'none') box.style.display = 'none';
      if (nav && nav.style.display !== 'none') nav.style.display = 'none';
      lastFavKey = '';
      return;
    }
    var ids = favIds();
    var total = Math.max(1, Math.ceil(ids.length / PAGE));
    if (favPage > total) favPage = total;
    if (favPage < 1) favPage = 1;
    var slice = ids.slice((favPage - 1) * PAGE, favPage * PAGE);
    var key = curLang() + '|' + favPage + '|' + curChar() + '|' + slice.join(',');
    if (key === lastFavKey && box && nav) {
      if (box.style.display === 'none') box.style.display = '';
      if (nav.style.display === 'none') nav.style.display = '';
      return;
    }
    lastFavKey = key;
    if (!box) {
      box = document.createElement('div'); box.className = 'bd2-favlist';
      host.parentNode.insertBefore(box, host.nextSibling);
    }
    if (!nav) {
      nav = document.createElement('div'); nav.className = 'bd2-fnav';
      box.parentNode.insertBefore(nav, box.nextSibling);
    }
    box.style.display = ''; nav.style.display = '';
    box.textContent = '';
    nav.textContent = '';
    if (!slice.length) {
      var e = document.createElement('div');
      e.className = 'bd2-empty';
      e.textContent = t('favEmpty');
      box.appendChild(e);
    } else {
      slice.forEach(function (id) {
        var item = document.createElement('button');
        item.type = 'button';
        item.className = 'bd2-fitem' + (id === curChar() ? ' bd2-fitem--active' : '');
        var name = document.createElement('span');
        name.className = 'bd2-fname';
        name.textContent = displayOf(id) || id;
        var h = document.createElement('span');
        h.className = 'bd2-heart on';
        h.appendChild(heartSvg(true));
        h.addEventListener('pointerdown', function (e) { e.stopPropagation(); });
        h.addEventListener('click', function (e) {
          e.stopPropagation(); e.preventDefault();
          favs.delete(id); save(); lastFavKey = ''; paintFavTab(); renderFavList(); paintHearts();
        });
        item.appendChild(name); item.appendChild(h);
        item.addEventListener('click', function (e) {
          e.stopPropagation();
          try { if (id === curChar()) return; } catch (err) {}
          setCharacter(id);
        });
        box.appendChild(item);
      });
    }
    var prev = document.createElement('button');
    prev.type = 'button';
    prev.setAttribute('aria-label', t('prevLabel'));
    var prevTri = document.createElement('span');
    prevTri.className = 'bd2-tri bd2-tri--left'; prev.appendChild(prevTri);
    prev.addEventListener('click', function () {
      favPage = favPage > 1 ? favPage - 1 : total; lastFavKey = ''; renderFavList();
    });
    var next = document.createElement('button');
    next.type = 'button';
    next.setAttribute('aria-label', t('nextLabel'));
    var nextTri = document.createElement('span');
    nextTri.className = 'bd2-tri bd2-tri--right'; next.appendChild(nextTri);
    next.addEventListener('click', function () {
      favPage = favPage < total ? favPage + 1 : 1; lastFavKey = ''; renderFavList();
    });
    var info = document.createElement('span');
    info.textContent = t('pageInfo', { a: favPage, b: total, n: ids.length });
    nav.appendChild(info); nav.appendChild(prev); nav.appendChild(next);
  }
  /* 属性行第 7 个图标：收藏类目 */
  function paintFavTab() {
    var row = document.querySelector('.wc-elems');
    if (!row) return;
    var favBtn = row.querySelector('.bd2-fav');
    if (!favBtn) {
      favBtn = document.createElement('button');
      favBtn.type = 'button'; favBtn.className = 'wc-elem bd2-fav';
      // Vue scoped 样式需要 data-v-xxx 属性，否则 .wc-elem 的盒子样式不生效
      var ref = row.querySelector('.wc-elem');
      if (ref) {
        Array.prototype.forEach.call(ref.attributes, function (a) {
          if (/^data-v-/.test(a.name) && !favBtn.hasAttribute(a.name)) favBtn.setAttribute(a.name, '');
        });
      }
      favBtn.addEventListener('click', function (e) {
        e.stopPropagation();
        try {
          if (!favOnly) {
            favOnly = true; favPage = 1; save();
            clearElemFilter();          // 清属性选择（异步，期间不自动退出）
          } else { favOnly = false; save(); }
          lastFavKey = ''; paintFavTab(); applyMode();
        } catch (err) {}
      });
      row.appendChild(favBtn);
    }
    setHeart(favBtn, favOnly);
    if (favBtn.classList.contains('on') !== favOnly) favBtn.classList.toggle('on', favOnly);
    if (favBtn.classList.contains('wc-elem--active') !== favOnly) {
      favBtn.classList.toggle('wc-elem--active', favOnly);
    }
    syncAttr(favBtn, 'aria-label', t('favTab'));
    syncAttr(favBtn, 'aria-pressed', favOnly ? 'true' : 'false');
  }
  function paintTools() {
    var panel = document.querySelector(SEL.panel);
    var list = document.querySelector(SEL.list);
    if (!panel || !list) return;
    var olds = panel.querySelectorAll('.bd2-tools');
    for (var k = 1; k < olds.length; k++) olds[k].remove();
    var row = panel.querySelector('.bd2-tools');
    if (!row) {
      row = document.createElement('div');
      row.className = 'bd2-tools';
      var r = document.createElement('button');
      r.type = 'button'; r.className = 'bd2-random';
      r.addEventListener('click', function () { randomPick(); });
      row.appendChild(r);
      list.parentNode.insertBefore(row, list);
    }
    var rr = row.querySelector('.bd2-random');
    if (rr) {
      if (!rr.querySelector('svg')) {
        rr.textContent = '';
        rr.appendChild(shuffleSvg());
      }
      syncAttr(rr, 'aria-label', t('randomLabel'));
    }
  }
  function positionTools() {
    var r = document.querySelector('.bd2-tools');
    var list = document.querySelector(SEL.list);
    if (!r || !list || !list.parentNode) return;
    if (r.nextSibling === list && r.parentNode === list.parentNode) return;
    list.parentNode.insertBefore(r, list);
  }
  /* 收藏模式：隐藏原列表，显示收藏列表 */
  function applyMode() {
    var list = document.querySelector(SEL.list);
    var navRow = document.querySelector('.wc-listnav');
    if (!list) return;
    if (favOnly) {
      if (list.style.display !== 'none') list.style.display = 'none';
      if (navRow && navRow.style.display !== 'none') navRow.style.display = 'none';
    } else {
      if (list.style.display !== '') list.style.display = '';
      if (navRow && navRow.style.display !== '') navRow.style.display = '';
    }
    renderFavList();
    positionTools();
  }
  function shuffled(arr) {
    for (var i = arr.length - 1; i > 0; i--) {
      var j = Math.floor(Math.random() * (i + 1));
      var t = arr[i]; arr[i] = arr[j]; arr[j] = t;
    }
    return arr;
  }
  function nextPick(ids) {
    var key = ids.join('|');
    if (key !== bagKey) {                 // 候选集变了 → 重开一轮
      bagKey = key; bag = shuffled(ids.slice()); lastPick = '';
    }
    if (!bag.length) {                    // 一轮用完 → 重新洗牌，且不与上次重复
      bag = shuffled(ids.slice());
      if (bag.length > 1 && bag[bag.length - 1] === lastPick) {
        var k = Math.floor(Math.random() * (bag.length - 1));
        var t = bag[bag.length - 1]; bag[bag.length - 1] = bag[k]; bag[k] = t;
      }
    }
    lastPick = bag.pop();
    return lastPick;
  }
  function secsLabel(n) {
    if (n < 60) return t('durSec', { n: n });
    if (n % 60 === 0 && n < 3600) return t('durMin', { n: n / 60 });
    if (n === 3600) return t('durHour');
    return t('durMinSec', { m: Math.floor(n / 60), s: n % 60 });
  }
  function panelVisible() {
    var el = document.querySelector(SEL.panel);
    return !!el && el.getClientRects().length > 0;
  }
  function paintTimerLabel() {
    var row = document.querySelector('.bd2-tools');
    var b = row && row.querySelector('.bd2-timer-toggle');
    if (!b) return;
    var txt;
    if (!timerOn) txt = t('timerOff');
    else if (panelVisible()) txt = t('timerWait');
    else txt = t('timerCount', { n: Math.max(0, Math.ceil((timerNextAt - Date.now()) / 1000)) });
    txt = txt.replace(/^⏱\s*/, '');
    var textNode = b.querySelector('.bd2-timer-text');
    if (textNode) syncText(textNode, txt); else syncText(b, txt);
    toggleClass(b, 'on', timerOn);
    syncAttr(b, 'aria-pressed', timerOn ? 'true' : 'false');
  }
  function stopTimer() {
    if (timerHandle) { clearTimeout(timerHandle); timerHandle = null; }
    if (timerUi) { clearInterval(timerUi); timerUi = null; }
    timerNextAt = 0;
  }
  function startTimer() {
    stopTimer();
    if (!timerOn) { paintTimerLabel(); return; }
    timerNextAt = Date.now() + timerSecs * 1000;
    timerHandle = setTimeout(timerFire, timerSecs * 1000);
    timerUi = setInterval(paintTimerLabel, 500);
    paintTimerLabel();
  }
  function timerFire() {
    timerHandle = null;
    if (!timerOn) return;
    if (panelVisible() || timerBusy) {           // 面板开着就先等着，不打断选人
      timerNextAt = Date.now() + 1000;
      timerHandle = setTimeout(timerFire, 1000);
      return;
    }
    timerBusy = true;
    Promise.resolve()
      .then(function () { return randomPick(true); })
      .catch(function () {})
      .then(function () { timerBusy = false; if (timerOn) startTimer(); });
  }
  function paintTimer() {
    var row = document.querySelector('.bd2-tools');
    if (!row) return;
    if (!row.querySelector('.bd2-timer-toggle')) {
      var btn = document.createElement('button');
      btn.type = 'button'; btn.className = 'bd2-timer-toggle';
      var icon = document.createElement('span');
      icon.className = 'bd2-timer-icon';
      icon.setAttribute('aria-hidden', 'true');
      icon.appendChild(clockSvg());
      var textNode = document.createElement('span');
      textNode.className = 'bd2-timer-text';
      btn.appendChild(icon); btn.appendChild(textNode);
      btn.addEventListener('click', function () {
        timerOn = !timerOn; save(); paintTimer();
        if (timerOn) startTimer(); else stopTimer();
      });
      var step = document.createElement('button');
      step.type = 'button'; step.className = 'bd2-timer-secs';
      step.addEventListener('click', function () {
        var i = TIMER_STEPS.indexOf(timerSecs);
        timerSecs = TIMER_STEPS[(i + 1) % TIMER_STEPS.length];
        if (!timerOn) timerOn = true;            // 设间隔即视为启用
        save(); paintTimer(); startTimer();
      });
      row.appendChild(btn); row.appendChild(step);
    }
    paintTimerLabel();
    var i2 = row.querySelector('.bd2-timer-secs');
    var label = secsLabel(timerSecs);
    syncText(i2, label);
    syncAttr(i2, 'aria-label', t('secsAria', { s: label }));
  }
  async function randomPick(quiet) {
    var ids = candidates();
    if (!ids.length) { toast(favOnly ? t('emptyFav') : t('emptyList')); return; }
    var id = nextPick(ids);
    if (ids.length > 1 && id === curChar()) id = nextPick(ids);   // 尽量别选中当前这个
    var ok = await setCharacter(id);
    var jumped = await syncListTo(id);   // 跳到该角色所在页，方便直接点❤
    var pageNow = favOnly ? favPage : curPage();
    var pageTotal = favOnly ? Math.max(1, Math.ceil(favIds().length / PAGE)) : totalPages();
    if (window.__bd2fav) window.__bd2fav.lastJump = { id: id, page: pageNow, jumped: jumped };
    if (quiet) return;   // 定时轮播不打扰：面板关着时弹 toast 是噪音
    var name = displayOf(id) || id;
    var where = t('lp') + t('pageShort', { a: pageNow, b: pageTotal }) + t('rp');
    toast(ok ? t('picked') + name + (jumped ? where : '') : t('locateFail') + where);
  }
  async function clearElemFilter() {
    var act = document.querySelector('.wc-elem:not(.bd2-fav).wc-elem--active');
    if (!act) return;
    pendingClear = true;
    act.click();
    await waitUntil(function () {
      return !document.querySelector('.wc-elem:not(.bd2-fav).wc-elem--active');
    }, 600);
    pendingClear = false;
  }
  /* 全页 tooltip 禁用：连上游 bundle 的 title 也一起剥掉（只影响提示，不影响功能） */
  function stripTitles() {
    var els = document.querySelectorAll('[title]');
    for (var i = 0; i < els.length; i++) els[i].removeAttribute('title');
  }
  function ensure() {
    if (!DB) return;
    if (!document.querySelector(SEL.panel)) return;
    stripTitles();
    decoratePanel();
    if (favOnly && !pendingClear && activeElem()) { favOnly = false; save(); }
    paintFavTab(); paintTools(); paintTimer(); paintHearts(); applyMode();
  }
  var scheduled = false;
  function schedule() {
    if (scheduled) return;
    scheduled = true;
    requestAnimationFrame(function () { scheduled = false; ensure(); });
  }
  function boot() {
    style();
    if (window.__BD2_CHARACTERS && window.__BD2_CHARACTERS.order &&
        window.__BD2_CHARACTERS.order.length > 200) {
      DB = window.__BD2_CHARACTERS;
      buildIndex();
    } else {
      try { console.warn('[bd2-fav] no character data'); } catch (_) {}
      return;
    }
    window.__bd2fav = {
      version: 35,
      build: 'jump-2',
      lastJump: null,
      favCount: function () { return favs.size; },
      timer: function () { return { on: timerOn, secs: timerSecs }; }
    };
    startTimer();
    // 动态后加的 title 也要在显示前掐掉（捕获期，悬停 dwell 之前移除就不会弹）
    document.addEventListener('mouseover', function (e) {
      var t = e.target && e.target.closest ? e.target.closest('[title]') : null;
      if (t) t.removeAttribute('title');
    }, true);
    document.addEventListener('visibilitychange', function () {
      if (timerOn && !document.hidden) startTimer();
    });
    schedule();
  }
  boot();
  new MutationObserver(schedule).observe(document.documentElement, { childList: true, subtree: true });
})();
