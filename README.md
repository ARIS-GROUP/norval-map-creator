<div align="center">

# 🗺️ Norval Map Creator

**Start, organise and texture game maps in Blender, ready for Unreal Engine.**<br/>
A map launcher, a zoned template, a Blender panel and a command bridge for AI agents.

[![License: MIT](https://img.shields.io/badge/license-MIT-blue.svg)](LICENSE)
![Platform: Windows](https://img.shields.io/badge/platform-Windows%2010%20%7C%2011-0078d4)
![Blender 4.2+](https://img.shields.io/badge/Blender-4.2%2B%20(tested%205.3)-e87d0d)
![Unreal Engine 5](https://img.shields.io/badge/Unreal%20Engine-5%20%7C%20Lyra-313131)

</div>

---

## ✨ Features

| Feature | What it does |
|---|---|
| 🚀 **Map launcher** | A terminal menu: search your maps, open one, or create a new one from the template. |
| 🧱 **Map template** | A ready-to-use `.blend` with four zones (Z1 to Z4), sub-collections per zone and an empty ground per zone. |
| 🎛️ **Blender panel** | Sidebar tab *Norval Games*: zones and sub-zones, solo a zone, coloured zone outlines, automatic polygon counter. |
| 🎨 **Texturing** | Edit Mode only: apply a material to selected faces, real-world (metre) UVs, searchable texture grid, "request this texture" button. |
| 🔌 **Command bridge** | Optional. Blender runs the Python scripts dropped into a folder, one at a time, protected by a local token. |
| 🤖 **AI skill** | Optional. `skill/norval-map-creator/SKILL.md`: modelling, physics and layout rules for an AI agent. |

## 📋 Requirements

- Windows 10 or 11, PowerShell 5.1 or later
- Blender 4.2 or later (tested with Blender 5.3)
- Optional: Unreal Engine 5 with the Lyra sample, to export the reference mannequin

---

## 📦 Installation

> [!IMPORTANT]
> Three commands, run once. Windows security settings are not changed: `-ExecutionPolicy Bypass` only applies to this one run.

```powershell
git clone https://github.com/ARIS-GROUP/norval-map-creator.git
cd norval-map-creator
powershell -ExecutionPolicy Bypass -File .\install.ps1
```

### ⚙️ Options

| Option | What it does |
|---|---|
| `-BlenderExe "C:\...\blender.exe"` | Blender to use. Auto-detected otherwise. |
| `-MapsDir "D:\MyMaps"` | Where new maps are created. Default: `maps\` in the repository. |
| `-Bridge` | Also start the command bridge in Blender. |

Example with every option:

```powershell
powershell -ExecutionPolicy Bypass -File .\install.ps1 -BlenderExe "C:\Program Files\Blender Foundation\Blender 5.3\blender.exe" -MapsDir "D:\MyMaps" -Bridge
```

### 🔧 What the installer does

1. Writes `config.json`.
2. Copies a small loader into Blender's `scripts\startup` folder, so the panel loads every time Blender starts.
3. Creates the **Norval Map Creator** shortcut on the desktop.

---

## 🖥️ Using the launcher

> [!TIP]
> Double-click **Norval Map Creator** on the desktop.

```
 ================================================================
  NORVAL GAMES MAP CREATOR                    Blender + bridge v3
 ================================================================
  Search : _                                       2 of 2 maps
 ----------------------------------------------------------------
 > Place_Marche                       0,1 MB   2026-12-18 21:40
   Survival_PostApo                  24,8 MB   2026-12-18 20:39
 ----------------------------------------------------------------
  Map      : Place_Marche
  Path     : D:\MyMaps\Place_Marche.blend
  Size     : 0,1 MB     Modified : 2026-12-18 21:40
 [Up/Down] move  [Enter] open  [Type] search  [Ctrl+N] new map  [Esc] quit
```

| Key | Action |
|---|---|
| ⬆️ ⬇️ `PgUp` `PgDn` `Home` `End` | Move through the list |
| ⌨️ Type letters | Filter the maps by name (`Backspace` to erase) |
| ↩️ `Enter` | Open the map in Blender with the panel loaded |
| ➕ `Ctrl+N` | New map: type a name, the template is copied and opened |
| ⎋ `Esc` | Quit |

Backups (`_avant_`, `.blend1`, autosave) are never listed. If something goes wrong, the error stays on screen and is saved to `%TEMP%\norval_map_creator_error.txt`.

---

## 🧱 The template

| Collection | Content |
|---|---|
| `CARTE / Z1_NordOuest … Z4_SudEst` | The four zones, each with `Structure`, `Interieurs`, `Portes`, `Details`, `Decor` |
| `00_Mannequins` | The height reference (see below) |
| `00_Commun`, `00_Lumiere` | Shared elements |
| `90_Travail` | Boolean cutters and work tools (hidden) |
| `99_Archives` | Archived originals (hidden) |
| `EXPORT_Blocs` | Copies prepared for the Unreal export (hidden) |

Each zone has an empty ground `SM_Sol_Z1 … Z4` (125 × 125 m) with `UV_Metres` and `UV_Bake`. The zone outlines follow these grounds. For other zones, store a JSON list such as `[{"nom": "Z5", "xmin": 0, "xmax": 50, "ymin": 0, "ymax": 50}]` in the scene property `norval_zones_grille`.

## 🧍 The reference mannequin (important)

The template ships with a generic 1.80 m box, `REF_Height_180cm`, because the Lyra mannequins (**SKM_Quinn** / **SKM_Manny**) are Epic Games content and cannot be redistributed here.

Replace that box with the real mannequin from your own Unreal project. It is **the reference for everything**:

- 👤 for **you**: door heights, stairs, cover, jumps and ceilings are judged against the real player;
- 🤖 for the **AI agent**: every measurement and placement rule in the skill is calibrated on it. The map adapts to the mannequin, never the other way round.

<details>
<summary><b>Exporting the mannequin from Lyra</b></summary>

1. In Unreal Editor, open your Lyra project and find `Content/Characters/Heroes/Mannequin/Meshes/SKM_Quinn` (or `SKM_Manny`).
2. Right-click it, then **Asset Actions > Export**, and choose **FBX**.
3. Export options: **Mesh** with **Skeleton**, no animation, default scale.
4. In Blender (your map open): **File > Import > FBX**. Scale 1.0, **Automatic Bone Orientation** off, **Apply Transform** off.
5. Move the imported objects into `00_Mannequins`, check the height is about **1.80 m**, then delete `REF_Height_180cm`.
6. Never edit the mannequin itself: only move it around the map.

Scale convention: 1 Blender unit = 1 m = 100 Unreal units (cm).

</details>

---

## 🔌 Command bridge (optional)

Install with `-Bridge`. Blender then watches the `_cmd_v3` folder next to the open `.blend` file (or `NORVAL_BRIDGE_DIR` if set).

| Topic | How it works |
|---|---|
| 📄 **Scripts** | Each `.py` file dropped there runs once, then is renamed `.fait`. Write it as `name.py.tmp`, then rename it to `name.py`. |
| 🏷️ **Action line** | The first line can describe the action: `# ACTION : short description`. |
| 🔑 **Token** | Each script must carry `# TOKEN : <token>` on one of its first 5 lines. The token is created on first start in `%APPDATA%\NorvalMapCreator\bridge_token.txt`. Without it the script is refused and never run. |
| 📊 **Results** | Each command gets `<name>.result.json` (COMPLETED, FAILED, REJECTED or INTERRUPTED). `_etat.json` mirrors `_etat.txt`; the history is in `_journal.txt`. |
| 👁️ **Viewport** | `blender/bridge/keep_view.py` provides `sauver_vues()` and `restaurer_vues(v)`, so a script never moves the artist's view. |

> [!WARNING]
> The token stops other programs from running code in Blender, but a script that carries it runs with your user rights: it is not a sandbox. Only give the token to tools you trust. `NORVAL_BRIDGE_TOKEN_REQUIRED=0` turns the token off (not recommended).

## 🎨 Texture requests

The **Request this texture** button writes the request to `texture_requests.md`, next to the map (or to `NORVAL_TEXTURE_REQUESTS` if set), for whoever makes the textures.

## 📁 Repository layout

```
launcher/NorvalMapCreator.ps1   terminal menu
install.ps1                     installer
blender/norval_startup.py       Blender startup loader
blender/norval_map_creator/     panel modules (zones, contours, texturing, ui)
blender/bridge/                 command bridge and keep_view
template/Template_Map_Norval.blend
skill/norval-map-creator/       AI agent skill
```

## 📜 License

MIT, see [LICENSE](LICENSE). Lyra and its mannequins belong to Epic Games and are not included.

<div align="center">

Made by **[Norval Games](https://norvalgames.com)** · [Discord](https://discord.gg/GJCU7vdwzx)

</div>
