# Capability Map: Wallpaper Engine Stage HUD

| Module id | Responsibility | Depends on |
|---|---|---|
| `audio-spectrum` | Read Wallpaper Engine audio samples and render a pink lower-stage spectrum | — |
| `now-playing` | Render current media title, artist, album art, and a local clock | — |
| `stage-decoration` | Render the procedural PIXI stage, foot reflection, and character in one shared WebGL context/FBO compositor | Existing stage/background layers |

Build order: `audio-spectrum` → `now-playing` → `stage-decoration`. The modules are independently testable; the order is a delivery sequence, not a runtime dependency.

Shared boundary: all three are optional visual layers. They must not block the existing viewer, character canvas, or settings UI. Wallpaper Engine APIs are feature-detected; browser/xwallpaper use must remain error-free, with API-dependent content hidden when the host API is unavailable.
