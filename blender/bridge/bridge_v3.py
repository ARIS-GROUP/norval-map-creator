# Command bridge v3.1: Blender runs the scripts dropped in the command folder, one at a time, on the main thread.
# Same protocol as v3 (agents keep working unchanged):
#   - drop a .py file; its first line may be "# ACTION : short description"
#   - _etat.txt is one line: "libre ..." when idle, "EN COURS ..." while a script runs
#   - _journal.txt gets "START : ..." then "OK" or "ERREUR" lines
# Fixes over v3.0:
#   - a file is only picked up once it has stopped changing (no half-written scripts);
#     writers can also drop "name.py.tmp" and rename it to "name.py" when done
#   - each command gets a JSON result next to it: name.result.json (status, times, error)
#   - _etat.json gives the same state as _etat.txt, structured
#   - after a Blender crash, a command left running is marked INTERRUPTED, never re-run
#   - a file is never run twice (moved before it runs), state files are written atomically
#   - the journal is rotated at 2 MB
# Security:
#   - every script must carry the local token on one of its first 5 lines: "# TOKEN : <token>"
#     The token is created on first start in %APPDATA%\NorvalMapCreator\bridge_token.txt (your user only),
#     never inside the command folder. A script without the right token is refused, not run.
#     Set NORVAL_BRIDGE_TOKEN_REQUIRED=0 to turn this off (not recommended).
#   - only plain .py files are taken: no links, nothing over 1 MB
#   - the command folder must be a local folder of the user
# Limits, on purpose: a running script cannot be stopped from outside, and there is no undo of what it did.
# exec is not a sandbox: only drop scripts from trusted sources.
import bpy, os, traceback, time, json, secrets, hmac

VERSION = "3.1"
CMD = os.environ.get("NORVAL_BRIDGE_DIR") or os.path.join(os.path.dirname(bpy.data.filepath) or os.path.expanduser("~"), "_cmd_v3")
LOG = os.path.join(CMD, "_journal.txt")
ETAT = os.path.join(CMD, "_etat.txt")
ETAT_JSON = os.path.join(CMD, "_etat.json")
STABLE_S = 1.0          # a file must be unchanged for this long before it runs
LOG_MAX = 2 * 1024 * 1024
MAX_SCRIPT = 1024 * 1024
TOKEN_REQUIS = os.environ.get("NORVAL_BRIDGE_TOKEN_REQUIRED", "1") != "0"
TOKEN_FICHIER = os.path.join(os.environ.get("APPDATA") or os.path.expanduser("~"), "NorvalMapCreator", "bridge_token.txt")
os.makedirs(CMD, exist_ok=True)


def _jeton():
    # local secret, created once, outside the command folder
    try:
        with open(TOKEN_FICHIER, encoding="utf-8") as fh:
            t = fh.read().strip()
        if len(t) >= 32:
            return t
    except OSError:
        pass
    os.makedirs(os.path.dirname(TOKEN_FICHIER), exist_ok=True)
    t = secrets.token_urlsafe(32)
    with open(TOKEN_FICHIER, "w", encoding="utf-8") as fh:
        fh.write(t)
    return t


JETON = _jeton()


def _refus(src):
    # reason to refuse a script, or None if it may run
    if not TOKEN_REQUIS:
        return None
    for l in src.splitlines()[:5]:
        s = l.strip().lstrip("#").strip()
        if s.upper().startswith("TOKEN") and ":" in s:
            return None if hmac.compare_digest(s.split(":", 1)[1].strip(), JETON) else "wrong token"
    return "no token"
_vu = {}                # file name -> (size, mtime, first time seen with these values)


def _atomique(chemin, texte):
    tmp = chemin + ".tmp~"
    with open(tmp, "w", encoding="utf-8") as fh:
        fh.write(texte)
    os.replace(tmp, chemin)


def _ecrire(ligne):
    try:
        if os.path.exists(LOG) and os.path.getsize(LOG) > LOG_MAX:
            os.replace(LOG, LOG + ".1")
    except OSError:
        pass
    with open(LOG, "a", encoding="utf-8") as fh:
        fh.write(ligne + "\n")
    print(ligne, flush=True)


def _etat(texte, **champs):
    _atomique(ETAT, texte + "\n")
    _atomique(ETAT_JSON, json.dumps(dict(champs, version=VERSION, updated=time.time()), ensure_ascii=False))


def _resultat(nom, **champs):
    _atomique(os.path.join(CMD, nom[:-3] + ".result.json"), json.dumps(dict(champs, command=nom, version=VERSION), ensure_ascii=False, indent=1))


