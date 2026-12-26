"""镜像当前上游站点的 standing 角色资源（Spine 4.2 + 语音）。

读取 standing-previews -> prototype catalog -> scene JSON，按哈希/大小校验，
下载骨架、图集贴图与 JP/KR 语音，并生成角色元数据与 manifest。
并发：默认 4 线程，可用 --jobs N 调整（1-8）。
用法: python3 tools/mirror.py [--refresh] [--limit N] [--jobs N]
"""
import concurrent.futures as futures
import hashlib
import json
import pathlib
import re
import sys
import threading
import time
import urllib.parse
import urllib.request

ROOT = pathlib.Path(__file__).resolve().parent.parent
MIRROR = ROOT / "assets"
TASKS = ROOT / "tasks" / "upstream.json"
MANIFEST = ROOT / "tasks" / "manifest.json"
CHAR_ORDER = ROOT / "tasks" / "char_order.json"
CHAR_LIST = ROOT / "viewer" / "src" / "utils" / "character_list.ts"
CHAR_EXTRAS = ROOT / "viewer" / "src" / "data" / "characterExtras.ts"
UPSTREAM_ORIGIN = "https://bd2l2dviewer.jelosus1.dev"
UPSTREAM = "bd2l2dviewer.jelosus1.dev/standing-previews"
INDEX_PATH = "data/standing-previews.json"
UA = "bd2-mirror/1.0"
DIALOGUE_ILLUSTRATION_PREFIX = "npc-illust_"

CHARACTER_EXTRAS_OVERRIDES = {
    "001297": {"elem": "fire", "names": {
        "en": "Liatris · Sweet Temptation",
        "zh": "莉亚特里斯 · 甜蜜的诱惑",
        "ja": "リアトリス · 甘い誘惑",
    }},
    "068001": {"elem": "dark", "names": {
        "en": "Valze · Night of Betrayal",
        "zh": "斐杰 · 背叛之夜",
        "ja": "バルゼ · 叛逆の夜",
    }},
    "067203": {"elem": "wind", "names": {
        "en": "Venaka · Cheers to Victory",
        "zh": "贝那卡 · 折桂之姿",
        "ja": "ベナカ · 勝利の主役",
    }},
    "003502": {"elem": "light", "names": {
        "en": "Sacred Justia · Pure Santa",
        "zh": "神圣悠丝缇亚 · 纯白圣诞",
        "ja": "神聖ユースティア · ピュア・サンタ",
    }},
    "003694": {"elem": "light", "names": {
        "en": "Olivier · Magical Winter",
        "zh": "奥利维耶 · 魔法冬日",
        "ja": "オリビエ · マジカル・ウィンター",
    }},
    "004292": {"elem": "dark", "names": {
        "en": "Palette · Miracle Present",
        "zh": "帕莱特 · 奇迹赠礼",
        "ja": "パレット · ミラクル・プレゼント",
    }},
    "067592": {"elem": "dark", "names": {
        "en": "Luvencia · Override Santa",
        "zh": "卢班希亚 · 疾驰圣诞",
        "ja": "ルベンシア · オーバーライド・サンタ",
    }},
    "067804": {"elem": "water", "names": {
        "en": "Mamonir · Miracle Santa",
        "zh": "马莫尼勒 · 奇迹圣诞",
        "ja": "マモニル · ミラクル・サンタ",
    }},
    "068002": {"elem": "dark", "names": {
        "en": "Valze · Dominant Santa",
        "zh": "斐杰 · 禁忌圣诞",
        "ja": "バルゼ · ドミナント・サンタ",
    }},
    "068092": {"elem": "dark", "names": {
        "en": "Valze · Ace Hunter",
        "zh": "斐杰 · 王牌猎人",
        "ja": "バルゼ · エースハンター",
    }},
}


def is_dialogue_illustration(item):
    return str(item.get("id", "")).startswith(DIALOGUE_ILLUSTRATION_PREFIX)


def safe_path_segment(value, field):
    if (
        not isinstance(value, str)
        or not value
        or value in (".", "..")
        or any(ch in value for ch in ("/", "\\", "\x00"))
        or any(ord(ch) < 32 for ch in value)
    ):
        raise ValueError(f"unsafe {field}: {value!r}")
    return value


