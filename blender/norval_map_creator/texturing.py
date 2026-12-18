# Plugin Norval Games : menu « Texturing », visible seulement en mode Édition (maillage).
# Appliquer vite un matériau existant aux faces sélectionnées, ou créer une texture neuve pour cette partie de l'objet, avec des UV en mètres.
import bpy, bmesh, re

CATEGORIES = (("TOUT", "All", ()), ("BOIS", "Wood", ("bois", "wood", "porte", "planche")), ("PIERRE", "Stone", ("pierre", "calcaire", "granit", "dalle", "pave", "brique", "marbre")),
              ("METAL", "Metal", ("fonte", "acier", "zinc", "alu", "metal", "fer", "rouille")), ("SOL", "Ground", ("sol", "terre", "sable", "place", "route")),
              ("ENDUIT", "Plaster", ("enduit", "beton", "plâtre", "platre", "faience", "mur")), ("VERRE", "Glass", ("verre", "vitre", "fenetre")),
              ("TISSU", "Fabric and cardboard", ("tissu", "tapis", "jute", "carton", "sac", "toile")))
_CACHE = {}
def _mats(context, filtre):
    s = context.scene; cle = (filtre, s.norval_tex_cat, s.norval_tex_sans_doublons, len(bpy.data.materials))
    if _CACHE.get('cle') == cle: return _CACHE['liste']
    _CACHE['cle'] = cle; _CACHE['liste'] = _mats_calcul(context, filtre); return _CACHE['liste']
def _mats_calcul(context, filtre):
    s = context.scene; f = (filtre or "").lower()
    cat = next((c for c in CATEGORIES if c[0] == s.norval_tex_cat), CATEGORIES[0])
    def ok(m):
        n = m.name.lower()
        if m.name.startswith((".", "99_")) or (s.norval_tex_sans_doublons and len(n) > 4 and n[-4] == "." and n[-3:].isdigit()): return False
        if f and f not in n: return False
        return not cat[2] or any(k in n for k in cat[2])
    return sorted([m for m in bpy.data.materials if ok(m)], key=lambda m: m.name)

def _slot(obj, mat):
    for i, s in enumerate(obj.material_slots):
        if s.material == mat: return i
    obj.data.materials.append(mat); return len(obj.data.materials) - 1

def _uv_metres(obj, seulement_sel=True, echelle=1.0):
    # projection « boîte » en mètres réels (monde) sur UV_Metres : les textures gardent la même taille partout
    me = obj.data; bm = bmesh.from_edit_mesh(me); mw = obj.matrix_world
    uv = bm.loops.layers.uv.get("UV_Metres") or bm.loops.layers.uv.new("UV_Metres")
    for f in bm.faces:
        if seulement_sel and not f.select: continue
        n = (mw.to_3x3() @ f.normal).normalized()
        for l in f.loops:
            p = mw @ l.vert.co
            if abs(n.z) >= max(abs(n.x), abs(n.y)): u, v = p.x, p.y
            elif abs(n.x) >= abs(n.y): u, v = p.y, p.z
            else: u, v = p.x, p.z
            l[uv].uv = (u / echelle, v / echelle)
    bmesh.update_edit_mesh(me)

class NORVAL_OT_tex_appliquer(bpy.types.Operator):
    bl_idname = "norval.tex_appliquer"; bl_label = "Apply to selected faces"
    bl_description = "Assign the chosen material to the selected faces (metre UVs if enabled)"
    bl_options = {'REGISTER', 'UNDO'}
    def execute(self, context):
        s = context.scene; mat = bpy.data.materials.get(s.norval_tex_mat)
        if not mat: self.report({'WARNING'}, "Pick a material first"); return {'CANCELLED'}
        n = 0
        for obj in context.objects_in_mode:
            if obj.type != 'MESH': continue
            i = _slot(obj, mat); bm = bmesh.from_edit_mesh(obj.data)
            for f in bm.faces:
                if f.select: f.material_index = i; n += 1
            bmesh.update_edit_mesh(obj.data)
            if s.norval_tex_uv: _uv_metres(obj, True, s.norval_tex_echelle)
        self.report({'INFO'}, f"{mat.name} assigned to {n} faces"); return {'FINISHED'}

