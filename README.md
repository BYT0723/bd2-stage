# bd2-stage · BD2 立绘舞台

Brown Dust 2 Live2D 壁纸：234 个角色全本地加载，支持收藏 / 随机 / 定时轮播。

> EN: A Brown Dust 2 Live2D wallpaper with 234 local characters, favorites, shuffle and timer autoplay. Viewer core by [Jelosus2/BD2-L2D-Viewer](https://github.com/Jelosus2/BD2-L2D-Viewer).

![preview](preview.png)

## 功能

- 234 角色，点击人物会做动作、说语音（日语 / 韩语）
- 按火 / 水 / 风 / 光 / 暗属性筛选
- ❤ 收藏：列表项右侧点心只收藏不切换；属性行末图标进独立收藏列表（自带分页）
- 🎲 随机：洗牌袋保证一轮内不重复，随机后自动跳到该角色所在页
- ⏱ 定时：5 分 / 15 分 / 1 小时三档，面板打开时暂停，关闭后继续
- 悬浮球选人 + 面板调位置 / 缩放 / 音量 / 语音 / 帧率 / 不透明度 / Logo / 悬浮球；「舞台 / 声音与帧率 / 面板」三组高级设置默认折叠并记住展开状态，低分辨率屏幕保持紧凑
- 换人转盘：旧人物定格反向转出，新人物随机从左/右 3D 转入；系统“减少动效”时自动关闭
- 语音按需加载 + 3 路复用，不再换人堆积 Audio 元素
- 帧率：活动 / 静止两档（30 / 60 / 跟随刷新率），默认活动跟随显示器、静止 30fps；两档可在面板或 Wallpaper Engine 属性中调整
- 显存：2D 渲染用不到的 MSAA / 深度缓冲全部关闭，图层高亮画布按需创建；2560×1440 下比旧版少占约 150–180MB（780M 核显实测）
- Wallpaper Engine：媒体卡片内嵌与墨金面板统一的频谱；读取当前媒体标题、艺人和封面，并显示本地时钟（默认关闭，属性里开启）
- 舞台装饰：可选属性舞台粒子（火余烬 / 水水滴 / 风飘叶 / 光尘 / 暗雾 / 香槟花瓣，默认关闭）和贴住脚底的倒影（默认 30fps，属性可调 15/30/60）；系统减少动效时关闭动态装饰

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

## 背景（配套壁纸）

立绘才是主角，所以三张背景都按“低对比舞台”做：中间亮、四周暗、右侧留白给属性面板，
颜色取自悬浮球的暗金配色，边缘没有画框线（背景是 `object-cover` 且可拖动，边缘一定会被裁）。

| 暖金舞台 | 深靛星空 | 素纸 |
| :-: | :-: | :-: |
| ![gilded](backgrounds/preview-gilded.jpg) | ![starlit](backgrounds/preview-starlit.jpg) | ![paper](backgrounds/preview-paper.jpg) |

| 文件（2560×1440） | 适合 |
| ---- | ---- |
| `backgrounds/bd2-gilded-stage-2560x1440.jpg` | 暖光把人从暗底里托起来，跟暗金 UI 同源（WE 里可以直接手选） |
| `backgrounds/bd2-starlit-vault-2560x1440.jpg` | **深色默认**，深靛星空正好接住页面自带的星尘粒子 |
| `backgrounds/bd2-parchment-2560x1440.jpg` | **浅色默认**，干净暖白纸底带细纸纹，适合浅色立绘 |

用法：

- **跟随系统**：默认按 `prefers-color-scheme` 选——浅色用素纸、深色用星空。GNOME 里就是
  `gsettings set org.gnome.desktop.interface color-scheme prefer-dark`（或 `default`），
  切完壁纸自己换；页面里执行不了 gsettings，读到的是同一个开关
- **Wallpaper Engine**：属性面板提供「浅色模式背景 / 深色模式背景」（`background` / `background_dark`），默认留空时按系统配色跟随素纸 / 星空；各自填图或视频就覆盖对应模式，两张都填时系统配色一变就实时切。WE 的 CEF 一般恒报浅色，这时只有浅色那张生效，想固定深色就把两张设成同一张
- **自定义**：在 Wallpaper Engine 属性面板把「浅色模式背景 / 深色模式背景」指向自己的图片或视频；清空对应属性即可恢复跟随系统
- 换尺寸 / 换配色：`make bg`，脚本见 `tools/gen_background.py`（`--size 3440x1440`、`--only a`）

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
make sync    # 同步上游素材到 assets/（约 517MB）
make build   # 从 viewer/ 源码构建 + 生成 index.html
make verify  # 校验 manifest / viewer 产物 / index.html 引用
```

上游 `main` 已删除旧版素材并改为不兼容的新结构；`tools/mirror.py` 固定到最后一个仍含旧版素材的提交 `6dba5e6c4953261bd49414033758c69f356aa7b0`，并通过 jsDelivr 多节点与 Raw GitHub 回退下载，全新 clone 可直接 `make sync` 拉取全部素材。

| 入库 | 不入库（可重建） |
| ---- | ---------------- |
| `viewer/` `templates/` `tools/` `tests/` `Makefile` `index.html` `project.json` | `assets/spines/` `assets/audios/` `assets/index-*.js/.css` `assets/*-*.js`（按需分包） `assets/viewer-build.json` `preview.gif` `favicon.ico` |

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
Spine 图层/音频池/渲染优化、墨金控制面板、收藏随机定时、换人转盘、主题背景、媒体 HUD/频谱
和舞台装饰都在源码中实现，不再执行字符串级 bundle 补丁或加载外部自定义脚本。

## 版权

- 角色立绘 / 语音版权归 NEOWIZ / GAMFS 所有，本仓库不含游戏资源
- 网页 Viewer 部分 © Jelosus2（开源，见 `viewer/LICENSE`），壁纸工程与适配部分由本仓库作者维护
- 本仓库自有代码采用 MIT License（见 `LICENSE`）