def safe_relative_url(path):
    if (
        not isinstance(path, str)
        or not path
        or "\\" in path
        or "\x00" in path
        or path.startswith("/")
        or any(ord(ch) < 32 for ch in path)
    ):
        raise ValueError(f"unsafe upstream URL: {path!r}")
    parsed = urllib.parse.urlsplit(path)
    if parsed.scheme or parsed.netloc or any(part in ("", ".", "..") for part in parsed.path.split("/")):
        raise ValueError(f"unsafe upstream URL: {path!r}")
    return path


def absolute(path):
    return urllib.parse.urljoin(UPSTREAM_ORIGIN + "/", safe_relative_url(path))


def get(url, timeout=30):
    req = urllib.request.Request(url, headers={"User-Agent": UA})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return r.read()


def fetch_json(url, attempts=3):
    last = None
    for attempt in range(attempts):
        try:
            return json.loads(get(url, timeout=30).decode("utf-8"))
        except Exception as exc:
            last = exc
            time.sleep(1 + attempt)
    raise IOError(f"failed to fetch {url}: {last}")


def fetch_bytes(url, attempts=3):
    last = None
    for attempt in range(attempts):
        try:
            return get(url, timeout=120)
        except Exception as exc:
            last = exc
            time.sleep(1 + attempt)
    raise IOError(f"failed to fetch {url}: {last}")


def sha256_file(path, chunk=1 << 20):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for block in iter(lambda: f.read(chunk), b""):
            h.update(block)
    return h.hexdigest()


def split_label(label):
    label = (label or "").strip()
    if ": " in label:
        char_name, costume_name = label.split(": ", 1)
        return char_name.strip(), costume_name.strip()
    return label, "???"


def character_asset_plan(item, scene):
    cid = safe_path_segment(item["id"], "character id")
    char_name, costume_name = split_label(item.get("label", ""))
    media = scene["media"]["standing"]
    skeleton = media["skeleton"]
    atlas = media["atlas"]
    pages = media.get("pages") or {}
    skeleton_url = safe_relative_url(skeleton["url"])
    atlas_url = safe_relative_url(atlas["url"])
    stem = safe_path_segment(
        pathlib.PurePosixPath(urllib.parse.urlparse(skeleton_url).path).stem,
        "skeleton stem",
    )
    files = [
        {
            "path": f"spines/{cid}/{stem}.skel",
            "url": skeleton_url,
            "bytes": skeleton["bytes"],
            "sha256": skeleton["sha256"],
        },
        {
            "path": f"spines/{cid}/{stem}.atlas",
            "url": atlas_url,
            "bytes": atlas["bytes"],
            "sha256": atlas["sha256"],
        },
    ]
    for page_name, page in pages.items():
        safe_name = safe_path_segment(page_name, "page name")
        if not re.fullmatch(r"\.[a-z0-9]+", pathlib.PurePosixPath(safe_name).suffix.lower()):
            raise ValueError(f"unsafe page name: {page_name!r}")
        page_url = safe_relative_url(page["url"])
        files.append({
            "path": f"spines/{cid}/{safe_name}",
            "url": page_url,
            "bytes": page["bytes"],
            "sha256": page["sha256"],
        })
    audio_files = {}
    voices = item.get("voices") or {}
    for lang in ("JP", "KR"):
        lines = voices.get(lang) or []
        if not lines:
            continue
        rels = []
        for index, entry in enumerate(lines, start=1):
            file_info = entry["file"]
            url = safe_relative_url(file_info["url"])
            ext = pathlib.PurePosixPath(urllib.parse.urlparse(url).path).suffix.lower()
            if ext not in (".webm", ".wav"):
                raise ValueError(f"unsafe audio URL: {url!r}")
            rel_audio = f"{cid}/{lang}/{index}{ext}"
            rels.append(rel_audio)
            files.append({
                "path": f"audios/{rel_audio}",
                "url": url,
                "bytes": file_info["bytes"],
                "sha256": file_info["sha256"],
            })
        audio_files[lang] = rels
    return {
        "id": cid,
        "label": item.get("label", ""),
        "char_name": char_name,
        "costume_name": costume_name,
        "spine": stem,
        "audio_files": audio_files,
        "files": files,
    }


