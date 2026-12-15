# 242 - regia effetti

import json
import os
import threading
import math
import socket
import time

PORTA = 10024
TIPO_DELAY = 26          # Modulation Delay
TIPO_RIVERBERO = 22      # Chorus + Chamber


# ------------------------------------------------------------------ OSC minimo (niente dipendenze)
def _s(t):
    b = t.encode("latin-1", "replace") + b"\x00"
    return b + b"\x00" * ((4 - len(b) % 4) % 4)


def _osc(addr, *a):
    import struct
    tag, dati = ",", b""
    for v in a:
        if isinstance(v, int):
            tag += "i"
            dati += struct.pack(">i", v)
        elif isinstance(v, float):
            tag += "f"
            dati += struct.pack(">f", v)
        else:
            tag += "s"
            dati += _s(str(v))
    return _s(addr) + _s(tag) + dati


def _leggi_risposta(p):
    import struct
    try:
        e = p.index(b"\x00")
        i = (e + 4) & ~3
        te = p.index(b"\x00", i)
        tags = p[i + 1:te].decode()
        j = (te + 4) & ~3
        if tags[:1] == "i":
            return struct.unpack(">i", p[j:j + 4])[0]
        if tags[:1] == "f":
            return struct.unpack(">f", p[j:j + 4])[0]
        if tags[:1] == "s":
            return p[j:p.index(b"\x00", j)].decode("latin-1")
    except Exception:
        pass
    return None


class Mixer:
    def __init__(self, ip):
        self.ip = ip
        self.s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        self.s.settimeout(0.5)

    def get(self, addr):
        for _ in range(2):
            try:
                self.s.sendto(_osc(addr), (self.ip, PORTA))
                t0 = time.time()
                while time.time() - t0 < 0.5:
                    d = self.s.recv(4096)
                    if d.startswith(_s(addr)):
                        return _leggi_risposta(d)
            except Exception:
                pass
        return None

    def set(self, addr, v):
        try:
            self.s.sendto(_osc(addr, v), (self.ip, PORTA))
            time.sleep(0.003)
        except Exception:
            pass

    def chiudi(self):
        try:
            self.s.close()
        except Exception:
            pass


# ------------------------------------------------------------------ scale
def n_freq(f):
    return max(0.0, min(1.0, math.log(f / 20.0) / math.log(1000.0)))


def n_gain(db):
    return max(0.0, min(1.0, (db + 15.0) / 30.0))


def n_q(q):
    return max(0.0, min(1.0, math.log(q / 10.0) / math.log(0.03)))


def n_fader(db):
    if db <= -90.0:
        return 0.0
    if db < -60.0:
        return (db + 90.0) / 480.0
    if db < -30.0:
        return (db + 70.0) / 160.0
    if db < -10.0:
        return (db + 50.0) / 80.0
    return min(1.0, (db + 30.0) / 40.0)


def n_delay_ms(ms):
    return max(0.0, min(1.0, (ms - 1.0) / 2999.0))


def n_decay_s(s):
    return max(0.0, min(1.0, math.log(max(0.1, s) / 0.1) / math.log(50.0)))


# [v19] utente 01-11: "escludi la spia dal monitoraggio, il bus 4": quando la regia sposta un fader, la mandata di
# quel canale/ritorno al bus 4 (monitor spia) si corregge al contrario se e' DOPO il fader -> la spia resta uguale.
SPIA_BUS = 4


def _spia_compensa(m, b, prima, dopo):
    """b = '/ch/NN' o '/rtn/N'. prima/dopo = fader in dB."""
    if prima is None or abs(dopo - prima) < 0.01:
        return
    try:
        tap = m.get(b + '/mix/%02d/tap' % SPIA_BUS)
        if tap is not None and int(tap) < 4:          # mandata PRIMA del fader: la spia non si muove gia' da sola
            return
        lv = m.get(b + '/mix/%02d/level' % SPIA_BUS)
        if lv is None:
            return
        m.set(b + '/mix/%02d/level' % SPIA_BUS, float(n_fader(max(-90.0, min(10.0, db_fader(lv) - (dopo - prima))))))
    except Exception:
        pass


_SCRITTI = {}


def _a_mano(b, ora):
    s = _SCRITTI.get(b)
    return s is not None and abs(ora - s) > 1.0


def _fader(m, b, dopo, prima=None):
    """Muove il fader di b ('/ch/NN' o '/rtn/N') lasciando uguale la spia (bus 4)."""
    if prima is None:
        f = m.get(b + '/mix/fader')
        prima = db_fader(f) if f is not None else None
    m.set(b + '/mix/fader', float(n_fader(dopo)))
    _SCRITTI[b] = float(dopo)
    _spia_compensa(m, b, prima, dopo)


# ------------------------------------------------------------------ chi e' chi sul mixer
def microfoni(m):
    """I canali dei cantanti: nome che comincia per 'Mic' (Mic Dom, Mic Giallo ...)."""
    out = []
    for c in range(1, 17):
        n = m.get("/ch/%02d/config/name" % c)
        if isinstance(n, str) and n.strip().lower().startswith("mic"):
            out.append(c)
    return out


def canali_base(m):
    """I canali della base che arriva dal PC: ritorno USB acceso, NON microfoni, e IN USO (fader sopra
    -45 dB e canale acceso). [24-10] prima prendeva anche 6, 9, 10 (USB acceso ma spenti/a -oo) e li alzava."""
    out = []
    for c in range(1, 17):
        b = "/ch/%02d" % c
        if m.get(b + "/preamp/rtnsw") != 1:
            continue
        nome = m.get(b + "/config/name")
        if isinstance(nome, str) and nome.strip().lower().startswith("mic"):
            continue
        f = m.get(b + "/mix/fader")
        if f is None or db_fader(f) <= -45.0 or not m.get(b + "/mix/on"):
            continue
        out.append(c)
    return out


def db_fader(n):
    n = max(0.0, min(1.0, float(n)))
    if n >= 0.5:
        return n * 40.0 - 30.0
    if n >= 0.25:
        return n * 80.0 - 50.0
    if n >= 0.0625:
        return n * 160.0 - 70.0
    return n * 480.0 - 90.0 if n > 0 else -90.0


def effetti(m):
    """{'riverbero': [k...], 'delay': [k...]} dai tipi caricati negli slot FX 1-4."""
    out = {"riverbero": [], "delay": []}
    for k in range(1, 5):
        t = m.get("/fx/%d/type" % k)
        if t == TIPO_RIVERBERO:
            out["riverbero"].append(k)
        elif t == TIPO_DELAY:
            out["delay"].append(k)
    return out


# ------------------------------------------------------------------ 1) impostazione di partenza
BASE = {"riverbero_db": -7.5, "corto_db": -9.5, "delay_db": -18.0, "presenza_db": 2.0}   # = il MINIMO per tutti i brani: il brano puo' solo aggiungere
# [25-10-2026] utente: "bisogna dare l'effetto sempre per ogni brano, ovvio che devi dare equilibrio, ma il riverbero
# ci deve essere come anche il delay; i riverberi sono di due tipi, vanno usati entrambi". Prima ne usavo UNO solo
# (scelta mia, "due insieme impastano"): FX3 restava fermo. Ora il PRIMO riverbero = LUNGO (ambiente), il SECONDO =
# CORTO (corpo della voce), piu' il delay: sempre tutti e tre, il brano decide solo quanto.


def configura(ip, log=print):
    m = Mixer(ip)
    try:
        mic = microfoni(m)
        fx = effetti(m)
        riv = fx["riverbero"][:2]          # lungo + corto: tutti e due, sempre
        dly = fx["delay"][:1]
        for c in mic:
            b = "/ch/%02d" % c
            m.set(b + "/preamp/hpon", 1)
            m.set(b + "/preamp/hpf", float(math.log(100 / 20.0) / math.log(20.0)))     # 100 Hz
            m.set(b + "/gate/on", 0)
            m.set(b + "/dyn/on", 1)
            m.set(b + "/dyn/mode", 0)
            m.set(b + "/dyn/thr", float((-18.0 + 60.0) / 60.0))
            m.set(b + "/dyn/ratio", 5)                                                  # 3:1
            m.set(b + "/dyn/knee", 0.4)
            m.set(b + "/dyn/attack", float(10 / 120.0))
            m.set(b + "/dyn/release", float(math.log(150 / 5.0) / math.log(800.0)))
            m.set(b + "/dyn/mgain", float(3.0 / 24.0))
            m.set(b + "/dyn/mix", 1.0)
            m.set(b + "/eq/on", 1)
            for k, (tipo, f, g, q) in enumerate(((2, 250, -2.0, 1.4), (2, 800, 0.0, 1.4),
                                                 (2, 3000, BASE["presenza_db"], 1.4), (4, 10000, 1.5, 0.7)), 1):
                m.set(b + "/eq/%d/type" % k, tipo)
                m.set(b + "/eq/%d/f" % k, float(n_freq(f)))
                m.set(b + "/eq/%d/g" % k, float(n_gain(g)))
                m.set(b + "/eq/%d/q" % k, float(n_q(q)))
            for k in range(1, 5):
                lv = (BASE["riverbero_db"] if k == riv[0] else BASE["corto_db"]) if k in riv else                     (BASE["delay_db"] if k in dly else -90.0)
                m.set(b + "/mix/%02d/level" % (6 + k), float(n_fader(lv)))
                m.set(b + "/mix/%02d/tap" % (6 + k), 4)                                  # post fader
        for k in range(1, 5):
            if k in riv:
                _fader(m, "/rtn/%d" % k, -3.0)
                m.set("/rtn/%d/mix/on" % k, 1)
                m.set("/fx/%d/par/08" % k, float(n_decay_s(1.8 if k == riv[0] else 1.1)))
            elif k in dly:
                _fader(m, "/rtn/%d" % k, -6.0)
                m.set("/rtn/%d/mix/on" % k, 1)
        log("configurato: microfoni %s, riverbero FX%s, delay FX%s" % (mic, riv, dly))
        return {"mic": mic, "riverbero": riv, "delay": dly}
    finally:
        m.chiudi()


# ------------------------------------------------------------------ voce a regola d'arte
# [07-11 v27] utente: "sistemare la voce che non risulti robotica ma piena e bella da sentire, corposa, con effetti
# regolati a regola d'arte e eq altrettanto". Sul mixer c'erano: passa-alto a 194 Hz (toglie il corpo), tagli -6 dB a
# 1,03/1,61 kHz e -7,5 a 3,2 kHz (vuoto al centro), +3 a 10 kHz (sibilanti), compressore spento sul Mic Dom.
# Il GAIN non si tocca (utente 01-11). La 4a banda resta piatta: e' quella libera per l'anti-Larsen.
VOCE = {
    "hpf_hz": 90.0,
    "comp": {"thr": -20.0, "ratio": 5, "knee": 2.0, "attack_ms": 10.0, "release_ms": 150.0, "mgain": 3.0},
    "eq": [(2, 190.0, 1.5, 1.0),        # corpo
           (2, 360.0, -2.0, 1.5),       # via l'effetto scatola
           (2, 3000.0, 2.0, 1.0),       # presenza, voce davanti
           (2, 1000.0, 0.0, 2.0)],      # piatta: libera per l'anti-Larsen
}
_PARAM_VOCE = ["/preamp/hpon", "/preamp/hpf", "/gate/on", "/dyn/on", "/dyn/mode", "/dyn/thr", "/dyn/ratio",
               "/dyn/knee", "/dyn/attack", "/dyn/release", "/dyn/mgain", "/dyn/mix", "/eq/on"] + \
              ["/eq/%d/%s" % (k, p) for k in range(1, 5) for p in ("type", "f", "g", "q")]


def _file_voce_prima(ip):
    d = os.path.join(os.environ.get('LOCALAPPDATA') or os.path.expanduser('~'), 'KaraDom')
    return os.path.join(d, 'voce_prima_%s.json' % str(ip).replace('.', '_'))


