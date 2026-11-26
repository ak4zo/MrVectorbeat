import math
from collections import Counter
from mrvectorbeat.tekst import (
    obradi_tekst, mala_slova, izdvoji_reci,
    ukloni_stop_reci, stemuj_rec
)


class JezickiModel:
    def __init__(self, indeks):
        self.duzine = [0] * indeks.broj_dokumenata
        self.ucestalosti_korpusa = {}

        for termin, postings in indeks.postings.items():
            ukupno = 0

            for doc_id, pozicije in postings:
                tf = len(pozicije)
                ukupno += tf
                self.duzine[doc_id] += tf

            self.ucestalosti_korpusa[termin] = ukupno

        self.ukupno_tokena = sum(self.duzine)

    def rangiraj(self, indeks, upit, mu=1000.0, dodatni_termini=None):
        if mu <= 0:
            raise ValueError("Mu mora biti pozitivan.")
        if self.ukupno_tokena == 0:
            return []

        ucestalosti_upita = Counter(obradi_tekst(upit))
        tezine_upita = dict(ucestalosti_upita)

        if dodatni_termini is not None:
            for termin, tezina in dodatni_termini.items():
                if not 0 < tezina < 1:
                    raise ValueError("Težina dodatog termina mora biti između 0 i 1.")
                if termin not in tezine_upita:
                    tezine_upita[termin] = tezina

        poznati_termini = {
            termin: tezina
            for termin, tezina in tezine_upita.items()
            if termin in self.ucestalosti_korpusa
        }
        if not poznati_termini:
            return []

        ukupna_tezina = sum(poznati_termini.values())

        skorovi = [
            -ukupna_tezina * math.log(duzina + mu)
            for duzina in self.duzine
        ]
        for termin, tezina in poznati_termini.items():
            p_korpus = self.ucestalosti_korpusa[termin] / self.ukupno_tokena
            podrska = mu * p_korpus
            osnovni_doprinos = tezina * math.log(podrska)
            for doc_id in range(len(skorovi)):
                skorovi[doc_id] += osnovni_doprinos
            for doc_id, pozicije in indeks.dohvati_postings(termin):
                tf = len(pozicije)
                skorovi[doc_id] += tezina * math.log1p(tf / podrska)

        return sorted(enumerate(skorovi), key=lambda par: (-par[1], par[0]))

def podeli_reci_upita(indeks, upit, doc_id):
    reci = ukloni_stop_reci(izdvoji_reci(mala_slova(upit)))
    reci = list(dict.fromkeys(reci))

    prisutne = []
    nedostaju = []

    for rec in reci:
        termin = stemuj_rec(rec)
        if indeks.dohvati_pozicije(termin, doc_id):
            prisutne.append(rec)
        else:
            nedostaju.append(rec)
    return prisutne, nedostaju