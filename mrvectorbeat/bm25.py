import math
from collections import Counter
from mrvectorbeat.tekst import obradi_tekst

class BM25Model:
    def __init__(self, indeks):
        self.broj_dokumenata = indeks.broj_dokumenata
        self.idf = {}
        self.duzine = [0] * self.broj_dokumenata

        for termin, postings in indeks.postings.items():
            df = len(postings)
            self.idf[termin] = math.log(
                1 + (self.broj_dokumenata - df + 0.5) / (df + 0.5)
            )
            for doc_id, pozicije in postings:
                self.duzine[doc_id] += len(pozicije)

        self.prosecna_duzina = (
            sum(self.duzine) / self.broj_dokumenata
            if self.broj_dokumenata > 0
            else 0.0
        )

    def rangiraj(self, indeks, upit, k1=1.2, b=0.75):
        if k1 <= 0:
            raise ValueError("k1 mora biti pozitivan.")
        if not 0 <= b <= 1:
            raise ValueError("b mora biti između 0 i 1.")
        if self.prosecna_duzina == 0:
            return []

        ucestalosti_upita = Counter(obradi_tekst(upit))
        skorovi = {}

        for termin, tf_upita in ucestalosti_upita.items():
            idf = self.idf.get(termin, 0.0)
            if idf == 0:
                continue
            for doc_id, pozicije in indeks.dohvati_postings(termin):
                tf = len(pozicije)
                duzina = self.duzine[doc_id]

                korekcija_duzine = 1 - b + b * duzina / self.prosecna_duzina
                doprinos = idf * (
                    tf * (k1 + 1)
                    / (tf + k1 * korekcija_duzine)
                )
                skorovi[doc_id] = (
                    skorovi.get(doc_id, 0.0)
                    + tf_upita * doprinos
                )

        return sorted(skorovi.items(), key=lambda par: (-par[1], par[0]))