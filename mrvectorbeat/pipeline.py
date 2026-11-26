# mrvectorbeat/pipeline.py
#
# SABLON. Ovde su samo IMENA funkcija i opis sta svaka treba da radi -
# tela su prazna (pass), pa se svaka funkcija moze pozvati bez greske,
# ali jos nista ne radi.
#
# VAZNO: ovo NISU fiksne funkcije. Imena, parametri i ono sto funkcija
# vraca su samo PREDLOG - slobodno ih menjajte, dodajte nove ili
# izbacite one koje vam ne trebaju, kako vam odgovara.
#
# Ideja ovog fajla: za svaki model postoji par funkcija
#   napravi_X() - gradi model JEDNOM i cuva ga u artifacts/
#                 (poziva je scripts/pripremi.py)
#   ucitaj_X()  - cita vec sacuvan model iz artifacts/
#                 (poziva je app.py)
# Tako aplikacija nikad ne gradi nista iznova pri svakom kliku.

# OVDE IDU importi vasih modula, npr.:
#   from mrvectorbeat import tekst, trie, indeks, ...
from pathlib import Path
import pandas as pd
import pickle
import json
from mrvectorbeat.katalog import procisti_katalog
from mrvectorbeat.tekst import obradi_tekst, stemuj_rec, obradi_tekst_sa_rasponima
from mrvectorbeat.trie import Trie
from mrvectorbeat.kgram import KGramIndeks
from mrvectorbeat.indeks import PozicioniIndeks
from mrvectorbeat.tfidf import TfidfModel
from mrvectorbeat.bm25 import BM25Model
from mrvectorbeat import evaluacija, rangiranje
from mrvectorbeat.jezicki import JezickiModel
from mrvectorbeat.pagerank import izracunaj_pagerank

KOREN = Path(__file__).resolve().parent.parent
ARTIFACTS = KOREN / "artifacts"

# Kolone koje zadrzavamo u katalogu. Sve ostalo iz CSV-a nam ne treba.
# Kartice u prikaz.py ocekuju bar: track_name, track_artist, godina,
# playlist_genre, tempo.
KOLONE = [
    "track_id",           # jedinstveni ID pesme, kljuc za sve kasnije
    "track_name",
    "track_artist",
    "lyrics",
    "track_album_name",
    "godina",             # ovu kolonu pravimo mi
    "playlist_genre",
    "playlist_subgenre",
    "track_popularity",
    "duration_ms",
    "danceability",
    "energy",
    "loudness",
    "speechiness",
    "acousticness",
    "instrumentalness",
    "liveness",
    "valence",
    "tempo",
    "porodica",           # ovu kolonu pravimo mi - isti kljuc za razlicite
                          # verzije iste pesme
]


def napravi_katalog():
    df = pd.read_csv(KOREN / "data" / "spotify_songs.csv")
    katalog = procisti_katalog(df)
    katalog = katalog[KOLONE].reset_index(drop=True)

    ARTIFACTS.mkdir(parents=True, exist_ok=True)
    katalog.to_parquet(ARTIFACTS / "katalog.parquet", index=False)
    print(f"Katalog: {len(df)} redova -> {len(katalog)} redova")

    return katalog


def ucitaj_katalog():
    return pd.read_parquet(ARTIFACTS / "katalog.parquet")


def napravi_tokene():
    katalog = ucitaj_katalog()
    tokeni = []
    rasponi = []
    for stihovi in katalog["lyrics"]:
        tokeni_pesme, rasponi_pesme = obradi_tekst_sa_rasponima(stihovi)
        tokeni.append(tokeni_pesme)
        rasponi.append(rasponi_pesme)

    print(stemuj_rec.cache_info())

    ARTIFACTS.mkdir(parents=True, exist_ok=True)
    with open(ARTIFACTS / "tokeni.pkl", "wb") as fajl:
        pickle.dump(tokeni, fajl)
    with open(ARTIFACTS / "rasponi.pkl", "wb") as fajl:
        pickle.dump(rasponi, fajl)
    ukupan_broj = sum(len(lista) for lista in tokeni)

    print(
        f"Tokeni: {len(tokeni)} pjesama, "
        f"{ukupan_broj} obrađenih tokena"
    )
    print(
        f"Rasponi: sačuvane originalne pozicije "
        f"za {ukupan_broj} tokena"
    )

    return tokeni



def ucitaj_tokene():
    with open(ARTIFACTS / "tokeni.pkl", "rb") as fajl:
        return pickle.load(fajl)

def ucitaj_raspone():
    with open(ARTIFACTS / "rasponi.pkl", "rb") as fajl:
        return pickle.load(fajl)

