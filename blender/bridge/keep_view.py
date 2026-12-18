# Garde la vue 3D du directeur : à appeler au début (sauver) et à la fin (restaurer) de chaque script.
import bpy
def sauver_vues():
    etats = []
    for win in bpy.context.window_manager.windows:
        for area in win.screen.areas:
            if area.type == 'VIEW_3D':
                sp = area.spaces.active; r = sp.region_3d
                etats.append((sp, r.view_location.copy(), r.view_rotation.copy(), r.view_distance, r.view_perspective, sp.lens, r.view_camera_offset[:], r.view_camera_zoom, sp.camera))
    return (etats, bpy.context.scene.camera)
def restaurer_vues(sauve):
    etats, cam = sauve
    if bpy.context.scene.camera != cam: bpy.context.scene.camera = cam
    for (sp, loc, rot, dist, persp, lens, off, zoom, spcam) in etats:
        r = sp.region_3d
        r.view_location = loc; r.view_rotation = rot; r.view_distance = dist; r.view_perspective = persp
        sp.lens = lens; r.view_camera_offset = off; r.view_camera_zoom = zoom