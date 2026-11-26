import heapq
from itertools import count

def normalizuj_ime(ime):
    return ime.lower().replace("'", "").replace("\u2019", "")



class Cvor:
    def __init__(self):
        self.deca = {}
        self.ime = None
        self.ucestalost = 0
        self.max_ucestalost = 0

class Trie:
    def __init__(self, obrnuto = False):
        self.koren = Cvor()
        self.obrnuto = obrnuto

    def pripremi_putanju(self, ime):
        putanja = normalizuj_ime(ime)
        if self.obrnuto:
            return putanja[::-1]

        return putanja

    def dodaj(self, ime):
        cvor = self.koren
        putanja = [cvor]
        for slovo in self.pripremi_putanju(ime):
            if slovo not in cvor.deca:
                cvor.deca[slovo] = Cvor()
            cvor = cvor.deca[slovo]
            putanja.append(cvor)

        if cvor.ime is None:
            cvor.ime = ime
        cvor.ucestalost += 1
        for predak in putanja:
            predak.max_ucestalost = max(
                predak.max_ucestalost,
                cvor.ucestalost
            )

    def nadji_prefiks(self, prefiks):
        cvor = self.koren
        for slovo in self.pripremi_putanju(prefiks):
            if slovo not in cvor.deca:
                return None
            cvor = cvor.deca[slovo]

        return cvor

    def predlozi(self, prefiks, k=10):
        if k <= 0:
            return []
        pocetni = self.nadji_prefiks(prefiks)
        if pocetni is None:
            return []

        red = []
        brojac = count()
        rezultat = []

        heapq.heappush(
            red,
            (-pocetni.max_ucestalost, next(brojac), False, pocetni)
        )
        while red and len(rezultat) < k:
            _, _, gotovo_ime, cvor = heapq.heappop(red)
            if gotovo_ime:
                rezultat.append((cvor.ime, cvor.ucestalost))
                continue
            if cvor.ime is not None:
                heapq.heappush(
                    red,
                    (-cvor.ucestalost, next(brojac), True, cvor)
                )
            for dete in cvor.deca.values():
                heapq.heappush(
                    red,
                    (-dete.max_ucestalost, next(brojac), False, dete)
                )

        return rezultat

    def pretrazi_obrazac(self, obrazac, k=10):
        if self.obrnuto:
            if obrazac.count("*") != 1 or not obrazac.startswith("*"):
                raise ValueError(
                    "Obrnuto stablo podržava samo *završetak. "
                    "Za početak* koristi obično stablo, "
                    "a za ostale obrasce k-gramski indeks."
                )
            zavrsetak = obrazac[1:]
            return self.predlozi(zavrsetak, k)

        if obrazac.count("*") != 1 or not obrazac.endswith("*"):
            raise ValueError(
                "Obično stablo podržava samo početak*. "
                "Za *završetak koristi obrnuto stablo, "
                "a za ostale obrasce k-gramski indeks."
            )
        prefiks = obrazac[:-1]
        return self.predlozi(prefiks, k)