def configura_voce(ip, log=print):
    """Filtro, compressore ed EQ della voce su tutti i canali Mic. Prima salva com'erano (una volta sola)."""
    import json
    m = Mixer(ip)
    try:
        if m.get('/-snap/index') is None:
            log('voce: mixer non risponde (%s)' % ip)
            return None
        mic = microfoni(m)
        f_prima = _file_voce_prima(ip)
        if not os.path.isfile(f_prima):
            prima = {}
            for c in mic:
                b = "/ch/%02d" % c
                prima[b] = {p: m.get(b + p) for p in _PARAM_VOCE}
            with open(f_prima, 'w', encoding='utf-8') as f:
                json.dump(prima, f, indent=1)
        c_ = VOCE["comp"]
        for c in mic:
            b = "/ch/%02d" % c
            m.set(b + "/preamp/hpon", 1)
            m.set(b + "/preamp/hpf", float(math.log(VOCE["hpf_hz"] / 20.0) / math.log(20.0)))
            m.set(b + "/gate/on", 0)
            m.set(b + "/dyn/on", 1)
            m.set(b + "/dyn/mode", 0)
            m.set(b + "/dyn/thr", float((c_["thr"] + 60.0) / 60.0))
            m.set(b + "/dyn/ratio", int(c_["ratio"]))
            m.set(b + "/dyn/knee", float(c_["knee"] / 5.0))
            m.set(b + "/dyn/attack", float(c_["attack_ms"] / 120.0))
            m.set(b + "/dyn/release", float(math.log(c_["release_ms"] / 5.0) / math.log(800.0)))
            m.set(b + "/dyn/mgain", float(c_["mgain"] / 24.0))
            m.set(b + "/dyn/mix", 1.0)
            m.set(b + "/eq/on", 1)
            for k, (tipo, fr, g, q) in enumerate(VOCE["eq"], 1):
                m.set(b + "/eq/%d/type" % k, int(tipo))
                m.set(b + "/eq/%d/f" % k, float(n_freq(fr)))
                m.set(b + "/eq/%d/g" % k, float(n_gain(g)))
                m.set(b + "/eq/%d/q" % k, float(n_q(q)))
        log('voce a regola d\'arte sui microfoni %s: passa-alto %.0f Hz, compressore 3:1 da %.0f dB, '
            'EQ +1,5 a 190 Hz, -2 a 360 Hz, +2 a 3 kHz (com\'era prima: %s)'
            % (mic, VOCE["hpf_hz"], c_["thr"], os.path.basename(f_prima)))
        return mic
    finally:
        m.chiudi()


def ripristina_voce(ip, log=print):
    """Rimette filtro, compressore ed EQ dei microfoni com'erano prima di configura_voce."""
    import json
    f_prima = _file_voce_prima(ip)
    if not os.path.isfile(f_prima):
        log('voce: niente da rimettere (%s non c\'e\')' % f_prima)
        return False
    prima = json.load(open(f_prima, encoding='utf-8'))
    m = Mixer(ip)
    try:
        for b, valori in prima.items():
            for p, v in valori.items():
                if v is not None:
                    m.set(b + p, v)
        os.replace(f_prima, f_prima + '.rimesso')
        log('voce: rimessa com\'era sui canali %s' % ', '.join(prima))
        return True
    finally:
        m.chiudi()


# ------------------------------------------------------------------ 2) a ogni brano
def scelte(a):
    """a: {'bpm', 'dens', 'br'} -> cosa fare (numeri leggibili)."""
    dens, bpm, br = a.get("dens"), a.get("bpm"), a.get("br")
    carattere = "medio" if dens is None else ("ballata" if dens < 2.2 else ("veloce" if dens > 3.6 else "medio"))
    out = {"carattere": carattere,
           # [v16] utente 01-11: "non esagerare" -> differenze fra i brani dimezzate, code piu' corte
           "decay_s": {"ballata": 2.0, "medio": 1.6, "veloce": 1.3}[carattere],
           "riverbero_db": BASE["riverbero_db"] + {"ballata": 1.0, "medio": 0.5, "veloce": 0.0}[carattere],
           "delay_db": BASE["delay_db"] + {"ballata": 1.5, "medio": 0.75, "veloce": 0.0}[carattere],
           "decay2_s": {"ballata": 1.2, "medio": 1.1, "veloce": 1.0}[carattere],
           "corto_db": BASE["corto_db"] + {"ballata": 0.5, "medio": 0.25, "veloce": 0.0}[carattere],
           "presenza_db": BASE["presenza_db"] + (0.0 if br is None else (1.5 if br < 0.08 else (-1.5 if br > 0.18 else 0.0)))}
    if a.get("pianobar"):
        out["carattere"] += " piano bar"
        out["decay_s"] = min(2.4, out["decay_s"] + 0.3)
        out["riverbero_db"] += 0.5
        out["decay2_s"] = min(1.4, out["decay2_s"] + 0.15)
        out["corto_db"] += 0.5
        out["delay_db"] -= 2.0
    if bpm:
        bpm = float(bpm)
        if carattere == "ballata" and bpm > 140:
            bpm /= 2.0
        elif carattere == "veloce" and bpm < 90:
            bpm *= 2.0
        battito = 60.0 / bpm
        f_lungo = {"ballata": 2.4, "medio": 2.0, "veloce": 1.8}[carattere]
        lo, hi = {"ballata": (1.7, 2.3), "medio": (1.3, 1.9), "veloce": (1.0, 1.6)}[carattere]
        out["decay_s"] = round(max(lo, min(hi, battito * f_lungo)), 2)
        out["decay2_s"] = round(max(0.8, min(1.3, battito * 1.1)), 2)
        suddivisione = {"ballata": 1.0, "medio": 0.75, "veloce": 0.5}[carattere]
        ms = battito * 1000.0 * suddivisione
        while ms > 900:
            ms /= 2.0
        while ms < 200:
            ms *= 2.0
        out["delay_ms"] = round(ms)
        out["bpm_usato"] = round(bpm)
        if a.get("pianobar"):
            out["decay_s"] = min(2.4, out["decay_s"] + 0.3)
            out["decay2_s"] = min(1.4, out["decay2_s"] + 0.15)
    # v37: scarti netti approvati dall'utente (07-12)
    out["decay_s"] = {"ballata": 2.4, "medio": 1.6, "veloce": 1.0}[carattere]
    out["decay2_s"] = {"ballata": 1.2, "medio": 0.9, "veloce": 0.6}[carattere]
    out["presenza_db"] = BASE["presenza_db"] + {"ballata": -1.5, "medio": 0.0, "veloce": 2.0}[carattere]
    return out


def nostri_accesi():
    """[25-10] Gli effetti NOSTRI (programma Mixer XR18) sono accesi? Battito in effetti_nostri.json (<5 s)."""
    try:
        d = json.load(open(os.path.join(os.environ.get("LOCALAPPDATA") or os.path.expanduser("~"),
                                        "KaraDom", "effetti_nostri.json"), encoding="utf-8"))
        return bool(d.get("acceso")) and time.time() - float(d.get("ts", 0)) < 5.0
    except Exception:
        return False


def brano(ip, a, log=print):
    sc = scelte(a)
    m = Mixer(ip)
    try:
        if m.get('/-snap/index') is None:
            log("MIXER NON RISPONDE (%s): niente da regolare" % ip)
            return sc
        mic = microfoni(m)
        fx = effetti(m)
        riv, dly = fx["riverbero"][:2], fx["delay"][:1]
        if not riv and not dly:
            log("sul mixer non trovo ne' riverberi ne' delay: regolo solo i volumi")
        if nostri_accesi():
            # [25-10] utente, scelta 1: SOLO i nostri effetti. Quelli dell'XR18 restano spenti (code doppie =
            # impasto); qui si regola solo la presenza della voce. Riverbero/delay li fa il Mixer (regia_brano.json).
            for k in riv + dly:
                m.set("/rtn/%d/mix/on" % k, 0)
            log("brano %s: effetti NOSTRI accesi -> effetti XR18 lasciati spenti, presenza %+.1f dB"
                % (sc["carattere"], sc["presenza_db"]))
            return sc
        for k in riv + dly:                                 # v39: ritorni chiusi o quasi a zero -> riaperti
            try:
                f, on = m.get("/rtn/%d/mix/fader" % k), m.get("/rtn/%d/mix/on" % k)
                ora = db_fader(f) if f is not None else None
                if on == 0 or (ora is not None and ora < RTN_MINIMO):
                    _fader(m, "/rtn/%d" % k, -6.0 if k in dly else -3.0, ora)
                    m.set("/rtn/%d/mix/on" % k, 1)
                    log("ritorno FX%d era %s: riaperto a %+.0f dB" % (k, 'spento' if on == 0 else '%.1f dB' % ora,
                                                                   -6.0 if k in dly else -3.0))
            except Exception as e:
                log("ritorno FX%d: %s" % (k, e))
        for i, k in enumerate(riv):
            m.set("/fx/%d/par/08" % k, float(n_decay_s(sc["decay_s"] if i == 0 else sc["decay2_s"])))
        for k in dly:
            if "delay_ms" in sc:
                m.set("/fx/%d/par/01" % k, float(n_delay_ms(sc["delay_ms"])))
        for c in mic:
            b = "/ch/%02d" % c
            for i, k in enumerate(riv):
                m.set(b + "/mix/%02d/level" % (6 + k), float(n_fader(sc["riverbero_db"] if i == 0 else sc["corto_db"])))
            for k in dly:
                m.set(b + "/mix/%02d/level" % (6 + k), float(n_fader(sc["delay_db"])))
        _presenza(m, mic, sc["presenza_db"] - BASE["presenza_db"], log)
        log("brano %s: riverbero lungo FX%s %.1f s %+.0f dB, corto FX%s %.1f s %+.0f dB, delay FX%s %s ms %+.0f dB, "
            "presenza %+.1f dB" % (sc["carattere"], riv[:1], sc["decay_s"], sc["riverbero_db"], riv[1:2], sc["decay2_s"],
                                   sc["corto_db"], dly, sc.get("delay_ms", "-"), sc["delay_db"], sc["presenza_db"]))
        return sc
    finally:
        m.chiudi()


PRESENZA_SU = 2.0      # v37: veloce +2 dB sull'aria
PRESENZA_GIU = 1.5


def _db_gain(n):
    return float(n) * 30.0 - 15.0


def _presenza(m, mic, offset, log=print):
    offset = max(-PRESENZA_GIU, min(PRESENZA_SU, offset))
    for c in mic:
        b = "/ch/%02d/eq" % c
        banda = None
        for k in range(1, 5):
            t, f, q = m.get(b + "/%d/type" % k), m.get(b + "/%d/f" % k), m.get(b + "/%d/q" % k)
            if t is None or f is None or q is None:
                continue
            hz = 20.0 * 1000.0 ** float(f)
            qq = 10.0 * 0.03 ** float(q)
            if int(t) == 2 and 2000.0 <= hz <= 5000.0 and qq <= 2.0:
                banda = k
                break
        if banda is None:
            # v36 [07-12] utente "anche l'eq": i mic hanno solo tagli + il taglio stretto anti-fischio a 3,2 kHz, nessuna
            # presenza larga -> si usa la banda LARGA dell'aria (5-12 kHz, campana o shelf, Q<=2). Le strette mai.
            for k in range(1, 5):
                t, f, q = m.get(b + "/%d/type" % k), m.get(b + "/%d/f" % k), m.get(b + "/%d/q" % k)
                if t is None or f is None or q is None:
                    continue
                hz = 20.0 * 1000.0 ** float(f)
                qq = 10.0 * 0.03 ** float(q)
                if int(t) in (2, 4) and 5000.0 < hz <= 12000.0 and (int(t) == 4 or qq <= 2.0):
                    banda = k
                    break
        if banda is None:
            log("ch%02d: nessuna banda larga di presenza o aria: EQ non toccato" % c)
            continue
        ora = m.get(b + "/%d/g" % banda)
        if ora is None:
            continue
        ora = _db_gain(ora)
        with _LOCK:
            d = _db()
            d.execute('CREATE TABLE IF NOT EXISTS eq33 (canale INTEGER PRIMARY KEY, tuo REAL, messo REAL)')
            r = d.execute('SELECT tuo, messo FROM eq33 WHERE canale=?', (c,)).fetchone()
            tuo = ora if (r is None or abs(ora - r[1]) > 0.3) else r[0]
            nuovo = max(-15.0, min(15.0, tuo + offset))
            d.execute('INSERT OR REPLACE INTO eq33 VALUES (?,?,?)', (c, tuo, nuovo))
            d.commit()
            d.close()
        m.set(b + "/%d/g" % banda, float(n_gain(nuovo)))
        log("ch%02d: presenza banda %d %+.1f dB (tua %+.1f, brano %+.1f)" % (c, banda, nuovo, tuo, offset))


# ------------------------------------------------------------------ volume percepito veloce (BS.1770)
# [07-11 v23] utente: "capisse in anticipo quale sia la sua regolazione, non e' il massimo sentire il volume
# alzarsi o abbassarsi durante il brano". La loudnorm di ffmpeg sul file intero costa 0,6-6 s: troppo per farla
# prima del play. 30 s dal centro con la pesatura K costano 0,1 s (20 basi vere: errore tipico 0,7 dB, max 1,8).
def _filtri_k(fs):
    G, Q, fc = 3.999843853973347, 0.7071752369554196, 1681.974450955533
    A = 10 ** (G / 40.0)
    w0 = 2 * math.pi * fc / fs
    al = math.sin(w0) / (2 * Q)
    b = [A * ((A + 1) + (A - 1) * math.cos(w0) + 2 * math.sqrt(A) * al), -2 * A * ((A - 1) + (A + 1) * math.cos(w0)),
         A * ((A + 1) + (A - 1) * math.cos(w0) - 2 * math.sqrt(A) * al)]
    a = [(A + 1) - (A - 1) * math.cos(w0) + 2 * math.sqrt(A) * al, 2 * ((A - 1) - (A + 1) * math.cos(w0)),
         (A + 1) - (A - 1) * math.cos(w0) - 2 * math.sqrt(A) * al]
    k1 = ([x / a[0] for x in b], [x / a[0] for x in a])
    Q2, fc2 = 0.5003270373238773, 38.13547087602444
    w0 = 2 * math.pi * fc2 / fs
    al = math.sin(w0) / (2 * Q2)
    b = [(1 + math.cos(w0)) / 2, -(1 + math.cos(w0)), (1 + math.cos(w0)) / 2]
    a = [1 + al, -2 * math.cos(w0), 1 - al]
    return k1, ([x / a[0] for x in b], [x / a[0] for x in a])


