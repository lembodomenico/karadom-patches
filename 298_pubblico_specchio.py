# 298 - Monitor pubblico come Karaoke 5: UN solo lettore video, lo stesso fotogramma su tutti e due i monitor

_VER = 2
A_CALDO = True

# [05-12-2026] Utente: "non possiamo fare la stessa cosa [di Karaoke 5]?". Karaoke 5 (finestra TV, form TKar2):
# il video del monitor TV e' collegato allo STESSO lettore del principale (Player = AVPlayer1), orologio = audio.
# KaraDom 5.3.12 invece apriva per il pubblico un SECONDO lettore (vlc_player_pubblico) che decodificava di nuovo
# lo stesso file e lo rincorreva con salti di posizione: due decodifiche separate = pubblico sfasato/in ritardo
# e doppio lavoro per il processore.
# Ora (solo col KaraDom Engine): il "lettore del pubblico" e' uno SPECCHIO del principale: non apre il file,
# non decodifica, disegna nella finestra del pubblico l'ultimo fotogramma mostrato dal principale, con lo stesso
# orologio. play/pausa/salti/velocita' sul pubblico non servono piu' (segue il principale da se').
# Il testo karaoke ASS del pubblico, la luce e il riempimento restano del pubblico.
# Solo KaraDom 5.3.12. Spegnibile: patch_298=0 (si torna al secondo lettore).

import sys
import time


def _spenta():
    try:
        from moduli.database import Database
        return str(Database.get_config('patch_298', '1')).strip() in ('0', 'no', 'off')
    except Exception:
        return False


def _KE():
    return sys.modules.get('moduli.karadom_engine')


_CLASSE = {}


def _classe_specchio(KE):
    C = _CLASSE.get(id(KE))
    if C is not None:
        return C
    MP = KE.MediaPlayer
    State = KE.State

    class Specchio(MP):
        """Lettore del pubblico che NON decodifica: mostra il fotogramma del principale."""

        def __init__(self, instance, principale):
            MP.__init__(self, instance)
            self._principale = principale
            self._attivo = False

        # --- comandi: il pubblico segue il principale da se' ---
        def play(self):
            with self._lock:
                if self._media is None:
                    return -1
                self._vuole_suonare = True
                self._attivo = True
                sc = KE._lo_schermo()
                if sc is not None:
                    sc.chiedi(lambda: self in sc.lettori or sc.lettori.append(self))
                self._cambia_stato(State.Playing)
                return 0

        def _avvia(self, inizio_ms):
            self.play()

        def pause(self):
            pass

        def set_pause(self, si):
            if si:
                self._cambia_stato(State.Paused)
            else:
                self.play()

        def set_time(self, ms):
            return None

        def set_position(self, f):
            return None

        def set_rate(self, r):
            return 0

        def get_rate(self):
            return self._principale.get_rate()

        def get_time(self):
            return self._principale.get_time()

        def get_length(self):
            return self._principale.get_length()

        def get_position(self):
            return self._principale.get_position()

        def is_playing(self):
            return self._principale.is_playing() if self._attivo else 0

        def get_state(self):
            return self._principale.get_state() if self._attivo else self._stato

        def get_fps(self):
            return self._principale.get_fps()

        def video_get_size(self, num=0):
            return self._principale.video_get_size(num)

        def video_get_width(self, num=0):
            return self._principale.video_get_width(num)

        def video_get_height(self, num=0):
            return self._principale.video_get_height(num)

        def audio_set_volume(self, v):
            return 0

        def audio_set_mute(self, m):
            return None

        def _ferma_rip(self):
            self._attivo = False
            sc = KE._schermo
            if sc is not None:
                def via():
                    if self in sc.lettori:
                        sc.lettori.remove(self)
                    u = self._uscita
                    if u is not None and u.viva() and u.ren:
                        u.disegna(None)
                sc.chiedi(via)

        # --- disegno (filo dello schermo) ---
        def _disegna_ora(self):
            if not self._attivo:
                return None
            p = self._principale
            r, u = p._rip, self._uscita
            if r is None or u is None:
                return 0.02
            if not u.viva():
                self._uscita = None
                u.distruggi()
                return None
            if p._uscita is None:
                # il principale non ha finestra: il fotogramma lo fa avanzare lo specchio
                f, _a = r.foto_da_mostrare()
            else:
                f = r.ultima_foto
            if f is None:
                return 0.01
            u.segui_misura()
            sotto = self._sotto
            logo = KE._MARCHIO['file'] is not None
            cambio = (u.riempi != self._riempi or getattr(u, '_margini_visti', (0, 0)) != self._margini)
            u.riempi = self._riempi
            u._margini_visti = self._margini
            if sotto is None and not cambio and f.id == u.ultimo_id and u._luce_vista == self._luce \
                    and u.dim == u._dim_vista:
                return 0.01
            if sotto is not None or logo:
                t_ms = int(r.adesso() * 1000)

                def sopra(ren, W, H, dst):
                    a, b = self._margini
                    vis = KE._Rect(0, a, W, max(1, H - a - b))
                    if sotto is not None:
                        sotto.disegna(ren, t_ms, vis)
                    if logo:
                        KE._disegna_marchio(u, ren, W, H, y0=a)
                u.disegna(f, self._luce, sopra)
            else:
                u.disegna(f, self._luce)
            u._luce_vista = self._luce
            u._dim_vista = u.dim
            return 1 / 30.0 if sotto is not None else 0.01

    Specchio._ver298 = _VER
    _CLASSE[id(KE)] = Specchio
    return Specchio


