"""Build the vendored viewer and copy its hashed JS/CSS into assets/.

Usage: python3 tools/build_viewer.py [--skip-typecheck]
"""
import hashlib
import json
import pathlib
import shutil
import subprocess
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
VIEWER = ROOT / "viewer"
ASSETS = ROOT / "assets"
META = ASSETS / "viewer-build.json"


def sha256(path: pathlib.Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def run(cmd: list[str], cwd: pathlib.Path) -> None:
    subprocess.run(cmd, cwd=cwd, check=True)


def remove_previous_build() -> None:
    if not META.exists():
        return
    try:
        old = json.loads(META.read_text())
    except Exception:
        return
    names = [(old.get(kind) or {}).get("file") for kind in ("js", "css")]
    names += [(item or {}).get("file") for item in (old.get("chunks") or [])]
    for name in names:
        if isinstance(name, str) and pathlib.Path(name).name == name and name.endswith((".js", ".css")):
            target = ASSETS / name
            if target.exists():
                target.unlink()


def main() -> int:
    if not (VIEWER / "node_modules").is_dir():
        print("viewer/node_modules 缺失，先运行: cd viewer && pnpm install --frozen-lockfile")
        return 1
    if "--skip-typecheck" not in sys.argv:
        run(["pnpm", "exec", "vue-tsc", "--build"], VIEWER)
    run(["pnpm", "exec", "vite", "build"], VIEWER)

    dist_assets = VIEWER / "dist" / "assets"
    js = sorted(dist_assets.glob("index-*.js"))
    css = sorted(dist_assets.glob("index-*.css"))
    if len(js) != 1 or len(css) != 1:
        print(f"unexpected viewer dist assets: js={js} css={css}")
        return 1

    ASSETS.mkdir(parents=True, exist_ok=True)
    remove_previous_build()
    copied = {}
    for kind, src in (("js", js[0]), ("css", css[0])):
        dest = ASSETS / src.name
        shutil.copyfile(src, dest)
        copied[kind] = {"file": src.name, "sha256": sha256(dest)}
    copied_chunks = []
    for src in sorted(p for p in dist_assets.glob("*.js") if p != js[0]):
        dest = ASSETS / src.name
        shutil.copyfile(src, dest)
        copied_chunks.append({"file": src.name, "sha256": sha256(dest)})
    copied["chunks"] = copied_chunks
    META.write_text(json.dumps(copied, indent=2) + "\n")
    print(f"built viewer: {copied['js']['file']} {copied['css']['file']} chunks={len(copied_chunks)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
