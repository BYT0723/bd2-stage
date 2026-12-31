# bd2-stage · BD2 立绘舞台

Brown Dust 2 Live2D 壁纸：233 个角色全本地加载，支持收藏 / 随机 / 定时轮播。

> EN: A Brown Dust 2 Live2D wallpaper with 233 local characters, favorites, shuffle and timer autoplay. Viewer core by [Jelosus2/BD2-L2D-Viewer](https://github.com/Jelosus2/BD2-L2D-Viewer).

![preview](preview.png)

## 功能

- 233 角色，点击人物会做动作、说语音（日语 / 韩语）
- 按火 / 水 / 风 / 光 / 暗属性筛选
- ❤ 收藏：列表项右侧点心只收藏不切换；属性行末图标进独立收藏列表（自带分页）
- 🎲 随机：洗牌袋保证一轮内不重复，随机后自动跳到该角色所在页
- ⏱ 定时：5 分 / 15 分 / 1 小时三档，面板打开时暂停，关闭后继续
- 悬浮球选人 + 面板调位置 / 缩放 / 音量 / 语音 / 帧率 / 不透明度 / Logo / 悬浮球；「舞台 / 声音与帧率 / 面板」三组高级设置默认折叠并记住展开状态，低分辨率屏幕保持紧凑；Wallpaper Engine 属性「紧凑面板 (Compact Panel)」默认关闭，开启后收紧面板密度与宽度
- 换人转盘：旧人物定格向随机一侧滑出并轻微缩小/淡出，新人物从另一侧滑入回正（WebGL 着色器卡片，舞台与倒影保持静止）；系统“减少动效”时自动关闭
- 语音按需加载 + 3 路复用，不再换人堆积 Audio 元素
- 帧率：活动 / 静止两档（30 / 60 / 跟随刷新率），默认活动跟随显示器、静止 30fps；两档可在面板或 Wallpaper Engine 属性中调整
- 显存：2D 渲染用不到的 MSAA / 深度缓冲全部关闭，图层高亮画布按需创建；2560×1440 下比旧版少占约 150–180MB（780M 核显实测）
- Wallpaper Engine：媒体卡片内嵌与墨金面板统一的频谱；读取当前媒体标题、艺人和封面，并显示本地时钟（默认关闭，属性里开启）
- 程序化舞台：PixiJS 按现有元素色系实时绘制舞台，与角色、倒影共用同一个 WebGL 画布和合成通道（渲染到离屏 RenderTexture 后由着色器叠加）；支持墨金深色与「素笺鎏金」浅色纸面两套主题（默认跟随系统亮暗，可在面板或 Wallpaper Engine 属性中固定）；浅色主题含留白墙面、暖褐同款地板、三扇浅色苏绣花鸟折屏（玉兰折枝与小鸟）和斜向平行日光，两套主题共用角色脚底光池与投影、呼吸光和元素粒子，跟随角色元素、缩放与位置；可在面板中关闭舞台效果对比，系统减少动效时只显示静态舞台，无 WebGL 时回退到 CSS 主题底色
- 舞台装饰：贴住脚底的倒影由 WebGL FBO 与着色器合成（默认 30fps，属性可调 15/30/60，不再每帧复制到 2D 画布）；面板与媒体 HUD 的毛玻璃背景模糊也由合成着色器完成，不再使用 CSS `backdrop-filter`；系统减少动效时关闭动态装饰

### Wallpaper Engine 音频与媒体

频谱、曲目信息和封面使用 Wallpaper Engine Web 壁纸 API：
`wallpaperRegisterAudioListener`、`wallpaperRegisterMediaPropertiesListener` 和
`wallpaperRegisterMediaThumbnailListener`。
频谱显示在媒体卡片底部，宽度跟随卡片，不再横跨整个屏幕。
媒体卡片和时钟默认不显示；在 Wallpaper Engine 属性面板把「媒体卡片与时钟 (Media HUD)」设为「显示 (On)」即可。
浏览器和 xwallpaper 不提供这些宿主 API，因此不会伪造频谱或歌曲信息；HUD 默认隐藏，舞台装饰仍可用。
媒体字段和封面由当前 Windows 媒体会话提供，可能缺失。封面只接受内嵌图片数据，不会发起外部图片请求。
壁纸自身语音播放期间会忽略以页面标题冒充的媒体事件，并暂停频谱响应，避免把自身语音算进媒体卡片或频谱；外部音乐继续显示，语音结束后频谱恢复。

- [Audio visualization API](https://github.com/wallpaper-engine-team/wallpaper-engine-docs/blob/master/docs/en/web/audio/visualizer.md)
- [Media properties and thumbnail API](https://github.com/wallpaper-engine-team/wallpaper-engine-docs/blob/master/docs/en/web/audio/media.md)

## 舞台

舞台由 `viewer/src/components/WallpaperPixiStage.vue` 使用 PixiJS 8 通过共享 WebGL 上下文绘制到离屏纹理，再由 `WallpaperCompositor` 与角色、倒影一次合成；不再提供背景/前景图片、视频或相关属性：

- 两套主题共用同一套布局与运动，按主题切换色板；地板沿用墨金主题的接地几何（地平线随角色位置移动、脚底光池与横线），浅色主题覆以暖褐薄染与古铜描线，并在角色身后绘制三扇折屏——浅色丝面、胡桃木框与黄铜铰链、玉兰折枝花鸟苏绣纹样（左扇花枝、中扇留白、右扇花鸟），屏风在墙面与地面留下柔和暖褐投影，配合斜向平行日光形成前后层次；「舞台主题」默认跟随系统亮暗，也可在面板“舞台”组或 Wallpaper Engine 属性中固定为深色墨金 / 浅色纸签；
- 元素色板（火 / 水 / 风 / 光 / 暗 / 无属性）与 `legacy.css` 中的舞台装饰 token 对齐，粒子形态与运动对应元素语义（余烬上升、水滴漂浮、风叶横移、光尘下落、暗雾上浮、金尘）；光影、地平线和粒子锚定角色缩放（`roleScale`）与位置偏移（`roleOffsetX` / `roleOffsetY`）；
- 面板“PixiJS 舞台效果”开关可随时切换对比，关闭后停止叠加 Pixi 舞台纹理并显示当前主题的纯色底，只剩角色与倒影；
- 开启“减少动效”后只渲染当前主题的静态构图；WebGL 不可用时保留 CSS 渐变回退（含对应主题底色）；
- 媒体 HUD 与控制面板固定使用深色墨金主题；脚底倒影随舞台主题切换为纸面或墨金配色。

## 用法

### 直接预览

```sh
python3 -m http.server
# 打开 http://localhost:8000
```

### Wallpaper Engine（Windows）

把本目录作为壁纸包导入即可，`project.json` 已配好属性面板。

### xwallpaper（Linux）

```sh
xwallpaper --output all /path/to/bd2-stage/index.html
```

> xwallpaper 会摘除页面键盘事件，间隔用点击循环档位代替输入框。

## 素材说明

素材不入库，`git clone` 后恢复：

```sh
make sync    # 同步上游素材到 assets/（约 571MB）
make build   # 从 viewer/ 源码构建 + 生成 index.html
make verify  # 校验 manifest / viewer 产物 / index.html 引用
```

`tools/mirror.py` 直接读取当前上游站点的 `standing-previews.json`、prototype catalog 与 scene JSON，按清单校验并下载 Spine 4.2 骨架、单页图集与日语/韩语语音（webm/wav 原格式保留），同时生成 `tasks/` 与 `viewer/src/` 下的角色列表、元素/多语言补充数据；陈旧资源会在完整同步后清理，全新 clone 可直接 `make sync` 拉取全部素材。

| 入库 | 不入库（可重建） |
| ---- | ---------------- |
| `viewer/` `templates/` `tools/` `tests/` `docs/` `tasks/` `Makefile` `index.html` `project.json` | `assets/spines/` `assets/audios/` `assets/index-*.js/.css` `assets/*-*.js`（按需分包） `assets/viewer-build.json` `preview.gif` `favicon.ico` |

## 开发

```sh
cd viewer && pnpm install --frozen-lockfile && cd ..
make viewer  # 从 viewer/ 源码构建并复制哈希 JS/CSS 到 assets/
make build   # viewer 构建并生成引用哈希产物的 index.html
make check   # 全部测试
make verify  # 校验素材、构建产物、index.html 引用
make smoke   # 无头 Chromium 冒烟
make all     # sync -> build -> verify -> check -> smoke
```

Viewer 核心源码位于 `viewer/`（vendored 自 `Jelosus2/BD2-L2D-Viewer@b899b92`，MIT），
桌面壁纸行为直接维护在 Vue/TypeScript 源码中：偏好设置与 Wallpaper Engine 属性归一化、
Spine 图层/音频池/渲染优化、PixiJS 程序化舞台、墨金控制面板、收藏随机定时、换人转盘、媒体 HUD/频谱
和舞台装饰都在源码中实现，不再执行字符串级 bundle 补丁或加载外部自定义脚本。

## 版权

- 角色立绘 / 语音版权归 NEOWIZ / GAMFS 所有，本仓库不含游戏资源
- 网页 Viewer 部分 © Jelosus2（开源，见 `viewer/LICENSE`），壁纸工程与适配部分由本仓库作者维护
- 本仓库自有代码采用 MIT License（见 `LICENSE`）