def load_old_manifest():
    try:
        manifest = json.loads(MANIFEST.read_text())
    except Exception:
        return {}
    out = {}
    for entry in manifest.get("files", []):
        try:
            out[entry["path"]] = (entry["size"], entry["sha256"])
        except KeyError:
            continue
    return out


def process_one(job, refresh, old):
    """单个文件：校验复用或下载，返回 (idx, rel, size, sha256, changed, missing)。"""
    idx, rel, dest, url, expected_size, expected_sha = job
    if not refresh and dest.exists() and dest.stat().st_size == expected_size:
        cached = old.get(rel)
        digest = cached[1] if cached and cached[0] == expected_size else sha256_file(dest)
        if digest == expected_sha:
            return idx, rel, expected_size, expected_sha, False, None
    try:
        data = fetch_bytes(absolute(url))
    except IOError:
        return idx, rel, 0, "", False, rel
    digest = hashlib.sha256(data).hexdigest()
    if len(data) != expected_size or digest != expected_sha:
        print(f"VERIFY FAILED {rel}: size={len(data)}/{expected_size} sha={digest[:12]}/{expected_sha[:12]}", flush=True)
        return idx, rel, 0, "", False, rel
    dest.parent.mkdir(parents=True, exist_ok=True)
    tmp = dest.with_name(dest.name + ".part")
    tmp.write_bytes(data)
    tmp.replace(dest)
    return idx, rel, len(data), digest, True, None


def fetch_plan(item):
    catalog = fetch_json(absolute(item["catalogUrl"]))
    option = None
    for product in catalog.get("items", []):
        for candidate in product.get("options", []):
            if candidate.get("id") == "standing":
                option = candidate
                break
        if option:
            break
    if not option or not option.get("sceneUrl"):
        raise ValueError(f"no standing scene for {item['id']}")
    scene = fetch_json(absolute(option["sceneUrl"]))
    return item, character_asset_plan(item, scene)


def read_old_extras():
    """保留旧版人工整理的元素/多语言名称，只解析 JSON 对象部分。"""
    try:
        text = CHAR_EXTRAS.read_text()
        match = re.search(r"characterExtras: Record<string, CharacterExtra> =\s*(\{.*\})\s*$", text, re.S)
        if not match:
            return {}
        return json.loads(match.group(1))
    except Exception:
        return {}


def read_old_order():
    try:
        return json.loads(CHAR_ORDER.read_text())
    except Exception:
        return []


def write_character_files(plans, index):
    ids = [plan["id"] for plan in plans]
    present = set(ids)
    old_order = read_old_order()
    order = [cid for cid in old_order if cid in present]
    order.extend(cid for cid in ids if cid not in set(order))
    old_extras = read_old_extras()
    extras = {}
    for plan in plans:
        cid = plan["id"]
        if cid in CHARACTER_EXTRAS_OVERRIDES:
            extras[cid] = CHARACTER_EXTRAS_OVERRIDES[cid]
        elif cid in old_extras:
            extras[cid] = old_extras[cid]
        else:
            label = plan["label"]
            extras[cid] = {"elem": "none", "names": {"en": label, "zh": label, "ja": label}}
    order_index = {cid: i for i, cid in enumerate(order)}
    plans_sorted = sorted(plans, key=lambda plan: order_index[plan["id"]])
    entries = {}
    for plan in plans_sorted:
        entry = {
            "charName": plan["char_name"],
            "costumeName": plan["costume_name"],
            "spine": plan["spine"],
            "cutscene": "",
            "dating": "",
        }
        if plan["audio_files"]:
            entry["audioFiles"] = plan["audio_files"]
        entries[plan["id"]] = entry
    type_annotation = """as { [key: string]: {
  charName: string,
  costumeName: string,
  spine: string,
  cutscene: string,
  dating: string,
  icon?: string,
  displayMode?: 'new' | 'updated',
  datingUsesTracks?: boolean,
  audioFiles?: { JP?: string[], KR?: string[] }
} }"""
    CHAR_LIST.write_text(
        "export default " + json.dumps(entries, indent=2, ensure_ascii=False) + " " + type_annotation + "\n"
    )
    TASKS.write_text(json.dumps(sorted(ids), indent=1) + "\n")
    CHAR_ORDER.write_text(json.dumps(order, indent=1) + "\n")
    CHAR_EXTRAS.write_text(
        f"// Generated from the upstream standing table ({len(order)} entries).\n"
        "export type CharacterExtra = { elem: string; names: { en: string; zh: string; ja: string } }\n"
        "export const characterOrder: string[] = " + json.dumps(order) + "\n"
        "export const characterExtras: Record<string, CharacterExtra> = "
        + json.dumps(extras, indent=1, ensure_ascii=False) + "\n"
    )
    return order