def _description(src, f):
    for l in src.splitlines()[:3]:
        s = l.strip().lstrip("#").strip()
        if s.upper().startswith("ACTION"):
            return s.split(":", 1)[1].strip() if ":" in s else s
    return f


def _pret(f):
    # True once the file has kept the same size and date for STABLE_S seconds
    try:
        st = os.stat(os.path.join(CMD, f))
    except OSError:
        return False
    cle = (st.st_size, st.st_mtime)
    avant = _vu.get(f)
    if not avant or avant[:2] != cle:
        _vu[f] = cle + (time.time(),)
        return False
    return time.time() - avant[2] >= STABLE_S and st.st_size > 0


def _reprise():
    # commands left "running" by a crash: mark them interrupted, never run them again
    for f in sorted(os.listdir(CMD)):
        if f.endswith(".py.encours"):
            nom = f[:-len(".encours")]
            os.replace(os.path.join(CMD, f), os.path.join(CMD, nom + ".interrompu"))
            _resultat(nom, status="INTERRUPTED", detail="Blender stopped while this command was running")
            _ecrire(time.strftime('%H:%M:%S') + f" INTERROMPU : {nom} (Blender stopped during the run, not re-run)")


def tick_v3():
    try:
        fichiers = sorted(f for f in os.listdir(CMD) if f.endswith(".py"))
        for disparu in set(_vu) - set(fichiers):
            _vu.pop(disparu, None)
        f = next((x for x in fichiers if _pret(x)), None)
        if not f:
            return 0.5
        p = os.path.join(CMD, f)
        if os.path.islink(p) or not os.path.isfile(p) or os.path.getsize(p) > MAX_SCRIPT:
            os.replace(p, p + ".refuse"); _vu.pop(f, None)
            _resultat(f, status="REJECTED", detail="not a plain file, or over 1 MB")
            _ecrire(time.strftime('%H:%M:%S') + f" REFUSE : {f} (not a plain file, or over 1 MB)")
            return 0.5
        src = open(p, encoding="utf-8").read()
        raison = _refus(src)
        if raison:
            os.replace(p, p + ".refuse"); _vu.pop(f, None)
            _resultat(f, status="REJECTED", detail=raison)
            _ecrire(time.strftime('%H:%M:%S') + f" REFUSE : {f} ({raison}, not run)")
            return 0.5
        desc = _description(src, f)
        os.replace(p, p + ".encours")          # moved first: never run twice
        _vu.pop(f, None)
        debut = time.strftime('%H:%M:%S')
        t0 = time.time()
        _etat(f"EN COURS depuis {debut} : {desc} ({f})", state="RUNNING", command=f, action=desc, started=t0)
        _resultat(f, status="RUNNING", action=desc, started=t0)
        _ecrire(f"{debut} START : {desc} ({f})")
        try:
            exec(compile(src, f, "exec"), {"__name__": "__cmd__", "bpy": bpy})
            res, detail = "OK", ""
        except Exception:
            res, detail = "ERREUR", traceback.format_exc()
        duree = time.time() - t0
        os.replace(p + ".encours", p + ".fait")
        _resultat(f, status="COMPLETED" if res == "OK" else "FAILED", action=desc, started=t0, duration=round(duree, 3), error=detail or None)
        _ecrire(f"{time.strftime('%H:%M:%S')} {res} : {desc} ({f}, {duree:.1f}s)" + ("\n" + detail if detail else ""))
        _etat(f"libre - dernier : {desc} -> {res} a {time.strftime('%H:%M:%S')}", state="IDLE", last_command=f, last_action=desc, last_result=res)
    except Exception:
        _ecrire(time.strftime('%H:%M:%S') + " ERREUR_PONT\n" + traceback.format_exc())
    return 0.5


# Hot reload: remove the previous registered version before registering the new one
ns = bpy.app.driver_namespace
ancien = ns.get("pont_tick")
if ancien and bpy.app.timers.is_registered(ancien):
    bpy.app.timers.unregister(ancien)
ns["pont_tick"] = tick_v3
_reprise()
bpy.app.timers.register(tick_v3, first_interval=0.5, persistent=True)
try:
    import ctypes
    ctypes.windll.kernel32.SetConsoleTitleW("Blender Bridge")
except Exception:
    pass
_etat("libre", state="IDLE")
_ecrire(time.strftime('%H:%M:%S') + f" PONT_V3_PRET (v{VERSION}, token {'required' if TOKEN_REQUIS else 'OFF'})")
