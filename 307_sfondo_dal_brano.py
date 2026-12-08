# 307 - sfondo dal brano

_VER = 1

import os


def _spenta():
    try:
        from moduli.database import Database
        return str(Database.get_config('patch_307', '1')).strip() in ('0', 'no', 'off')
    except Exception:
        return False


def _versione_5312():
    for dove, come in (('moduli.versione', 'APP_VERSION'), ('moduli.ui', 'APP_VERSION'),
                       ('moduli.updater', 'CURRENT_VERSION')):
        try:
            v = str(getattr(__import__(dove, fromlist=[come]), come) or '')
            if v:
                n = tuple(int(x) for x in v.strip().split('.')[:3] if x.isdigit())
                return n >= (5, 3, 12)
        except Exception:
            continue
    return False


def _p(s):
    try:
        print('[307] %s' % s, flush=True)
    except Exception:
        pass


_cache = {}


def _immagine(percorso):
    try:
        if not percorso or not str(percorso).lower().endswith('.mp3') or not os.path.isfile(percorso):
            return None
        chiave = (percorso, os.path.getmtime(percorso))
    except Exception:
        return None
    if chiave in _cache:
        return _cache[chiave]
    im = None
    try:
        from mutagen.id3 import ID3
        foto = ID3(percorso).getall('APIC')
        if foto:
            foto.sort(key=lambda f: (f.type != 3, -len(f.data)))
            import io
            from PIL import Image, ImageFilter, ImageEnhance
            src = Image.open(io.BytesIO(foto[0].data)).convert('RGB')
            W, H = 1920, 1080
            if abs(src.width / float(src.height) - W / float(H)) < 0.05:
                im = src.resize((W, H), Image.LANCZOS)
            else:
                s = max(W / float(src.width), H / float(src.height))
                bg = src.resize((max(1, int(src.width * s)), max(1, int(src.height * s))), Image.LANCZOS)
                l, t = (bg.width - W) // 2, (bg.height - H) // 2
                bg = bg.crop((l, t, l + W, t + H)).filter(ImageFilter.GaussianBlur(30))
                bg = ImageEnhance.Brightness(bg).enhance(0.45)
                r = min(W / float(src.width), H / float(src.height))
                fg = src.resize((max(1, int(src.width * r)), max(1, int(src.height * r))), Image.LANCZOS)
                bg.paste(fg, ((W - fg.width) // 2, (H - fg.height) // 2))
                im = bg
            im = ImageEnhance.Brightness(im).enhance(0.8)
    except Exception as e:
        _p('immagine non letta: %s' % e)
        im = None
    if len(_cache) > 20:
        _cache.clear()
    _cache[chiave] = im
    return im


def _percorso(engine, filename):
    for p in (getattr(engine, 'file_path', None), filename):
        try:
            if p and os.path.isfile(str(p)):
                return str(p)
        except Exception:
            pass
    return None


def apply():
    if _spenta() or not _versione_5312():
        return False
    try:
        import moduli.monitor as M
    except Exception as e:
        _p('monitor non trovato: %s' % e)
        return False
    K = M.KaraokeMonitor
    if getattr(K, '_s307', 0) >= _VER:
        return True
    load_vera = K.load_text
    clear_vera = K.clear

    def _ripristina(self):
        if getattr(self, '_s307_attivo', False):
            self._s307_attivo = False
            try:
                self.reload_background_settings()
            except Exception:
                pass

    def load_text(self, full_text, syllables, engine=None, filename="", *a, **k):
        im = None
        try:
            if not (engine and getattr(engine, 'is_video', False)):
                im = _immagine(_percorso(engine, filename))
        except Exception:
            im = None
        if im is not None:
            try:
                self._bg_src = im
                self._bg_solid = None
                self._bg_enabled = True
                self._bg_fullscreen = True
                if self._bg_logo_src is None:
                    try:
                        self._bg_logo_src = M._get_pil().open('img/logo_stage.png').convert('RGBA')
                    except Exception:
                        self._bg_logo_src = None
                self._bg_size = (0, 0)
                self._bg_photo = None
                self._bg_last_key = None
                self._bg_font_str = None
                self._s307_attivo = True
            except Exception as e:
                _p('sfondo: %s' % e)
        else:
            _ripristina(self)
        return load_vera(self, full_text, syllables, engine, filename, *a, **k)

    def clear(self, *a, **k):
        _ripristina(self)
        return clear_vera(self, *a, **k)

    K.load_text = load_text
    K.clear = clear
    K._s307 = _VER
    _p('sfondo dalla foto dentro l mp3 attivo')
    return True


def revert():
    return False


try:
    apply()
except Exception:
    pass
