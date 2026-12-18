# Norval Games : interface unique de l'onglet « Norval Games » (textes affichés en anglais).
# À charger EN DERNIER, après les modules qui définissent les opérateurs et les propriétés de scène
# (zones, contours, texturing, panneau d'origine, caméra, graines, chute).
# Ce module ne crée aucun opérateur existant : il retire les anciens panneaux et dessine une seule
# interface repliable (catégories = panneaux fermés, sous-menus = layout.panel fermés).
# Règle : rien de lourd dans les fonctions draw (pas de parcours de faces, lecture de fichier en cache).
import bpy, os, time, json

VERSION = "2.0.0"
TAB = "Norval Games"
ICONES_ZONES = ('STRIP_COLOR_03', 'STRIP_COLOR_05', 'STRIP_COLOR_01', 'STRIP_COLOR_04')
ZONES_DEF = (("Z1_NordOuest", "Z1 North-West"), ("Z2_NordEst", "Z2 North-East"),
             ("Z3_SudOuest", "Z3 South-West"), ("Z4_SudEst", "Z4 South-East"))
CATS_DEF = ("Structure", "Interieurs", "Portes", "Details", "Decor")
CATS_EN = ("Structure", "Interiors", "Doors", "Details", "Decor")
DN = bpy.app.driver_namespace

# ---------------------------------------------------------------- espaces de noms des modules
# Les modules sont chargés par exec : on récupère leurs fonctions (_mats, _vignette, zones…)
# via les globals de leurs anciennes fonctions draw, avant de retirer ces panneaux.
def _ns_de(nom_classe):
    c = getattr(bpy.types, nom_classe, None)
    f = getattr(c, "draw", None) if c else None
    return getattr(f, "__globals__", None)

_NS = DN.get("norval_ui_ns") or {}
for cle, cls in (("zones", "NORVAL_PT_zones_polygones"), ("contours", "NORVAL_PT_contours"),
                 ("tex", "NORVAL_PT_texturing_textures")):
    g = _ns_de(cls)
    if g and not g.get("_NORVAL_UI"): _NS[cle] = g
DN["norval_ui_ns"] = _NS

def _f(cle, nom):
    return (_NS.get(cle) or {}).get(nom)

def _op_ok(idname):
    # vrai si l'opérateur est enregistré (ex. « fusecam.rendu » -> bpy.types.FUSECAM_OT_rendu)
    a, b = idname.split(".")
    return hasattr(bpy.types, a.upper() + "_OT_" + b)

def _fmt(n): return f"{n:,}".replace(",", " ")

# ---------------------------------------------------------------- pont de commande (lecture en cache)
def _dossier_pont():
    d = DN.get("norval_bridge_dir") or os.environ.get("NORVAL_BRIDGE_DIR")
    if d and os.path.isdir(d): return d
    base = os.path.dirname(bpy.data.filepath) if bpy.data.filepath else ""
    for _ in range(4):
        if not base: break
        p = os.path.join(base, "_cmd_v3")
        if os.path.isdir(p): return p
        nb = os.path.dirname(base)
        if nb == base: break
        base = nb
    return ""

_PONT = {"t": 0.0, "etat": None}
def _pont():
    now = time.time()
    if _PONT["etat"] is not None and now - _PONT["t"] < 3.0: return _PONT["etat"]
    res = {"ok": False, "texte": "Bridge not found", "journal": [], "dossier": ""}
    d = _dossier_pont(); res["dossier"] = d
    if d:
        fe = os.path.join(d, "_etat.txt")
        try:
            with open(fe, encoding="utf-8", errors="replace") as fh: txt = fh.read().strip()
            age = now - os.path.getmtime(fe)
            res["ok"] = txt.lower().startswith("libre") and age < 120
            der = txt.split(":", 1)[1].strip() if ":" in txt else txt
            res["texte"] = ("Free" if txt.lower().startswith("libre") else "Busy") + (" (stale)" if age >= 120 else "")
            res["derniere"] = der[:120]
        except Exception:
            res["texte"] = "No state file"
        try:
            with open(os.path.join(d, "_journal.txt"), "rb") as fh:
                fh.seek(0, 2); n = fh.tell(); fh.seek(max(0, n - 4000))
                lignes = fh.read().decode("utf-8", "replace").splitlines()
            res["journal"] = [l[:110] for l in lignes[-5:]]
        except Exception: pass
    _PONT["t"] = now; _PONT["etat"] = res
    return res

