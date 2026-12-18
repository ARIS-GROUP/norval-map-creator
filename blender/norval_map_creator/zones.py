# Norval Games : chargement à chaud des zones de la carte Souk (Z1 à Z4), du décor et des mannequins.
import bpy

CATS = ("Structure", "Interieurs", "Portes", "Details", "Decor")
CATS_LBL = ("Structure", "Interiors", "Doors", "Details", "Decor")
ZONES = (("Z1_NordOuest", "Z1 North-West"), ("Z2_NordEst", "Z2 North-East"), ("Z3_SudOuest", "Z3 South-West"), ("Z4_SudEst", "Z4 South-East"))

def _lc(nom, base=None):
    base = base or bpy.context.view_layer.layer_collection
    if base.collection.name == nom: return base
    for ch in base.children:
        r = _lc(nom, ch)
        if r: return r

def _applique(self, context):
    s = context.scene
    for i, (nom, _) in enumerate(ZONES):
        l = _lc(nom)
        if not l: continue
        on = s.norval_zones[i]
        l.exclude = not on
        if on:
            for ch in l.children:
                k = next((j for j, c in enumerate(CATS) if ch.collection.name.endswith("_" + c)), None)
                ch.exclude = (not s.norval_souszones[k]) if k is not None else False
                if k == 4 and not s.norval_decor: ch.exclude = True
    for nom in ("EXPORT_Blocs", "99_Archives"):          # copies : jamais affichées en même temps que la carte
        l = _lc(nom)
        if l: l.exclude = True
    for nom, prop in (("00_Mannequins", "norval_quinn"), ("90_Travail", "norval_travail")):
        l = _lc(nom)
        if l: l.exclude = not getattr(s, prop)

class NORVAL_OT_zones_toutes(bpy.types.Operator):
    bl_idname = "norval.zones_toutes"; bl_label = "All zones"
    etat: bpy.props.BoolProperty(default=True)
    def execute(self, context):
        context.scene.norval_zones = [self.etat] * 4
        return {'FINISHED'}

class NORVAL_OT_zone_seule(bpy.types.Operator):
    bl_idname = "norval.zone_seule"; bl_label = "Solo zone"
    index: bpy.props.IntProperty()
    def execute(self, context):
        context.scene.norval_zones = [i == self.index for i in range(4)]
        return {'FINISHED'}

_TRIS = {}
def _tris(o):
    if o.name in _TRIS and o.mode != 'EDIT': return _TRIS[o.name]
    v = _tris_calcul(o); _TRIS[o.name] = v; return v
def _tris_calcul(o):
    if o.type != 'MESH': return 0
    if o.mode == 'EDIT':
        import bmesh
        try: bm = bmesh.from_edit_mesh(o.data); return sum(len(f.verts) - 2 for f in bm.faces)
        except Exception: pass
    me = o.data; return max(0, len(me.loops) - 2 * len(me.polygons))
class NORVAL_OT_polygones(bpy.types.Operator):
    bl_idname = "norval.polygones"; bl_label = "Count polygons"
    def execute(self, context):
        s = context.scene; res = {"total_scene": 0, "visible": 0, "zones": {}, "cats": {c: 0 for c in CATS}}
        for o in s.objects:
            t = _tris(o); res["total_scene"] += t
            if o.visible_get(): res["visible"] += t
        for nom, _ in ZONES:
            col = bpy.data.collections.get(nom)
            if not col: continue
            tz = 0
            for c in CATS:
                sc_ = bpy.data.collections.get(nom[:2] + "_" + c)
                if sc_:
                    tc = sum(_tris(o) for o in sc_.all_objects); res["cats"][c] += tc; tz += tc
            res["zones"][nom] = tz
        import json; s.norval_poly = json.dumps(res); return {'FINISHED'}
def _fmt(n): return f"{n:,}".replace(",", " ")

# couleur d'une zone : même teinte que son contour dans la vue 3D (Z1 jaune, Z2 bleu, Z3 rouge, Z4 vert)
ICONES_ZONES = ('STRIP_COLOR_03', 'STRIP_COLOR_05', 'STRIP_COLOR_01', 'STRIP_COLOR_04')

class NORVAL_PT_zones(bpy.types.Panel):
    bl_label = "Map zones"; bl_idname = "NORVAL_PT_zones"
    bl_space_type = 'VIEW_3D'; bl_region_type = 'UI'; bl_category = "Norval Games"
    bl_options = {'DEFAULT_CLOSED'}
    def draw_header(self, context): self.layout.label(icon='WORLD')
    def draw(self, context):
        s = context.scene; r = self.layout.row(align=True)
        for i, (nom, label) in enumerate(ZONES):
            r.label(text=label[:2], icon=ICONES_ZONES[i] if s.norval_zones[i] else 'STRIP_COLOR_09')

class _SousPanneau:
    bl_space_type = 'VIEW_3D'; bl_region_type = 'UI'; bl_category = "Norval Games"
    bl_parent_id = "NORVAL_PT_zones"; bl_options = {'DEFAULT_CLOSED'}
    icone = 'DOT'
    def draw_header(self, context): self.layout.label(icon=self.icone)

