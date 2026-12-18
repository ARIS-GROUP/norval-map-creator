# Norval Map Creator

A small toolkit to start and organise game maps in **Blender**, built for Unreal Engine (Lyra) projects.

- **Map launcher**: a terminal menu that lists your maps, opens one, or creates a new map from a template.
- **Map template**: a ready-to-use `.blend` with four zones (Z1 to Z4), sub-collections per zone and an empty ground per zone.
- **Blender panel** (sidebar tab *Norval Games*):
  - **Map zones**: show/hide zones and sub-zones, solo a zone, coloured zone outlines in the viewport, automatic polygon counter.
  - **Texturing** (Edit Mode only): apply a material to the selected faces, create a new material for part of an object, real-world (metre) UVs, a searchable and paginated texture grid, and a "request this texture" button.
- **Command bridge** (optional): Blender runs the Python scripts dropped into a folder, one at a time. Useful to drive Blender from an AI agent or from external tools.
- **AI skill** (optional): `skill/norval-map-creator/SKILL.md`, a set of modelling rules for an AI agent working with this toolkit.

## Requirements

- Windows 10 or 11, PowerShell 5.1 or later
- Blender 4.2 or later (tested with Blender 5.3)
- Optional: Unreal Engine 5 with the Lyra sample, to export the reference mannequin

## Installation

```powershell
git clone https://github.com/ARIS-GROUP/norval-map-creator.git
cd norval-map-creator
powershell -ExecutionPolicy Bypass -File .\install.ps1
```

Options:

| Option | Meaning |
|---|---|
| `-BlenderExe "C:\...\blender.exe"` | Blender to use (auto-detected otherwise) |
| `-MapsDir "D:\MyMaps"` | where new maps are created (default: `maps\` in the repository) |
| `-Bridge` | also start the command bridge in Blender |

The installer:

1. writes `config.json`;
2. copies a small loader into Blender's `scripts\startup` folder, so the panel loads every time Blender starts;
3. creates the **Norval Map Creator** shortcut on the desktop.

## Using the launcher

Double-click **Norval Map Creator** on the desktop:

```
  NORVAL MAP CREATOR  |  Blender
  ----------------------------------------------
   1. Survival_PostApo                 modified 2026-12-18 20:39

   N. New map (from template)
   Q. Quit
```

- Type a number to open an existing map.
- Type **N**, then a name: the template is copied into your maps folder and opened.

## The template

| Collection | Content |
|---|---|
| `CARTE / Z1_NordOuest … Z4_SudEst` | the four zones, each with `Structure`, `Interieurs`, `Portes`, `Details`, `Decor` |
| `00_Mannequins` | the height reference (see below) |
| `00_Commun`, `00_Lumiere` | shared elements |
| `90_Travail` | boolean cutters and work tools (hidden) |
| `99_Archives` | archived originals (hidden) |
| `EXPORT_Blocs` | copies prepared for the Unreal export (hidden) |

Each zone has an empty ground `SM_Sol_Z1 … Z4` (125 × 125 m) with `UV_Metres` and `UV_Bake`. The zone outlines follow these grounds. To define other zones, store a JSON list `[{"nom": "Z5", "xmin": 0, "xmax": 50, "ymin": 0, "ymax": 50}]` in the scene property `norval_zones_grille`.

## The reference mannequin (important)

The template ships with a generic 1.80 m box, `REF_Height_180cm`, because the Lyra mannequins (**SKM_Quinn** / **SKM_Manny**) are Epic Games content and cannot be redistributed here.

Replace that box with the real mannequin from your own Unreal project. The mannequin is **the reference for everything**:

- for **you**: door heights, stairs, cover, jumps and ceilings are all judged against the real player;
- for the **AI agent**: every measurement, scale check and placement rule in the skill is calibrated on it. The map adapts to the mannequin, never the other way round.

### Exporting the mannequin from Lyra

1. In Unreal Editor, open your Lyra project and find `Content/Characters/Heroes/Mannequin/Meshes/SKM_Quinn` (or `SKM_Manny`).
2. Right-click it, then **Asset Actions > Export**, and choose **FBX**.
3. Export options: **Mesh** with **Skeleton**, no animation, and keep the default scale.
4. In Blender (open your map): **File > Import > FBX**. Use scale 1.0, keep **Automatic Bone Orientation** off, and keep **Apply Transform** off.
5. Move the imported objects into `00_Mannequins`, check the height is about **1.80 m**, then delete `REF_Height_180cm`.
6. Never edit the mannequin itself: only move it around the map.

Scale convention: 1 Blender unit = 1 m = 100 Unreal units (cm).

## Command bridge (optional)

Install with `-Bridge`. Blender then watches the `_cmd_v3` folder next to the open `.blend` file (or `NORVAL_BRIDGE_DIR` if that variable is set):

- every `.py` file dropped there is run once, then renamed `.fait`;
- the first line can describe the action: `# ACTION : short description`;
- every script must carry the local token on one of its first 5 lines: `# TOKEN : <token>`. The token is created on first start in `%APPDATA%\NorvalMapCreator\bridge_token.txt`; a script without it is refused and never run (`NORVAL_BRIDGE_TOKEN_REQUIRED=0` turns this off, not recommended);
- each command gets `<name>.result.json` (COMPLETED, FAILED, REJECTED or INTERRUPTED) and `_etat.json` mirrors `_etat.txt`;
- the progress is written to `_journal.txt` and `_etat.txt` (`START`, then `OK` or `ERREUR`).

`blender/bridge/keep_view.py` provides `sauver_vues()` and `restaurer_vues(v)`, so a script never moves the artist's viewport.

**Security**: the bridge runs any Python script found in that folder with your user rights. Only enable it on a machine you trust, and make sure only you (or your own tools) can write to that folder.

## Texture requests

The **Request this texture** button writes the request to `texture_requests.md`, next to the map (or to `NORVAL_TEXTURE_REQUESTS` if set), for whoever makes the textures.

## Repository layout

```
launcher/NorvalMapCreator.ps1   terminal menu
install.ps1                     installer
blender/norval_startup.py       Blender startup loader
blender/norval_map_creator/     panel modules (zones, contours, texturing, ui: unified collapsible panel)
blender/bridge/                 command bridge and keep_view
template/Template_Map_Norval.blend
skill/norval-map-creator/       AI agent skill
```

## License

MIT, see [LICENSE](LICENSE). Lyra and its mannequins belong to Epic Games and are not included.
