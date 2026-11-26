import math
from collections import Counter
from mrvectorbeat.tekst import obradi_tekst


class TfidfModel:
    def __init__(self, indeks):
        self.broj_dokumenata = indeks.broj_dokumenata
        self.idf = {}

        kvadrati_normi = [0.0] * self.broj_dokumenata

        for termin, postings in indeks.postings.items():
            df = len(postings)
            self.idf[termin] = math.log10(self.broj_dokumenata / df)

            for doc_id, pozicije in postings:
                tf = len(pozicije)
                tezina = 1 + math.log10(tf)

                kvadrati_normi[doc_id] += tezina * tezina

        self.norme_lnc = [
            math.sqrt(vrednost)
            for vrednost in kvadrati_normi
        ]

    def napravi_vektor_upita(self, upit):
        ucestalosti = Counter(obradi_tekst(upit))
        vektor = {}

        for termin, tf in ucestalosti.items():
            idf = self.idf.get(termin, 0.0)
            tezina = (1 + math.log10(tf)) * idf

            if tezina > 0:
                vektor[termin] = tezina

        return vektor

    def rangiraj_tfidf(self, indeks, upit):
        vektor_upita = self.napravi_vektor_upita(upit)
        skorovi = {}

        for termin, tezina_upita in vektor_upita.items():
            idf = self.idf[termin]

            for doc_id, pozicije in indeks.dohvati_postings(termin):
                tf = len(pozicije)
                tezina_pesme = (1 + math.log10(tf)) * idf

                skorovi[doc_id] = (
                    skorovi.get(doc_id, 0.0)
                    + tezina_upita * tezina_pesme
                )

        return sorted(skorovi.items(), key=lambda par: (-par[1], par[0]))

    def rangiraj_kosinus(self, indeks, upit):
        vektor_upita = self.napravi_vektor_upita(upit)

        norma_upita = math.sqrt(
            sum(tezina * tezina for tezina in vektor_upita.values())
        )

        if norma_upita == 0:
            return []

        skorovi = {}

        for termin, tezina_upita in vektor_upita.items():
            normalizovana_tezina_upita = tezina_upita / norma_upita

            for doc_id, pozicije in indeks.dohvati_postings(termin):
                norma_pesme = self.norme_lnc[doc_id]

                if norma_pesme == 0:
                    continue

                tf = len(pozicije)
                tezina_pesme = (1 + math.log10(tf)) / norma_pesme

                skorovi[doc_id] = (
                    skorovi.get(doc_id, 0.0)
                    + normalizovana_tezina_upita * tezina_pesme
                )

        return sorted(skorovi.items(), key=lambda par: (-par[1], par[0]))