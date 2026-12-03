# 289 - Entrata KaraDom (animazione + suono) prima di ogni MP3

_VER = 10
A_CALDO = True

# [29-11-2026] Utente: "l'intro che abbiamo messo nelle demo per YouTube si puo' mettere anche sugli mp3?" -> opzione 3:
# la suona KaraDom prima dell'MP3, SENZA toccare i file. v2: solo nella zona del testo, tra le barre. v3: DENTRO la zona del testo (niente finestra sopra a tutto: utente
# 'l'entrata va bene ma non deve sovrastare le barre'). Come funziona:
#  - al PLAY di un .mp3 (non sottofondo, non ripresa da pausa) si apre una finestra SOPRA il monitor pubblico (o sopra il
#    principale se il pubblico e' chiuso) e ci suona l'entrata con lo STESSO VLC dei video (stessa uscita audio);
#  - finita l'entrata (~6 s) la finestra si chiude e parte il brano con il play di sempre: storico, lista, registrazione,
#    scaletta e voto partono come prima (si chiamano solo dopo l'entrata);
#  - STOP o un altro brano durante l'entrata = entrata chiusa, il brano non parte.
# File: %LOCALAPPDATA%\KaraDom\entrata_karadom.mp4 (se manca: nessuna entrata, tutto come prima).
# v4 [29-11] utente: 'deve sembrare che a muoversi sia solo il logo' -> niente video con sfondo suo: si fotografa la zona
# del testo cosi' com'e' sullo schermo e sopra si disegnano i fotogrammi TRASPARENTI del logo (cartella entrata_strati:
# NNN.png + indice.json), a tempo con l'audio dell'entrata (VLC senza video). Senza strati o foto: come v3 (video).
# v6 [29-11] utente: "deve coprire tutto lo schermo restando sotto le barre, impercettibile la differenza con lo sfondo,
# come si muovesse solo il logo". Il riquadro copre TUTTA la zona sotto le barre (center_container = stessa area del
# background_canvas di KaraDom) e come fondo usa la STESSA immagine che KaraDom ha appena disegnato li' (_bg_photo):
# pixel identici. Sopra, i fotogrammi trasparenti del logo. Se l'immagine non c'e': tinta del fondo / foto dello schermo.
# v8 [30-11] utente: "fallo finire dove si trova durante la riproduzione" -> il logo dell'entrata viaggia fino al punto e
# alla misura ESATTI del logo piccolo di KaraDom (alto a destra: 98%/2% della zona, largo come logo_photo_small) e negli
# ultimi istanti si dissolve nell'immagine vera di KaraDom (img/logo_stage.png): al via del brano nessuno scatto.
# v9 [30-11] utente: "PER OGNI BRANO" -> non solo .mp3: anche MIDI/KAR, video, YouTube e basi online (registro: MIDI
# Baglioni e base YouTube partite senza entrata). Fuori restano sottofondo, ripresa dalla pausa, brano gia' in corso.
# v10 [03-12] utente: "su un monitor un brano e sull'altro il brano precedente" -> col fondo di misura diversa dalla
# zona si FOTOGRAFAVA lo schermo, che poteva avere ancora il testo del brano prima: ora l'immagine di KaraDom si rifa'
# alla misura della zona (o tinta), mai foto dello schermo.
# Spegnibile: entrata_mp3=0 (patch_289=0 toglie la patch).

import os
import time

_FILE = os.path.join(os.environ.get('LOCALAPPDATA') or os.path.expanduser('~'), 'KaraDom', 'entrata_karadom.mp4')
_STRATI = os.path.join(os.path.dirname(_FILE), 'entrata_strati')
_MAX_S = 9.0
# [30-11] file dell'entrata (animazione + suono) per i PC che non li hanno: scaricati UNA volta, controllati con l'impronta
_RIS_URL = 'https://raw.githubusercontent.com/lembodomenico/karadom-patches/main/risorse/entrata_karadom_1.zip'
_RIS_SHA = 'f2bb0170026835aff0d9aa5e42d04b9f40df735f30d7a42dd2230fb71d42d4bf'          # rete di sicurezza: oltre questo il brano parte comunque


def _cfg(k, d):
    try:
        from moduli.database import Database
        return str(Database.get_config(k, d)).strip()
    except Exception:
        return d


def _spenta():
    return _cfg('patch_289', '1') in ('0', 'no', 'off')


