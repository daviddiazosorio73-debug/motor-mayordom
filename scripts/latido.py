"""Latido: reloj propio del motor (orden del Fundador, 2-dic-2026: «ninguno puede faltar").

GitHub se salta crons programados cuando está cargado. Este proceso corre sin parar (cadena de
trabajos de ~5 h 40 min que se relanzan solos) y, minuto a minuto, lanza cada workflow de
.github/agenda.json cuando toca su hora. Si un horario se perdió (latido reiniciándose, GitHub caído),
lo recupera apenas puede, dentro de `recuperar_h`. Nunca lanza dos veces el mismo horario: si ya hay
una corrida creada después de ese horario, o una en cola, no hace nada.
"""
import json, os, subprocess, sys, time
from datetime import datetime, timedelta, timezone

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
REPO = os.environ.get("GITHUB_REPOSITORY", "daviddiazosorio73-debug/canales-agent")
DURACION_MIN = int(os.environ.get("LATIDO_MIN", "340"))
EN_COLA = {"queued", "pending", "waiting", "requested"}


def campo(expr, v, lo, hi):
    for parte in expr.split(","):
        paso = 1
        if "/" in parte:
            parte, p = parte.split("/"); paso = int(p)
        if parte == "*":
            a, b = lo, hi
        elif "-" in parte:
            a, b = map(int, parte.split("-"))
        else:
            a = b = int(parte)
            if paso > 1:
                b = hi
        if a <= v <= b and (v - a) % paso == 0:
            return True
    return False


def cron_ok(expr, t):
    mi, h, dom, mes, dow = expr.split()
    d = (t.isoweekday() % 7)  # domingo = 0
    dow_ok = campo(dow.replace("7", "0"), d, 0, 6)
    dom_ok = campo(dom, t.day, 1, 31)
    dia = (dom_ok or dow_ok) if (dom != "*" and dow != "*") else (dom_ok and dow_ok)
    return campo(mi, t.minute, 0, 59) and campo(h, t.hour, 0, 23) and campo(mes, t.month, 1, 12) and dia


def ultimo_horario(expr, ahora, horas):
    t = ahora.replace(second=0, microsecond=0)
    for _ in range(int(horas * 60) + 1):
        if cron_ok(expr, t):
            return t
        t -= timedelta(minutes=1)
    return None


def gh(*args):
    r = subprocess.run(["gh", "api", *args], capture_output=True, text=True)
    if r.returncode:
        raise RuntimeError(r.stderr.strip()[-300:])
    return r.stdout


def corridas(wf, n=5):
    return json.loads(gh(f"repos/{REPO}/actions/workflows/{wf}/runs?per_page={n}"))["workflow_runs"]


def lanzar(wf, inputs=None):
    args = ["-X", "POST", f"repos/{REPO}/actions/workflows/{wf}/dispatches", "-f", "ref=" + os.environ.get("GITHUB_REF_NAME", "master")]
    for k, v in (inputs or {}).items():
        args += ["-f", f"inputs[{k}]={v}"]
    gh(*args)


def ts(s):
    return datetime.fromisoformat(s.replace("Z", "+00:00"))


def otro_latido_vivo():
    yo = os.environ.get("GITHUB_RUN_ID")
    try:
        return any(str(r["id"]) != yo and r["status"] == "in_progress" for r in corridas("latido.yml", 10))
    except Exception as e:
        print("aviso:", e); return False


def main():
    if otro_latido_vivo():
        print("Ya hay un latido corriendo: este termina."); return
    fin = time.monotonic() + DURACION_MIN * 60
    hechos, ultimo_pull = set(), time.monotonic()
    while time.monotonic() < fin:
        if time.monotonic() - ultimo_pull > 1800:
            subprocess.run(["git", "-C", ROOT, "pull", "-q", "--ff-only"], capture_output=True); ultimo_pull = time.monotonic()
        agenda = json.load(open(os.path.join(ROOT, ".github", "agenda.json")))["tareas"]
        ahora = datetime.now(timezone.utc)
        for e in agenda:
            for expr in e["cron"]:
                s = ultimo_horario(expr, ahora, e.get("recuperar_h", 6))
                if not s or (e["workflow"], s) in hechos or ahora - s < timedelta(minutes=1):
                    continue
                try:
                    rs = corridas(e["workflow"])
                    # una corrida «en cola» de más de 3 h está trabada (pasó con producir del 7 al 11-dic): no bloquea
                    if any(r["status"] in EN_COLA and ahora - ts(r["created_at"]) < timedelta(hours=3) for r in rs):
                        print(f"{ahora:%H:%M} {e['workflow']} ({expr}): ya hay una en cola.")
                    elif rs and ts(rs[0]["created_at"]) >= s:
                        pass  # ya corrió (cron de GitHub o autoencadenado)
                    else:
                        ins = dict(e.get("inputs", {}))
                        if e.get("input_cron"):
                            ins[e["input_cron"]] = expr
                        lanzar(e["workflow"], ins)
                        print(f"{ahora:%Y-%m-%d %H:%M}Z lanzado {e['workflow']} (horario {s:%H:%M}Z, {expr})", flush=True)
                    hechos.add((e["workflow"], s))
                except Exception as ex:
                    print(f"{ahora:%H:%M} {e['workflow']}: error {ex} (reintento al minuto)", flush=True)
        time.sleep(60 - datetime.now(timezone.utc).second + 1)
    # relevo: el siguiente latido arranca ya (el cron de latido.yml es solo respaldo)
    for i in range(5):
        try:
            lanzar("latido.yml"); print("Relevo lanzado."); break
        except Exception as ex:
            print("relevo:", ex); time.sleep(20)


if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] == "--probar":
        t = datetime(2026, 12, 5, 12, 7, tzinfo=timezone.utc)  # sábado
        assert cron_ok("7 12-23 * * 6", t) and not cron_ok("7 0-7 * * 0", t)
        assert cron_ok("*/20 * * * *", t.replace(minute=40)) and cron_ok("17 * * * *", t.replace(minute=17))
        assert ultimo_horario("41 * * * *", t, 6) == t.replace(hour=11, minute=41)
        print("ok")
    else:
        main()
