# 333 - suggerimenti righe dentro la scaletta

import sys

_VER = 2
A_CALDO = True
_ALTO = 250


def _versione_5312():
    for dove, come in (('moduli.versione', 'APP_VERSION'), ('moduli.ui', 'APP_VERSION'),
                       ('moduli.updater', 'CURRENT_VERSION')):
        try:
            v = str(getattr(__import__(dove, fromlist=[come]), come) or '')
            if v:
                return tuple(int(x) for x in v.strip().split('.')[:3] if x.isdigit()) >= (5, 3, 12)
        except Exception:
            continue
    return False


def _spenta():
    try:
        from moduli.database import Database
        return str(Database.get_config('patch_333', '1')).strip() in ('0', 'no', 'off')
    except Exception:
        return False


def _regione(cv):
    try:
        sr = [float(x) for x in str(cv.cget('scrollregion')).split()]
        if len(sr) == 4:
            return sr
    except Exception:
        pass
    return [0.0, 0.0, float(max(cv.winfo_width(), 900)), float(cv.winfo_height())]


def _fai_posto(self, text_item_id):
    cv = self._sc_cv
    cv.update_idletasks()
    bb = cv.bbox(text_item_id)
    if not bb:
        return
    ch = cv.winfo_height()
    cy = cv.canvasy(0)
    h = max(bb[3] - bb[1], self._S(30))
    fondo = bb[1] - cy + h + 4 + _ALTO + 2
    if fondo <= ch:
        return
    sposta = min(fondo - ch, max(0, bb[1] - cy))
    if sposta <= 0:
        return
    sr = _regione(cv)
    if getattr(self, '_sc_333_sr', None) is None:
        self._sc_333_sr = list(sr)
    cima = cy + sposta
    alto = max(sr[3], cima + ch)
    if alto > sr[3]:
        cv.config(scrollregion=(sr[0], sr[1], sr[2], alto))
    tot = alto - sr[1]
    if tot > 0:
        cv.yview_moveto((cima - sr[1]) / tot)
    cv.update_idletasks()


def _rimetti(self):
    sr = getattr(self, '_sc_333_sr', None)
    if sr is None:
        return
    self._sc_333_sr = None
    try:
        cv = self._sc_cv
        ora = _regione(cv)
        if ora[3] > sr[3]:
            cy = cv.canvasy(0)
            cv.config(scrollregion=tuple(sr))
            tot = sr[3] - sr[1]
            ch = cv.winfo_height()
            cima = max(sr[1], min(cy, sr[3] - ch))
            cv.yview_moveto(max(0.0, (cima - sr[1]) / tot) if tot > 0 else 0.0)
    except Exception as e:
        print('[333] %s' % e)


def _aggancia(self):
    fr = getattr(self, '_sc_brano_sugg', None)
    en = getattr(self, '_sc_edit_entry', None)
    if en is not None and not getattr(en, '_p333', False):
        en._p333 = True
        def fine(e, s=self, w=en):
            if e.widget is not w:
                return
            def poi():
                ora = getattr(s, '_sc_edit_entry', None)
                if ora is None or ora is w or not ora.winfo_exists():
                    _rimetti(s)
            s._sc_cv.after_idle(poi)
        en.bind('<Destroy>', fine, add='+')
    if fr is None or getattr(fr, '_p333', False):
        return
    orig = fr.place

    def place(*a, **k):
        try:
            if 'height' in k and en is not None and not _spenta():
                p = self.parent
                cv = self._sc_cv
                giu = cv.winfo_rooty() + cv.winfo_height() - p.winfo_rooty()
                y = int(k.get('y', 0))
                k['height'] = max(self._S(80), min(int(k['height']), giu - y))
        except Exception as e:
            print('[333] %s' % e)
        return orig(*a, **k)

    fr.place = place
    fr._p333 = True


def apply():
    if _spenta() or not _versione_5312():
        return False
    try:
        import moduli.libreria as L
    except Exception:
        return False
    C = getattr(L, 'LibreriaSlider', None)
    if C is None:
        return False
    if getattr(C, '_ver333', None) == _VER:
        return True
    if '_o333_edit' not in C.__dict__:
        C._o333_edit = C._sc_edit_brano

    def _sc_edit_brano(self, iid, text_item_id, *a, **k):
        try:
            _fai_posto(self, text_item_id)
        except Exception as e:
            print('[333] %s' % e)
        r = C._o333_edit(self, iid, text_item_id, *a, **k)
        try:
            _aggancia(self)
        except Exception as e:
            print('[333] %s' % e)
        return r

    _sc_edit_brano._p333 = True
    C._sc_edit_brano = _sc_edit_brano
    C._ver333 = _VER
    return True
