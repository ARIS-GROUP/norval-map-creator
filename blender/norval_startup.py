# Norval Map Creator: Blender startup loader.
# Installed by install.ps1 into Blender's "scripts/startup" folder, so it runs every time Blender starts.
# It loads the map tools (zones, outlines, texturing, polygon counter), then the unified "Norval Games" panel (ui.py) and, if enabled, the command bridge.
import bpy, os, json

CONFIG = os.path.join(os.path.dirname(os.path.realpath(__file__)), "norval_map_creator.json")

def _config():
    try:
        with open(CONFIG, encoding="utf-8") as fh: return json.load(fh)
    except Exception: return {}

def _load():
    cfg = _config(); root = cfg.get("repo_dir", "")
    mods = os.path.join(root, "blender", "norval_map_creator")
    for name in ("zones.py", "contours.py", "texturing.py", "ui.py"):   # ui.py: unified panel, always last
        path = os.path.join(mods, name)
        try:
            src = open(path, encoding="utf-8").read()
            exec(compile(src, name, "exec"), {"__name__": "norval_" + name[:-3]})
            print("[Norval Map Creator] loaded", name)
        except Exception as e:
            print("[Norval Map Creator] failed to load", name, ":", e)
    if cfg.get("bridge", False) and bpy.data.filepath:
        try:
            exec(compile(open(os.path.join(root, "blender", "bridge", "bridge_v3.py"), encoding="utf-8").read(), "bridge_v3.py", "exec"), {"__name__": "bridge_v3"})
            print("[Norval Map Creator] bridge v3 running")
        except Exception as e:
            print("[Norval Map Creator] bridge failed:", e)
    return None

def _on_load(*_):
    bpy.app.timers.register(_load, first_interval=1.5)

def register():
    if _on_load not in bpy.app.handlers.load_post: bpy.app.handlers.load_post.append(_on_load)
    bpy.app.timers.register(_load, first_interval=2.0)

def unregister():
    if _on_load in bpy.app.handlers.load_post: bpy.app.handlers.load_post.remove(_on_load)