# ---------------------------------------------------------------- analyse de la sélection (sur clic)
_ANALYSE = DN.setdefault("norval_ui_analyse", {})

class NORVAL_OT_analyse_selection(bpy.types.Operator):
    bl_idname = "norval.analyse_selection"; bl_label = "Analyze"
    bl_description = "Analyze the active mesh: faces, edges, quads, triangles, n-gons, open edges, non-manifold, duplicate vertices, unapplied transforms"
    def execute(self, context):
        import bmesh
        o = context.active_object
        if not o or o.type != 'MESH':
            self.report({'WARNING'}, "Select a mesh object first"); return {'CANCELLED'}
        edit = o.mode == 'EDIT'
        if edit: o.update_from_editmode()
        bm = bmesh.new(); bm.from_mesh(o.data)
        quads = tris = ngons = 0
        for f in bm.faces:
            k = len(f.verts)
            if k == 3: tris += 1
            elif k == 4: quads += 1
            else: ngons += 1
        ouvertes = sum(1 for e in bm.edges if e.is_boundary)
        nonman = sum(1 for e in bm.edges if not e.is_manifold and not e.is_boundary) + sum(1 for v in bm.verts if not v.is_manifold)
        nv = len(bm.verts)
        doubles = 0
        try:
            r = bmesh.ops.find_doubles(bm, verts=bm.verts, dist=0.0001); doubles = len(r["targetmap"])
        except Exception: pass
        res = {"obj": o.name, "verts": nv, "faces": len(bm.faces), "edges": len(bm.edges), "quads": quads, "tris": tris,
               "ngons": ngons, "ouvertes": ouvertes, "nonman": nonman, "doubles": doubles,
               "triangles": sum(len(f.verts) - 2 for f in bm.faces),
               "rot": any(abs(a) > 1e-5 for a in o.rotation_euler) if o.rotation_mode != 'QUATERNION' else any(abs(a) > 1e-5 for a in o.rotation_quaternion[1:]),
               "ech": any(abs(a - 1.0) > 1e-5 for a in o.scale), "t": time.strftime("%H:%M:%S")}
        bm.free()
        _ANALYSE.clear(); _ANALYSE.update(res)
        self.report({'INFO'}, f"{o.name}: {res['faces']} faces analyzed"); return {'FINISHED'}

# ---------------------------------------------------------------- base des panneaux
class _Base:
    bl_space_type = 'VIEW_3D'; bl_region_type = 'UI'; bl_category = TAB
    bl_options = {'DEFAULT_CLOSED'}
    icone = 'DOT'
    def draw_header(self, context): self.layout.label(icon=self.icone)

def _section(layout, ident, titre, icone):
    h, b = layout.panel("norval_ui_" + ident, default_closed=True)
    h.label(text=titre, icon=icone)
    return b

# ---------------------------------------------------------------- en-tête
class NORVALUI_PT_entete(bpy.types.Panel):
    bl_label = "NORVAL GAMES"; bl_idname = "NORVALUI_PT_entete"
    bl_space_type = 'VIEW_3D'; bl_region_type = 'UI'; bl_category = TAB
    bl_options = {'HIDE_HEADER'}; bl_order = 0
    def draw(self, context):
        p = _pont(); L = self.layout
        r = L.row(align=True)
        r.label(text=f"NORVAL GAMES  v{VERSION}", icon='EVENT_N')
        r.label(text="Bridge: " + p["texte"], icon='STRIP_COLOR_04' if p["ok"] else 'STRIP_COLOR_01')
        if p.get("derniere"):
            L.label(text="Last: " + p["derniere"][:60], icon='INFO')