def napravi_trie():
    katalog = ucitaj_katalog()
    stabla = {
        "Pesme": Trie(),
        "Izvođači": Trie(),
        "Pesme_obrnuto": Trie(obrnuto=True),
        "Izvođači_obrnuto": Trie(obrnuto=True)
    }
    for ime in katalog["track_name"].dropna():
        stabla["Pesme"].dodaj(ime)
        stabla["Pesme_obrnuto"].dodaj(ime)
    for ime in katalog["track_artist"].dropna():
        stabla["Izvođači"].dodaj(ime)
        stabla["Izvođači_obrnuto"].dodaj(ime)

    ARTIFACTS.mkdir(parents=True, exist_ok=True)
    with open(ARTIFACTS / "trie.pkl", "wb") as fajl:
        pickle.dump(stabla, fajl)
    print("Trie: napravljena stabla pjesama i izvođača")

    return stabla



def ucitaj_trie():
    with open(ARTIFACTS / "trie.pkl", "rb") as fajl:
        return pickle.load(fajl)


def ucitaj_porodice():
    """Vraca recnik track_id -> porodica."""
    pass


def ucitaj_popularnost():
    """Vraca recnik ime (pesma ili izvodjac) -> popularnost."""
    pass


def napravi_kgram():
    katalog = ucitaj_katalog()
    indeksi = {
        "Pesme": KGramIndeks(),
        "Izvođači": KGramIndeks()
    }

    for ime in katalog["track_name"].dropna():
        indeksi["Pesme"].dodaj(ime)
    for ime in katalog["track_artist"].dropna():
        indeksi["Izvođači"].dodaj(ime)

    ARTIFACTS.mkdir(parents=True, exist_ok=True)
    with open(ARTIFACTS / "kgram.pkl", "wb") as fajl:
        pickle.dump(indeksi, fajl)

    for tip, indeks in indeksi.items():
        print(
            f"K-gram ({tip}): "
            f"{len(indeks.imena)} različitih imena, "
            f"{len(indeks.postings)} različitih trigrama"
        )
    return indeksi


def ucitaj_kgram():
    with open(ARTIFACTS / "kgram.pkl", "rb") as fajl:
        return pickle.load(fajl)


def napravi_indeks():
    tokeni = ucitaj_tokene()
    indeks = PozicioniIndeks(tokeni)

    ARTIFACTS.mkdir(parents=True, exist_ok=True)
    with open(ARTIFACTS / "indeks.pkl", "wb") as fajl:
        pickle.dump(indeks, fajl)

    broj_postings_zapisa = sum(
        len(lista)
        for lista in indeks.postings.values()
    )
    print(
        f"Pozicioni indeks: "
        f"{indeks.broj_dokumenata} pjesama, "
        f"{len(indeks.postings)} različitih termina, "
        f"{broj_postings_zapisa} postings zapisa"
    )
    return indeks


def ucitaj_indeks():
    with open(ARTIFACTS / "indeks.pkl", "rb") as fajl:
        return pickle.load(fajl)


def napravi_tfidf():
    indeks = ucitaj_indeks()
    model = TfidfModel(indeks)

    ARTIFACTS.mkdir(parents=True, exist_ok=True)

    with open(ARTIFACTS / "tfidf.pkl", "wb") as fajl:
        pickle.dump(model, fajl)

    print(f"TF-IDF priprema: {len(model.idf)} termina, {len(model.norme_lnc)} normi pjesama")

    return model



def ucitaj_tfidf():
    with open(ARTIFACTS / "tfidf.pkl", "rb") as fajl:
        return pickle.load(fajl)


def napravi_bm25():
    indeks = ucitaj_indeks()
    model = BM25Model(indeks)

    ARTIFACTS.mkdir(parents=True, exist_ok=True)
    with open(ARTIFACTS / "bm25.pkl", "wb") as fajl:
        pickle.dump(model, fajl)

    print(f"BM25: {model.broj_dokumenata} pjesama, {len(model.idf)} termina, prosječna dužina {model.prosecna_duzina:.2f}")
    return model


def ucitaj_bm25():
    with open(ARTIFACTS / "bm25.pkl", "rb") as fajl:
        return pickle.load(fajl)


def ucitaj_qrels(skup=None):
    qrels = pd.read_csv(
        KOREN / "data" / "qrels.csv",
        dtype={"track_id": str},
        keep_default_na=False
    )
    if skup is not None:
        qrels = qrels[qrels["skup"] == skup]

    return qrels.reset_index(drop=True)