def _vuole_entrata(s):
    if _cfg('entrata_mp3', '1') in ('0', 'no', 'off') or not os.path.exists(_FILE):
        return False
    f = str(getattr(s, '_original_file', None) or getattr(s, 'current_file', '') or '')
    if not f:
        return False
    if getattr(s, 'is_paused', False) or getattr(s, 'is_playing', False):
        return False
    try:
        if s._brano_e_sottofondo() or getattr(s, '_sottofondo_solo_audio', False):
            return False
    except Exception:
        pass
    return True


def _zona(s):
    """(x, y, w, h) dove mostrare l'entrata: la ZONA DEL TESTO (center_container) del monitor pubblico se aperto,
    se no del principale. [v2 29-11] utente: "l'intro deve partire sotto le barre sia superiore che inferiore"."""
    def area(mon, fallback):
        for w in (getattr(mon, 'center_container', None), fallback):
            try:
                if w is None:
                    continue
                w.update_idletasks()
                if w.winfo_width() > 50 and w.winfo_height() > 50:
                    return w.winfo_rootx(), w.winfo_rooty(), w.winfo_width(), w.winfo_height()
            except Exception:
                pass
        return None
    try:
        mp = getattr(s, 'monitor_pubblico', None)
        if mp is not None and getattr(mp, 'visible', False):
            z = area(getattr(mp, 'monitor_frame', None), mp.window)
            if z:
                return z
    except Exception:
        pass
    return area(s.monitor, s.monitor) or (0, 0, 0, 0)


def _fotografa(w):
    """pixel veri dello schermo sotto il widget w (PIL Image) o None."""
    x, y, ww, hh = w.winfo_rootx(), w.winfo_rooty(), w.winfo_width(), w.winfo_height()
    try:
        from PIL import ImageGrab
        return ImageGrab.grab(bbox=(x, y, x + ww, y + hh), all_screens=True)
    except Exception:
        pass
    try:
        import ctypes
        from ctypes import wintypes
        from PIL import Image
        u, g = ctypes.windll.user32, ctypes.windll.gdi32
        sdc = u.GetDC(0); mdc = g.CreateCompatibleDC(sdc); bmp = g.CreateCompatibleBitmap(sdc, ww, hh)
        g.SelectObject(mdc, bmp); g.BitBlt(mdc, 0, 0, ww, hh, sdc, x, y, 0x00CC0020)

        class BIH(ctypes.Structure):
            _fields_ = [('biSize', wintypes.DWORD), ('biWidth', wintypes.LONG), ('biHeight', wintypes.LONG),
                        ('biPlanes', wintypes.WORD), ('biBitCount', wintypes.WORD), ('biCompression', wintypes.DWORD),
                        ('biSizeImage', wintypes.DWORD), ('biXPelsPerMeter', wintypes.LONG),
                        ('biYPelsPerMeter', wintypes.LONG), ('biClrUsed', wintypes.DWORD), ('biClrImportant', wintypes.DWORD)]
        bi = BIH(ctypes.sizeof(BIH), ww, -hh, 1, 32, 0, 0, 0, 0, 0, 0)
        buf = ctypes.create_string_buffer(ww * hh * 4)
        g.GetDIBits(mdc, bmp, 0, hh, buf, ctypes.byref(bi), 0)
        g.DeleteObject(bmp); g.DeleteDC(mdc); u.ReleaseDC(0, sdc)
        return Image.frombuffer('RGB', (ww, hh), buf, 'raw', 'BGRX', 0, 1)
    except Exception as e:
        print('[289] foto zona non riuscita: %s' % e)
        return None


