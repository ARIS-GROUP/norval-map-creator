---
name: norval-map-creator
description: Model, organise and export game maps in Blender with the Norval Map Creator toolkit (zones Z1 to Z4, command bridge, Norval Games panel), for Unreal Engine (Lyra). Load it before any Blender map work driven through the bridge.
---

# Norval Map Creator: modelling rules for an AI agent

Reference files in this folder, read them before modelling:
- `physics.md`: weights, spans, supports, cantilevers, stable stacks, cables, souk orders of magnitude (validated sheet).
- `gutters.md`: full recipe for realistic gutters and downpipes.

## 1. Reference and scale
- The Lyra mannequin (SKM_Quinn or SKM_Manny, exported from the project, see README) is the reference. Never edit it: the map adapts to it.
- 1 Blender unit = 1 m = 100 Unreal units. Measure passages, steps, jumps and cover on the mannequin.

## 2. Command bridge
- Write each script in a scratch folder, check its syntax, then copy it into `_cmd_v3` next to the map. One script at a time: wait until `_etat.txt` starts with the idle state before dropping the next one.
- First line: `# ACTION : short description`. Second line: `# TOKEN : <token>` read from `%APPDATA%\NorvalMapCreator\bridge_token.txt` (never print it). Without it the script is refused.
- Write the file as `name.py.tmp` then rename it to `name.py`. Read `name.result.json` (or `_journal.txt` for `ERREUR`) and fix before going on.
- Every script starts with `exec(open(<keep_view.py>).read()); _v = sauver_vues()` and ends with `restaurer_vues(_v)`: never move the artist's viewport.
- Save and copy the file (`<map>_avant_<step>.blend`) before any change. Archive into `99_Archives` instead of deleting.
- Never touch Blender while the artist says they are working in it, unless they ask.

## 3. Organisation
- Zones: Z1 if x < 0 and y >= 0, Z2 if x >= 0 and y >= 0, Z3 if x < 0 and y < 0, Z4 if x >= 0 and y < 0.
- Each zone has the sub-collections Structure, Interieurs, Portes, Details, Decor. Work tools go to `90_Travail`, export copies to `EXPORT_Blocs`.
- Collections excluded by the artist stay excluded: re-enable them only for the time of a boolean or a render, then restore.
- Before adding an element, check it does not already exist (no duplicates). Never rebuild something the artist deleted.

## 4. Building
- Intact base first, damage afterwards. Right angles, nothing floating, no holes, interiors modelled.
- Cut walls with boolean cutters (EXACT solver), never by hand-moving wall vertices.
- Edges are never razor sharp: bevel about 1 to 1.5 cm, 3 segments, angle limit 30 degrees.
- Breaks and chips: deformed subdivided icospheres used as boolean cutters; the outer surface keeps the main material, the hollow gets a secondary raw material.
- Props have their origin at the foot, centred on the base. A prop made of several parts is joined into one object.
- Door and window frames are wood (jambs, lintels); only the window sill stays stone. Props are never placed in front of a doorway.
- Clean topology is preferred: quads where possible, closed and manifold meshes, applied rotation and scale.

## 5. Materials and UVs
- UV0 = `UV_Metres` (real-world metres, textures repeat), UV1 = `UV_Bake`.
- First validate the 3D with a grey checker material, then texture. Real materials (cast iron, steel, concrete, stone), never a plastic look.
- No plaster patches or posters glued on walls as separate objects: wear goes into the wall material; posters are a final finishing step.
- Keep viewport shaders light: avoid many image samples per pixel and true displacement in the viewport. Anti-tiling is handled in Unreal.
- Ground decals are placed by a human artist in the engine, not in Blender.

## 6. Structural physics (summary, details in physics.md)
- Nothing floats: every object rests on something or shows its attachment (hook, nail, bracket, cable).
- Spans: timber joist depth about span / 20, 3 to 5 m max; stone lintel 1.5 to 2 m max, extending 15 to 20 cm each side; beyond that a relieving arch or a timber/steel lintel.
- Segmental arches push sideways: massive jambs, a neighbouring wall or a visible tie rod.
- Pillars at least 30 × 30 cm (one storey), 40 × 40 cm (two). Load-bearing stone walls 40 cm or more on the ground floor, thinner as they rise.
- Cantilevers: concrete balcony 1.2 to 1.5 m, timber balcony about 1 m, awning 1 to 1.5 m, stone cornice less than half of the embedded stone.
- Stacks: crates staggered, height at most 3 times the base, heaviest at the bottom; bags with staggered joints; pallets 10 to 15 high; nothing overhanging by more than a third; never in front of a doorway.
- Cables hang as a catenary, sag 2 to 5 % of the span. Gutter hangers every 50 to 70 cm, downpipe brackets every 1.5 to 2 m and at each elbow.
- Use real weights (physics.md, section 1) to decide what can hold what.

## 7. Known pitfalls
- `smart_project` on many objects at once can hang for 20+ minutes: process one object at a time. From a bridge timer, `pack_islands` in CONCAVE mode can hang: fall back to `lightmap_pack` and `pack_islands` in AABB mode.
- After adding a modifier in a loop, call `view_layer.update()` before `evaluated_depsgraph_get()`. Objects in an excluded collection are not evaluated.
- After a deletion, keep only still-valid objects (otherwise `ReferenceError`).
- Small objects dropped from high up in a physics simulation fall through the ground: keep a ground collider and short drops.
- To reload a mesh from a backup, match the exact name (not `startswith`: `SM_A` also matches `SM_A_Top`).
- Reload only the targeted mesh from a backup, never the whole file. `libraries.load` of whole scenes creates duplicate scenes.
- To split along zones: `bmesh.ops.bisect_plane` without `clear_inner`, then delete the faces whose centre is outside the zone.
- Check icon names against the current Blender version (for example `STRIP_COLOR_01` replaced `SEQUENCE_COLOR_01`).

## 8. Physics and lighting
- Physics stays off in Blender except for explicit simulations (for example chains: rigid links with point constraints, collisions with supports and the ground, baked once on a short frame range).
- No lighting work in Blender: all lighting (sun, moon, interiors, night, exposure) is done in Unreal and in the project settings.

## 9. Export to Unreal
- FBX, forward -Z, up Y, metres. Export per zone and in 20 m blocks so the engine can stream and cull them. Only image textures travel through FBX: bake procedural materials.
- In Unreal: World Partition for large maps, Nanite on opaque meshes, complex collision on props where precise collision matters.