def napravi_evaluaciju():
    katalog = ucitaj_katalog()
    indeks = ucitaj_indeks()
    tfidf_model = ucitaj_tfidf()
    bm25_model = ucitaj_bm25()
    qrels = ucitaj_qrels()
    upiti = evaluacija.pripremi_upite(qrels, katalog)
    porodice = katalog["porodica"].tolist()

    grafik_bm25, parametri_bm25 = evaluacija.ispitaj_bm25(
        bm25_model, indeks, upiti, porodice
    )
    k1 = parametri_bm25["k1"]
    b = parametri_bm25["b"]
    print(f"Izabrani BM25 parametri: k1={k1}, b={b}")

    modeli = {
        "TF-IDF": tfidf_model,
        "Kosinus": tfidf_model,
        "BM25": bm25_model
    }

    for broj, podaci in enumerate(upiti, start=1):
        rang_liste = {}
        for mera, model in modeli.items():
            rang_liste[mera] = rangiranje.pretrazi(
                model, indeks, podaci["upit"], porodice, mera, k1=k1, b=b
            )
        podaci["rang_liste"] = rang_liste
        print(f"Evaluacija: obrađen upit {broj}/{len(upiti)}")

    rezultat = {
        "upiti": upiti,
        "bm25_parametri": parametri_bm25,
        "grafik_bm25": grafik_bm25
    }

    ARTIFACTS.mkdir(parents=True, exist_ok=True)
    with open(ARTIFACTS / "evaluacija.pkl", "wb") as fajl:
        pickle.dump(rezultat, fajl)
    print(f"Evaluacija: sačuvane rang-liste za {len(upiti)} upita i 3 modela")

    return rezultat


def ucitaj_evaluaciju():
    with open(ARTIFACTS / "evaluacija.pkl", "rb") as fajl:
        return pickle.load(fajl)


def napravi_jezicki(mu=1000.0):
    indeks = ucitaj_indeks()
    model = JezickiModel(indeks)

    ARTIFACTS.mkdir(parents=True, exist_ok=True)
    with open(ARTIFACTS / "jezicki.pkl", "wb") as fajl:
        pickle.dump(model, fajl)
    print(f"Jezički model: {len(model.duzine)} pjesama, {len(model.ucestalosti_korpusa)} termina, {model.ukupno_tokena} tokena")

    return model


def ucitaj_jezicki():
    with open(ARTIFACTS / "jezicki.pkl", "rb") as fajl:
        return pickle.load(fajl)


def ucitaj_graf():
    with open(KOREN / "data" / "crawler" / "graf.json", encoding="utf-8") as fajl:
        return json.load(fajl)


def napravi_rangove():
    graf = ucitaj_graf()
    rangovi, iteracije = izracunaj_pagerank(graf)
    dolazne = {url: set() for url in graf["cvorovi"]}

    for izvor, odredista in graf["veze"].items():
        for odrediste in set(odredista):
            dolazne[odrediste].add(izvor)

    izvodjaci = []

    for url, cvor in graf["cvorovi"].items():
        for ime in cvor["izvodjaci"]:
            izvodjaci.append({
                "ime": ime,
                "url": url,
                "skor": rangovi[url],
                "dolaznih": len(dolazne[url])
            })
    izvodjaci.sort(
        key=lambda red: (-red["skor"], red["ime"].casefold(), red["url"])
    )

    vidjeni = set()
    rang_lista = []

    for red in izvodjaci:
        if red["ime"] not in vidjeni:
            rang_lista.append(red)
            vidjeni.add(red["ime"])

    rezultat = {
        "rangovi": rangovi,
        "izvodjaci": rang_lista,
        "dolazne": dolazne,
        "izlaznih": {
            url: len(set(graf["veze"].get(url, [])))
            for url in graf["cvorovi"]
        },
        "iteracije": iteracije,
        "d": 0.85
    }

    ARTIFACTS.mkdir(parents=True, exist_ok=True)
    with open(ARTIFACTS / "rangovi.pkl", "wb") as fajl:
        pickle.dump(rezultat, fajl)

    print(f"PageRank: {len(rangovi)} čvorova, {iteracije} iteracija")
    print(f"Zbir rangova: {sum(rangovi.values()):.12f}")
    print(f"Rangirano izvođača iz kataloga: {len(rang_lista)}")

    return rezultat



def ucitaj_rangove():
    with open(ARTIFACTS / "rangovi.pkl", "rb") as fajl:
        return pickle.load(fajl)


def napravi_kdrvo():
    """Gradi k-d stablo nad audio-osobinama kataloga i snima ga u
    artifacts/."""
    pass


def ucitaj_kdrvo():
    """Cita gotovo k-d stablo iz artifacts/."""
    pass


def napravi_semantiku():
    """Gradi semanticki model nad katalogom i snima ga u artifacts/."""
    pass


def ucitaj_semantiku():
    """Cita gotov semanticki model iz artifacts/."""
    pass


def napravi_rag_korpus():
    """Gradi korpus za AI DJ Bot-a i snima ga u artifacts/."""
    pass


def ucitaj_rag_korpus():
    """Cita gotov RAG korpus iz artifacts/."""
    pass


def napravi_hibrid_evaluaciju():
    """Racuna metrike hibridne pretrage nad qrels i snima tabelu u
    artifacts/."""
    pass


def ucitaj_hibrid_evaluaciju():
    """Cita gotovu tabelu metrika hibridne pretrage iz artifacts/."""
    pass


def napravi_autoplay():
    """Gradi Autoplay nad data/music4all_istorija.csv i snima ga u
    artifacts/."""
    pass


def ucitaj_autoplay():
    """Cita gotov Autoplay iz artifacts/."""
    pass
