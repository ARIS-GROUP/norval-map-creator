# Plugin Norval Games : contour carré de chaque zone de la carte, toujours visible dans la vue 3D (zone affichée ou masquée).
# Les zones sont lues dans la propriété de scène « norval_zones_grille » (JSON : liste de {nom, xmin, xmax, ymin, ymax}).
# Si elle est vide, elles sont calculées à partir des sols SM_Sol_Z1 à Z4. On peut en ajouter d'autres plus tard dans ce JSON.
import bpy, gpu, json
from gpu_extras.batch import batch_for_shader
from mathutils import Vector

COULEURS = [(1.0, 0.85, 0.1, 1.0), (0.25, 0.55, 1.0, 1.0), (1.0, 0.3, 0.3, 1.0), (0.4, 0.95, 0.35, 1.0), (0.9, 0.5, 1.0, 1.0), (1.0, 0.6, 0.2, 1.0)]

def zones(scene):
    txt = scene.get("norval_zones_grille", "")
    if txt:
        try: return json.loads(txt)
        except Exception: pass
    res = []
    for i in range(1, 10):
        o = bpy.data.objects.get(f"SM_Sol_Z{i}")
        if not o: continue
        bb = [o.matrix_world @ Vector(c) for c in o.bound_box]
        res.append({"nom": f"Z{i}", "xmin": min(v.x for v in bb), "xmax": max(v.x for v in bb), "ymin": min(v.y for v in bb), "ymax": max(v.y for v in bb)})
    return res

def dessiner():
    sc = bpy.context.scene
    if not sc.get("norval_contours_actifs", True): return
    sh = gpu.shader.from_builtin('POLYLINE_UNIFORM_COLOR')
    gpu.state.blend_set('ALPHA'); gpu.state.depth_test_set('NONE')
    vp = gpu.state.viewport_get()
    for i, z in enumerate(zones(sc)):
        h = 0.05
        p = [(z["xmin"], z["ymin"], h), (z["xmax"], z["ymin"], h), (z["xmax"], z["ymax"], h), (z["xmin"], z["ymax"], h), (z["xmin"], z["ymin"], h)]
        b = batch_for_shader(sh, 'LINE_STRIP', {"pos": p})
        sh.bind(); sh.uniform_float("viewportSize", (vp[2], vp[3])); sh.uniform_float("lineWidth", 3.0); sh.uniform_float("color", COULEURS[i % len(COULEURS)])
        b.draw(sh)
    gpu.state.depth_test_set('LESS_EQUAL'); gpu.state.blend_set('NONE')

class NORVAL_OT_contours(bpy.types.Operator):
    bl_idname = "norval.contours_zones"; bl_label = "Zone outlines"
    bl_description = "Show or hide the square outline around each zone"
    def execute(self, context):
        s = context.scene; s["norval_contours_actifs"] = not s.get("norval_contours_actifs", True)
        for a in context.screen.areas:
            if a.type == 'VIEW_3D': a.tag_redraw()
        return {'FINISHED'}

class NORVAL_PT_contours(bpy.types.Panel):
    bl_space_type = 'VIEW_3D'; bl_region_type = 'UI'; bl_category = "Norval Games"; bl_label = "Zone outlines"; bl_idname = "NORVAL_PT_contours"
    bl_parent_id = "NORVAL_PT_zones"; bl_options = {'DEFAULT_CLOSED'}
    def draw_header(self, context): self.layout.label(icon='STRIP_COLOR_04')
    def draw(self, context):
        on = context.scene.get("norval_contours_actifs", True)
        self.layout.operator("norval.contours_zones", text="Hide outlines" if on else "Show outlines", icon='MESH_PLANE')
        ic = ('STRIP_COLOR_03', 'STRIP_COLOR_05', 'STRIP_COLOR_01', 'STRIP_COLOR_04')
        for i, z in enumerate(zones(context.scene)):
            self.layout.label(text=f"{z['nom']} : {z['xmax'] - z['xmin']:.0f} × {z['ymax'] - z['ymin']:.0f} m", icon=ic[i % 4])

_h = bpy.app.driver_namespace.get("norval_contours_handle")
if _h:
    try: bpy.types.SpaceView3D.draw_handler_remove(_h, 'WINDOW')
    except Exception: pass
for c in (NORVAL_OT_contours, NORVAL_PT_contours):
    try: bpy.utils.unregister_class(getattr(bpy.types, c.__name__))
    except Exception: pass
    bpy.utils.register_class(c)
bpy.app.driver_namespace["norval_contours_handle"] = bpy.types.SpaceView3D.draw_handler_add(dessiner, (), 'WINDOW', 'POST_VIEW')
for w in bpy.context.window_manager.windows:
    for a in w.screen.areas:
        if a.type == 'VIEW_3D': a.tag_redraw()