# ---------------------------------------------------------------- 1. MAP
class NORVALUI_PT_map(_Base, bpy.types.Panel):
    bl_label = "MAP"; bl_idname = "NORVALUI_PT_map"; bl_order = 1; icone = 'WORLD'
    def draw_header(self, context):
        r = self.layout.row(align=True); r.label(icon='WORLD')
        s = context.scene
        if hasattr(s, "norval_zones"):
            for i in range(4): r.label(text="", icon=ICONES_ZONES[i] if s.norval_zones[i] else 'STRIP_COLOR_09')
    def draw(self, context):
        s = context.scene; L = self.layout
        if not hasattr(s, "norval_zones"):
            L.label(text="Zones module not loaded", icon='ERROR'); return
        b = _section(L, "zones", "Zones", 'STRIP_COLOR_03')
        if b:
            col = b.column(align=True)
            for i, (nom, label) in enumerate(ZONES_DEF):
                r = col.row(align=True); r.label(text="", icon=ICONES_ZONES[i])
                r.prop(s, "norval_zones", index=i, text=label, toggle=True)
                r.operator("norval.zone_seule", text="", icon='SOLO_ON').index = i
            r = b.row(align=True)
            r.operator("norval.zones_toutes", text="All", icon='HIDE_OFF').etat = True
            r.operator("norval.zones_toutes", text="None", icon='HIDE_ON').etat = False
        b = _section(L, "souszones", "Sub-zones", 'OUTLINER_COLLECTION')
        if b:
            col = b.column(align=True)
            for j, lbl in enumerate(CATS_EN): col.prop(s, "norval_souszones", index=j, text=lbl, toggle=True)
        b = _section(L, "decor", "Decor and tools", 'TOOL_SETTINGS')
        if b:
            c = b.column()
            c.prop(s, "norval_decor", text="Decor"); c.prop(s, "norval_quinn", text="Quinn mannequins")
            c.prop(s, "norval_travail", text="Cutters and tools")
        b = _section(L, "contours", "Outlines", 'MESH_PLANE')
        if b:
            on = s.get("norval_contours_actifs", True)
            if _op_ok("norval.contours_zones"):
                b.operator("norval.contours_zones", text="Hide outlines" if on else "Show outlines", icon='HIDE_ON' if on else 'HIDE_OFF')
            zf = _f("contours", "zones")
            if zf:
                try:
                    for i, z in enumerate(zf(s)):
                        b.label(text=f"{z['nom']}: {z['xmax'] - z['xmin']:.0f} x {z['ymax'] - z['ymin']:.0f} m", icon=ICONES_ZONES[i % 4])
                except Exception: b.label(text="Outline data unavailable", icon='ERROR')

