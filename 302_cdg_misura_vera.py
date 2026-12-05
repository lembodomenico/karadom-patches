# 302 - CDG: misura vera dello schermo a ogni fotogramma (niente immagine spostata/tagliata) e disegno piu' leggero

_VER = 1
A_CALDO = True

# [05-12-2026] Prova su DOMMSI (dopo la 301): sul monitor pubblico il CDG era spostato a destra e tagliato in basso.
# monitor.show_cdg_frame calcolava misura e posizione UNA volta sola (_cdg_canvas_size) e non le rifaceva piu':
# se lo schermo cambia o la prima misura e' presa prima che la finestra sia sistemata, resta sbagliata per sempre.
# Ora: misura della tela letta a ogni fotogramma (costa nulla), posizione rifatta se cambia; l'immagine Tk si
# riusa (paste, 19 ms invece di 31 ms a 1536x1106) invece di rifarla e ricrearla sulla tela a ogni fotogramma.
# Vale dalla 5.3.12 in poi. Spegnibile: patch_302=0.


def _spenta():
    try:
        from moduli.database import Database
        return str(Database.get_config('patch_302', '1')).strip() in ('0', 'no', 'off')
    except Exception:
        return False


def _da_5312():
    for dove, come in (('moduli.versione', 'APP_VERSION'), ('moduli.ui', 'APP_VERSION'),
                       ('moduli.updater', 'CURRENT_VERSION')):
        try:
            v = str(getattr(__import__(dove, fromlist=[come]), come) or '')
            if v:
                return tuple(int(x) for x in v.strip().split('.')[:3] if x.isdigit()) >= (5, 3, 12)
        except Exception:
            continue
    return False


def show_cdg_frame(self, pil_image):
    """Mostra un fotogramma CDG adattato alla misura VERA della tela (patch 302)."""
    try:
        if self.text_widget.winfo_viewable():
            # cambio di disposizione (testo -> tela): lo fa l'originale, una volta
            self._cdg_canvas_size = None
            self._p302 = None
            return self._o302_show(pil_image)
        from PIL import ImageTk, Image
        vc = self.video_canvas
        cw, ch = vc.winfo_width(), vc.winfo_height()
        if cw <= 1 or ch <= 1:
            cw, ch = self.center_container.winfo_width(), self.center_container.winfo_height()
        if cw <= 1 or ch <= 1:
            return self._o302_show(pil_image)
        st = getattr(self, '_p302', None)
        if st is None or st['tela'] != (cw, ch) or not vc.find_withtag('cdg'):
            ir = 300 / 216.0
            if cw / float(ch) > ir:
                nh = ch
                nw = int(nh * ir)
            else:
                nw = cw
                nh = int(nw / ir)
            scaled = pil_image.resize((nw, nh), Image.NEAREST)
            foto = ImageTk.PhotoImage(scaled)
            vc.delete('cdg')
            vc.create_image((cw - nw) // 2, (ch - nh) // 2, anchor='nw', image=foto, tags='cdg')
            self._cdg_photo = foto
            self._p302 = {'tela': (cw, ch), 'img': (nw, nh), 'foto': foto}
            return
        nw, nh = st['img']
        st['foto'].paste(pil_image.resize((nw, nh), Image.NEAREST))
    except Exception as e:
        print('[302] CDG: %s' % e)
        try:
            self._p302 = None
            return self._o302_show(pil_image)
        except Exception:
            pass


def apply():
    if _spenta() or not _da_5312():
        return False
    try:
        from moduli import monitor as M
    except Exception as e:
        print('[302] monitor non trovato: %s' % e)
        return False
    C = M.KaraokeMonitor
    if getattr(C, '_ver302', None) != _VER:
        if '_o302_show' not in C.__dict__:
            C._o302_show = C.__dict__['show_cdg_frame']
        C.show_cdg_frame = show_cdg_frame
        C._ver302 = _VER
    print('[302] CDG: misura vera a ogni fotogramma, immagine riusata')
    return True
