# bd2-stage · 代理提示词

## 新 worktree 必做：素材自举（否则无限 loading）

`assets/spines`、`assets/audios`（约 517MB）被 gitignore，新 worktree 里没有；
bundle 是本地优先，spine 缺失就会卡 loading。建完 slot 后先跑：

```sh
MAIN=/home/walter/Workspace/Github/bd2-stage   # 建 worktree 的源仓库目录
WT=~/Workspace/Worktrees/<新 worktree 名>       # 新 worktree 目录
mkdir -p "$WT/assets"
cp -al "$MAIN"/assets/spines "$WT"/assets/spines
cp -al "$MAIN"/assets/audios "$WT"/assets/audios
cp "$MAIN"/assets/index-*.js "$MAIN"/assets/index-*.css \
   "$MAIN"/assets/viewer-build.json "$WT"/assets/
cp "$MAIN"/favicon.ico "$MAIN"/preview.gif "$WT"/
cd "$WT" && python3 tools/stamp.py && python3 tools/verify.py
```

- 跨文件系统时 `cp -al` 会失败，改成 `cp -r`。
- 素材是只读输入，不要在 worktree 里跑 `make sync`。

## 画面变更必须更新 preview

任何影响渲染画面的改动（`viewer/src/` 的舞台、角色、面板、媒体 HUD，`templates/`，或改变默认展示内容）完成后，
必须重新生成仓库根目录的 `preview.png`（README 预览图，2560×1440）：

```sh
python3 -m http.server 8899 --bind 127.0.0.1 &
# 用 Chromium/Playwright 打开 http://127.0.0.1:8899/index.html?char=003803
# 视口 2560×1440、color_scheme=dark、等待角色渲染完成，
# 点击 .wc-btn 打开面板后截图，覆盖保存为 preview.png
```