# ---------------------------------------------------------------- 2. TEXTURING (mode Édition)
class NORVALUI_PT_texturing(_Base, bpy.types.Panel):
    bl_label = "TEXTURING"; bl_idname = "NORVALUI_PT_texturing"; bl_order = 2; icone = 'MATERIAL'
    @classmethod
    def poll(cls, context): return context.mode == 'EDIT_MESH'
    def draw(self, context):
        s = context.scene; L = self.layout; obj = context.edit_object
        if not hasattr(s, "norval_tex_mat"):
            L.label(text="Texturing module not loaded", icon='ERROR'); return
        if obj: L.label(text=f"{obj.name}: {obj.data.total_face_sel} faces selected", icon='FACESEL')
        b = _section(L, "tex_appliquer", "Apply", 'BRUSH_DATA')
        if b:
            b.prop(s, "norval_tex_filtre", text="", icon='VIEWZOOM')
            b.prop_search(s, "norval_tex_mat", bpy.data, "materials", text="Material")
            r = b.row(align=True)
            r.operator("norval.tex_pipette", text="", icon='EYEDROPPER')
            r.operator("norval.tex_appliquer", text="Apply to selected faces", icon='CHECKMARK')
        b = _section(L, "tex_biblio", "Library", 'ASSET_MANAGER')
        if b: self._bibliotheque(context, b)
        b = _section(L, "tex_nouvelle", "New texture", 'ADD')
        if b:
            b.prop(s, "norval_tex_partie", text="Part name")
            b.operator("norval.tex_nouvelle", text="New texture for selection", icon='MATERIAL')
            if _op_ok("norval.tex_demander"):
                b.operator("norval.tex_demander", text="Request this texture", icon='URL')
            if getattr(s, "norval_tex_derniere", ""): b.label(text=f"Last request: {s.norval_tex_derniere}", icon='CHECKMARK')
        b = _section(L, "tex_uv", "UV", 'UV')
        if b:
            c = b.column(align=True)
            c.prop(s, "norval_tex_uv", text="Meter UVs when applying"); c.prop(s, "norval_tex_echelle", text="Tile size (m)")
            c.operator("norval.tex_uv", text="Meter UVs (selection)", icon='UV')

    def _bibliotheque(self, context, L):
        s = context.scene
        mats = _f("tex", "_mats"); vign = _f("tex", "_vignette")
        if not (mats and vign and hasattr(s, "norval_tex_page")):
            L.label(text="Library unavailable", icon='ERROR'); return
        r = L.row(align=True); r.prop(s, "norval_tex_filtre", text="", icon='VIEWZOOM')
        if _op_ok("norval.tex_demander"): r.operator("norval.tex_demander", text="", icon='URL')
        L.prop(s, "norval_tex_cat", text="")
        r = L.row(align=True); r.prop(s, "norval_tex_colonnes", text="Columns"); r.prop(s, "norval_tex_taille", text="Size")
        lst = mats(context, s.norval_tex_filtre)                       # liste en cache dans le module texturing
        r = L.row(align=True); r.label(text=f"{len(lst)} textures"); r.prop(s, "norval_tex_par_page", text="Per page")
        r.prop(s, "norval_tex_sans_doublons", text="", icon='DUPLICATE')
        if not lst:
            b = L.box(); b.label(text="No texture found", icon='INFO')
            if _op_ok("norval.tex_demander"): b.operator("norval.tex_demander", text=f"Request \"{s.norval_tex_filtre}\" from Artist", icon='URL')
            return
        N = s.norval_tex_par_page; npages = max(1, (len(lst) + N - 1) // N); pg = min(s.norval_tex_page, npages - 1)
        page = lst[pg * N:pg * N + N]
        r = L.row(align=True); r.operator("norval.tex_page", text="", icon='TRIA_LEFT').pas = -1
        r.label(text=f"Page {pg + 1} / {npages}"); r.operator("norval.tex_page", text="", icon='TRIA_RIGHT').pas = 1
        g = L.grid_flow(columns=s.norval_tex_colonnes, even_columns=True, even_rows=True, align=False)
        for mm in page:
            col = g.box().column(align=True)
            col.template_icon(icon_value=vign(mm), scale=s.norval_tex_taille)
            col.operator("norval.tex_choisir", text=mm.name[:18], depress=(mm.name == s.norval_tex_mat)).nom = mm.name

# ---------------------------------------------------------------- 3. ANALYSIS
class NORVALUI_PT_analyse(_Base, bpy.types.Panel):
    bl_label = "ANALYSIS"; bl_idname = "NORVALUI_PT_analyse"; bl_order = 3; icone = 'VIEWZOOM'
    def draw(self, context):
        s = context.scene; L = self.layout
        b = _section(L, "polygones", "Polygons", 'MESH_DATA')
        if b:
            txt = getattr(s, "norval_poly", "")
            if not txt: b.label(text="Counting...", icon='TIME')
            else:
                try: d = json.loads(txt)
                except Exception: d = None
                if d:
                    b.label(text=f"Scene: {_fmt(d['total_scene'])} triangles"); b.label(text=f"Visible: {_fmt(d['visible'])}")
                    for i, (nom, lbl) in enumerate(ZONES_DEF): b.label(text=f"{lbl}: {_fmt(d['zones'].get(nom, 0))}", icon=ICONES_ZONES[i])
                    b.separator()
                    for c, lbl in zip(CATS_DEF, CATS_EN): b.label(text=f"{lbl} (total): {_fmt(d['cats'].get(c, 0))}")
            if _op_ok("norval.polygones"): b.operator("norval.polygones", text="Recount", icon='FILE_REFRESH')
        b = _section(L, "selection", "Selection", 'RESTRICT_SELECT_OFF')
        if b:
            o = context.active_object
            b.label(text="Active: " + (o.name if o else "none"), icon='OBJECT_DATA')
            b.operator("norval.analyse_selection", text="Analyze", icon='VIEWZOOM')
            a = _ANALYSE
            if a:
                c = b.column(align=True)
                c.label(text=f"{a['obj']} (at {a['t']})" + ("" if o and o.name == a['obj'] else "  [not active]"))
                c.label(text=f"Vertices: {_fmt(a['verts'])}   Faces: {_fmt(a['faces'])}   Edges: {_fmt(a['edges'])}")
                c.label(text=f"Quads: {_fmt(a['quads'])}   Tris: {_fmt(a['tris'])}   N-gons: {_fmt(a['ngons'])}")
                c.label(text=f"Triangles (export): {_fmt(a['triangles'])}")
                for cle, lbl in (("ouvertes", "Open edges"), ("nonman", "Non-manifold"), ("doubles", "Duplicate vertices")):
                    c.label(text=f"{lbl}: {a[cle]}", icon='ERROR' if a[cle] else 'CHECKMARK')
                c.label(text="Rotation: " + ("not applied" if a["rot"] else "applied"), icon='ERROR' if a["rot"] else 'CHECKMARK')
                c.label(text="Scale: " + ("not applied" if a["ech"] else "applied"), icon='ERROR' if a["ech"] else 'CHECKMARK')

# ---------------------------------------------------------------- 4. SCENE TOOLS (ancien panneau)
def _shading(context):
    scr = getattr(context, "screen", None)
    if scr:
        for a in scr.areas:
            if a.type == 'VIEW_3D': return a.spaces[0].shading.type
    return ""

class NORVALUI_PT_outils(_Base, bpy.types.Panel):
    bl_label = "SCENE TOOLS"; bl_idname = "NORVALUI_PT_outils"; bl_order = 4; icone = 'SCENE_DATA'
    def draw(self, context):
        s = context.scene; L = self.layout; q = s.get("fuse_qualite")
        cam = _op_ok("fusecam.voir")
        # barre rapide toujours visible
        r = L.row(align=True); r.scale_y = 1.3
        if _op_ok("fusecam.rendu"):
            sh = _shading(context)
            r.operator("fusecam.rendu", text="Render" if sh != 'RENDERED' else "Material", icon='SHADING_RENDERED', depress=(sh == 'RENDERED'))
        if _op_ok("fusecam.tour"): r.operator("fusecam.tour", text="Tour", icon='PLAY')
        if _op_ok("fusecam.pause"): r.operator("fusecam.pause", text="", icon='PAUSE')
        if _op_ok("fusecam.quitter"): r.operator("fusecam.quitter", text="", icon='CANCEL')
        L.label(text="Camera: " + (s.camera.name if s.camera else "none") + "   |   Quality: " + str(q or "custom"), icon='CAMERA_DATA')

        b = _section(L, "cameras", "Cameras and tour", 'OUTLINER_OB_CAMERA')
        if b:
            if cam:
                r = b.row(align=True)
                for t, n, ic in (("Tour", "CAM_Tour", 'PLAY'), ("Quinn", "CAM_Quinn", 'OUTLINER_OB_ARMATURE'), ("Top", "CAM_Dessus", 'VIEW_ORTHO')):
                    r.operator("fusecam.voir", text=t, icon=ic).nom = n
            if hasattr(s, "fusecam_vitesse"): b.prop(s, "fusecam_vitesse", text="Speed (m/s)")
            b.prop(s, "frame_current", text="Frame")
        b = _section(L, "qualite", "Render quality", 'SHADING_RENDERED')
        if b:
            if _op_ok("fusecam.qualite"):
                r = b.row(align=True)
                for nom, lab in (("BASSE", "Low"), ("MOYENNE", "Medium"), ("HAUTE", "High"), ("ULTRA", "Ultra")):
                    r.operator("fusecam.qualite", text=lab, depress=(q == nom)).niveau = nom
            e = s.eevee; c = b.column(align=True)
            for attr, lab in (("use_raytracing", "Ray tracing (Lumen-like)"), ("use_gtao", "Ambient occlusion"),
                              ("use_shadows", "Shadows"), ("use_volumetric_shadows", "Volumetric shadows")):
                if hasattr(e, attr): c.prop(e, attr, text=lab)
            if hasattr(e, "taa_samples"): b.prop(e, "taa_samples", text="Viewport samples")
            b.prop(s.render, "resolution_percentage", text="Resolution %")
        b = _section(L, "graines", "Seeds (variants)", 'FILE_REFRESH')
        if b:
            if _op_ok("fuse.nouvelle_graine"):
                b.operator("fuse.nouvelle_graine", text="New variant (all unlocked)", icon='FILE_REFRESH').famille = ""
            for f, lbl in (("taches", "Stains"), ("ecaillures", "Chipping"), ("teintes", "Tints"), ("decals", "Decals")):
                r = b.row(align=True)
                if "fuse_graine_" + f in s: r.prop(s, '["fuse_graine_' + f + '"]', text=lbl)
                else: r.label(text=lbl)
                if _op_ok("fuse.nouvelle_graine"): r.operator("fuse.nouvelle_graine", text="", icon='FILE_REFRESH').famille = f
                if "fuse_verrou_" + f in s: r.prop(s, '["fuse_verrou_' + f + '"]', text="", icon='LOCKED')
        b = _section(L, "chute", "Physics drop", 'PHYSICS')
        if b:
            if _op_ok("norval.chute"):
                r = b.row(align=True); r.scale_y = 1.3; r.alert = True
                r.operator("norval.chute", text="Redo the drop simulation", icon='PHYSICS')
            else: b.label(text="Drop module not loaded", icon='INFO')
            r = b.row(align=True)
            if "fuse_graine_chute" in s: r.prop(s, '["fuse_graine_chute"]', text="Drop seed")
            if "fuse_verrou_chute" in s: r.prop(s, '["fuse_verrou_chute"]', text="", icon='LOCKED')
        b = _section(L, "verif", "Checks", 'TEXTURE')
        if b:
            if _op_ok("norval.damier"):
                b.operator("norval.damier", text="1 m checker (texture check)", icon='TEXTURE', depress=(s.get("fuse_damier", 0.0) > 0.5))

# ---------------------------------------------------------------- 5. BRIDGE
class NORVALUI_PT_pont(_Base, bpy.types.Panel):
    bl_label = "BRIDGE"; bl_idname = "NORVALUI_PT_pont"; bl_order = 5; icone = 'LINKED'
    def draw(self, context):
        p = _pont(); L = self.layout
        L.label(text="State: " + p["texte"], icon='STRIP_COLOR_04' if p["ok"] else 'STRIP_COLOR_01')
        if p.get("derniere"):
            c = L.column(align=True); c.label(text="Last action:")
            t = p["derniere"]
            for i in range(0, min(len(t), 120), 40): c.label(text=t[i:i + 40])
        b = _section(L, "journal", "Log (last 5 lines)", 'TEXT')
        if b:
            c = b.column(align=True)
            for l in p["journal"] or ["(empty)"]: c.label(text=l)

# ---------------------------------------------------------------- enregistrement
NOUVEAUX = (NORVAL_OT_analyse_selection, NORVALUI_PT_entete, NORVALUI_PT_map, NORVALUI_PT_texturing,
            NORVALUI_PT_analyse, NORVALUI_PT_outils, NORVALUI_PT_pont)
ANCIENS = ("NORVAL_PT_main", "NORVAL_PT_tour", "NORVAL_PT_qualite", "NORVAL_PT_graines", "NORVAL_PT_verif",
           "NORVAL_PT_zones", "NORVAL_PT_zones_affichage", "NORVAL_PT_zones_souszones", "NORVAL_PT_zones_annexes",
           "NORVAL_PT_zones_polygones", "NORVAL_PT_contours", "NORVAL_PT_texturing", "NORVAL_PT_texturing_textures",
           "FUSECAM_PT_damier", "FUSECAM_PT_qualite", "FUSECAM_PT_panneau", "FUSE_PT_graines")
_NORVAL_UI = True   # marque ce module (ses globals ne doivent pas remplacer ceux des modules)

def _retirer(nom):
    c = getattr(bpy.types, nom, None)
    if c:
        try: bpy.utils.unregister_class(c)
        except Exception: pass

# enfants d'abord, puis parents
for nom in reversed(ANCIENS): _retirer(nom)
for c in reversed(NOUVEAUX): _retirer(c.__name__)
for c in NOUVEAUX: bpy.utils.register_class(c)
_PONT["etat"] = None
try:
    for w in bpy.context.window_manager.windows:
        for a in w.screen.areas:
            if a.type == 'VIEW_3D': a.tag_redraw()
except Exception: pass
print("[Norval] interface", VERSION, "chargee")
