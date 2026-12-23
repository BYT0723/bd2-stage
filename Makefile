# bd2-stage · BD2 立绘舞台
PY ?= python3

.PHONY: help sync viewer build verify check smoke fpscheck all manifest bg

help:
	@echo "make sync      同步上游素材到 assets/（HEAD 比对，必要时 --refresh）"
	@echo "make viewer    从 viewer/ 源码构建并复制 JS/CSS 到 assets/"
	@echo "make build     viewer 构建 + 生成 index.html（引用源码构建哈希产物）"
	@echo "make verify    校验 manifest hash / viewer 产物 / index.html 引用"
	@echo "make check     静态检查 + 全部测试"
	@echo "make smoke     无头浏览器冒烟（抓未捕获异常）"
	@echo "make fpscheck  运行时帧率探针（真实 GPU；软件渲染时 SKIP）"
	@echo "make bg        重新生成配套背景图（backgrounds/）"
	@echo "make all       sync -> build -> verify -> check -> smoke"

sync:
	$(PY) tools/mirror.py

manifest:
	$(PY) tools/manifest.py

viewer:
	$(PY) tools/build_viewer.py

build: viewer
	$(PY) tools/stamp.py

verify:
	$(PY) tools/verify.py

check:
	$(PY) tools/test.py

smoke:
	$(PY) tools/smoke.py

fpscheck:
	$(PY) tools/fps_check.py

bg:
	$(PY) tools/gen_background.py

all: sync build verify check smoke
