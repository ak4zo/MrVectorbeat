def izdvoji_porodice(rang_lista, porodice):
    rezultat = []
    vidjene_porodice = set()

    for doc_id, skor in rang_lista:
        porodica = porodice[doc_id]

        if porodica in vidjene_porodice:
            continue

        vidjene_porodice.add(porodica)
        rezultat.append((doc_id, skor))

    return rezultat

def pretrazi(model, indeks, upit, porodice, mera="TF-IDF", k1=1.2, b=0.75):
    if mera == "TF-IDF":
        rang_lista = model.rangiraj_tfidf(indeks, upit)
    elif mera == "Kosinus":
        rang_lista = model.rangiraj_kosinus(indeks, upit)
    elif mera == "BM25":
        rang_lista = model.rangiraj(indeks, upit, k1=k1, b=b)
    else:
        raise ValueError("Nepoznata mjera rangiranja.")

    return izdvoji_porodice(rang_lista, porodice)