def lufs_veloce(path, ffmpeg="ffmpeg", sr=22050):
    import subprocess
    import numpy as np
    from scipy.signal import lfilter
    fl = getattr(subprocess, "CREATE_NO_WINDOW", 0)
    durata = 240.0
    try:
        from mutagen import File as _MF
        durata = float(_MF(path).info.length or 240.0)
    except Exception:
        pass
    r = subprocess.run([ffmpeg, "-hide_banner", "-nostats", "-ss", str(max(0.0, durata / 2 - 15)), "-t", "30", "-vn",
                        "-i", path, "-ac", "2", "-ar", str(sr), "-f", "s16le", "-"], capture_output=True, timeout=30,
                       creationflags=fl)
    x = np.frombuffer(r.stdout, dtype=np.int16).astype(np.float64).reshape(-1, 2) / 32768.0
    if len(x) < sr * 3:
        return None
    (b1, a1), (b2, a2) = _filtri_k(sr)
    y = lfilter(b2, a2, lfilter(b1, a1, x, axis=0), axis=0)
    blocco, passo = int(0.4 * sr), int(0.1 * sr)
    n = (len(y) - blocco) // passo + 1
    q = np.cumsum(np.concatenate([np.zeros((1, 2)), y ** 2]), axis=0)
    ms = (q[np.arange(n) * passo + blocco] - q[np.arange(n) * passo]) / blocco
    l = -0.691 + 10 * np.log10(ms.sum(axis=1) + 1e-12)
    l = l[l > -70]
    if not l.size:
        return None
    rel = -0.691 + 10 * np.log10(np.mean(10 ** ((l + 0.691) / 10))) - 10
    l = l[l > rel]
    return round(float(-0.691 + 10 * np.log10(np.mean(10 ** ((l + 0.691) / 10)))), 1)


# ------------------------------------------------------------------ analisi del brano (ffmpeg + numpy)
def analizza(path, ffmpeg="ffmpeg", sr=11025):
    import subprocess
    import numpy as np
    fl = getattr(subprocess, "CREATE_NO_WINDOW", 0) | getattr(subprocess, "BELOW_NORMAL_PRIORITY_CLASS", 0)

    def pcm(inizio):
        r = subprocess.run([ffmpeg, "-hide_banner", "-nostats", "-ss", str(inizio), "-t", "90", "-vn", "-i", path,
                            "-ac", "1", "-ar", str(sr), "-f", "s16le", "-"], capture_output=True, timeout=120,
                           creationflags=fl)
        return np.frombuffer(r.stdout, dtype=np.int16).astype(np.float32) / 32768.0
    x = pcm(30)
    if x.size < sr * 10:
        x = pcm(0)
    if x.size < sr * 8:
        return {}
    hop, win = 128, 1024
    n = 1 + (x.size - win) // hop
    idx = np.arange(win)[None, :] + hop * np.arange(n)[:, None]
    S = np.abs(np.fft.rfft(x[idx] * np.hanning(win)[None, :], axis=1))
    f = np.fft.rfftfreq(win, 1.0 / sr)
    bordi = np.geomspace(40, 5000, 25)
    B = np.stack([S[:, (f >= a) & (f < b)].sum(axis=1) for a, b in zip(bordi[:-1], bordi[1:])], axis=1)
    fl_ = np.maximum(0, np.diff(np.log1p(B * 50), axis=0)).sum(axis=1)
    fl_ = np.maximum(fl_ - np.convolve(fl_, np.ones(32) / 32, mode="same"), 0)
    fps = sr / hop
    # densita' dei colpi (ballata / veloce)
    o = fl_
    picchi = ((o[1:-1] > o[:-2]) & (o[1:-1] > o[2:]) & (o[1:-1] > o.mean() + o.std())).sum()
    dens = float(picchi / (x.size / sr))
    # BPM: autocorrelazione con armoniche e preferenza intorno a 110 (banco 113 brani: come librosa)
    oz = (o - o.mean()) / (o.std() + 1e-9)
    ac = np.correlate(oz, oz, mode="full")[oz.size - 1:]
    ac /= ac[0] + 1e-9
    bpms = np.arange(55.0, 210.0, 0.5)
    lag = 60.0 * fps / bpms

    def val(l):
        i = np.floor(l).astype(int)
        fr = l - i
        ok = i + 1 < ac.size
        v = np.zeros_like(l)
        v[ok] = ac[i[ok]] * (1 - fr[ok]) + ac[i[ok] + 1] * fr[ok]
        return v
    sc = val(lag) + 0.5 * val(2 * lag) + 0.25 * val(4 * lag) + 0.3 * val(3 * lag)
    prior = np.exp(-0.5 * (np.log2(bpms / 110.0) / 0.7) ** 2)
    bpm = float(bpms[int(np.argmax(sc * prior))])
    br = float(S[:, f > 2000].sum() / (S.sum() + 1e-9))
    out = {"bpm": round(bpm, 1), "dens": round(dens, 2), "br": round(br, 3)}
    # tonalita' della base (cromagramma + profili di Krumhansl): serve a intonatore e armonie
    try:
        sel = (f >= 55) & (f <= 2000)
        pc = np.round(12 * np.log2(f[sel] / 440.0)).astype(int) % 12
        energia = (S[:, sel] ** 2).sum(axis=0)
        croma = np.bincount((pc + 9) % 12, weights=energia, minlength=12)     # 0 = Do
        mag = np.array([6.35, 2.23, 3.48, 2.33, 4.38, 4.09, 2.52, 5.19, 2.39, 3.66, 2.29, 2.88])
        mi = np.array([6.33, 2.68, 3.52, 5.38, 2.60, 3.53, 2.54, 4.75, 3.98, 2.69, 3.34, 3.17])
        prove = []
        for tn in range(12):
            for modo, prof in ((0, mag), (1, mi)):
                prove.append((float(np.corrcoef(croma, np.roll(prof, tn))[0, 1]), tn, modo))
        prove.sort(reverse=True)
        out["tonica"], out["modo"], out["fiducia"] = prove[0][1], prove[0][2], round(prove[0][0], 3)
    except Exception:
        pass
    # volume percepito del brano: misura veloce (0,1 s) -> si puo' fare prima del play
    try:
        v = lufs_veloce(path, ffmpeg)
        if v is not None and v > -60:
            out["lufs"] = v
    except Exception:
        pass
    return out


# ================================================================== aggancio a KaraDom
_VER = 41
# v40 [09-12-2026] utente: "sulla regia metti appena meno riverbero" -> mandate voce ai riverberi -1,5 dB (lungo -7,5, corto -9,5)
# v39 [07-12-2026] utente: "MA LO DEVE FARE DA SOLO" -> ritorni degli effetti trovati a -inf/-55/-54 (scena o altro
# programma): effetti mai sentiti. A ogni brano, se un ritorno di riverbero/delay e' spento o sotto RTN_MINIMO dB,
# la regia lo riapre al suo valore (-3 riverberi, -6 delay). Un livello scelto a mano sopra il minimo resta com'e'.
RTN_MINIMO = -30.0
# v39 [07-12] utente: "IL PB FALLO ANCHE A -2" -> tono del piano bar di base -2 (prima -1). Ricaricare il brano col
# campo Ton che mostra gia' il tono del PB non conta piu' come scelta dell'utente (prima Antonacci restava "ricordato -1").
PB_BASE = -2
# v38 [07-12-2026] il PB tornava a +0: al fade out la 249 rimette il campo Ton a 0 e il set_pitch(0) che ne segue arriva
# con is_playing ancora vero (la sfumatura e' in corso) -> ricordato come scelta. Ora da stop/fade_out fino al prossimo
# load_file niente viene ricordato.
# v37 [07-12-2026] utente: "TU VEDI MA IO NON VEDO" -> scarti fra i brani troppo piccoli (stessi valori da un brano
# all'altro). Approvati dall'utente: riverbero lungo 2,4/1,6/1,0 s, corto 1,2/0,9/0,6 s, aria (High) +1,5/+3/+5 dB
# per ballata/media/veloce (aria = rispetto al +3 dell'utente: -1,5 / 0 / +2). Delay sempre a tempo col brano.
# v36 [07-12-2026] utente: "non muove gli effetti" + PB che non tiene il tono. Due cause (spia 312 sul vero):
#  1) brano MAI analizzato: analisi oltre 1,5 s -> "parte com'e' e non cambio niente" -> sui brani nuovi gli effetti
#     restavano quelli del brano prima. Ora il brano parte comunque subito, e appena l'analisi e' pronta (entro 20 s,
#     nell'intro) si regolano gli effetti (riverberi, delay, mandate, presenza: niente volumi).
#  2) dopo il play la patch 144 (play_brano della libreria) rimette il tono della RIGA (0) -> set_pitch(0) a brano
#     partito, e la v35 lo ricordava pure come scelta. Ora play_brano della libreria finisce col tono del piano bar e
#     quel set_pitch(0) non viene ricordato.
# v35 [30-11-2026] utente: "verifica che il bottone del piano bar faccia il suo lavoro". Il tono del piano bar NON arrivava:
# load_file caricava a -1 ma subito dopo KaraDom chiama play(tonalita del campo Ton = 0) che rimetteva current_pitch a 0
# (registro: load_file ton=-1, poi play() ton=0, SPIA tono=0). E a fine brano il campo Ton rimesso a 0 (249) passava da
# set_pitch(0) e veniva RICORDATO come scelta dell'utente -> il brano dopo "+0". Ora: play riceve il tono del piano bar
# (e il campo Ton lo mostra); si ricorda solo un set_pitch a brano IN CORSO (scelta vera); zeri finti tolti una volta.
_LOCK = threading.Lock()
_STATO = {"ip": None, "t": 0.0, "gen": 0}


def _titolare():
    """Solo sui PC del titolare: licenza FIRMATA intestata a Domenico Lembo (come la 233/241)."""
    try:
        from moduli.licensing import load_license
        d = load_license() or {}
        return (str(d.get('nome', '')).strip().lower(),
                str(d.get('cognome', '')).strip().lower()) == ('domenico', 'lembo')
    except Exception:
        return False


def _config(k, d):
    try:
        from moduli.database import Database
        return Database.get_config(k, d)
    except Exception:
        return d


def _log(msg):
    try:
        print('[242] %s' % msg)
        d = os.path.join(os.environ.get('LOCALAPPDATA') or os.path.expanduser('~'), 'KaraDom')
        with open(os.path.join(d, 'regia_effetti.log'), 'a', encoding='utf-8') as f:
            f.write('%s %s\n' % (time.strftime('%d-%m %H:%M:%S'), msg))
    except Exception:
        pass


def _risponde(ip):
    m = Mixer(ip)
    try:
        return m.get('/-snap/index') is not None
    finally:
        m.chiudi()


def _diretto():
    """Mixer col cavo diretto (169.254.x.x): broadcast da ogni scheda 169.254 del PC."""
    try:
        locali = [i[4][0] for i in socket.getaddrinfo(socket.gethostname(), None, socket.AF_INET)
                  if i[4][0].startswith('169.254.')]
    except Exception:
        locali = []
    for loc in locali:
        s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        try:
            s.setsockopt(socket.SOL_SOCKET, socket.SO_BROADCAST, 1)
            s.bind((loc, 0))
            s.settimeout(0.8)
            s.sendto(_osc('/xinfo'), ('169.254.255.255', PORTA))
            d, a = s.recvfrom(2048)
            if d.startswith(_s('/xinfo')):
                return a[0]
        except Exception:
            pass
        finally:
            s.close()
    return None


def _ip_mixer():
    if _STATO['ip'] and time.time() - _STATO['t'] < 120:
        return _STATO['ip']
    if not _STATO['ip'] and _STATO['t'] and time.time() - _STATO['t'] < 300:
        return None
    prove = [str(_config(k, '') or '').strip() for k in ('console_xr18_ip', 'xr18_ip', 'xr18_ip_found')]
    if _STATO['ip']:
        prove.insert(0, _STATO['ip'])
    prove.append('127.0.0.1')     # [v29] mixer vero assente ma Mixer Virtuale aperto su questo PC: si usa quello
    ip = next((p for p in prove if p and _risponde(p)), None) or _diretto()
    if not ip:
        try:
            from moduli.cuffia_guida import discover_xr18
            ip = discover_xr18()
        except Exception:
            ip = None
    _STATO['ip'], _STATO['t'] = ip, time.time()
    return ip