class NORVAL_OT_tex_nouvelle(bpy.types.Operator):
    bl_idname = "norval.tex_nouvelle"; bl_label = "New texture for selection"
    bl_description = "Create a material for this part of the object (copy of the chosen material, or new) and assign it to the selected faces"
    bl_options = {'REGISTER', 'UNDO'}
    def execute(self, context):
        s = context.scene; obj = context.edit_object
        base = bpy.data.materials.get(s.norval_tex_mat)
        partie = re.sub(r"[^\w]+", "_", s.norval_tex_partie.strip()) or "Partie"
        nom = f"M_{obj.name}_{partie}"
        mat = base.copy() if base else bpy.data.materials.new(nom)
        mat.name = nom; mat.use_nodes = True; mat.use_fake_user = True
        i = _slot(obj, mat); bm = bmesh.from_edit_mesh(obj.data); n = 0
        for f in bm.faces:
            if f.select: f.material_index = i; n += 1
        bmesh.update_edit_mesh(obj.data)
        if s.norval_tex_uv: _uv_metres(obj, True, s.norval_tex_echelle)
        s.norval_tex_mat = mat.name
        self.report({'INFO'}, f"{mat.name} created and assigned to {n} faces"); return {'FINISHED'}

class NORVAL_OT_tex_uv(bpy.types.Operator):
    bl_idname = "norval.tex_uv"; bl_label = "Metre UVs (selection)"
    bl_description = "Recompute UV_Metres of the selected faces in real-world metres"
    bl_options = {'REGISTER', 'UNDO'}
    def execute(self, context):
        for obj in context.objects_in_mode:
            if obj.type == 'MESH': _uv_metres(obj, True, context.scene.norval_tex_echelle)
        return {'FINISHED'}

class NORVAL_OT_tex_pipette(bpy.types.Operator):
    bl_idname = "norval.tex_pipette"; bl_label = "Pick material from active face"
    bl_description = "Select the material of the active face"
    def execute(self, context):
        obj = context.edit_object; bm = bmesh.from_edit_mesh(obj.data); f = bm.faces.active
        if f and f.material_index < len(obj.material_slots) and obj.material_slots[f.material_index].material:
            context.scene.norval_tex_mat = obj.material_slots[f.material_index].material.name
        return {'FINISHED'}

class NORVAL_PT_texturing(bpy.types.Panel):
    bl_label = "Texturing"; bl_idname = "NORVAL_PT_texturing"
    bl_space_type = 'VIEW_3D'; bl_region_type = 'UI'; bl_category = "Norval Games"
    @classmethod
    def poll(cls, context): return context.mode == 'EDIT_MESH'          # visible uniquement en mode Édition
    def draw_header(self, context): self.layout.label(icon='STRIP_COLOR_07')
    def draw(self, context):
        s = context.scene; L = self.layout
        obj = context.edit_object; nsel = obj.data.total_face_sel
        L.label(text=f"{obj.name}: {nsel} selected faces", icon='FACESEL')
        L.prop(s, "norval_tex_filtre", text="", icon='VIEWZOOM')
        L.prop_search(s, "norval_tex_mat", bpy.data, "materials", text="Material")
        r = L.row(align=True); r.operator("norval.tex_pipette", text="", icon='EYEDROPPER'); r.operator("norval.tex_appliquer", icon='CHECKMARK')
        b = L.box(); b.label(text="New texture for this part", icon='ADD')
        b.prop(s, "norval_tex_partie", text="Part name"); b.operator("norval.tex_nouvelle", icon='MATERIAL')
        c = L.column(align=True); c.prop(s, "norval_tex_uv", text="Metre UVs on assign"); c.prop(s, "norval_tex_echelle", text="Tile size (m)")
        c.operator("norval.tex_uv", icon='UV')