def prune_stale(planned):
    removed = 0
    for sub in ("spines", "audios"):
        base = MIRROR / sub
        if not base.exists():
            continue
        for path in sorted(base.rglob("*"), reverse=True):
            rel = str(path.relative_to(MIRROR))
            if path.is_file() and rel not in planned:
                path.unlink()
                removed += 1
            elif path.is_dir() and not any(path.iterdir()):
                path.rmdir()
    return removed


def main():
    refresh = "--refresh" in sys.argv
    limit = int(sys.argv[sys.argv.index("--limit") + 1]) if "--limit" in sys.argv else 0
    jobs = int(sys.argv[sys.argv.index("--jobs") + 1]) if "--jobs" in sys.argv else 4
    jobs = max(1, min(8, jobs))
    index = fetch_json(absolute(INDEX_PATH))
    items = [item for item in index.get("items", []) if not is_dialogue_illustration(item)]
    if limit:
        items = items[:limit]
    plans = []
    with futures.ThreadPoolExecutor(max_workers=jobs) as ex:
        plan_futures = [ex.submit(fetch_plan, item) for item in items]
        for future in plan_futures:
            _, plan = future.result()
            plans.append(plan)
    print(f"plans ready: {len(plans)}", flush=True)
    old = load_old_manifest() if not refresh else {}
    jobs_list = []
    for plan in plans:
        for entry in plan["files"]:
            jobs_list.append((
                len(jobs_list),
                entry["path"],
                MIRROR / entry["path"],
                entry["url"],
                entry["bytes"],
                entry["sha256"],
            ))
    results = [None] * len(jobs_list)
    total = 0
    changed = 0
    missing = []
    done = 0
    lock = threading.Lock()

    def on_done(future):
        nonlocal total, changed, done
        idx, rel, size, sha, was, miss = future.result()
        results[idx] = (rel, size, sha, miss)
        with lock:
            done += 1
            if miss:
                missing.append(miss)
            else:
                total += size
                changed += 1 if was else 0
            if done % 100 == 0 or done == len(jobs_list):
                print(f"[{done}/{len(jobs_list)}] total={total/1e6:.1f}MB updated={changed} missing={len(missing)}", flush=True)

    with futures.ThreadPoolExecutor(max_workers=jobs) as ex:
        future_list = [ex.submit(process_one, job, refresh, old) for job in jobs_list]
        for future in future_list:
            future.add_done_callback(on_done)
        for future in futures.as_completed(future_list):
            future.result()

    missing.sort()
    files = [
        {"path": rel, "size": size, "sha256": sha}
        for rel, size, sha, miss in results
        if not miss
    ]
    files.sort(key=lambda entry: entry["path"])
    spk_map = {plan["id"]: plan["spine"] for plan in plans}
    audio_map = {plan["id"]: plan["audio_files"] for plan in plans}
    if not limit and not missing:
        order = write_character_files(plans, index)
        planned = {job[1] for job in jobs_list}
        removed = prune_stale(planned)
        print(f"metadata updated: order={len(order)} pruned={removed}")
    manifest = {
        "characters": len(plans),
        "file_count": len(files),
        "files": files,
        "total_bytes": total,
        "missing": missing,
        "upstream": f"{UPSTREAM}@{index.get('revision', 'unknown')}",
        "spine_audio_maps": {"spine": spk_map, "audio": audio_map},
    }
    MANIFEST.write_text(json.dumps(manifest, indent=1) + "\n")
    print(f"DONE files={len(files)} total={total/1e6:.1f}MB updated={changed} missing={len(missing)}")
    if missing:
        print("MISSING:", missing[:20])
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
