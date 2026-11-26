import math
from collections import Counter
from html import escape
from mrvectorbeat.rangiranje import izdvoji_porodice

def slicne_pesme(model, indeks, tokeni_pesme, doc_id, porodice, k=10):
    if k <= 0:
        return []

    norma_izabrane = model.norme_lnc[doc_id]
    if norma_izabrane == 0:
        return []

    ucestalosti = Counter(tokeni_pesme)
    porodica_izabrane = porodice[doc_id]
    skorovi = {}

    for termin, tf in ucestalosti.items():
        tezina_izabrane = (1 + math.log10(tf)) / norma_izabrane
        for drugi_id, pozicije in indeks.dohvati_postings(termin):
            if porodice[drugi_id] == porodica_izabrane:
                continue

            norma_druge = model.norme_lnc[drugi_id]
            if norma_druge == 0:
                continue

            tf_druge = len(pozicije)
            tezina_druge = (1 + math.log10(tf_druge)) / norma_druge
            skorovi[drugi_id] = (
                skorovi.get(drugi_id, 0.0)
                + tezina_izabrane * tezina_druge
            )
    rang_lista = sorted(skorovi.items(), key=lambda par: (-par[1], par[0]))

    return izdvoji_porodice(rang_lista, porodice)[:k]

def doprinosi_termina(model, prvi_tokeni, drugi_tokeni, prvi_id, drugi_id, k=10):
    prve_ucestalosti = Counter(prvi_tokeni)
    druge_ucestalosti = Counter(drugi_tokeni)

    prva_norma = model.norme_lnc[prvi_id]
    druga_norma = model.norme_lnc[drugi_id]

    if prva_norma == 0 or druga_norma == 0:
        return 0.0, []

    doprinosi = []

    for termin, prvi_tf in prve_ucestalosti.items():
        drugi_tf = druge_ucestalosti.get(termin, 0)

        if drugi_tf == 0:
            continue

        prva_tezina = (1 + math.log10(prvi_tf)) / prva_norma
        druga_tezina = (1 + math.log10(drugi_tf)) / druga_norma
        doprinos = prva_tezina * druga_tezina

        doprinosi.append({
            "Termin": termin,
            "Broj u prvoj": prvi_tf,
            "Broj u drugoj": drugi_tf,
            "Doprinos": doprinos
        })

    ukupna_slicnost = sum(red["Doprinos"] for red in doprinosi)

    doprinosi.sort(key=lambda red: (-red["Doprinos"], red["Termin"]))

    for red in doprinosi:
        red["Udio u sličnosti (%)"] = 100 * red["Doprinos"] / ukupna_slicnost

    return ukupna_slicnost, doprinosi[:k]

def istakni_termine(stihovi, tokeni, rasponi, termini):
    trazeni = set(termini)
    delovi = []
    prethodni_kraj = 0

    for token, (pocetak, kraj) in zip(tokeni, rasponi):
        if token not in trazeni:
            continue

        delovi.append(escape(stihovi[prethodni_kraj:pocetak]))
        rec = escape(stihovi[pocetak:kraj])
        delovi.append(
            f"<mark style='background:#ffe082;color:#171717'>{rec}</mark>"
        )
        prethodni_kraj = kraj

    delovi.append(escape(stihovi[prethodni_kraj:]))
    return "<div style='white-space:pre-wrap;line-height:1.7'>" + "".join(delovi) + "</div>"