# 317 - apostrofi e virgolette Windows nel testo

_VER = 1
A_CALDO = True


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

_MAPPA = {0x91: "'", 0x92: "'", 0x82: "'", 0x8B: "'", 0x9B: "'",
          0x93: '"', 0x94: '"', 0x84: '"', 0x96: '-', 0x97: '-', 0x85: '...'}


def _pulisci(s):
    if not isinstance(s, str) or not any(0x80 <= ord(c) <= 0x9F for c in s):
        return s
    out = []
    for c in s:
        o = ord(c)
        if 0x80 <= o <= 0x9F:
            r = _MAPPA.get(o)
            if r is None:
                r = bytes([o]).decode('cp1252', 'ignore')
            out.append(r)
        else:
            out.append(c)
    return ''.join(out)


def _pulisci_sillabe(v):
    if not isinstance(v, list) or not v:
        return v
    try:
        if not any(isinstance(x, (tuple, list)) and x and isinstance(x[0], str)
                   and any(0x80 <= ord(c) <= 0x9F for c in x[0]) for x in v):
            return v
        return [((_pulisci(x[0]),) + tuple(x[1:])) if isinstance(x, tuple) and x and isinstance(x[0], str)
                else ([_pulisci(x[0])] + list(x[1:]) if isinstance(x, list) and x and isinstance(x[0], str) else x)
                for x in v]
    except Exception:
        return v


def _proprieta(nome, pulitore):
    chiave = '_p317_' + nome

    def leggi(self):
        d = self.__dict__
        if chiave in d:
            return d[chiave]
        if nome in d:
            return d[nome]
        raise AttributeError(nome)

    def scrivi(self, v):
        self.__dict__[chiave] = pulitore(v)

    def togli(self):
        self.__dict__.pop(chiave, None)
        self.__dict__.pop(nome, None)

    p = property(leggi, scrivi, togli)
    return p


def apply():
    if not _versione_5312():
        return False
    try:
        from moduli import engine as E
    except Exception as e:
        print('[317] modulo non trovato: %s' % e)
        return False
    C = getattr(E, 'KaraokeTextEngine', None)
    if C is None:
        return False
    if getattr(C, '_ver317', None) == _VER:
        return True
    C.syllables_data = _proprieta('syllables_data', _pulisci_sillabe)
    C.full_text = _proprieta('full_text', _pulisci)
    C._ver317 = _VER
    return True
