from functools import lru_cache
from nltk.corpus import wordnet
from mrvectorbeat.tekst import (
    mala_slova, izdvoji_reci, ukloni_stop_reci, obradi_tekst
)
from mrvectorbeat.rangiranje import izdvoji_porodice

@lru_cache(maxsize=10000)
def sinonimi_reci(rec):
    kandidati = []
    vidjeni = set()

    for znacenje in wordnet.synsets(rec)[:2]:
        leme = sorted(
            znacenje.lemmas(),
            key=lambda lema: (-lema.count(), lema.name())
        )
        for lema in leme:
            naziv = lema.name().lower()
            if "_" in naziv:
                continue
            if naziv == rec or naziv in vidjeni:
                continue
            if len(izdvoji_reci(naziv)) != 1:
                continue

            vidjeni.add(naziv)
            kandidati.append(naziv)

    return tuple(kandidati)


def pronadji_sinonime(upit, model, tezina=0.3, po_reci=2, ukupno=6):
    if not 0 < tezina < 1:
        raise ValueError("Težina sinonima mora biti između 0 i 1.")
    if po_reci <= 0 or ukupno <= 0:
        return {}, []

    reci = ukloni_stop_reci(izdvoji_reci(mala_slova(upit)))
    reci = list(dict.fromkeys(reci))

    originalni_termini = set(obradi_tekst(upit))
    dodatni_termini = {}
    dodate_reci = []

    for rec in reci:
        broj_dodatih = 0
        for sinonim in sinonimi_reci(rec):
            tokeni = obradi_tekst(sinonim)
            if len(tokeni) != 1:
                continue

            termin = tokeni[0]

            if termin in originalni_termini or termin in dodatni_termini:
                continue
            if termin not in model.ucestalosti_korpusa:
                continue

            dodatni_termini[termin] = tezina
            dodate_reci.append(sinonim)
            broj_dodatih += 1

            if len(dodatni_termini) >= ukupno:
                return dodatni_termini, dodate_reci
            if broj_dodatih >= po_reci:
                break

    return dodatni_termini, dodate_reci

def potrebno_prosirenje(indeks, upit, rezultati, prag=0.75):
    termini = set(obradi_tekst(upit))

    if not termini:
        return False

    if not rezultati:
        return True

    najbolja_pokrivenost = 0.0

    for doc_id, skor in rezultati[:3]:
        broj_prisutnih = sum(
            bool(indeks.dohvati_pozicije(termin, doc_id))
            for termin in termini
        )

        pokrivenost = broj_prisutnih / len(termini)
        najbolja_pokrivenost = max(najbolja_pokrivenost, pokrivenost)

    return najbolja_pokrivenost < prag


def pretrazi_sa_prosirenjem(model, indeks, upit, porodice, mu=1000.0, k=10):
    if k <= 0:
        return [], []
    rang_lista = model.rangiraj(indeks, upit, mu=mu)
    rezultati = izdvoji_porodice(rang_lista, porodice)[:k]

    if not potrebno_prosirenje(indeks, upit, rezultati):
        return rezultati, []

    dodatni_termini, dodate_reci = pronadji_sinonime(upit, model)
    if not dodatni_termini:
        return rezultati, []

    prosirena_lista = model.rangiraj(
        indeks, upit, mu=mu, dodatni_termini=dodatni_termini
    )
    prosireni_rezultati = izdvoji_porodice(prosirena_lista, porodice)[:k]

    return prosireni_rezultati, dodate_reci