class NORVAL_PT_zones_affichage(_SousPanneau, bpy.types.Panel):
    bl_label = "Zone display"; bl_idname = "NORVAL_PT_zones_affichage"; bl_options = set(); icone = 'STRIP_COLOR_03'
    def draw(self, context):
        s = context.scene; col = self.layout.column(align=True)
        for i, (nom, label) in enumerate(ZONES):
            r = col.row(align=True); r.label(text="", icon=ICONES_ZONES[i])
            r.prop(s, "norval_zones", index=i, text=label, toggle=True)
            r.operator("norval.zone_seule", text="", icon='SOLO_ON').index = i
        r = self.layout.row(align=True)
        r.operator("norval.zones_toutes", text="All").etat = True
        r.operator("norval.zones_toutes", text="None").etat = False

class NORVAL_PT_zones_souszones(_SousPanneau, bpy.types.Panel):
    bl_label = "Sub-zones"; bl_idname = "NORVAL_PT_zones_souszones"; icone = 'STRIP_COLOR_05'
    def draw(self, context):
        s = context.scene; col = self.layout.column(align=True)
        for j, lbl in enumerate(CATS_LBL): col.prop(s, "norval_souszones", index=j, text=lbl, toggle=True)

class NORVAL_PT_zones_annexes(_SousPanneau, bpy.types.Panel):
    bl_label = "Decor and tools"; bl_idname = "NORVAL_PT_zones_annexes"; icone = 'STRIP_COLOR_06'
    def draw(self, context):
        s = context.scene; c = self.layout.column()
        c.prop(s, "norval_decor", text="Decor"); c.prop(s, "norval_quinn", text="Mannequins"); c.prop(s, "norval_travail", text="Cutters and tools")

class NORVAL_PT_zones_polygones(_SousPanneau, bpy.types.Panel):
    bl_label = "Polygons"; bl_idname = "NORVAL_PT_zones_polygones"; icone = 'STRIP_COLOR_02'
    def draw(self, context):
        s = context.scene; box = self.layout.column()
        if not s.norval_poly: box.label(text="Counting...", icon='TIME')
        if s.norval_poly:
            import json; d = json.loads(s.norval_poly)
            box.label(text=f"Scene: {_fmt(d['total_scene'])} triangles"); box.label(text=f"Visible: {_fmt(d['visible'])}")
            for i, (nom, lbl) in enumerate(ZONES): box.label(text=f"{lbl} : {_fmt(d['zones'].get(nom, 0))}", icon=ICONES_ZONES[i])
            box.separator()
            for c, lbl in zip(CATS, CATS_LBL): box.label(text=f"{lbl} (total): {_fmt(d['cats'].get(c, 0))}")
CLASSES = (NORVAL_OT_zones_toutes, NORVAL_OT_zone_seule, NORVAL_OT_polygones, NORVAL_PT_zones, NORVAL_PT_zones_affichage, NORVAL_PT_zones_souszones, NORVAL_PT_zones_annexes, NORVAL_PT_zones_polygones)
for c in CLASSES:
    try: bpy.utils.unregister_class(getattr(bpy.types, c.__name__, c))
    except Exception: pass
    bpy.utils.register_class(c)
bpy.types.Scene.norval_zones = bpy.props.BoolVectorProperty(size=4, default=(True, True, True, True), update=_applique)
bpy.types.Scene.norval_decor = bpy.props.BoolProperty(default=True, update=_applique)
bpy.types.Scene.norval_quinn = bpy.props.BoolProperty(default=False, update=_applique)
bpy.types.Scene.norval_travail = bpy.props.BoolProperty(default=False, update=_applique)

bpy.types.Scene.norval_souszones = bpy.props.BoolVectorProperty(size=5, default=(True, True, True, True, True), update=_applique)
bpy.types.Scene.norval_poly = bpy.props.StringProperty(default="")

_ETAT = {"sale": True}
def _marque(scene, depsgraph):
    for u in depsgraph.updates:
        idb = u.id
        if u.is_updated_geometry and isinstance(idb, (bpy.types.Object, bpy.types.Mesh)):
            nom = idb.name if isinstance(idb, bpy.types.Object) else None
            if nom: _TRIS.pop(nom, None)                          # seul cet objet sera recompté
            else:
                for o in bpy.data.objects:
                    if o.data == idb: _TRIS.pop(o.name, None)
            _ETAT["sale"] = True
        elif isinstance(idb, (bpy.types.Collection, bpy.types.Scene, bpy.types.Object)):
            _ETAT["sale"] = True                                  # affichage, ajout, suppression : totaux refaits depuis le cache
def _minuteur():
    if _ETAT["sale"]:
        _ETAT["sale"] = False
        try:
            with bpy.context.temp_override(scene=bpy.context.scene): bpy.ops.norval.polygones()
            for w in bpy.context.window_manager.windows:
                for a in w.screen.areas:
                    if a.type == 'VIEW_3D': a.tag_redraw()
        except Exception: _ETAT["sale"] = True
    return 1.0
for h in list(bpy.app.handlers.depsgraph_update_post):
    if getattr(h, "__name__", "") == "_marque": bpy.app.handlers.depsgraph_update_post.remove(h)
bpy.app.handlers.depsgraph_update_post.append(_marque)
_ancien = bpy.app.driver_namespace.get("norval_poly_minuteur")
if _ancien and bpy.app.timers.is_registered(_ancien): bpy.app.timers.unregister(_ancien)
bpy.app.driver_namespace["norval_poly_minuteur"] = _minuteur
bpy.app.timers.register(_minuteur, first_interval=1.0, persistent=True)