class NORVAL_OT_tex_choisir(bpy.types.Operator):
    bl_idname = "norval.tex_choisir"; bl_label = "Pick"
    nom: bpy.props.StringProperty()
    def execute(self, context): context.scene.norval_tex_mat = self.nom; return {'FINISHED'}

bpy.types.Scene.norval_tex_mat = bpy.props.StringProperty(name="Material")
bpy.types.Scene.norval_tex_filtre = bpy.props.StringProperty(name="Filter", description="Filter the quick list (e.g. wood, stone, iron)")
bpy.types.Scene.norval_tex_partie = bpy.props.StringProperty(name="Part", default="Part")
bpy.types.Scene.norval_tex_uv = bpy.props.BoolProperty(name="Metre UVs", default=True)
bpy.types.Scene.norval_tex_echelle = bpy.props.FloatProperty(name="Tile", default=1.0, min=0.05, max=20.0, unit='LENGTH')
for c in (NORVAL_OT_tex_appliquer, NORVAL_OT_tex_nouvelle, NORVAL_OT_tex_uv, NORVAL_OT_tex_pipette, NORVAL_OT_tex_choisir, NORVAL_PT_texturing):
    try: bpy.utils.unregister_class(getattr(bpy.types, c.__name__))
    except Exception: pass
    bpy.utils.register_class(c)

import os as _os
# Texture requests file: NORVAL_TEXTURE_REQUESTS if set, otherwise next to the open .blend file
DEMANDES = _os.environ.get("NORVAL_TEXTURE_REQUESTS") or _os.path.join(_os.path.dirname(bpy.data.filepath) or _os.path.expanduser("~"), "texture_requests.md")

class NORVAL_OT_tex_demander(bpy.types.Operator):
    bl_idname = "norval.tex_demander"; bl_label = "Request this texture"
    bl_description = "Send a texture request (added to texture_requests.md next to the map)"
    def execute(self, context):
        import datetime, os
        s = context.scene; txt = (s.norval_tex_filtre or "").strip()
        if not txt: self.report({'WARNING'}, "Type the texture you need in the search field first"); return {'CANCELLED'}
        obj = context.edit_object
        os.makedirs(os.path.dirname(DEMANDES), exist_ok=True)
        neuf = not os.path.exists(DEMANDES)
        with open(DEMANDES, "a", encoding="utf-8") as fh:
            if neuf: fh.write("# Demandes de textures (envoyées depuis Blender, menu Norval Games > Texturing)\n\n")
            fh.write(f"- [ ] {datetime.datetime.now():%d/%m/%Y %H:%M} : « {txt} » pour {obj.name if obj else '?'} (partie : {s.norval_tex_partie}) \n")
        s.norval_tex_derniere = txt
        self.report({'INFO'}, f"Request sent: {txt}"); return {'FINISHED'}

def _image_de(mm):
    # image de couleur du matériau si elle existe (aperçu à plat immédiat)
    if not mm.use_nodes or not mm.node_tree: return None
    imgs = [n.image for n in mm.node_tree.nodes if n.type == 'TEX_IMAGE' and n.image]
    if not imgs: return None
    for i in imgs:
        nm = i.name.lower()
        if any(k in nm for k in ("basecolor", "base_color", "diff", "albedo", "color", "col")): return i
    return imgs[0]
_ICONES = {}
def _vignette(mm):
    ic = _ICONES.get(mm.name)
    if ic: return ic
    try:
        im = _image_de(mm)
        if im:
            im.preview_ensure(); _ICONES[mm.name] = im.preview.icon_id; return _ICONES[mm.name]
        if mm.preview_render_type != 'FLAT': mm.preview_render_type = 'FLAT'     # matériau procédural : aperçu calculé à plat
        mm.preview_ensure(); i = mm.preview.icon_id
        if i: _ICONES[mm.name] = i
        return i
    except Exception:
        return 0

