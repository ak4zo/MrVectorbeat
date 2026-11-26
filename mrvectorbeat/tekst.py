import re
from functools import lru_cache
from nltk.corpus import stopwords
from nltk.stem import PorterStemmer

def mala_slova(tekst):
    return tekst.lower()


def izdvoji_reci(tekst):
    tekst = tekst.replace("’", "")
    tekst = tekst.replace("'", "")
    return re.findall(r"[a-z]+", tekst)

@lru_cache(maxsize=1)
def stop_lista():
    rezultat = set()

    for rec in stopwords.words("english"):
        tokeni = izdvoji_reci(mala_slova(rec))
        rezultat.update(tokeni)

    return rezultat

def ukloni_stop_reci(tokeni):
    stop_reci = stop_lista()
    return [rec for rec in tokeni if rec not in stop_reci]

stemer = PorterStemmer()

@lru_cache(maxsize=None)
def stemuj_rec(rec):
    return stemer.stem(rec)

def stemuj(tokeni):
    return [stemuj_rec(rec) for rec in tokeni]

def obradi_tekst(tekst):
    tekst = mala_slova(tekst)
    tokeni = izdvoji_reci(tekst)
    tokeni = ukloni_stop_reci(tokeni)
    return stemuj(tokeni)

def obradi_tekst_sa_rasponima(tekst):
    znakovi = []
    originalne_pozicije = []

    for pozicija, znak in enumerate(tekst):
        if znak in ("'", "’"):
            continue
        for mali_znak in znak.lower():
            znakovi.append(mali_znak)
            originalne_pozicije.append(pozicija)
    normalizovan = "".join(znakovi)

    tokeni = []
    rasponi = []
    stop_reci = stop_lista()

    for poklapanje in re.finditer(r"[a-z]+", normalizovan):
        rec = poklapanje.group()
        if rec in stop_reci:
            continue

        tokeni.append(stemuj_rec(rec))
        pocetak = originalne_pozicije[poklapanje.start()]
        kraj = originalne_pozicije[poklapanje.end() - 1] + 1
        rasponi.append((pocetak, kraj))

    return tokeni, rasponi