# Pont de commande v3 : Blender exécute les scripts déposés dans _cmd_v3, un par un.
# Convention : la première ligne d'un script peut être « # ACTION : description courte ».
# Le pont écrit « START : description (fichier) » au début et « OK » ou « ERREUR » à la fin,
# dans _journal.txt, dans _etat.txt (une ligne, toujours à jour) et dans la console « Blender Bridge ».
import bpy, os, traceback, time

# Command folder: NORVAL_BRIDGE_DIR if set, otherwise "_cmd_v3" next to the open .blend file
CMD = os.environ.get("NORVAL_BRIDGE_DIR") or os.path.join(os.path.dirname(bpy.data.filepath) or os.path.expanduser("~"), "_cmd_v3")
LOG = os.path.join(CMD, "_journal.txt")
ETAT = os.path.join(CMD, "_etat.txt")
os.makedirs(CMD, exist_ok=True)


def _ecrire(ligne):
    with open(LOG, "a", encoding="utf-8") as fh:
        fh.write(ligne + "\n")
    print(ligne, flush=True)


def _description(src, f):
    for l in src.splitlines()[:3]:
        s = l.strip().lstrip("#").strip()
        if s.upper().startswith("ACTION"):
            return s.split(":", 1)[1].strip() if ":" in s else s
    return f


def tick_v3():
    try:
        fichiers = sorted(f for f in os.listdir(CMD) if f.endswith(".py"))
        if not fichiers:
            return 0.5
        f = fichiers[0]
        p = os.path.join(CMD, f)
        src = open(p, encoding="utf-8").read()
        desc = _description(src, f)
        os.replace(p, p + ".encours")
        debut = time.strftime('%H:%M:%S')
        open(ETAT, "w", encoding="utf-8").write(f"EN COURS depuis {debut} : {desc} ({f})\n")
        _ecrire(f"{debut} START : {desc} ({f})")
        t0 = time.time()
        try:
            exec(compile(src, f, "exec"), {"__name__": "__cmd__", "bpy": bpy})
            res, detail = "OK", ""
        except Exception:
            res, detail = "ERREUR", "\n" + traceback.format_exc()
        os.replace(p + ".encours", p + ".fait")
        _ecrire(f"{time.strftime('%H:%M:%S')} {res} : {desc} ({f}, {time.time() - t0:.1f}s){detail}")
        open(ETAT, "w", encoding="utf-8").write(f"libre — dernier : {desc} → {res} à {time.strftime('%H:%M:%S')}\n")
    except Exception:
        _ecrire(time.strftime('%H:%M:%S') + " ERREUR_PONT\n" + traceback.format_exc())
    return 0.5


# Rechargement à chaud : on retire l'ancienne version enregistrée avant d'enregistrer la nouvelle
ns = bpy.app.driver_namespace
ancien = ns.get("pont_tick")
if ancien and bpy.app.timers.is_registered(ancien):
    bpy.app.timers.unregister(ancien)
ns["pont_tick"] = tick_v3
bpy.app.timers.register(tick_v3, first_interval=0.5, persistent=True)
try:
    import ctypes
    ctypes.windll.kernel32.SetConsoleTitleW("Blender Bridge")
except Exception:
    pass
open(ETAT, "w", encoding="utf-8").write("libre\n")
_ecrire(time.strftime('%H:%M:%S') + " PONT_V3_PRET")