class NORVAL_PT_texturing_textures(bpy.types.Panel):
    bl_label = "Textures"; bl_idname = "NORVAL_PT_texturing_textures"; bl_parent_id = "NORVAL_PT_texturing"
    bl_space_type = 'VIEW_3D'; bl_region_type = 'UI'; bl_category = "Norval Games"
    def draw_header(self, context): self.layout.label(icon='STRIP_COLOR_05')
    def draw(self, context):
        s = context.scene; L = self.layout
        r = L.row(align=True); r.prop(s, "norval_tex_filtre", text="", icon='VIEWZOOM')
        r.operator("norval.tex_demander", text="", icon='URL')                     # bouton à droite : demander la texture
        r = L.row(align=True); r.prop(s, "norval_tex_colonnes", text="Columns"); r.prop(s, "norval_tex_taille", text="Size")
        lst = _mats(context, s.norval_tex_filtre)
        L.prop(s, "norval_tex_cat", text="")
        r = L.row(align=True); r.label(text=f"{len(lst)} textures"); r.prop(s, "norval_tex_par_page", text="Per page"); r.prop(s, "norval_tex_sans_doublons", text="", icon='DUPLICATE')
        if not lst:
            b = L.box(); b.label(text="No texture found", icon='INFO')
            b.operator("norval.tex_demander", text=f"Request '{s.norval_tex_filtre}'", icon='URL')
            return
        N = s.norval_tex_par_page; npages = max(1, (len(lst) + N - 1) // N); s_page = min(s.norval_tex_page, npages - 1)
        deb = s_page * N; page = lst[deb:deb + N]
        r = L.row(align=True); r.operator("norval.tex_page", text="", icon='TRIA_LEFT').pas = -1
        r.label(text=f"Page {s_page + 1} / {npages}"); r.operator("norval.tex_page", text="", icon='TRIA_RIGHT').pas = 1
        g = L.grid_flow(columns=s.norval_tex_colonnes, even_columns=True, even_rows=True, align=False)
        for mm in page:
            ic = _vignette(mm)
            col = g.box().column(align=True)
            col.template_icon(icon_value=ic, scale=s.norval_tex_taille)               # grande vignette carrée
            op = col.operator("norval.tex_choisir", text=mm.name[:18], depress=(mm.name == s.norval_tex_mat))
            op.nom = mm.name

        if s.norval_tex_derniere: L.label(text=f"Last request: {s.norval_tex_derniere}", icon='CHECKMARK')

class NORVAL_OT_tex_page(bpy.types.Operator):
    bl_idname = "norval.tex_page"; bl_label = "Page"
    pas: bpy.props.IntProperty()
    def execute(self, context):
        s = context.scene; n = len(_mats(context, s.norval_tex_filtre)); dern = max(0, (n - 1) // s.norval_tex_par_page)
        s.norval_tex_page = min(max(0, s.norval_tex_page + self.pas), dern); return {'FINISHED'}

def _filtre_change(self, context): self.norval_tex_page = 0
bpy.types.Scene.norval_tex_page = bpy.props.IntProperty(default=0)
bpy.types.Scene.norval_tex_par_page = bpy.props.IntProperty(default=6, min=2, max=24, update=_filtre_change)
bpy.types.Scene.norval_tex_sans_doublons = bpy.props.BoolProperty(default=True, description='Hide numbered copies (.001, .002...) and archives', update=_filtre_change)
bpy.types.Scene.norval_tex_cat = bpy.props.EnumProperty(items=[(c[0], c[1], '') for c in CATEGORIES], default='TOUT', update=_filtre_change)
bpy.types.Scene.norval_tex_colonnes = bpy.props.IntProperty(default=4, min=1, max=6)
bpy.types.Scene.norval_tex_taille = bpy.props.FloatProperty(default=2.6, min=1.0, max=12.0)
bpy.types.Scene.norval_tex_derniere = bpy.props.StringProperty(default="")
bpy.types.Scene.norval_tex_filtre = bpy.props.StringProperty(name="Search", description="Search a texture by name (wood, stone, cardboard...)", update=_filtre_change)
for c in (NORVAL_OT_tex_demander, NORVAL_OT_tex_page, NORVAL_PT_texturing_textures):
    try: bpy.utils.unregister_class(getattr(bpy.types, c.__name__))
    except Exception: pass
    bpy.utils.register_class(c)