def _db():
    import sqlite3
    d = os.path.join(os.environ.get('LOCALAPPDATA') or os.path.expanduser('~'), 'KaraDom')
    os.makedirs(d, exist_ok=True)
    c = sqlite3.connect(os.path.join(d, 'regia.db'), timeout=10)
    c.execute('CREATE TABLE IF NOT EXISTS effetti (chiave TEXT PRIMARY KEY, bpm REAL, dens REAL, br REAL, quando REAL)')
    for col in ('lufs REAL', 'tonica INTEGER', 'modo INTEGER', 'fiducia REAL'):
        try:
            c.execute('ALTER TABLE effetti ADD COLUMN ' + col)
        except Exception:
            pass
    c.execute('CREATE TABLE IF NOT EXISTS base (canale INTEGER PRIMARY KEY, db REAL)')
    return c


def _chiave(path):
    try:
        st = os.stat(path)
        return '%s|%d|%d' % (os.path.normcase(os.path.normpath(path)), st.st_size, int(st.st_mtime))
    except Exception:
        return None


def _analisi(path):
    k = _chiave(path)
    if not k:
        return None
    with _LOCK:
        c = _db()
        r = c.execute('SELECT bpm, dens, br, lufs, tonica, modo, fiducia FROM effetti WHERE chiave=?',
                      (k,)).fetchone()
        c.close()
    if r and r[3] is not None and r[4] is not None:
        return {'bpm': r[0], 'dens': r[1], 'br': r[2], 'lufs': r[3], 'tonica': r[4], 'modo': r[5], 'fiducia': r[6]}
    try:
        from moduli.normalizzazione import _get_ffmpeg_path
        ff = _get_ffmpeg_path()
    except Exception:
        ff = 'ffmpeg'
    a = analizza(path, ff)
    if a:
        with _LOCK:
            c = _db()
            c.execute('INSERT OR REPLACE INTO effetti (chiave, bpm, dens, br, quando, lufs, tonica, modo, fiducia) '
                      'VALUES (?,?,?,?,?,?,?,?,?)', (k, a.get('bpm'), a.get('dens'), a.get('br'), time.time(),
                                                     a.get('lufs'), a.get('tonica'), a.get('modo'), a.get('fiducia')))
            c.commit()
            c.close()
    return a


_EST = ('.mp3', '.mp4', '.wav', '.flac', '.m4a', '.ogg', '.wma', '.aac', '.mkv', '.avi', '.webm', '.mov',
        '.kfn', '.mpg', '.mpeg', '.m4v', '.opus')


_ULTIMO = {}          # canale -> ultimo dB messo da noi (per capire se l'utente l'ha spostato a mano)
_OFFSET = {'db': 0.0}


def _volume_base(ip, lufs, nome, sistema, path=None):
    _ripulisci_v21()
    """Fader dei canali della base = misura dell'utente + correzione del brano (LUFS verso -11).
    Se tra un brano e l'altro l'utente ha spostato il fader, quella diventa la sua nuova misura."""
    try:
        target = float(_config('regia_target_lufs', '-11'))
    except Exception:
        target = -11.0
    corr = max(BASE_MIN - BASE_CENTRO, min(BASE_MAX - BASE_CENTRO, target - lufs))   # [v25] da -10: +-10 dB
    if pb_acceso():
        corr -= 6.0                                          # piano bar: base piu' bassa
    m = Mixer(ip)
    try:
        canali = canali_base(m)
        if not canali:
            return
        pk = _picco_brano(path)                              # [v28] fuori dal lucchetto (lo prende lei)
        with _LOCK:
            c = _db()
            base = dict(c.execute('SELECT canale, db FROM base').fetchall())
            # [24-10] si leggono TUTTI i fader prima di scriverne uno: 15-16 sono collegati (link) e
            # scrivendo il 15 cambiava anche il 16 -> la sua "misura" risultava gia' corretta (doppia)
            letti = {ch: m.get('/ch/%02d/mix/fader' % ch) for ch in canali}
            for ch in canali:
                ora = letti[ch]
                if ora is None:
                    continue
                ora_db = db_fader(ora)
                if ch not in base:
                    base[ch] = BASE_CENTRO                           # [v25] si parte da -10
                elif _a_mano('/ch/%02d' % ch, ora_db):
                    base[ch] = ora_db                                # spostato DAVVERO a mano: e' il nuovo centro
                # [v26] utente: "fermo restando la mia mano che deve essere riconosciuta e mantenuta":
                # se la sua posizione e' fuori da -20..0 il limite si sposta con lui
                nuovo = max(min(BASE_MIN, base[ch]), min(max(BASE_MAX, base[ch]), base[ch] + corr))
                # [v28] utente 08-11: "i fader della base li devi muovere ma ti devi fermare appena sottosoglia del
                # meter": se di questo brano conosco gia' il picco, il fader non sale oltre il punto in cui il meter
                # arriva a METER_FERMA (mai abbassato per questo sotto la posizione attuale se l'hai messa tu)
                if pk is not None and nuovo > METER_FERMA - pk and not _a_mano('/ch/%02d' % ch, ora_db):
                    _log('%s | base: tetto del meter %+.1f (picco del brano %.1f dB) invece di %+.1f'
                         % (nome, METER_FERMA - pk, pk, nuovo))
                    nuovo = METER_FERMA - pk
                _fader(m, '/ch/%02d' % ch, nuovo, ora_db)
                _ULTIMO[ch] = nuovo
                _AGC['fader'][ch] = nuovo                    # la regia dei microfoni segue la base nuova
                _AGC['base_inizio'] = nuovo                  # [v21] non e' una mossa a mano
                _AGC['base_messo'] = nuovo
                c.execute('INSERT OR REPLACE INTO base VALUES (?,?)', (ch, base[ch]))
            c.commit()
            c.close()
        _OFFSET['db'] = corr
        _log('%s | base %.1f LUFS -> fader %+.1f dB (canali %s, misura tua %s)'
             % (nome, lufs, corr, canali, ', '.join('%.1f' % base[c] for c in canali if c in base)))
        # la correzione la fa il mixer: quella dentro KaraDom (241) si toglie, se no si raddoppia
        if sistema is not None:
            def togli241():
                try:
                    sistema.__dict__['_gen241'] = sistema.__dict__.get('_gen241', 0) + 1
                    sistema.__dict__['_att241'] = 1.0
                    sistema.normalization_gain = 1.0
                    sistema.set_volume(sistema.get_volume())
                except Exception:
                    pass
            try:
                sistema.master.after(0, togli241)
            except Exception:
                togli241()
    finally:
        m.chiudi()


NOTE = ['Do', 'Do#', 'Re', 'Mib', 'Mi', 'Fa', 'Fa#', 'Sol', 'Lab', 'La', 'Sib', 'Si']


def _per_gli_effetti(path, a, sc):
    """Il brano per i NOSTRI effetti voce (Mixer XR18): tonalita', tempo, carattere."""
    try:
        import json
        d = os.path.join(os.environ.get('LOCALAPPDATA') or os.path.expanduser('~'), 'KaraDom')
        j = {'t': time.time(), 'brano': os.path.basename(path), 'tonica': a.get('tonica'), 'modo': a.get('modo'),
             'fiducia': a.get('fiducia'), 'bpm': a.get('bpm'), 'delay_ms': (sc or {}).get('delay_ms'),
             'carattere': (sc or {}).get('carattere')}
        tmp = os.path.join(d, 'regia_brano.json.tmp')
        json.dump(j, open(tmp, 'w', encoding='utf-8'))
        os.replace(tmp, os.path.join(d, 'regia_brano.json'))
        if a.get('tonica') is not None:
            _log('%s | tonalita %s %s (fiducia %.2f)' % (os.path.basename(path), NOTE[int(a['tonica']) % 12],
                                                        'minore' if a.get('modo') == 1 else 'maggiore',
                                                        a.get('fiducia') or 0))
    except Exception as e:
        _log('effetti voce: %s' % e)


# ------------------------------------------------------------------ PIANO BAR
# [24-10] utente: "un bottone generale" (non per brano). Acceso: base piu' bassa (-6 dB), voce piu' avanti
# (+3 dB nell'equilibrio voce/base), effetti piu' caldi, e la base abbassata di tono con una regola FISSA
# PER BRANO: -1 semitono di partenza; MIDI: dalla nota alta della melodia (fino a -3, oppure 0 se e' gia'
# bassa); se l'utente cambia tono su un brano in piano bar, quel valore resta per quel brano.
def _pb_file():
    return os.path.join(os.environ.get('LOCALAPPDATA') or os.path.expanduser('~'), 'KaraDom', 'pianobar.json')


def pb_acceso():
    try:
        import json
        return bool(json.load(open(_pb_file(), encoding='utf-8')).get('on'))
    except Exception:
        return False


def _pb_metti(on):
    import json
    try:
        json.dump({'on': bool(on), 't': time.time()}, open(_pb_file(), 'w', encoding='utf-8'))
    except Exception:
        pass


def _pb_ricordato(path, semitoni=None):
    k = os.path.normcase(os.path.normpath(str(path)))
    with _LOCK:
        c = _db()
        c.execute('CREATE TABLE IF NOT EXISTS pianobar (brano TEXT PRIMARY KEY, semitoni INTEGER)')
        if semitoni is None:
            r = c.execute('SELECT semitoni FROM pianobar WHERE brano=?', (k,)).fetchone()
            c.close()
            return None if r is None else int(r[0])
        c.execute('INSERT OR REPLACE INTO pianobar VALUES (?,?)', (k, int(semitoni)))
        c.commit()
        c.close()


