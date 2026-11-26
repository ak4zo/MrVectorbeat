import math
from collections import Counter
from mrvectorbeat.rangiranje import izdvoji_porodice

def napravi_profil(model, tokeni, dopada, ne_dopada):
    profil = {}

    for ids, faktor in ((dopada, 1.0), (ne_dopada, -0.5)):
        if not ids:
            continue
        for doc_id in ids:
            norma = model.norme_lnc[doc_id]
            if norma == 0:
                continue
            ucestalosti = Counter(tokeni[doc_id])

            for termin, tf in ucestalosti.items():
                tezina = (1 + math.log10(tf)) / norma
                doprinos = faktor * tezina / len(ids)
                profil[termin] = profil.get(termin, 0.0) + doprinos

    return {
        termin: tezina
        for termin, tezina in profil.items()
        if tezina != 0
    }


def napravi_plejlistu(model, indeks, tokeni, porodice, prikazani_ids, dopada, ne_dopada, k=10):
    if k <= 0:
        return [], [], False
    dopada = list(dict.fromkeys(dopada))
    ne_dopada = list(dict.fromkeys(ne_dopada))

    pretpostavljene_oznake = not dopada and not ne_dopada
    if pretpostavljene_oznake:
        dopada = list(prikazani_ids[:3])
    if not dopada:
        return [], [], pretpostavljene_oznake

    profil = napravi_profil(model, tokeni, dopada, ne_dopada)
    pozitivni_termini = {
        termin: tezina
        for termin, tezina in profil.items()
        if tezina > 0
    }

    najvaznije_reci = sorted(
        pozitivni_termini,
        key=lambda termin: (-pozitivni_termini[termin], termin)
    )[:10]

    iskljuceni_ids = list(prikazani_ids) + dopada + ne_dopada
    iskljucene_porodice = {porodice[doc_id] for doc_id in iskljuceni_ids}
    skorovi = {}

    for termin in pozitivni_termini:
        for doc_id, pozicije in indeks.dohvati_postings(termin):
            if porodice[doc_id] not in iskljucene_porodice:
                skorovi.setdefault(doc_id, 0.0)
    for termin, tezina_profila in profil.items():
        for doc_id, pozicije in indeks.dohvati_postings(termin):
            if doc_id not in skorovi:
                continue
            norma = model.norme_lnc[doc_id]
            if norma == 0:
                continue
            tezina_pesme = (1 + math.log10(len(pozicije))) / norma
            skorovi[doc_id] += tezina_profila * tezina_pesme

    rang_lista = sorted(
        ((doc_id, skor) for doc_id, skor in skorovi.items() if skor > 0),
        key=lambda par: (-par[1], par[0])
    )
    rezultat = izdvoji_porodice(rang_lista, porodice)[:k]

    return rezultat, najvaznije_reci, pretpostavljene_oznake