def _risorse():
    """Scarica in sottofondo i file dell'entrata se su questo PC mancano o sono di un'altra versione."""
    segno = os.path.join(_STRATI, 'versione.txt')
    try:
        if os.path.exists(_FILE) and open(segno).read().strip() == _RIS_SHA:
            return
    except Exception:
        pass

    def lavora():
        import hashlib, shutil, tempfile, urllib.request, zipfile
        try:
            dati = urllib.request.urlopen(_RIS_URL, timeout=120).read()
            if hashlib.sha256(dati).hexdigest() != _RIS_SHA:
                print('[289] file entrata: impronta sbagliata, scartati')
                return
            base = os.path.dirname(_FILE)
            os.makedirs(base, exist_ok=True)
            tmp = tempfile.mkdtemp(prefix='entrata_', dir=base)
            zp = os.path.join(tmp, 'e.zip')
            open(zp, 'wb').write(dati)
            with zipfile.ZipFile(zp) as z:
                z.extractall(tmp)
            open(os.path.join(tmp, 'entrata_strati', 'versione.txt'), 'w').write(_RIS_SHA)
            if os.path.isdir(_STRATI):
                shutil.rmtree(_STRATI, ignore_errors=True)
            os.replace(os.path.join(tmp, 'entrata_strati'), _STRATI)
            os.replace(os.path.join(tmp, 'entrata_karadom.mp4'), _FILE)
            shutil.rmtree(tmp, ignore_errors=True)
            print('[289] file entrata scaricati (%d KB)' % (len(dati) // 1024))
        except Exception as e:
            print('[289] file entrata non scaricati: %s' % e)
    import threading
    threading.Thread(target=lavora, daemon=True).start()


def _strati():
    try:
        import json
        return json.load(open(os.path.join(_STRATI, 'indice.json')))
    except Exception:
        return None


def _chiudi(s):
    st = s.__dict__.pop('_e289', None)
    if not st:
        return
    try:
        st['p'].stop()
        st['p'].release()
    except Exception:
        pass
    try:
        st['win'].destroy()
    except Exception:
        pass


def _titolare():
    # [30-11-2026] patch solo per i PC del titolare (licenza Domenico Lembo)
    try:
        from moduli.licensing import load_license
        d = load_license() or {}
        return (str(d.get('nome', '')).strip().lower(),
                str(d.get('cognome', '')).strip().lower()) == ('domenico', 'lembo')
    except Exception:
        return False


def apply():
    if not _titolare():
        return False
    if _spenta():
        return False
    _risorse()
    import tkinter as tk
    import moduli.system as SM
    C = SM.KaraokeMonitorSystem
    if not hasattr(C, '_o289_play'):
        C._o289_play = C.__dict__.get('play') or C.play
        C._o289_stop = C.__dict__.get('stop') or C.stop
    o_play, o_stop = C._o289_play, C._o289_stop

    def play(self, tonalita=None, *a, **k):
        if getattr(self, '_e289', None):                 # entrata gia' in corso: niente doppio play
            return True
        if not _vuole_entrata(self):
            return o_play(self, tonalita, *a, **k)
        try:
            if not self.engine.ensure_vlc():
                return o_play(self, tonalita, *a, **k)
            # v3: un riquadro DENTRO la zona del testo (center_container) del pubblico se aperto, se no del principale:
            #     non esce mai dalla zona e non copre le barre (niente finestra "sempre in primo piano")
            dove = None
            mp = getattr(self, 'monitor_pubblico', None)
            if mp is not None and getattr(mp, 'visible', False):
                dove = getattr(getattr(mp, 'monitor_frame', None), 'center_container', None)
            if dove is None:
                dove = getattr(self.monitor, 'center_container', None)
            if dove is None or dove.winfo_width() < 50 or dove.winfo_height() < 50:
                return o_play(self, tonalita, *a, **k)
            ind = _strati()
            mon = dove.master if hasattr(dove.master, 'background_canvas') else None
            bgp, tinta, foto = None, None, None
            if ind:
                try:
                    dove.update_idletasks()
                    zw0, zh0 = dove.winfo_width(), dove.winfo_height()
                    if mon is not None and getattr(mon, '_bg_photo', None) is not None and                             tuple(getattr(mon, '_bg_size', (0, 0))) == (zw0, zh0) and getattr(mon, '_bg_src', None) is not None:
                        bgp = mon._bg_photo                            # la stessa immagine di KaraDom, stessi pixel
                    elif mon is not None and getattr(mon, '_bg_src', None) is not None:
                        # [03-12 v10] misura diversa: si rifa' l'immagine di KaraDom alla misura della zona (stesso
                        # calcolo di monitor._bg_render_image). PRIMA qui si FOTOGRAFAVA lo schermo: la foto poteva
                        # contenere ancora il testo del BRANO PRECEDENTE (pubblico col brano vecchio, principale col nuovo)
                        from PIL import Image, ImageTk
                        src = mon._bg_src
                        if getattr(mon, '_bg_fullscreen', True):
                            r = max(zw0 / float(src.width), zh0 / float(src.height))
                            rw, rh = max(1, int(src.width * r)), max(1, int(src.height * r))
                            im = src.resize((rw, rh), Image.LANCZOS)
                            le, to = max(0, (rw - zw0) // 2), max(0, (rh - zh0) // 2)
                            im = im.crop((le, to, le + zw0, to + zh0))
                        else:
                            r = min(zw0 / float(src.width), zh0 / float(src.height))
                            rw, rh = max(1, int(src.width * r)), max(1, int(src.height * r))
                            im = Image.new('RGB', (zw0, zh0), (6, 12, 28))
                            im.paste(src.resize((rw, rh), Image.LANCZOS), ((zw0 - rw) // 2, (zh0 - rh) // 2))
                        bgp = ImageTk.PhotoImage(im)
                    elif mon is not None:
                        tinta = getattr(mon, '_bg_solid', None) or mon.background_canvas.cget('bg')
                except Exception as e:
                    print('[289] fondo KaraDom: %s' % e)
                if bgp is None and tinta is None:
                    tinta = '#060c1c'                          # v10: mai la foto dello schermo (brano precedente)
            if ind and (bgp is not None or tinta is not None or foto is not None):
                # v4: fotografia della zona com'e' + logo trasparente sopra; audio dell'entrata senza video
                from PIL import Image, ImageTk
                zw, zh = dove.winfo_width(), dove.winfo_height()
                sc = min(zw / float(ind['w']), zh / float(ind['h']))
                ox, oy = (zw - ind['w'] * sc) / 2.0, (zh - ind['h'] * sc) / 2.0
                win = tk.Canvas(dove, highlightthickness=0, bd=0, width=zw, height=zh, bg=tinta or '#060c1c')
                win.place(x=0, y=0, relwidth=1, relheight=1)
                win.tk.call('raise', win._w)                   # Canvas.lift() e' tag_raise: serve il raise della finestra
                win._fondo = bgp if bgp is not None else (ImageTk.PhotoImage(foto) if foto is not None else None)
                if win._fondo is not None:
                    win.create_image(0, 0, anchor='nw', image=win._fondo)
                print('[289] entrata sul fondo di KaraDom (%s) %dx%d' % ('immagine' if bgp is not None else 'tinta' if tinta else 'foto', zw, zh))
                win._id_logo = win.create_image(0, 0, anchor='nw')
                win._ultimo = -1
                fot = {r[0]: r for r in ind['fotogrammi']}

                # v8: dove KaraDom mette il logo piccolo durante la riproduzione (monitor._disegna_logo_canvas)
                arrivo = None
                try:
                    lps = getattr(mon, 'logo_photo_small', None) if mon is not None else None
                    st = Image.open('img/logo_stage.png').convert('RGBA')
                    sw = lps.width() if lps is not None else int(st.width * 0.22)
                    st = st.resize((sw, max(1, int(st.height * sw / float(st.width)))), Image.LANCZOS)
                    X0, Y0 = int(zw * 0.98) - st.width, int(zh * 0.02)
                    sb = st.getchannel('A').point(lambda v: 255 if v > 200 else 0).getbbox() or (0, 0, st.width, st.height)
                    ult = [r for r in ind['fotogrammi'] if r[1] is not None][-1]
                    fi = Image.open(os.path.join(_STRATI, '%03d.png' % ult[0]))
                    fb = fi.getchannel('A').point(lambda v: 255 if v > 200 else 0).getbbox() or (0, 0, fi.width, fi.height)
                    # rettangolo pieno del logo finale dell'entrata (schermo) e di quello di KaraDom
                    Fr = ox + (ult[1] + fb[2]) * sc; Fcy = oy + (ult[2] + (fb[1] + fb[3]) / 2.0) * sc
                    Tr = X0 + sb[2]; Tcy = Y0 + (sb[1] + sb[3]) / 2.0
                    A = (sb[2] - sb[0]) / max(1.0, (fb[2] - fb[0]) * sc)
                    arrivo = dict(st=st, X0=X0, Y0=Y0, Fr=Fr, Fcy=Fcy, Tr=Tr, Tcy=Tcy, A=A,
                                  t0=ind.get('angolo', [4.55, 5.35])[0], t1=ind.get('angolo', [4.55, 5.35])[1])
                    print('[289] arrivo logo: %dx%d in (%d,%d) scala %.2f' % (st.width, st.height, X0, Y0, A))
                except Exception as e:
                    print('[289] arrivo logo: %s' % e)

                def _ease(x):
                    x = min(1.0, max(0.0, x))
                    return x * x * (3 - 2 * x)

                def disegna(sec):
                    i = min(len(fot) - 1, max(0, int(sec * ind['fps'])))
                    if i == win._ultimo:
                        return
                    win._ultimo = i
                    r = fot.get(i)
                    if not r or r[1] is None:
                        win.itemconfigure(win._id_logo, image='')
                        return
                    im = Image.open(os.path.join(_STRATI, '%03d.png' % i)).convert('RGBA')
                    t = i / float(ind['fps'])
                    x, y, k = ox + r[1] * sc, oy + r[2] * sc, sc
                    if arrivo is not None and t >= arrivo['t0']:
                        q = _ease((t - arrivo['t0']) / (arrivo['t1'] - arrivo['t0']))
                        a = 1 + q * (arrivo['A'] - 1)
                        x = x + q * ((arrivo['Tr'] - arrivo['A'] * (arrivo['Fr'] - x)) - x)
                        y = y + q * ((arrivo['Tcy'] + arrivo['A'] * (y - arrivo['Fcy'])) - y)
                        k = sc * a
                    nw, nh = max(1, int(im.width * k)), max(1, int(im.height * k))
                    im = im.resize((nw, nh), Image.LANCZOS if k < 0.6 else Image.BILINEAR)
                    if arrivo is not None and t >= arrivo['t1']:
                        f = min(1.0, (t - arrivo['t1']) / 0.35)       # dissolvenza nel logo vero di KaraDom
                        st = arrivo['st']
                        L = int(min(x, arrivo['X0'])); T = int(min(y, arrivo['Y0']))
                        R = int(max(x + nw, arrivo['X0'] + st.width)) + 1; B = int(max(y + nh, arrivo['Y0'] + st.height)) + 1
                        tela = Image.new('RGBA', (R - L, B - T), (0, 0, 0, 0))
                        if f < 1:
                            a1 = im.copy(); a1.putalpha(a1.getchannel('A').point(lambda v: int(v * (1 - f))))
                            tela.alpha_composite(a1, (int(x) - L, int(y) - T))
                        a2 = st.copy(); a2.putalpha(a2.getchannel('A').point(lambda v: int(v * f)))
                        tela.alpha_composite(a2, (arrivo['X0'] - L, arrivo['Y0'] - T))
                        im, x, y = tela, L, T
                    win._logo = ImageTk.PhotoImage(im)
                    win.itemconfigure(win._id_logo, image=win._logo)
                    win.coords(win._id_logo, int(x), int(y))
                inst = self.engine.vlc_instance
                p = inst.media_player_new()
                m = inst.media_new(_FILE)
                m.add_option(':no-video')
                p.set_media(m)
                win._disegna = disegna
            else:
                win = tk.Frame(dove, bg='black')
                win.place(x=0, y=0, relwidth=1, relheight=1)
                win.lift()
                win.update_idletasks()
                inst = self.engine.vlc_instance
                p = inst.media_player_new()
                p.set_media(inst.media_new(_FILE))
                p.set_hwnd(win.winfo_id())
            p.play()
            self._e289 = {'win': win, 'p': p, 't0': time.time(), 'file': self.current_file,
                          'gen': getattr(self, '_play_generation', 0)}
            print('[289] entrata KaraDom prima di %s' % os.path.basename(str(self.current_file)))

            def _guarda():
                st = getattr(self, '_e289', None)
                if not st:
                    return
                try:
                    import vlc
                    fine = st['p'].get_state() in (vlc.State.Ended, vlc.State.Error, vlc.State.Stopped)
                except Exception:
                    fine = False
                trascorso = time.time() - st['t0']
                dis = getattr(st['win'], '_disegna', None)
                if dis is not None:
                    try:
                        ms = st['p'].get_time()
                        dis((ms / 1000.0) if ms and ms > 0 else 0.0)
                    except Exception:
                        pass
                if (fine and trascorso > 1.0) or trascorso > _MAX_S:
                    stesso = (st['file'] == getattr(self, 'current_file', None)
                              and st['gen'] == getattr(self, '_play_generation', 0))
                    _chiudi(self)
                    if stesso:
                        o_play(self, tonalita, *a, **k)
                    return
                self.master.after(15, _guarda)
            self.master.after(15, _guarda)
            return True
        except Exception as e:
            print('[289] entrata saltata: %s' % e)
            _chiudi(self)
            return o_play(self, tonalita, *a, **k)

    def stop(self, *a, **k):
        if getattr(self, '_e289', None):
            print('[289] stop durante l\'entrata: chiusa')
            _chiudi(self)
        return o_stop(self, *a, **k)

    if not hasattr(C, '_o289_load'):
        C._o289_load = C.__dict__.get('load_file') or C.load_file
    o_load = C._o289_load

    def load_file(self, *a, **k):
        if getattr(self, '_e289', None):                 # altro brano durante l'entrata: entrata chiusa subito
            print('[289] altro brano durante l\'entrata: chiusa')
            _chiudi(self)
        return o_load(self, *a, **k)

    C.play = play
    C.stop = stop
    C.load_file = load_file
    print('[289] entrata prima di ogni brano pronta (v%d)' % _VER + ('' if os.path.exists(_FILE) else ' (manca %s: spenta)' % _FILE))
    return True