def _melodia_alta(path):
    """Nota alta (95 percentile) della melodia di un MIDI: canale non batteria con tante note e
    altezza da voce (mediana piu' vicina a Sol 4). None se non si capisce."""
    import struct
    try:
        d = open(path, 'rb').read()
        if d[:4] != b'MThd':
            return None
        note = {}
        pos = 14
        while pos + 8 <= len(d):
            tipo, ln = d[pos:pos + 4], struct.unpack('>I', d[pos + 4:pos + 8])[0]
            corpo = d[pos + 8:pos + 8 + ln]
            pos += 8 + ln
            if tipo != b'MTrk':
                continue
            i, run = 0, None
            while i < len(corpo):
                while corpo[i] & 0x80:
                    i += 1
                i += 1
                st = corpo[i]
                if st == 0xFF:
                    i += 2
                    L = 0
                    while True:
                        b = corpo[i]
                        i += 1
                        L = (L << 7) | (b & 0x7f)
                        if not b & 0x80:
                            break
                    i += L
                    continue
                if st in (0xF0, 0xF7):
                    i += 1
                    L = 0
                    while True:
                        b = corpo[i]
                        i += 1
                        L = (L << 7) | (b & 0x7f)
                        if not b & 0x80:
                            break
                    i += L
                    continue
                if st & 0x80:
                    run = st
                    i += 1
                if run is None:
                    break
                n = 1 if (run & 0xF0) in (0xC0, 0xD0) else 2
                if (run & 0xF0) == 0x90 and corpo[i + 1] > 0 and (run & 0x0F) != 9:
                    note.setdefault(run & 0x0F, []).append(corpo[i])
                i += n
        migliore = None
        for ch, v in note.items():
            if len(v) < 50:
                continue
            v = sorted(v)
            med = v[len(v) // 2]
            if 55 <= med <= 79 and (migliore is None or abs(med - 67) < abs(migliore[0] - 67)):
                migliore = (med, v[int(len(v) * 0.95)])
        return migliore[1] if migliore else None
    except Exception:
        return None


def pb_semitoni(path):
    """Di quanto abbassare il brano in piano bar (numero negativo o 0)."""
    r = _pb_ricordato(path)
    if r is not None:
        return r
    if os.path.splitext(str(path))[1].lower() in ('.mid', '.midi', '.kar'):
        alta = _melodia_alta(path)
        if alta is not None:
            return -3 if alta >= 77 else (-2 if alta >= 74 else (-1 if alta >= 69 else 0))
    return PB_BASE


# [06-11 v20] utente: "un bottone solo a me per togliere e mettere l'automatismo riguardo l'audio".
# Bottone AUTO accanto a PB (verde = acceso). Spento: niente volumi/effetti al brano, niente regia dei fader
# durante il brano, e la 241 non corregge piu' il volume dentro KaraDom. Flag %LOCALAPPDATA%\KaraDom\regia_auto.json
def _auto_file():
    return os.path.join(os.environ.get('LOCALAPPDATA') or os.path.expanduser('~'), 'KaraDom', 'regia_auto.json')


def auto_acceso():
    try:
        import json
        return bool(json.load(open(_auto_file(), encoding='utf-8')).get('on', True))
    except Exception:
        return True


def _auto_metti(on):
    import json
    try:
        json.dump({'on': bool(on), 't': time.time()}, open(_auto_file(), 'w', encoding='utf-8'))
    except Exception:
        pass


def _togli241(sistema):
    """Spegnendo AUTO a brano in corso: il volume torna quello del cursore, senza correzione della 241."""
    try:
        sistema.__dict__['_gen241'] = sistema.__dict__.get('_gen241', 0) + 1
        if sistema.__dict__.get('_att241', 1.0) != 1.0 or getattr(sistema, 'normalization_gain', 1.0) != 1.0:
            v = sistema.get_volume()
            sistema.__dict__['_att241'] = 1.0
            sistema.normalization_gain = 1.0
            sistema.set_volume(v)
    except Exception as e:
        _log('togli 241: %s' % e)


def _pb_bottone():
    """[06-11 v20] utente: "sposta i bottoni PB e AUTO in alto di fianco a quelli gia' esistenti":
    si mettono nella fila in alto del monitor (SMP OVT OVF MIM KMN REC SOT), in fondo, stessa misura."""
    try:
        import moduli.monitor as mm
        from moduli.glow_button import GlowButton as G
        from moduli.ui_scale import S as _S, F as _F
    except Exception as e:
        _log('bottoni PB/AUTO: %s' % e)
        return
    M = mm.KaraokeMonitor
    prima = getattr(M, '_o242_tb', None) or M.setup_toolbar_buttons
    M._o242_tb = prima

    def metti(self):
        r = None
        try:
            if getattr(self, '_pb242b', None) is not None or getattr(self, 'buttons_frame', None) is None:
                return r
            h = _S(45)
            misura = dict(width=round(h * 1.5), height=h, corner_radius=_S(16), text_color='white',
                          font=_F('Segoe UI', 12, 'bold'))
            colore = lambda: '#ff9f1c' if pb_acceso() else '#4a4a4a'
            colore_a = lambda: '#2e9e44' if auto_acceso() else '#4a4a4a'
            bt = {}

            def senza_mixer(chiave, nome, ripristina):
                esito = {}

                def prova():
                    ip = None
                    try:
                        _STATO['t'] = 0
                        ip = _ip_mixer()
                        esito['ok'] = bool(ip) and _risponde(ip)
                    except Exception:
                        esito['ok'] = False
                    esito['ip'] = ip

                def guarda(volte=0):
                    if 'ok' not in esito:
                        if volte < 80:
                            self.after(100, guarda, volte + 1)
                        return
                    if esito['ok']:
                        return
                    ip = esito.get('ip')
                    _log('%s: NESSUN MIXER COLLEGATO%s (ne il vero ne quello virtuale): volumi ed effetti non si '
                         'possono regolare' % (nome, ' a %s' % ip if ip else ''))
                    try:
                        bt[chiave].configure(fg_color='#c0392b')
                        self.after(2000, lambda: bt[chiave].configure(fg_color=ripristina()))
                    except Exception:
                        pass
                threading.Thread(target=prova, daemon=True, name='regia242prova').start()
                self.after(100, guarda)

            def premi():
                on = not pb_acceso()
                _pb_metti(on)
                bt['pb'].configure(fg_color=colore())
                _log('PIANO BAR %s' % ('ACCESO' if on else 'spento'))
                senza_mixer('pb', 'PIANO BAR', colore)
                cur = _STATO.get('ultimo_brano')
                if cur:
                    _al_brano(cur[0], cur[1])            # volumi ed effetti subito; il tono dal brano dopo

            def premi_auto():
                on = not auto_acceso()
                _auto_metti(on)
                bt['auto'].configure(fg_color=colore_a())
                _log('AUTOMATISMO AUDIO %s' % ('ACCESO' if on else 'SPENTO'))
                if on:
                    senza_mixer('auto', 'AUTO', colore_a)
                cur = _STATO.get('ultimo_brano')
                if on and cur:
                    _al_brano(cur[0], cur[1])            # rimette subito volumi ed effetti del brano
                elif not on and cur and cur[1] is not None:
                    _togli241(cur[1])
            bt['pb'] = G(self.buttons_frame, text='PB', command=premi, fg_color=colore(), **misura)
            bt['auto'] = G(self.buttons_frame, text='AUTO', command=premi_auto, fg_color=colore_a(), **misura)
            bt['pb'].pack(side='left', padx=0)
            bt['auto'].pack(side='left', padx=0)
            self._pb242b = bt['pb']
            try:
                self._add_tooltip(bt['pb'], "PIANO BAR: brano abbassato di tono, effetti piu' caldi")
                self._add_tooltip(bt['auto'], 'AUTO: regia di effetti ed EQ sul mixer, i volumi restano tuoi (verde = accesa, grigio = spenta)')
            except Exception:
                pass
            _log('bottoni PB/AUTO messi (AUTO %s)' % ('acceso' if auto_acceso() else 'spento'))
        except Exception as e:
            _log('bottoni PB/AUTO: %s' % e)
        return r

    def setup_toolbar_buttons(self, *a, **kw):
        r = prima(self, *a, **kw)
        metti(self)
        return r
    M.setup_toolbar_buttons = setup_toolbar_buttons
    try:
        import gc
        for o in gc.get_objects():
            if isinstance(o, M) and getattr(o, 'buttons_frame', None) is not None:
                metti(o)
    except Exception as e:
        _log('bottoni a caldo: %s' % e)


def _prima_del_play(path, sistema, attesa=1.5):
    """Analisi (in memoria o veloce, ~0,5 s) e regolazione di base, effetti e mandate PRIMA che il brano parta.
    Se non ce la fa entro 'attesa' secondi il brano parte com'e' e durante il brano non si tocca niente."""
    nome = os.path.basename(path)
    if not auto_acceso():
        _log('%s | automatismo audio SPENTO (bottone AUTO)' % nome)
        return
    stato = {'tardi': False, 'fatto': False}
    if not (_STATO['ip'] and time.time() - _STATO['t'] < 600):
        attesa = 0

    def lavora():
        try:
            a = _analisi(path)
            if not a:
                return
            ip = _STATO['ip'] if _STATO['ip'] and time.time() - _STATO['t'] < 600 else _ip_mixer()
            if not ip or stato['tardi']:
                return
            a = dict(a, pianobar=pb_acceso())
            sc = brano(ip, a, log=lambda t: _log('%s | %s' % (nome, t)))
            _per_gli_effetti(path, a, sc)
            stato['fatto'] = True
        except Exception as e:
            _log('%s | errore: %s' % (nome, e))
    t0 = time.time()
    th = threading.Thread(target=lavora, daemon=True, name='regia242prima')
    th.start()
    th.join(attesa)
    if th.is_alive():
        _log('%s | analisi non pronta in %.1f s: il brano parte subito, gli effetti si regolano appena pronta (v36)'
             % (nome, attesa))

        def dopo():
            th.join(20.0)
            if th.is_alive():
                stato['tardi'] = True
                _log('%s | analisi ancora non pronta dopo 20 s: effetti lasciati come sono' % nome)
            elif stato['fatto']:
                _log('%s | effetti regolati a brano partito (%.1f s)' % (nome, time.time() - t0))
        threading.Thread(target=dopo, daemon=True, name='regia242dopo').start()
    elif stato['fatto']:
        _log('%s | regolato PRIMA del play (%.2f s)' % (nome, time.time() - t0))


_LIBRERIE = []


def _prepara_scaletta():
    """I brani in scaletta si analizzano mentre aspettano: al play la regolazione e' gia' pronta."""
    time.sleep(20)
    while True:
        try:
            for lib in list(_LIBRERIE):
                for r in list(getattr(lib, 'righe', None) or ()):
                    p = r.get('path') if isinstance(r, dict) else None
                    if not p or '://' in str(p) or os.path.splitext(str(p))[1].lower() not in _EST:
                        continue
                    k = _chiave(p)
                    if not k:
                        continue
                    with _LOCK:
                        c = _db()
                        x = c.execute('SELECT lufs FROM effetti WHERE chiave=?', (k,)).fetchone()
                        c.close()
                    if x is None or x[0] is None:
                        if os.path.isfile(p):
                            _analisi(p)
                            time.sleep(1)
        except Exception as e:
            _log('scaletta: %s' % e)
        time.sleep(15)


def _al_brano(path, sistema=None):
    _STATO['ultimo_brano'] = (path, sistema)
    gen = _STATO['gen'] = _STATO['gen'] + 1
    if not auto_acceso():
        _log('%s | automatismo audio SPENTO (bottone AUTO)' % os.path.basename(str(path)))
        return

    def lavora():
        try:
            time.sleep(0.5)
            if _STATO['gen'] != gen:
                return                       # nel frattempo e' partito un altro brano
            ip = _ip_mixer()
            if not ip:
                _log('mixer non trovato: niente regia effetti')
                return
            a = _analisi(path)
            if not a or _STATO['gen'] != gen:
                return
            if not auto_acceso():
                _log('%s | AUTO spento mentre analizzavo: non tocco niente' % os.path.basename(str(path)))
                return
            a = dict(a, pianobar=pb_acceso())
            sc = brano(ip, a, log=lambda t: _log('%s | %s' % (os.path.basename(path), t)))
            _per_gli_effetti(path, a, sc)
        except Exception as e:
            _log('errore: %s' % e)
    threading.Thread(target=lavora, daemon=True, name='regia242').start()


# ------------------------------------------------------------------ volume automatico dei microfoni
# [24-10] VERIFICATO sul ferro: i livelli /meters/1 dei canali sono PRIMA del fader (ch15 -30 dB, fader
# -21, Main -50). Quindi il contributo di una voce = livello + fader, e quello della base idem.
# Si tiene l'equilibrio voce/base che usa l'utente (imparato), la voce segue la base del brano;
# duetto/gruppo: ogni voce attiva scende di 10*log10(N) cosi' la somma resta come una voce sola.
_AGC = {'margine': None, 'imparo': [], 'fader': {}, 'messo': {}, 'partenza': {}, 'canali': None, 't_canali': 0}


def _suona():
    try:
        import json
        d = os.path.join(os.environ.get('LOCALAPPDATA') or os.path.expanduser('~'), 'KaraDom', 'studio_bridge.json')
        j = json.load(open(d, encoding='utf-8'))
        return bool(j.get('playing')) and time.time() - float(j.get('ts', 0)) < 3
    except Exception:
        return False


MARGINE_VOCE = 2.0     # [v17] utente 01-11: "col microfono devi stare APPENA SOPRA la base"
BASE_TETTO = -5.0      # [v17] "la base non deve andare oltre -5 salvo che non la sposto io"
BASE_PAVIMENTO = -10.0  # [v24] utente 07-11: "a -25 -30 e' oggettivo, dovrebbe stare almeno a -10"
# [v25] utente 07-11: "deve adeguare dal -10 in su e in giu', al massimo a 0 o -20"
BASE_CENTRO, BASE_MIN, BASE_MAX = -10.0, -20.0, 0.0
BASE_SU_INIZIO = 2.0   # [v21] utente 07-11: "non dovevi alzare molto il volume della base"
BASE_SU_BRANO = 1.5
BASE_GIU_BRANO = 3.0
MIC_SU = 3.0
MIC_SECONDI = 20.0     # [v23] il microfono si sistema solo nei primi 20 s in cui quella voce canta
MIC_GIU = 6.0
# [v28] meter: livello della base DOPO il fader (picco del canale prima del fader + fader). Oltre METER_SOGLIA
# il fader scende subito fino a METER_FERMA = appena sotto la soglia; salendo non la supera mai.
METER_SOGLIA = -1.0
METER_FERMA = -2.0


def _picco_brano(path, nuovo=None):
    """Picco della base (prima del fader) visto l'ultima volta che questo brano e' suonato; con nuovo lo aggiorna."""
    k = _chiave(path) if path else None
    if not k:
        return None
    try:
        with _LOCK:
            c = _db()
            c.execute('CREATE TABLE IF NOT EXISTS picchi (chiave TEXT PRIMARY KEY, db REAL)')
            r = c.execute('SELECT db FROM picchi WHERE chiave=?', (k,)).fetchone()
            if nuovo is not None and (r is None or nuovo > r[0] + 0.05):
                c.execute('INSERT OR REPLACE INTO picchi VALUES (?,?)', (k, float(nuovo)))
                c.commit()
                r = (float(nuovo),)
            c.close()
        return r[0] if r else None
    except Exception as e:
        _log('picco brano: %s' % e)
        return None


# [v30] utente 08-11: "giusto miscuglio tra voce e musica per il pubblico e per me in cuffia la giusta armonia".
# CUFFIA = bus chiamati "IEM..." (IEM L / IEM R): voce CUFFIA_VOCE dB sopra la musica, effetti (ritorno USB /rtn/aux)
# CUFFIA_EFFETTI dB sotto la voce, MISURATI sui meter mentre canti (non copiati dai fader). La sala non si tocca mai.
CUFFIA_VOCE = 10.0     # misurato 08-11 col mix che va bene all'utente: voce +10..+15 sulla musica in cuffia
CUFFIA_EFFETTI = -20.0     # [v32] utente 08-11 "troppi effetti" -> da -14 a -20
CUFFIA_PASSO = 0.5      # dB ogni 2 s: nessun salto udibile


def _cuffia_passo(ip, mic, base, liv, adesso):
    from collections import deque
    C = _AGC.setdefault('cuf', {'q': deque(), 't': 0.0, 'bus': None, 't_bus': 0.0, 'scritti': {}, 'mano': set()})
    canto = {ch: liv[ch - 1] for ch in mic}
    chi = max(canto, key=canto.get) if canto else None
    C['q'].append((adesso, chi, canto.get(chi, -128.0), max(liv[ch - 1] for ch in base), max(liv[16], liv[17])))
    while C['q'] and adesso - C['q'][0][0] > 4.0:
        C['q'].popleft()
    if adesso - C['t'] < 2.0:
        return
    C['t'] = adesso
    utili = [x for x in C['q'] if x[2] > -60 and x[3] > -60]
    if len(utili) < 10:
        return                                   # serve voce E musica insieme per misurare l'equilibrio
    conta = {}
    for x in utili:
        conta[x[1]] = conta.get(x[1], 0) + 1
    ch = max(conta, key=conta.get)
    righe = [x for x in utili if x[1] == ch]
    med = lambda k: sorted(x[k] for x in righe)[len(righe) // 2]
    V, B, X = med(2), med(3), med(4)
    m = Mixer(ip)
    try:
        if C['bus'] is None or adesso - C['t_bus'] > 30:
            C['t_bus'] = adesso
            C['bus'] = [b for b in range(1, 7) if str(m.get('/bus/%d/config/name' % b) or '').strip().lower().startswith('iem')]
        if not C['bus']:
            return
        b0 = C['bus'][0]
        def leggi(a):
            v = m.get(a)
            if v is None:
                return None
            v = db_fader(v)
            s0 = C['scritti'].get(a)
            if s0 is not None and abs(v - s0) > 1.0 and a not in C['mano']:
                C['mano'].add(a)
                _log('cuffia: %s spostato a mano (%+.1f): lo lascio dove lo hai messo' % (a, v))
            return v
        def scrivi(radice, nuovo):
            for b in C['bus']:
                a = '%s/mix/%02d/level' % (radice, b)
                if a in C['mano']:
                    continue
                ora = m.get(a)
                ora = db_fader(ora) if ora is not None else nuovo
                dest = ora + (nuovo - vecchio[radice])     # stesso spostamento su IEM L e IEM R
                m.set(a, float(n_fader(dest)))
                C['scritti'][a] = dest
        sv = leggi('/ch/%02d/mix/%02d/level' % (ch, b0))
        sb = leggi('/ch/%02d/mix/%02d/level' % (base[0], b0))
        sf = leggi('/rtn/aux/mix/%02d/level' % b0)
        if sv is None or sb is None:
            return
        C.setdefault('base_inizio', sb)
        vecchio = {'/ch/%02d' % ch: sv, '/ch/%02d' % base[0]: sb, '/rtn/aux': sf}
        err = (V + sv) - (B + sb) - CUFFIA_VOCE
        cambi = []
        if err < -1.0:                           # voce troppo bassa: prima la voce (max +10), poi la musica giu'
            if sv < 9.9 and '/ch/%02d/mix/%02d/level' % (ch, b0) not in C['mano']:
                nv = min(10.0, sv + min(CUFFIA_PASSO, -err)); scrivi('/ch/%02d' % ch, nv); cambi.append('voce %+.1f' % nv); sv = nv
            elif sb > -40:
                nb = sb - min(CUFFIA_PASSO, -err)
                for c in base:
                    vecchio['/ch/%02d' % c] = leggi('/ch/%02d/mix/%02d/level' % (c, b0)) or nb
                    scrivi('/ch/%02d' % c, vecchio['/ch/%02d' % c] - min(CUFFIA_PASSO, -err))
                cambi.append('musica %+.1f' % nb)
        elif err > 1.0:                          # voce troppo alta: prima la musica torna su, poi la voce giu'
            if sb < C['base_inizio'] - 0.1:
                for c in base:
                    vecchio['/ch/%02d' % c] = leggi('/ch/%02d/mix/%02d/level' % (c, b0)) or sb
                    scrivi('/ch/%02d' % c, vecchio['/ch/%02d' % c] + min(CUFFIA_PASSO, err))
                cambi.append('musica %+.1f' % (sb + min(CUFFIA_PASSO, err)))
            elif '/ch/%02d/mix/%02d/level' % (ch, b0) not in C['mano']:
                nv = sv - min(CUFFIA_PASSO, err); scrivi('/ch/%02d' % ch, nv); cambi.append('voce %+.1f' % nv); sv = nv
        if sf is not None and X > -70:           # effetti sotto la voce, misurati
            ef = (X + sf) - (V + sv) - CUFFIA_EFFETTI
            if abs(ef) > 1.0 and '/rtn/aux/mix/%02d/level' % b0 not in C['mano']:
                nf = max(-40.0, min(10.0, sf - max(-CUFFIA_PASSO, min(CUFFIA_PASSO, ef))))
                scrivi('/rtn/aux', nf); cambi.append('effetti %+.1f' % nf)
        if cambi:
            _log('cuffia: voce %+.1f sulla musica (obiettivo %+.0f), effetti %+.1f sotto la voce -> %s'
                 % (err + CUFFIA_VOCE, CUFFIA_VOCE, (X + (sf or -90)) - (V + sv), ', '.join(cambi)))
    finally:
        m.chiudi()


# [v30] utente 08-11: "in ogni caso devi stare sempre sotto soglia, riguardo i meter". Indici /meters/1 dell'XR18
# VERIFICATI sul ferro (cuffie su LRAFL = LR identico): 0-15 canali pre-fader, 16-17 aux, 18-25 ritorni FX,
# 26-31 bus 1-6, 32-35 mandate FX, 36-37 Main LR, 38-39 cuffie/monitor.
# [v31] utente 08-11: "la prima preoccupazione deve essere quella di non innescare". GIRO di ogni microfono verso le
# casse = gain + fader + master LR. Tetto per microfono (regia.db agc 'larsen_NN'): la regia NON alza mai il fader
# della voce oltre tetto - gain - master. Mic Dom: 29,5 (08-11, mattina: gain 21 fader +8,5 master 0, non innescava;
# alle 14:45 a 44,6 innescava). Microfono mai visto: tetto = il suo giro di quando la regia lo trova.
def _larsen(ch, v=None):
    with _LOCK:
        c = _db()
        c.execute('CREATE TABLE IF NOT EXISTS agc (chiave TEXT PRIMARY KEY, valore REAL)')
        if v is None:
            r = c.execute("SELECT valore FROM agc WHERE chiave=?", ('larsen_%02d' % ch,)).fetchone()
            c.close()
            return r[0] if r else None
        c.execute('INSERT OR REPLACE INTO agc VALUES (?,?)', ('larsen_%02d' % ch, float(v)))
        c.commit()
        c.close()


def _aggiorna_tetti_larsen(m, mic):
    t = _AGC.setdefault('tetto', {})
    try:
        master = db_fader(m.get('/lr/mix/fader'))
        for ch in mic:
            src = m.get('/ch/%02d/config/insrc' % ch)
            g = m.get('/headamp/%02d/gain' % (int(src) + 1)) if src is not None and int(src) < 16 else None
            f = _AGC['fader'].get(ch)
            if g is None or f is None:
                continue
            gain = float(g) * 72.0 - 12.0
            giro = _larsen(ch)
            if giro is None:
                giro = gain + f + master
                _larsen(ch, giro)
                _log('anti-innesco: microfono %d, giro verso le casse %.1f dB preso come tetto' % (ch, giro))
            t[ch] = giro - gain - master
    except Exception as e:
        _log('tetto larsen: %s' % e)


def _sempre_sotto_soglia(ip, mic, base, liv, adesso):
    from collections import deque
    S = _AGC.setdefault('soglia', {'q': deque(), 't': 0.0, 'bus': None, 't_bus': 0.0})
    S['q'].append((adesso, liv))
    while S['q'] and adesso - S['q'][0][0] > 0.6:
        S['q'].popleft()
    if adesso - S['t'] < 0.3:
        return
    pk = [max(x[1][i] for x in S['q']) for i in range(len(liv))]
    m = None
    try:
        # 1) SALA (Main LR): giu' insieme base e microfoni della regia (l'equilibrio resta)
        lr = max(pk[36], pk[37])
        if lr > METER_SOGLIA:
            S['t'] = adesso
            giu = lr - METER_FERMA
            m = m or Mixer(ip)
            letti = {c: m.get('/ch/%02d/mix/fader' % c) for c in list(base) + list(mic)}
            for c, v in letti.items():
                if v is None:
                    continue
                if c in base and c != base[0] and c - 1 in base:
                    continue                           # 15-16 in link: basta scrivere il primo
                nuovo = db_fader(v) - giu
                _fader(m, '/ch/%02d' % c, nuovo, db_fader(v))
                _AGC['fader'][c] = nuovo
            _log('meter SALA %.1f oltre la soglia (%.0f): base e voci GIU di %.1f dB insieme' % (lr, METER_SOGLIA, giu))
        # 2) CUFFIE (bus IEM): giu' insieme tutte le mandate verso quel bus
        if S['bus'] is None or adesso - S['t_bus'] > 30:
            m = m or Mixer(ip)
            S['bus'] = [b for b in range(1, 7) if str(m.get('/bus/%d/config/name' % b) or '').strip().lower().startswith('iem')]
            S['t_bus'] = adesso
        # [v30] VERIFICATO sul ferro: i meter dei bus 26-31 sono PRIMA del fader del bus; l'uscita cuffie 38-39 e' DOPO
        # (fader IEM 0 -> +10: bus fermo a -27/-31, uscita cuffie -24,6 -> -16,7). Uscita oltre: giu' i fader dei bus IEM.
        usc = max(pk[38], pk[39])
        if S['bus'] and usc > METER_SOGLIA:
            S['t'] = adesso
            giu = usc - METER_FERMA
            m = m or Mixer(ip)
            for b in S['bus']:
                v = m.get('/bus/%d/mix/fader' % b)
                if v is not None:
                    m.set('/bus/%d/mix/fader' % b, float(n_fader(db_fader(v) - giu)))
            _log('meter USCITA CUFFIE %.1f oltre la soglia: fader IEM GIU di %.1f dB (armonia invariata)' % (usc, giu))
        for b in S['bus']:
            if pk[25 + b] > METER_SOGLIA:
                S['t'] = adesso
                giu = pk[25 + b] - METER_FERMA
                m = m or Mixer(ip)
                fatti = []
                for radice in ['/ch/%02d' % c for c in range(1, 17)] + ['/rtn/aux'] + ['/rtn/%d' % k for k in range(1, 5)]:
                    a = '%s/mix/%02d/level' % (radice, b)
                    v = m.get(a)
                    if v is None or db_fader(v) <= -85:
                        continue
                    if radice in ('/ch/16', '/ch/12', '/ch/10') and m.get('/config/chlink/%d-%d' % (int(radice[-2:]) - 1, int(radice[-2:]))) == 1:
                        continue                       # canale in link col precedente: si muove con lui
                    m.set(a, float(n_fader(db_fader(v) - giu)))
                    C = _AGC.get('cuf')
                    if C is not None:
                        C['scritti'][a] = db_fader(v) - giu
                    fatti.append(radice)
                _log('meter CUFFIA bus %d %.1f oltre la soglia: tutto GIU di %.1f dB (%s)' % (b, pk[25 + b], giu, ', '.join(fatti)))
        # 3) VOCI: dopo il fader mai oltre la soglia
        for c in mic:
            f = _AGC['fader'].get(c)
            if f is not None and pk[c - 1] > -60 and pk[c - 1] + f > METER_SOGLIA:
                S['t'] = adesso
                m = m or Mixer(ip)
                nuovo = METER_FERMA - pk[c - 1]
                _fader(m, '/ch/%02d' % c, nuovo, f)
                _AGC['fader'][c] = nuovo
                _log('meter VOCE %d %.1f oltre la soglia: fader %+.1f -> %+.1f' % (c, pk[c - 1] + f, f, nuovo))
    finally:
        if m is not None:
            m.chiudi()


def _tetto_meter(ip, base, liv, adesso):
    """Durante il brano: se il meter della base va oltre la soglia, il fader scende fino a stare appena sotto."""
    from collections import deque
    q = _AGC.setdefault('meter', deque())
    q.append((adesso, max(liv[ch - 1] for ch in base)))
    while q and adesso - q[0][0] > 1.0:
        q.popleft()
    picco = max(v for _, v in q)
    if picco < -60:
        return
    if picco > _AGC.get('picco_brano', -200.0) + 0.05:
        _AGC['picco_brano'] = picco
        if adesso - _AGC.get('t_picco_salvato', 0) > 2:
            _AGC['t_picco_salvato'] = adesso
            ub = _STATO.get('ultimo_brano')
            if ub:
                _picco_brano(ub[0], picco)
    f = _AGC['fader'].get(base[0])
    if f is None or picco + f <= METER_SOGLIA or adesso - _AGC.get('t_meter', 0) < 0.3:
        return
    _AGC['t_meter'] = adesso
    m = Mixer(ip)
    try:
        letti = {ch: m.get('/ch/%02d/mix/fader' % ch) for ch in base}
        if any(v is not None and _a_mano('/ch/%02d' % ch, db_fader(v)) for ch, v in letti.items()):
            if not _AGC.get('mano_meter'):
                _AGC['mano_meter'] = True
                _log('meter base oltre la soglia ma il fader lo hai messo tu a mano: non lo tocco')
            return
        nuovo = METER_FERMA - picco
        for ch, v in letti.items():
            _fader(m, '/ch/%02d' % ch, nuovo, db_fader(v) if v is not None else None)
            _AGC['fader'][ch] = nuovo
        _AGC['base_messo'] = _AGC['base_inizio'] = nuovo
        _log('meter base %.1f dB oltre la soglia (%.0f): fader base %+.1f -> %+.1f, appena sotto (%.0f)'
             % (picco + f, METER_SOGLIA, f, nuovo, METER_FERMA))
    finally:
        m.chiudi()


def _margine_salvato(v=None):
    with _LOCK:
        c = _db()
        c.execute('CREATE TABLE IF NOT EXISTS agc (chiave TEXT PRIMARY KEY, valore REAL)')
        if v is None:
            r = c.execute("SELECT valore FROM agc WHERE chiave='margine_v17'").fetchone()
            c.close()
            return r[0] if r else MARGINE_VOCE
        c.execute("INSERT OR REPLACE INTO agc VALUES ('margine_v17', ?)", (float(v),))
        c.commit()
        c.close()


def _mic_base(ch, v=None):
    """La posizione del fader del microfono scelta dall'utente (i limiti -8/+3 valgono da QUI, sempre).
    [24-10] prima la 'partenza' si rifaceva a ogni brano e i limiti si sommavano: mic1 +7 dB."""
    with _LOCK:
        c = _db()
        c.execute('CREATE TABLE IF NOT EXISTS agc (chiave TEXT PRIMARY KEY, valore REAL)')
        k = 'mic%02d' % ch
        if v is None:
            r = c.execute('SELECT valore FROM agc WHERE chiave=?', (k,)).fetchone()
            c.close()
            return r[0] if r else None
        c.execute('INSERT OR REPLACE INTO agc VALUES (?, ?)', (k, float(v)))
        c.commit()
        c.close()


# [24-10 v11] GUADAGNO automatico dei microfoni. Utente: "non si autoregola". Col gain a +20 dB il canto
# leggero arrivava a -52 dB: sotto la soglia del fader (-50) la regia non lo vedeva, e il fader recupera 3 dB.
# Ora, mentre si canta, i picchi di ogni microfono si portano fra -18 e -10 dB col GUADAGNO (headamp), 1 dB
# per passo; il guadagno trovato si ricorda (tabella agc, 'gain_NN') e si riparte da li'.
GAIN_MAX = 45.0
GAIN_MIN = 0.0


def _gain_salvato(ch, v=None):
    with _LOCK:
        c = _db()
        c.execute('CREATE TABLE IF NOT EXISTS agc (chiave TEXT PRIMARY KEY, valore REAL)')
        k = 'gain_%02d' % ch
        if v is None:
            r = c.execute('SELECT valore FROM agc WHERE chiave=?', (k,)).fetchone()
            c.close()
            return r[0] if r else None
        c.execute('INSERT OR REPLACE INTO agc VALUES (?, ?)', (k, float(v)))
        c.commit()
        c.close()


def _headamp(m, ch):
    src = m.get('/ch/%02d/config/insrc' % ch)
    return '/headamp/%02d/gain' % ((int(src) if src is not None else ch - 1) + 1)


def _gain_passo(m, picchi):
    """picchi: {canale: picco degli ultimi 3 s di canto (dB)}."""
    for ch, pk in picchi.items():
        a = _headamp(m, ch)
        n = m.get(a)
        if n is None:
            continue
        g = float(n) * 72.0 - 12.0
        if pk < -18.0 and g < GAIN_MAX:
            nuovo = min(GAIN_MAX, g + min(3.0, (-14.0 - pk) / 2.0))
        elif pk > -10.0 and g > GAIN_MIN:
            nuovo = max(GAIN_MIN, g - min(3.0, (pk + 14.0) / 2.0))
        else:
            continue
        nuovo = round(nuovo * 2) / 2.0
        if abs(nuovo - g) < 0.5:
            continue
        m.set(a, float((nuovo + 12.0) / 72.0))
        _gain_salvato(ch, nuovo)
        _log('microfono %d: picchi %.0f dB -> guadagno %+.1f -> %+.1f dB' % (ch, pk, g, nuovo))


# [24-10 v11] anche la BASE si regola sul livello VERO che arriva al mixer (prima: un fader deciso a inizio
# brano dal file, senza sapere quanto forte la manda KaraDom). Obiettivo: la base nel mix (livello + fader)
# a BASE_OBIETTIVO di media; se l'utente sposta il fader a mano, l'obiettivo si sposta con lui e si ricorda.
BASE_OBIETTIVO = -27.0      # [24-10] a -20 "si alza anche troppo"


def _base_obiettivo(v=None):
    with _LOCK:
        c = _db()
        c.execute('CREATE TABLE IF NOT EXISTS agc (chiave TEXT PRIMARY KEY, valore REAL)')
        if v is None:
            r = c.execute("SELECT valore FROM agc WHERE chiave='base_obiettivo'").fetchone()
            c.close()
            return r[0] if r else BASE_OBIETTIVO
        c.execute("INSERT OR REPLACE INTO agc VALUES ('base_obiettivo', ?)", (float(v),))
        c.commit()
        c.close()


def _base_passo(m, base, livello_pre):
    """livello_pre: media degli ultimi 3 s della base PRIMA del fader (dB)."""
    if livello_pre < -60:
        return
    ch0 = base[0]
    ora_n = m.get('/ch/%02d/mix/fader' % ch0)
    if ora_n is None:
        return
    ora = db_fader(ora_n)
    messo = _AGC.setdefault('base_messo', None)
    obiettivo = _AGC.get('base_obiettivo')
    if obiettivo is None:
        obiettivo = _AGC['base_obiettivo'] = _base_obiettivo()
    mano = _a_mano('/ch/%02d' % ch0, ora)                     # [v21] diverso da quello scritto dalla regia
    if mano:                                                   # spostato a mano: e' il suo gusto
        obiettivo = _AGC['base_obiettivo'] = obiettivo + (ora - _SCRITTI['/ch/%02d' % ch0])
        _base_obiettivo(obiettivo)
        _log('base spostata a mano a %.1f dB: la tengo come tua' % ora)
        _AGC['base_mano'] = ora                                # [v17] la posizione scelta da lui
        for ch in base:
            _SCRITTI['/ch/%02d' % ch] = ora
    if _AGC.get('base_inizio') is None or mano:
        _AGC['base_inizio'] = ora
    bi = _AGC['base_inizio']
    tetto = max(BASE_TETTO, _AGC.get('base_mano', -100.0))
    voluto = min(tetto, max(bi - BASE_GIU_BRANO, min(bi + BASE_SU_BRANO, max(-30.0, min(6.0, obiettivo - livello_pre)))))
    if abs(voluto - ora) < 0.75:
        _AGC['base_messo'] = ora
        return
    nuovo = ora + max(-0.25, min(0.25, voluto - ora))
    for ch in base:
        _fader(m, '/ch/%02d' % ch, nuovo, ora)
        _AGC['fader'][ch] = nuovo
    _AGC['base_messo'] = nuovo


def _agc_inizio_brano():
    _AGC['canto'] = {}
    _AGC['base_inizio'] = None
    _AGC['base_messo'] = None          # il fader della base messo a inizio brano non e' una mossa a mano
    _AGC['messo'] = {}
    _AGC['t_canali'] = 0
    _AGC['meter'] = None
    _AGC.pop('meter', None)
    _AGC['picco_brano'] = -200.0
    if _AGC.get('cuf'):
        _AGC['cuf']['mano'] = set()             # a ogni brano si riparte (le tue mosse restano dove sono)
        _AGC['cuf']['scritti'] = {}
    _AGC['mano_meter'] = False


def _ripulisci_v21():
    try:
        with _LOCK:
            c = _db()
            c.execute('CREATE TABLE IF NOT EXISTS agc (chiave TEXT PRIMARY KEY, valore REAL)')
            if not c.execute("SELECT 1 FROM agc WHERE chiave='pulito_v25'").fetchone():
                c.execute('CREATE TABLE IF NOT EXISTS base (canale INTEGER PRIMARY KEY, db REAL)')
                c.execute('DELETE FROM base')
                c.execute("INSERT OR REPLACE INTO agc VALUES ('pulito_v25', 1)")
                c.commit()
                _log('v21: misure della base imparate prima cancellate (si riparte dai fader come sono)')
            c.close()
    except Exception as e:
        _log('v21 pulizia: %s' % e)


def _agc_giro():
    import struct
    _ripulisci_v21()
    from collections import deque
    storia = {}
    base_storia = deque()
    s = None
    ultimo_abbonamento = 0.0
    ultimo_passo = 0.0
    ultimo_gain = 0.0
    while True:
        try:
            if str(_config('regia_agc', '1')).strip() in ('0', 'no', 'off') or not _suona() or not auto_acceso():
                time.sleep(0.5)
                continue
            ip = _ip_mixer()
            if not ip:
                time.sleep(2)
                continue
            if s is None:
                s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
                try:
                    s.ioctl(socket.SIO_UDP_CONNRESET, False)
                except Exception:
                    pass
                s.settimeout(0.3)
            adesso = time.time()
            if adesso - ultimo_abbonamento > 8:
                s.sendto(_osc('/meters', '/meters/1'), (ip, PORTA))
                ultimo_abbonamento = adesso
            if _AGC['canali'] is None or adesso - _AGC['t_canali'] > 30:
                m = Mixer(ip)
                try:
                    _AGC['canali'] = (microfoni(m), canali_base(m))
                    for ch in _AGC['canali'][0] + _AGC['canali'][1]:
                        v = m.get('/ch/%02d/mix/fader' % ch)
                        if v is not None:
                            _AGC['fader'][ch] = db_fader(v)
                    _aggiorna_tetti_larsen(m, _AGC['canali'][0])
                finally:
                    m.chiudi()
                _AGC['t_canali'] = adesso
                if _AGC['margine'] is None:
                    _AGC['margine'] = MARGINE_VOCE          # [v18] sempre +2 dB, mai imparato
            try:
                d = s.recv(65535)
            except socket.timeout:
                continue
            if not d.startswith(_s('/meters/1')):
                continue
            j = d.index(b',b') + 4
            n = struct.unpack('>i', d[j:j + 4])[0]
            blob = d[j + 4:j + 4 + n]
            k = struct.unpack('<i', blob[:4])[0]
            liv = [x / 256.0 for x in struct.unpack('<%dh' % k, blob[4:4 + 2 * k])]
            mic, base = _AGC['canali']
            if base:
                _tetto_meter(ip, base, liv, adesso)        # [v28] fermarsi appena sotto la soglia del meter
            try:
                _sempre_sotto_soglia(ip, mic or [], base or [], liv, adesso)   # [v30] tutti i meter sotto soglia
            except Exception as e:
                _log('soglia: %s' % e)
            if mic and base:
                try:
                    _cuffia_passo(ip, mic, base, liv, adesso)   # [v30] armonia in cuffia (IEM), sala intatta
                except Exception as e:
                    _log('cuffia: %s' % e)
            if not mic or not base:
                continue
            for ch in mic:
                q = storia.setdefault(ch, deque())
                q.append((adesso, liv[ch - 1]))
                while q and adesso - q[0][0] > 3:
                    q.popleft()
            b_lv = max(liv[ch - 1] for ch in base) + _AGC['fader'].get(base[0], -90)
            base_storia.append((adesso, b_lv))
            while base_storia and adesso - base_storia[0][0] > 3:
                base_storia.popleft()
            if adesso - ultimo_gain > 2.0:
                ultimo_gain = adesso
                picchi = {}
                for ch in mic:
                    canto = [v for _, v in storia[ch] if v > -65]
                    if len(canto) >= 10:
                        picchi[ch] = max(canto)
                if picchi and False:       # [v15] utente 01-11: "non toccare i gain" -> guadagno mai cambiato
                    mg = Mixer(ip)
                    try:
                        _gain_passo(mg, picchi)
                    finally:
                        mg.chiudi()
            if adesso - ultimo_passo < 0.5:
                continue
            ultimo_passo = adesso
            cb = sum(v for _, v in base_storia) / len(base_storia)
            if cb < -70:
                continue                                   # base ferma o muta: niente da seguire
            # [v23] la base NON si muove durante il brano: e' gia' stata messa prima del play
            medie = {}
            for ch in mic:
                canta = [v for _, v in storia[ch] if v > -60]
                if len(canta) >= 6:
                    medie[ch] = sum(canta) / len(canta)
            if not medie:
                continue
            forte = max(medie.values())
            attivi = {ch: v for ch, v in medie.items() if v >= forte - 12}
            nvoci = len(attivi)
            m = Mixer(ip)
            try:
                # l'utente ha spostato un fader a mano? quello e' il suo gusto: si sposta l'equilibrio
                for ch in attivi:
                    if ch in _AGC['messo']:
                        ora = m.get('/ch/%02d/mix/fader' % ch)
                        if ora is not None and _a_mano('/ch/%02d' % ch, db_fader(ora)):
                            delta = db_fader(ora) - _AGC['messo'][ch]
                            # [v18] utente: la voce sta APPENA SOPRA la base "a prescindere": la mossa a mano
                            # NON cambia l'equilibrio (+2 dB), sposta solo il centro dei +-6 dB
                            _AGC['fader'][ch] = db_fader(ora)
                            _AGC['partenza'][ch] = db_fader(ora)
                            _mic_base(ch, db_fader(ora))
                            _AGC['messo'][ch] = db_fader(ora)
                            _SCRITTI['/ch/%02d' % ch] = db_fader(ora)
                            _log('microfono %d spostato a mano di %+.1f dB: la voce torna appena sopra la base (%+.1f dB)'
                                 % (ch, delta, MARGINE_VOCE))
                # la prima volta: si impara l'equilibrio che usa l'utente
                if _AGC['margine'] is None:
                    for ch, v in attivi.items():
                        _AGC['imparo'].append(v + _AGC['fader'].get(ch, 0) + 10 * math.log10(nvoci) - cb)
                    if len(_AGC['imparo']) >= 20:
                        _AGC['margine'] = sorted(_AGC['imparo'])[len(_AGC['imparo']) // 2]
                        _margine_salvato(_AGC['margine'])
                        _log('equilibrio voce/base imparato: voce %+.1f dB sopra la base' % _AGC['margine'])
                    continue
                obiettivo = cb + _AGC['margine'] - 10 * math.log10(nvoci) + (3.0 if pb_acceso() else 0.0)
                for ch, v in attivi.items():
                    ora = _AGC['fader'].get(ch)
                    if ora is None:
                        continue
                    canto = _AGC.setdefault('canto', {})
                    canto[ch] = canto.get(ch, 0.0) + 0.5
                    if canto[ch] > MIC_SECONDI:
                        continue                         # [v23] dopo i primi 20 s di canto il microfono sta fermo
                    if ch not in _AGC['partenza']:
                        mb = _mic_base(ch)
                        if mb is None:
                            mb = ora
                            _mic_base(ch, mb)
                        _AGC['partenza'][ch] = mb
                    part = _AGC['partenza'][ch]
                    voluto = max(part - MIC_GIU, min(part + MIC_SU, obiettivo - v))    # [v21] alza al massimo +3
                    tl = _AGC.get('tetto', {}).get(ch)
                    if tl is not None and voluto > tl:
                        voluto = tl                      # [v31] prima di tutto NON innescare
                    if abs(voluto - ora) < 0.75:
                        continue
                    nuovo = ora + max(-0.25, min(0.25, voluto - ora))
                    _fader(m, '/ch/%02d' % ch, nuovo, ora)
                    _AGC['fader'][ch] = nuovo
                    _AGC['messo'][ch] = nuovo
            finally:
                m.chiudi()
        except Exception as e:
            if str(e) != _STATO.get('agc_err'):
                _STATO['agc_err'] = str(e)
                _log('agc: %s (non lo ripeto)' % e)
            if '10054' in str(e):
                try:
                    s.close()
                except Exception:
                    pass
                s = None
                _STATO['t'] = 0
                ultimo_abbonamento = 0.0
            time.sleep(1)


def apply():
    if not _titolare():
        return False
    if str(_config('patch_242', '1')).strip() in ('0', 'no', 'off'):
        _log('spenta (patch_242=0)')
        return False
    try:
        import moduli.system as ms
    except Exception as e:
        _log('moduli: %s' % e)
        return False
    S = ms.KaraokeMonitorSystem
    if getattr(S, '_ver242', None) == _VER:
        return True
    load0 = getattr(S, '_o242_load', None) or S.load_file
    S._o242_load = load0

    def load_file(self, *a, **k):
        try:
            a = list(a)
            path0 = a[0] if a else k.get('file_path')
            solo = k.get('solo_audio', a[2] if len(a) > 2 else False)
            if path0 and pb_acceso() and not solo and not getattr(self, '_bu_carica_sottofondo', False):
                ton = k.get('tonalita', a[1] if len(a) > 1 else 0) or 0
                _pb_rich = int(ton)
                if int(ton) == 0:
                    ton = pb_semitoni(path0)
                elif not (self.__dict__.get('_pb242') and int(ton) == self.__dict__['_pb242'][2]):
                    _pb_ricordato(path0, int(ton))           # tono scelto dall'utente in scaletta
                if 'tonalita' in k or len(a) < 2:
                    k['tonalita'] = int(ton)
                else:
                    a[1] = int(ton)
                _log('%s | piano bar: tono %+d' % (os.path.basename(str(path0)), int(ton)))
                self.__dict__['_pb242'] = (os.path.normcase(os.path.normpath(str(path0))), _pb_rich, int(ton))
        except Exception as e:
            _log('piano bar tono: %s' % e)
        self.__dict__['_regia242_fatta'] = False
        self.__dict__['_pb242_finito'] = False
        self.__dict__['_lufs242'] = None
        path_prima = None
        try:
            a2 = list(a)
            path_prima = a2[0] if a2 else k.get('file_path')
            if (path_prima and not getattr(self, '_bu_carica_sottofondo', False) and not k.get('solo_audio')
                    and '://' not in str(path_prima) and os.path.splitext(str(path_prima))[1].lower() in _EST
                    and os.path.isfile(str(path_prima))):
                _prima_del_play(str(path_prima), self)
        except Exception as e:
            _log('prima del play: %s' % e)
        r = load0(self, *a, **k)
        try:
            path = getattr(self, '_original_file', None) or getattr(self, 'current_file', None) or path_prima
            if path:
                _STATO['ultimo_brano'] = (str(path), self)
                _STATO['gen'] = _STATO['gen'] + 1
        except Exception as e:
            _log('load: %s' % e)
        return r

    S.load_file = load_file
    pitch0 = getattr(S, '_o242_pitch', None) or S.set_pitch
    S._o242_pitch = pitch0

    def set_pitch(self, semitoni):
        r = pitch0(self, semitoni)
        try:
            cur = _STATO.get('ultimo_brano')
            # v35: solo una scelta VERA (brano in corso, non dentro play/stop): il campo Ton rimesso a 0 a fine brano
            # non e' una scelta dell'utente
            if (pb_acceso() and cur and getattr(self, 'is_playing', False)
                    and not self.__dict__.get('_pb242_zitto') and not self.__dict__.get('_pb242_finito')):
                _pb_ricordato(cur[0], int(semitoni))         # in piano bar il tono scelto resta per il brano
        except Exception:
            pass
        return r
    S.set_pitch = set_pitch

    # v35: play(tonalita del campo Ton) non deve cancellare il tono del piano bar deciso nel load_file
    play0 = getattr(S, '_o242_play', None) or S.play
    S._o242_play = play0

    def play(self, tonalita=None, *a, **k):
        pb = self.__dict__.get('_pb242')
        try:
            if (pb and pb_acceso() and tonalita is not None and int(tonalita) == pb[1]
                    and os.path.normcase(os.path.normpath(str(getattr(self, '_original_file', None)
                                                           or getattr(self, 'current_file', '') or ''))) == pb[0] and not getattr(self, 'is_paused', False)):
                tonalita = pb[2]
                _log('%s | piano bar: tono %+d al play' % (os.path.basename(pb[0]), int(tonalita)))

                def campo(t=int(tonalita)):
                    try:
                        lib = getattr(self, 'libreria', None)
                        pv = getattr(lib, 'pitch_var', None)
                        if pv is not None and pv.get() != t:
                            pv.set(t)
                        ref = getattr(lib, 'pitch_label_ref', None)
                        if ref and ref.get('label'):
                            ref['label'].config(text=("0" if t == 0 else "%+d" % t))
                    except Exception:
                        pass
                root = getattr(self, 'root', None) or getattr(self, '_root', None)
                if root is not None:
                    root.after(0, campo)
        except Exception as e:
            _log('piano bar play: %s' % e)
        _z242 = self.__dict__.get('_pb242_zitto', False)
        self.__dict__['_pb242_zitto'] = True
        try:
            return play0(self, tonalita, *a, **k)
        finally:
            self.__dict__['_pb242_zitto'] = _z242
    S.play = play

    for nome in ('stop', 'fade_out'):
        o = getattr(S, '_o242_' + nome, None) or getattr(S, nome)
        setattr(S, '_o242_' + nome, o)

        def fz(self, *a, _o=o, **k):
            self.__dict__['_pb242_finito'] = True            # v38: dal fade/stop al prossimo brano niente si ricorda
            _z242 = self.__dict__.get('_pb242_zitto', False)
            self.__dict__['_pb242_zitto'] = True
            try:
                return _o(self, *a, **k)
            finally:
                self.__dict__['_pb242_zitto'] = _z242
        setattr(S, nome, fz)

    try:                                                   # v35: via gli zeri ricordati per sbaglio (una volta)
        with _LOCK:
            c = _db()
            c.execute('CREATE TABLE IF NOT EXISTS pianobar (brano TEXT PRIMARY KEY, semitoni INTEGER)')
            c.execute('CREATE TABLE IF NOT EXISTS pb_pulito_v35 (k TEXT PRIMARY KEY)')
            if not c.execute("SELECT 1 FROM pb_pulito_v35").fetchone():
                n = c.execute('DELETE FROM pianobar WHERE semitoni=0').rowcount
                c.execute("INSERT INTO pb_pulito_v35 VALUES ('si')")
                c.commit()
                _log('piano bar: tolti %d toni 0 ricordati per sbaglio' % n)
            c.close()
    except Exception as e:
        _log('piano bar pulizia: %s' % e)
    _pb_bottone()
    try:
        import moduli.libreria as ml
        L = getattr(ml, 'LibreriaSlider', None)
    except Exception:
        L = None
    if L is not None and not getattr(L, '_o242_init', None):
        init0 = L.__init__
        L._o242_init = init0

        def l_init(self, *a, **k):
            init0(self, *a, **k)
            _LIBRERIE.append(self)
        L.__init__ = l_init
    if L is not None and not getattr(L, '_o242_play_brano', None) and hasattr(L, 'play_brano'):
        pbr0 = L.play_brano
        L._o242_play_brano = pbr0

        def play_brano(self, *a, **k):
            sy = getattr(self, 'system', None)
            if sy is not None:
                _z242 = sy.__dict__.get('_pb242_zitto', False)
                sy.__dict__['_pb242_zitto'] = True          # il tono della riga rimesso dalla libreria non e' una scelta
            try:
                return pbr0(self, *a, **k)
            finally:
                try:
                    if sy is not None:
                        pb = sy.__dict__.get('_pb242')
                        file_ora = os.path.normcase(os.path.normpath(str(getattr(sy, '_original_file', None)
                                                                        or getattr(sy, 'current_file', '') or '')))
                        if (pb and pb_acceso() and file_ora == pb[0] and pb[2] != pb[1]
                                and int(getattr(sy, 'current_pitch', 0) or 0) != pb[2]):
                            sy.current_pitch = pb[2]
                            pitch0(sy, pb[2])
                            pv = getattr(self, 'pitch_var', None)
                            if pv is not None:
                                pv.set(pb[2])
                            ref = getattr(self, 'pitch_label_ref', None)
                            if ref and ref.get('label'):
                                ref['label'].config(text=("0" if pb[2] == 0 else "%+d" % pb[2]))
                            _log('%s | piano bar: tono %+d rimesso dopo la riga della scaletta'
                                 % (os.path.basename(pb[0]), pb[2]))
                except Exception as e:
                    _log('piano bar dopo la riga: %s' % e)
                finally:
                    if sy is not None:
                        sy.__dict__['_pb242_zitto'] = _z242
        L.play_brano = play_brano
    threading.Thread(target=_prepara_scaletta, daemon=True, name='regia242scaletta').start()
    S._ver242 = _VER
    _log('regia attiva (v%d): SOLO effetti ed EQ (riverberi, delay a tempo, effetto sulla voce, presenza); i volumi li fa il titolare' % _VER)
    return True


def revert():
    return False
