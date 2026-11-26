import math
from mrvectorbeat import rangiranje

def preciznost_na_5(rang_lista, ocene, prag_relevantnosti=1):
    pogodaka = sum(
        ocene.get(porodica, 0) >= prag_relevantnosti
        for porodica in rang_lista[:5]
    )

    return pogodaka / 5

def reciprocni_rang(rang_lista, ocene, prag_relevantnosti=1):
    for mesto, porodica in enumerate(rang_lista, start=1):
        if ocene.get(porodica, 0) >= prag_relevantnosti:
            return 1 / mesto

    return 0.0

def prosecna_preciznost(rang_lista, ocene, prag_relevantnosti=1):
    ukupno_relevantnih = sum(
        ocena >= prag_relevantnosti
        for ocena in ocene.values()
    )

    if ukupno_relevantnih == 0:
        return 0.0
    pogodaka = 0
    zbir_preciznosti = 0.0

    for mesto, porodica in enumerate(rang_lista, start=1):
        if ocene.get(porodica, 0) >= prag_relevantnosti:
            pogodaka += 1
            zbir_preciznosti += pogodaka / mesto

    return zbir_preciznosti / ukupno_relevantnih

def ndcg_na_5(rang_lista, ocene, prag_relevantnosti=1):
    dcg = 0.0

    for mesto, porodica in enumerate(rang_lista[:5], start=1):
        ocena = ocene.get(porodica, 0)
        if ocena >= prag_relevantnosti:
            dcg += ocena / math.log2(mesto + 1)

    idealne_ocene = sorted(
        (ocena for ocena in ocene.values() if ocena >= prag_relevantnosti),
        reverse=True
    )[:5]
    idealni_dcg = sum(
        ocena / math.log2(mesto + 1)
        for mesto, ocena in enumerate(idealne_ocene, start=1)
    )
    if idealni_dcg == 0:
        return 0.0

    return dcg / idealni_dcg

def izmeri(rang_lista, ocene, skup):
    prag = 2 if skup == "poznata_stavka" else 1
    return {
        "P@5": preciznost_na_5(rang_lista, ocene, prag),
        "RR": reciprocni_rang(rang_lista, ocene, prag),
        "AP": prosecna_preciznost(rang_lista, ocene, prag),
        "nDCG@5": ndcg_na_5(rang_lista, ocene, prag)
    }

def pripremi_upite(qrels, katalog):
    porodice_po_id = dict(zip(katalog["track_id"], katalog["porodica"]))
    podaci = qrels.copy()
    podaci["porodica"] = podaci["track_id"].map(porodice_po_id)
    nedostaju = podaci.loc[podaci["porodica"].isna(), "track_id"].unique()

    if len(nedostaju) > 0:
        raise ValueError(
            f"Qrels sadrži track_id koji nisu u katalogu: {list(nedostaju[:5])}"
        )
    upiti = []

    for (skup, upit, tipfeler), grupa in podaci.groupby(
        ["skup", "upit", "tipfeler"], sort=False
    ):
        ocene = grupa.groupby("porodica")["ocena"].max().to_dict()
        upiti.append({
            "skup": skup,
            "upit": upit,
            "tipfeler": int(tipfeler),
            "ocene": ocene
        })

    return upiti

def napravi_tabele(upiti, porodice):
    nazivi_grupa = [
        "Poznata stavka bez tipfelera",
        "Poznata stavka sa tipfelerom",
        "Tematski upiti"
    ]
    modeli = ["TF-IDF", "Kosinus", "BM25"]
    mere = ["P@5", "RR", "AP", "nDCG@5"]

    zbirovi = {
        grupa: {
            model: {mera: 0.0 for mera in mere}
            for model in modeli
        }
        for grupa in nazivi_grupa
    }
    brojevi = {grupa: 0 for grupa in nazivi_grupa}

    for podaci in upiti:
        if podaci["skup"] == "tema":
            grupa = "Tematski upiti"
        elif podaci["tipfeler"] == 1:
            grupa = "Poznata stavka sa tipfelerom"
        else:
            grupa = "Poznata stavka bez tipfelera"

        brojevi[grupa] += 1

        for model in modeli:
            rang_porodica = [
                porodice[doc_id]
                for doc_id, skor in podaci["rang_liste"][model]
            ]
            metrike = izmeri(rang_porodica, podaci["ocene"], podaci["skup"])
            for mera, vrednost in metrike.items():
                zbirovi[grupa][model][mera] += vrednost

    tabele = {}

    for grupa in nazivi_grupa:
        redovi = []
        broj = brojevi[grupa]
        for model in modeli:
            prosek = {
                mera: zbirovi[grupa][model][mera] / broj if broj else 0.0
                for mera in mere
            }
            redovi.append({
                "Model": model,
                "P@5": prosek["P@5"],
                "MRR": prosek["RR"],
                "MAP": prosek["AP"],
                "nDCG@5": prosek["nDCG@5"]
            })
        tabele[grupa] = {
            "broj_upita": broj,
            "redovi": redovi
        }

    return tabele

def ispitaj_bm25(model, indeks, upiti, porodice):
    k1_vrednosti = [0.05, 0.1, 0.2, 0.3, 0.6, 1.2, 1.8, 2.4]
    b_vrednosti = [0.0, 0.5, 0.75, 1.0]

    test_upiti = [
        podaci
        for podaci in upiti
        if podaci["skup"] == "poznata_stavka" and podaci["tipfeler"] == 0
    ]
    if not test_upiti:
        raise ValueError("Nema upita za poznatu stavku bez tipfelera.")

    rezultati = []

    for b in b_vrednosti:
        for k1 in k1_vrednosti:
            zbir_rr = 0.0
            for podaci in test_upiti:
                rang_lista = rangiranje.pretrazi(
                    model, indeks, podaci["upit"], porodice, "BM25", k1=k1, b=b
                )
                rang_porodica = [
                    porodice[doc_id]
                    for doc_id, skor in rang_lista
                ]
                zbir_rr += reciprocni_rang(rang_porodica, podaci["ocene"], 2)

            mrr = zbir_rr / len(test_upiti)
            rezultati.append({"k1": k1, "b": b, "MRR": mrr})
            print(f"BM25 parametri: k1={k1}, b={b}, MRR={mrr:.6f}")

    najbolji = max(rezultati, key=lambda red: red["MRR"])
    parametri = {
        "k1": najbolji["k1"],
        "b": najbolji["b"]
    }

    return rezultati, parametri
