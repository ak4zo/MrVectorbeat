from mrvectorbeat.tekst import obradi_tekst

def presek(prva, druga):
    rezultat = []
    i = 0
    j = 0

    while i < len(prva) and j < len(druga):
        if prva[i] == druga[j]:
            rezultat.append(prva[i])
            i += 1
            j += 1
        elif prva[i] < druga[j]:
            i += 1
        else:
            j += 1
    return rezultat


def unija(prva, druga):
    rezultat = []
    i = 0
    j = 0

    while i < len(prva) and j < len(druga):
        if prva[i] == druga[j]:
            rezultat.append(prva[i])
            i += 1
            j += 1
        elif prva[i] < druga[j]:
            rezultat.append(prva[i])
            i += 1
        else:
            rezultat.append(druga[j])
            j += 1

    while i < len(prva):
        rezultat.append(prva[i])
        i += 1
    while j < len(druga):
        rezultat.append(druga[j])
        j += 1
    return rezultat


def razlika(prva, druga):
    rezultat = []
    i = 0
    j = 0

    while i < len(prva) and j < len(druga):
        if prva[i] == druga[j]:
            i += 1
            j += 1
        elif prva[i] < druga[j]:
            rezultat.append(prva[i])
            i += 1
        else:
            j += 1

    while i < len(prva):
        rezultat.append(prva[i])
        i += 1
    return rezultat

def pretrazi(indeks, upit, operator="AND"):
    operator = operator.upper()

    if operator not in ("AND", "OR", "NOT"):
        raise ValueError("Podržani operatori su AND, OR i NOT.")

    termini = obradi_tekst(upit)

    if not termini:
        return []

    postings_liste = [
        indeks.dohvati_postings(termin)
        for termin in termini
    ]

    if operator == "AND":
        postings_liste.sort(key=len)

        if not postings_liste[0]:
            return []

    rezultat = [
        doc_id
        for doc_id, pozicije in postings_liste[0]
    ]

    for postings in postings_liste[1:]:
        if operator in ("AND", "NOT") and not rezultat:
            break

        doc_ids = [
            doc_id
            for doc_id, pozicije in postings
        ]

        if operator == "AND":
            rezultat = presek(rezultat, doc_ids)
        elif operator == "OR":
            rezultat = unija(rezultat, doc_ids)
        else:
            rezultat = razlika(rezultat, doc_ids)

    return rezultat