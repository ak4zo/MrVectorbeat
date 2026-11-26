from mrvectorbeat.trie import normalizuj_ime
import re

def izdvoji_trigrame(ime):
    ime = "$" + normalizuj_ime(ime) + "$"
    return {
        ime[i:i + 3]
        for i in range(len(ime) - 2)
    }


class KGramIndeks:
    def __init__(self):
        self.imena = {}
        self.ucestalosti = {}
        self.grami_po_imenu = {}
        self.postings = {}

    def dodaj(self, ime):
        normalizovano = normalizuj_ime(ime)
        if normalizovano in self.imena:
            self.ucestalosti[normalizovano] += 1
            return
        self.imena[normalizovano] = ime
        self.ucestalosti[normalizovano] = 1

        grami = izdvoji_trigrame(normalizovano)
        self.grami_po_imenu[normalizovano] = grami
        for gram in grami:
            if gram not in self.postings:
                self.postings[gram] = set()
            self.postings[gram].add(normalizovano)

    def kandidati_obrasca(self, obrazac):
        delovi = ("$" + obrazac + "$").split("*")
        liste = []

        for deo in delovi:
            if not deo or deo == "$":
                continue
            if len(deo) >= 3:
                grami = {
                    deo[i:i + 3]
                    for i in range(len(deo) - 2)
                }
                for gram in grami:
                    lista = self.postings.get(gram)
                    if not lista:
                        return set()
                    liste.append(lista)
            else:
                lista = set()
                for gram, imena in self.postings.items():
                    if deo in gram:
                        lista.update(imena)
                if not lista:
                    return set()
                liste.append(lista)

        if not liste:
            return set()

        liste.sort(key=len)
        kandidati = liste[0].copy()
        for lista in liste[1:]:
            kandidati.intersection_update(lista)
            if not kandidati:
                break
        return kandidati

    def pretrazi_obrazac(self, obrazac, k=10):
        if k <= 0:
            return []

        obrazac = normalizuj_ime(obrazac)
        if "*" not in obrazac:
            raise ValueError(
                "K-gramska pretraga očekuje obrazac sa zvezdicom."
            )
        kandidati = self.kandidati_obrasca(obrazac)

        izraz = ".*".join(
            re.escape(deo)
            for deo in obrazac.split("*")
        )
        sablon = re.compile(izraz, flags=re.DOTALL)

        pogodjena_imena = [
            ime
            for ime in kandidati
            if sablon.fullmatch(ime)
        ]
        pogodjena_imena.sort(
            key=lambda ime: (-self.ucestalosti[ime], ime)
        )
        return [
            (self.imena[ime], self.ucestalosti[ime])
            for ime in pogodjena_imena[:k]
        ]

    def predlozi_ispravku(self, unos, prag=0.3):
        grami_unosa = izdvoji_trigrame(unos)
        if not grami_unosa:
            return None

        kandidati = set()
        for gram in grami_unosa:
            kandidati.update(self.postings.get(gram, set()))

        najbolje_ime = None
        najbolji_kljuc = None
        najbolja_slicnost = 0.0

        for ime in kandidati:
            grami_imena = self.grami_po_imenu[ime]
            presek = len(grami_unosa & grami_imena)
            unija = len(grami_unosa) + len(grami_imena) - presek
            slicnost = presek / unija
            kljuc = (
                -slicnost,
                -self.ucestalosti[ime],
                ime
            )
            if najbolji_kljuc is None or kljuc < najbolji_kljuc:
                najbolji_kljuc = kljuc
                najbolje_ime = ime
                najbolja_slicnost = slicnost

        if najbolje_ime is None or najbolja_slicnost <= prag:
            return None
        return self.imena[najbolje_ime], najbolja_slicnost