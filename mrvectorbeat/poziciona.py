from mrvectorbeat.tekst import obradi_tekst
from mrvectorbeat.bulova import pretrazi


def spoji_pozicije(poceci, sledece_pozicije, pomeraj):
    rezultat = []
    i = 0
    j = 0

    while i < len(poceci) and j < len(sledece_pozicije):
        trazena_pozicija = poceci[i] + pomeraj

        if trazena_pozicija == sledece_pozicije[j]:
            rezultat.append(poceci[i])
            i += 1
            j += 1
        elif trazena_pozicija < sledece_pozicije[j]:
            i += 1
        else:
            j += 1

    return rezultat


def pretrazi_frazu(indeks, upit):
    termini = obradi_tekst(upit)
    if not termini:
        return {}

    kandidati = pretrazi(indeks, upit, operator="AND")
    rezultat = {}
    for doc_id in kandidati:
        poceci = indeks.dohvati_pozicije(
            termini[0], doc_id
        )
        for pomeraj, termin in enumerate(termini[1:], start=1):
            sledece_pozicije = indeks.dohvati_pozicije(
                termin, doc_id
            )
            poceci = spoji_pozicije(
                poceci,
                sledece_pozicije,
                pomeraj
            )
            if not poceci:
                break
        if poceci:
            rezultat[doc_id] = poceci

    return rezultat

def nadji_bliske_parove(prva, druga, prag, isti_termin=False):
    parovi = []
    levo = 0

    for pozicija_prve in prva:
        while (
            levo < len(druga)
            and druga[levo] <= pozicija_prve - prag
        ):
            levo += 1

        j = levo

        while (
            j < len(druga)
            and druga[j] < pozicija_prve + prag
        ):
            pozicija_druge = druga[j]
            if isti_termin:
                if pozicija_prve < pozicija_druge:
                    parovi.append(
                        (pozicija_prve, pozicija_druge)
                    )
            else:
                parovi.append(
                    (pozicija_prve, pozicija_druge)
                )

            j += 1

    return parovi


def pretrazi_blizinu(indeks, upit, prag=3):
    termini = obradi_tekst(upit)

    if not termini:
        return {}

    if len(termini) != 2:
        raise ValueError("Pretraga po blizini zahtijeva tačno dva termina nakon obrade upita.")
    if prag <= 0:
        raise ValueError("Prag rastojanja mora biti pozitivan.")

    prvi, drugi = termini
    kandidati = pretrazi(indeks, upit, operator="AND")
    rezultat = {}

    for doc_id in kandidati:
        prve_pozicije = indeks.dohvati_pozicije(
            prvi, doc_id
        )
        druge_pozicije = indeks.dohvati_pozicije(
            drugi, doc_id
        )
        parovi = nadji_bliske_parove(
            prve_pozicije,
            druge_pozicije,
            prag,
            isti_termin=(prvi == drugi)
        )
        if parovi:
            rezultat[doc_id] = parovi

    return rezultat