def _setup(self, monitor_pubblico_frame, filepath, _o=None):
    KE = _KE()
    prin = getattr(self, 'vlc_player', None)
    inst = getattr(self, 'vlc_instance_no_audio', None)
    if _spenta() or KE is None or prin is None or not isinstance(prin, KE.MediaPlayer) \
            or not isinstance(inst, KE.Instance):
        return self._o298_setup(monitor_pubblico_frame, filepath)
    S = _classe_specchio(KE)
    # il codice di prima resta tutto (nasconde i livelli Tk, aggancia la finestra): cambia solo il lettore creato
    inst.media_player_new = lambda uri=None: S(inst, self.vlc_player)
    try:
        ok = self._o298_setup(monitor_pubblico_frame, filepath)
    finally:
        try:
            del inst.media_player_new
        except Exception:
            pass
    if ok and not _LOG[0]:
        _LOG[0] = True
        print('[298] monitor pubblico: stesso fotogramma del principale (un solo lettore, come Karaoke 5)')
    return ok


_LOG = [False]


def _versione():
    for dove, come in (('moduli.versione', 'APP_VERSION'), ('moduli.ui', 'APP_VERSION'),
                       ('moduli.updater', 'CURRENT_VERSION')):
        try:
            v = str(getattr(__import__(dove, fromlist=[come]), come) or '')
            if v:
                return v
        except Exception:
            continue
    return ''


def apply():
    if _spenta():
        return False
    if tuple(int(x) for x in str(_versione() or '').strip().split('.')[:3] if x.isdigit()) < (5, 3, 12):
        return False                 # solo KaraDom 5.3.12 (KaraDom Engine)
    try:
        from moduli import engine as EN
    except Exception as e:
        print('[298] engine non trovato: %s' % e)
        return False
    C = None
    for nome in dir(EN):
        o = getattr(EN, nome)
        if isinstance(o, type) and 'setup_public_video_player' in o.__dict__:
            C = o
            break
    if C is None:
        print('[298] setup_public_video_player non trovato')
        return False
    if getattr(C, '_ver298', None) != _VER:
        if '_o298_setup' not in C.__dict__:
            C._o298_setup = C.__dict__['setup_public_video_player']
        C.setup_public_video_player = _setup
        C._ver298 = _VER
    print('[298] monitor pubblico specchio del principale: pronto')
    return True

# [05-12-2026] Utente: 'fallo per tutti, dalla 12 in poi': vale dalla 5.3.12 in poi.
