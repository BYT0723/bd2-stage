# Implementation Plan: Element Ambience & Cover-Driven HUD Accent

Source spec: `SPEC-element-ambience-hud-accent.md`

## Overview

用现有粒子层与媒体卡片完成两项延续 V1/V2 的舞台改造：粒子随角色属性改变颜色与运动，HUD 与频谱随当前封面取色；两条链路都保持无网络、可回退、不改变默认关闭属性。

## Architecture Decisions

- 粒子仍复用 `.bd2-stage-petals` 的 24 个 `.bd2-stage-petal` 节点；属性通过 `wrapper` 与粒子层的 `data-bd2-element` 传入 CSS，不创建额外 DOM 层；地面光晕用 `::before`。
- 可见度：粒子尺寸提升并封顶错落（`:nth-child(3n/4n)`）、辉光与透明度提高、动画周期缩短并均匀错开、水粒从顶部下落覆盖整屏；浅色下保持 normal blend 与增强的纸面投影。
- 属性来自 Pinia `characterStore.selectedCharacterId` + `window.__BD2_CHARACTERS.elem[id]`，通过既有的 MutationObserver / output 回调与 carousel 钩子刷新。
- 封面调色板在 `bd2-now-playing.js` 内用 24×24 canvas 量化采样；结果同时写到卡片 CSS 变量和 `window.__bd2HudPalette`（供频谱读取）。异步结果带 token 防止过期缩略图覆盖。
- 无封面或低饱和封面返回 `null`，CSS 回退到现有金色/青铜变量值。

## Task List

- [x] Task 1: 先写测试（stage/HUD/spectrum）并跑出 RED。文件：`tests/test_stage_decoration.py`、`tests/test_now_playing.py`、`tests/test_audio_spectrum.py`。
- [x] Task 2: 实现 `custom/bd2-stage-decoration.js` 属性识别、属性调色板/动画与地面光晕。验证：stage 测试 GREEN。
- [x] Task 3: 实现 `custom/bd2-now-playing.js` 封面取色与 CSS 变量、`custom/bd2-audio-spectrum.js` 调色板消费。验证：HUD/频谱测试 GREEN。
- [x] Task 4: 运行 `python3 tools/patch.py && python3 tools/verify.py && make check`；Chromium 明暗、WE 默认属性、封面取色与键盘/焦点/a11y 检查。

## Risks

| Risk | Impact | Mitigation |
| --- | --- | --- |
| 封面 canvas 采样在 WE/无 Image 环境异常 | HUD 卡死或抛错 | 全程 try/catch + 特征检测，失败保持金色回退 |
| 修改粒子 CSS 语法/选择器破坏旧断言 | 测试失败 | 保留基础选择器与关键 token，更新意图已变化的颜色断言 |
| 切换角色后属性不刷新 | 舞台粒子一直停在旧属性 | 同时挂到 carousel 钩子、MutationObserver 与初始化 |

## Open Questions

无。

## Outcome

- Stage tests: `data-bd2-element` starts on the selected character's element, switches with the Pinia store, and the 6 element palettes/animations + ground aura are covered.
- HUD tests: pixel quantizer returns `null` for empty/grayscale covers and yields dark/paper accents + spectrum palette; stale async thumbnails are token-guarded; no-cover fallback remains gold/bronze.
- `python3 tools/patch.py && python3 tools/verify.py`: `VERIFY OK files=1959 total=540.7MB`.
- `make check`: `check_fav_random.py` all PASS; `tools/test.py` 37/37 passed.
- Chromium headless at 1920×1080 and 1366×768: fire embers / water drops / light motes, light-paper petal dimming, WE defaults, cover-driven ink HUD, paper HUD and no-cover fallback all render with empty console logs.
- Visibility pass 2026-12-24: 9 tiny particles → 24 larger, brighter, varied-size particles with shorter cycles, stronger two-radius glow/aura, and fixed water drops falling below the viewport; 1600×900 dark/light captures for all element types confirmed clearly visible particles and clean consoles. Stage contract now asserts 24 particles and the boosted sizes/glow/opacity/light-mode tokens.
- Known environment gap: `make smoke` still fails in headless GPU mode (WebGL unavailable), same as clean main; real Windows Wallpaper Engine CEF/media/thumbnail/audio and 4K/ultrawide were not verified.
