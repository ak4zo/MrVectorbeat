# app.py
#
# SABLON aplikacije. Bocna traka i sve strane vec postoje, ali su strane
# prazne - na svakoj je samo naslov i komentar koje gotove funkcije tu
# mozete koristiti.
#
# Funkcije za ucitavanje (ucitaj_X ispod) pozivaju pipeline.ucitaj_X().
# Dok su one u pipeline.py prazne, vracaju None - aplikacija se pokrece
# bez greske, samo jos nema sta da prikaze.
#
# VAZNO: ovo nije fiksno - imena funkcija, sta primaju i sta vracaju su
# samo PREDLOG, menjajte ih kako vam odgovara.
#
# Pokretanje iz korena projekta:
#   streamlit run app.py

import streamlit as st
import pandas as pd
import re
from st_keyup import st_keyup

from mrvectorbeat import pipeline, prikaz, tekst, bulova, isecak, poziciona, rangiranje, slicnost, evaluacija, jezicki, prosirenje, plejlista
from mrvectorbeat.pagerank import slicni_izvodjaci

# OVDE IDU importi vasih modula, npr.:
#   from mrvectorbeat import tekst, upit, indeks, tfidf, bm25, ...

st.set_page_config(page_title="Mr Vectorbeat", layout="wide")
st.markdown(prikaz.CSS, unsafe_allow_html=True)


# --- Ucitavanje modela ---------------------------------------------------
#
# Svaka funkcija je obavijena dekoratorom da se ucita SAMO JEDNOM, a ne
# pri svakom kliku:
#   @st.cache_data      - za tabele i recnike (pandas DataFrame, dict)
#   @st.cache_resource  - za modele (objekti klasa, FAISS indeks, ...)

@st.cache_resource
def ucitaj_indeks():
    return pipeline.ucitaj_indeks()


@st.cache_resource
def ucitaj_trie():
    return pipeline.ucitaj_trie()


@st.cache_data
def ucitaj_katalog():
    return pipeline.ucitaj_katalog()

@st.cache_resource
def ucitaj_raspone():
    return pipeline.ucitaj_raspone()

@st.cache_data
def ucitaj_izvodjace():
    pass


@st.cache_data
def broj_reci():
    pass


@st.cache_resource
def ucitaj_tfidf():
    return pipeline.ucitaj_tfidf()


@st.cache_resource
def ucitaj_bm25():
    return pipeline.ucitaj_bm25()


@st.cache_data
def ucitaj_evaluaciju():
    return pipeline.ucitaj_evaluaciju()


@st.cache_data
def ucitaj_qrels():
    return pipeline.ucitaj_qrels()


@st.cache_data
def ucitaj_graf():
    return pipeline.ucitaj_graf()


@st.cache_resource
def ucitaj_kgram():
    return pipeline.ucitaj_kgram()


@st.cache_data
def ucitaj_porodice():
    return pipeline.ucitaj_porodice()


@st.cache_data
def ucitaj_popularnost():
    return pipeline.ucitaj_popularnost()


@st.cache_resource
def ucitaj_kdrvo():
    return pipeline.ucitaj_kdrvo()


@st.cache_resource
def ucitaj_semantiku():
    return pipeline.ucitaj_semantiku()


@st.cache_resource
def ucitaj_rag_korpus():
    return pipeline.ucitaj_rag_korpus()


@st.cache_resource
def ucitaj_autoplay():
    return pipeline.ucitaj_autoplay()


@st.cache_data
def ucitaj_hibrid_evaluaciju():
    return pipeline.ucitaj_hibrid_evaluaciju()


@st.cache_resource
def ucitaj_sbert():
    pass


@st.cache_resource
def zagrej_ollama():
    pass


@st.cache_data
def ucitaj_labele_pesama():
    pass


@st.cache_data
def ucitaj_labele_autoplay():
    pass


@st.cache_data
def ucitaj_katalog_po_id():
    pass


@st.cache_resource
def ucitaj_jezicki():
    return pipeline.ucitaj_jezicki()


@st.cache_resource
def ucitaj_tokene_po_pesmi():
    return pipeline.ucitaj_tokene()

@st.cache_resource
def ucitaj_parametre_bm25():
    return pipeline.ucitaj_evaluaciju()["bm25_parametri"]

@st.cache_resource
def ucitaj_rangove():
    return pipeline.ucitaj_rangove()


@st.cache_data
def ucitaj_audio_vektore():
    pass


@st.cache_data
def ucitaj_sbert_vektore():
    pass


# ind = ucitaj_indeks()
# stablo = ucitaj_trie()
# kgram_indeks = ucitaj_kgram()
# porodice = ucitaj_porodice()
# df = ucitaj_katalog()
# izvodjaci = ucitaj_izvodjace()
# SBERT i Ollama se ucitavaju odmah pri pokretanju - trebaju i "Po smislu"
# i "AI DJ Bot", pa cekanje ide na start, a ne na prvi upit.
ucitaj_sbert()
zagrej_ollama()


# --- Bocna traka -------------------------------------------------------

with st.sidebar:
    st.markdown(prikaz.LOGO, unsafe_allow_html=True)

    strana = st.radio("Izaberite stranu", ["Obrada teksta", "Pretraga", "Stihovi", "Jezicki model", "Evaluacija",
                                           "Izvodjaci", "Katalog", "Radio", "Po smislu", "AI DJ Bot",
                                           "Hibridna pretraga", "Klasteri", "Autoplay"])

    st.divider()
    st.caption("Ucitani indeksi")
    # OVDE IDE statistika preko prikaz.statistika(labela, broj):
    #   prikaz.statistika("Pesama", len(df))
    #   prikaz.statistika("Izvodjaca", len(izvodjaci))
    #   prikaz.statistika("Reci u indeksu", broj_reci())

def sacuvaj_oznaku(doc_id):
    oznaka = st.session_state[f"ukus_{doc_id}"]
    if oznaka == "Bez oznake":
        st.session_state["oznake_ukusa"].pop(doc_id, None)
    else:
        st.session_state["oznake_ukusa"][doc_id] = oznaka


def obrisi_oznake_ukusa():
    st.session_state["oznake_ukusa"] = {}
    for kljuc in list(st.session_state):
        if kljuc.startswith("ukus_"):
            del st.session_state[kljuc]

# --- Pretraga ----------------------------------------------------------



if strana == "Pretraga":
    stablo = ucitaj_trie()
    st.title("Pretraga")
    st.caption("Kucajte naziv pesme ili izvodjaca.")

    tip = st.radio(
        "Pretražuj",
        ["Pesme", "Izvođači"],
        horizontal=True
    )
    unos = st_keyup(
        "Naziv:",
        debounce=250,
        key="pretraga_imena"
    )
    if unos and unos.strip():
        prefiks = re.sub(r"\*+", "*", unos.strip())
        if "*" not in prefiks:
            predlozi = stablo[tip].predlozi(prefiks, k=10)
        elif prefiks.count("*") == 1 and prefiks.endswith("*"):
            predlozi = stablo[tip].pretrazi_obrazac(prefiks, k=10)
        elif prefiks.count("*") == 1 and prefiks.startswith("*"):
            predlozi = stablo[tip + "_obrnuto"].pretrazi_obrazac(prefiks, k=10)
        else:
            kgram_indeks = ucitaj_kgram()
            predlozi = kgram_indeks[tip].pretrazi_obrazac(prefiks, k=10)
        
        if predlozi:
            for ime, ucestalost in predlozi:
                prikaz.sugestija(
                    ime,
                    prefiks,
                    f"{tip} · {ucestalost} pojavljivanja"
                )
        else:
            st.info("Nema rezultata za ovaj unos.")
            if "*" not in prefiks:
                kgram_indeks = ucitaj_kgram()
                ispravka = kgram_indeks[tip].predlozi_ispravku(
                    prefiks,
                    prag=0.3
                )
                if ispravka is not None:
                    ime, slicnost = ispravka
                    st.write(f"Da li ste mislili: **{ime}**?")
                    st.caption(f"Žakardova sličnost: {slicnost:.3f}")


# --- Katalog -----------------------------------------------------------

elif strana == "Katalog":
    df = ucitaj_katalog()
    st.title("Katalog")

    zanrovi = sorted(df["playlist_genre"].dropna().unique())
    zanr = st.selectbox(
        "Žanr",
        ["Svi žanrovi"] + zanrovi
    )

    sortiranja = {
        "Popularnost": "track_popularity",
        "Godina izdanja": "godina",
        "Tempo": "tempo"
    }
    sortiranje = st.selectbox(
        "Sortiraj po",
        list(sortiranja)
    )
    rastuce = st.checkbox("Rastući redoslijed", value=False)

    po_strani = st.selectbox(
        "Broj pjesama po strani",
        [12, 24, 48]
    )

    izbor = df
    if zanr != "Svi žanrovi":
        izbor = izbor[izbor["playlist_genre"] == zanr]
    izbor = izbor.sort_values(
        sortiranja[sortiranje],
        ascending=rastuce,
        na_position="last",
        kind="stable"
    )

    ukupno = len(izbor)
    if ukupno == 0:
        st.info("Nema pjesama za izabrane filtere.")
    else:
        broj_strana = (ukupno + po_strani - 1) // po_strani

        strana_kataloga = st.selectbox(
            "Stranica",
            range(1, broj_strana + 1),
            key=f"katalog_strana_{zanr}_{sortiranje}_{rastuce}_{po_strani}"
        )
        st.caption(
            f"Ukupno pjesama: {ukupno} | "
            f"Strana {strana_kataloga} od {broj_strana}"
        )

        pocetak = (strana_kataloga - 1) * po_strani
        kraj = pocetak + po_strani
        pesme_na_strani = izbor.iloc[pocetak:kraj]

        for pozicija, (_, pesma) in enumerate(
            pesme_na_strani.iterrows()
        ):
            if pozicija % 4 == 0:
                kolone = st.columns(4)
            with kolone[pozicija % 4]:
                prikaz.plocica(pesma)


# --- Stihovi -----------------------------------------------------------

elif strana == "Stihovi":
    ind = ucitaj_indeks()
    df = ucitaj_katalog()
    st.title("Pretraga po stihovima")
    st.caption("Pretražuje sadržaj pjesama, ne naslove.")

    rezim = st.radio("Režim pretrage", ["Bulova", "Frazna", "Blizina", "Rangirano"], horizontal=True)

    operator = "AND"
    prag = 3
    mera = "TF-IDF" 

    if rezim == "Bulova":
        operator = st.radio("Operator", ["AND", "OR", "NOT"], horizontal=True)

        if operator == "AND":
            st.caption("Pjesma mora sadržati sve obrađene termine.")
        elif operator == "OR":
            st.caption("Pjesma mora sadržati bar jedan obrađeni termin.")
        else:
            st.caption("Pjesma mora sadržati prvi obrađeni termin, a nijedan od ostalih.")

    elif rezim == "Frazna":
        st.caption("Obrađeni termini moraju biti uzastopni i u zadatom redoslijedu.")
    elif rezim == "Blizina":
        prag = st.number_input("Rastojanje mora biti manje od:", min_value=1, max_value=50, value=3, step=1)
        st.caption("Unesi dvije riječi. Redoslijed nije bitan; rastojanje se mjeri u obrađenim tokenima.")
    else:
        mera = st.radio("Mjera rangiranja", ["TF-IDF", "Kosinus", "BM25"], horizontal=True)
        if mera == "Kosinus":
            st.caption("Kosinusna sličnost po semi lnc.ltc.")
        elif mera == "BM25":
            parametri = ucitaj_parametre_bm25()
            st.caption(f"BM25: k1={parametri['k1']}, b={parametri['b']}, izabrano evaluacijom.")
    
    upit = st.text_input("Unesi riječi iz stihova:", key="bulova_upit")
    po_strani = st.selectbox("Broj rezultata po strani", [10, 20, 50], key="stihovi_po_strani")

    if upit.strip():
        termini = tekst.obradi_tekst(upit)

        if termini:
            st.caption("Obrađeni termini: " + ", ".join(termini))
        else:
            st.caption("Nakon obrade nije ostao nijedan termin.")

        rezultati = []
        skorovi = {}
        pogoci_fraze = {}
        pogoci_blizine = {}

        neispravan_upit = rezim == "Blizina" and bool(termini) and len(termini) != 2

        if neispravan_upit:
            st.warning("Za pretragu po blizini potrebna su tačno dva termina nakon obrade upita.")

        elif rezim == "Frazna":
            pogoci_fraze = poziciona.pretrazi_frazu(ind, upit)
            rezultati = list(pogoci_fraze)

        elif rezim == "Blizina":
            pogoci_blizine = poziciona.pretrazi_blizinu(ind, upit, prag)
            rezultati = list(pogoci_blizine)

        elif rezim == "Rangirano":
            parametri_bm25 = {}
            if mera == "BM25":
                model = ucitaj_bm25()
                parametri_bm25 = ucitaj_parametre_bm25()
            else:
                model = ucitaj_tfidf()
            rang_lista = rangiranje.pretrazi(model, ind, upit, df["porodica"], mera, **parametri_bm25)

            rezultati = [doc_id for doc_id, skor in rang_lista]
            skorovi = dict(rang_lista)

        else:
            rezultati = bulova.pretrazi(ind, upit, operator)

        if not neispravan_upit:
            if not rezultati:
                st.info("Nema rezultata za ovaj upit.")

            else:
                ukupno = len(rezultati)
                broj_strana = (ukupno + po_strani - 1) // po_strani

                stranica = st.selectbox(
                    "Stranica rezultata",
                    range(1, broj_strana + 1),
                    key=f"stihovi_strana_{rezim}_{upit}_{operator}_{prag}_{mera}_{po_strani}"
                )

                st.caption(f"Ukupno rezultata: {ukupno} | Strana {stranica} od {broj_strana}")

                pocetak = (stranica - 1) * po_strani
                kraj = pocetak + po_strani
                rasponi = ucitaj_raspone()

                kontekst = (rezim, upit, operator, prag, mera, stranica, po_strani)
                if st.session_state.get("slicne_kontekst") != kontekst:
                    st.session_state["slicne_kontekst"] = kontekst
                    st.session_state["slicne_rezultat"] = None

                for mesto, doc_id in enumerate(rezultati[pocetak:kraj], start=pocetak + 1):
                    pesma = df.iloc[doc_id]
                    prikaz.kartica(mesto, pesma, skor=skorovi.get(doc_id))
                    kraj_pogotka = None

                    if rezim == "Frazna":
                        pocetak_fraze = pogoci_fraze[doc_id][0]
                        pozicije = [pocetak_fraze]
                        kraj_pogotka = pocetak_fraze + len(termini) - 1

                    elif rezim == "Blizina":
                        par = min(
                            pogoci_blizine[doc_id],
                            key=lambda p: (min(p), max(p))
                        )

                        pozicije = [min(par)]
                        kraj_pogotka = max(par)

                        st.caption(f"Rastojanje pronađenog para: {abs(par[0] - par[1])}")

                    else:
                        termini_za_isecak = termini[:1] if operator == "NOT" else termini
                        pozicije = []

                        for termin in termini_za_isecak:
                            pozicije.extend(ind.dohvati_pozicije(termin, doc_id))

                    odlomak = isecak.napravi_isecak(
                        pesma["lyrics"],
                        rasponi[doc_id],
                        pozicije,
                        kraj_pogotka=kraj_pogotka
                    )

                    if odlomak:
                        st.text(odlomak)

                    if st.button("Slične pjesme", key=f"slicne_dugme_{doc_id}"):
                        model = ucitaj_tfidf()
                        tokeni = ucitaj_tokene_po_pesmi()

                        lista_slicnih = slicnost.slicne_pesme(
                            model, ind, tokeni[doc_id], doc_id, df["porodica"], k=10
                        )

                        st.session_state["slicne_rezultat"] = {
                            "izabrana": doc_id,
                            "lista": lista_slicnih
                        }

                izbor_slicnih = st.session_state.get("slicne_rezultat")
                if izbor_slicnih is not None:
                    izabrani_id = izbor_slicnih["izabrana"]
                    izabrana_pesma = df.iloc[izabrani_id]
                    lista_slicnih = izbor_slicnih["lista"]

                    st.divider()
                    st.subheader(f"Slične pjesme: {izabrana_pesma['track_name']}")
                    st.caption(f"Izvođač: {izabrana_pesma['track_artist']}")

                    if not lista_slicnih:
                        st.info("Nema sličnih pjesama iz drugih porodica.")
                    else:
                        for mesto, (slicni_id, skor) in enumerate(lista_slicnih, start=1):
                            prikaz.kartica(mesto, df.iloc[slicni_id], skor=skor)

                        opcije = [doc_id for doc_id, skor in lista_slicnih]
                        drugi_id = st.selectbox(
                            "Izaberi pjesmu za poređenje",
                            opcije,
                            index=None,
                            placeholder="Izaberi pjesmu",
                            format_func=lambda doc_id: (
                                f"{df.iloc[doc_id]['track_name']} — "
                                f"{df.iloc[doc_id]['track_artist']}"
                            ),
                            key=f"poredjenje_{izabrani_id}"
                        )
                        if drugi_id is not None:
                            tokeni = ucitaj_tokene_po_pesmi()
                            model = ucitaj_tfidf()
                            druga_pesma = df.iloc[drugi_id]

                            slicnost_para, tabela = slicnost.doprinosi_termina(
                                model, tokeni[izabrani_id], tokeni[drugi_id],
                                izabrani_id, drugi_id
                            )

                            st.subheader("Poređenje tekstova")
                            st.caption(f"Kosinusna sličnost: {slicnost_para:.6f}")
                            st.dataframe(tabela, hide_index=True)
                            st.caption("Termini su stemovani; istaknuti su njihovi originalni oblici u tekstovima.")

                            najvazniji_termini = [red["Termin"] for red in tabela]

                            prvi_html = slicnost.istakni_termine(
                                izabrana_pesma["lyrics"], tokeni[izabrani_id],
                                rasponi[izabrani_id], najvazniji_termini
                            )
                            drugi_html = slicnost.istakni_termine(
                                druga_pesma["lyrics"], tokeni[drugi_id],
                                rasponi[drugi_id], najvazniji_termini
                            )

                            levo, desno = st.columns(2)
                            with levo:
                                st.subheader(izabrana_pesma["track_name"])
                                st.caption(izabrana_pesma["track_artist"])
                                st.markdown(prvi_html, unsafe_allow_html=True)
                            with desno:
                                st.subheader(druga_pesma["track_name"])
                                st.caption(druga_pesma["track_artist"])
                                st.markdown(drugi_html, unsafe_allow_html=True)

    else:
        st.info("Unesi riječi za pretragu.")


# --- Jezicki model -----------------------------------------------------

elif strana == "Jezicki model":
    st.title("Koja je ovo pjesma?")
    st.caption("Unesi dio stiha kojeg se sjećaš. Neke riječi mogu nedostajati ili biti drugačije.")

    if "oznake_ukusa" not in st.session_state:
        st.session_state["oznake_ukusa"] = {}
    if "plejlista_aktivna" not in st.session_state:
        st.session_state["plejlista_aktivna"] = False

    upit = st.text_input("Dio stiha:", key="jezicki_upit")

    if upit.strip():
        termini = tekst.obradi_tekst(upit)

        if not termini:
            st.info("Nakon obrade nije ostao nijedan termin.")

        else:
            model = ucitaj_jezicki()
            ind = ucitaj_indeks()
            df = ucitaj_katalog()

            rezultati, dodate_reci = prosirenje.pretrazi_sa_prosirenjem(
                model, ind, upit, df["porodica"]
            )
            if dodate_reci:
                st.info("Uključeni su i rezultati za: " + ", ".join(dodate_reci))

            if not rezultati:
                st.info("Nema rezultata za ovaj upit.")
            else:
                for mesto, (doc_id, skor) in enumerate(rezultati, start=1):
                    pesma = df.iloc[doc_id]
                    prikaz.kartica(mesto, pesma, skor=skor)
                    prisutne, nedostaju = jezicki.podeli_reci_upita(ind, upit, doc_id)

                    st.write("Sadrži: " + (", ".join(prisutne) if prisutne else "nijedan termin upita"))
                    st.write("Nedostaje: " + (", ".join(nedostaju) if nedostaju else "ništa"))

                    kljuc_oznake = f"ukus_{doc_id}"
                    if kljuc_oznake not in st.session_state:
                        st.session_state[kljuc_oznake] = st.session_state["oznake_ukusa"].get(
                            doc_id, "Bez oznake"
                        )

                    st.radio(
                        "Tvoj utisak",
                        ["Bez oznake", "Dopada mi se", "Ne dopada mi se"],
                        horizontal=True,
                        key=kljuc_oznake,
                        on_change=sacuvaj_oznaku,
                        args=(doc_id,)
                    )

                st.divider()
                st.subheader("Plejlista po mom ukusu")
                oznake = st.session_state["oznake_ukusa"]

                dopada = [
                    doc_id
                    for doc_id, oznaka in oznake.items()
                    if oznaka == "Dopada mi se"
                ]
                ne_dopada = [
                    doc_id
                    for doc_id, oznaka in oznake.items()
                    if oznaka == "Ne dopada mi se"
                ]
                st.caption(f"Dopada se: {len(dopada)} | Ne dopada se: {len(ne_dopada)}")

                with st.expander("Pregled označenih pjesama"):
                    if not oznake:
                        st.write("Nema oznaka.")
                    else:
                        for oznaceni_id, oznaka in oznake.items():
                            oznacena = df.iloc[oznaceni_id]
                            st.write(f"{oznacena['track_name']} — {oznacena['track_artist']}: {oznaka}")
                        st.button("Ukloni sve oznake", on_click=obrisi_oznake_ukusa)

                if st.button("Napravi plejlistu", key="napravi_plejlistu"):
                    st.session_state["plejlista_aktivna"] = True

                if st.session_state["plejlista_aktivna"]:
                    if not dopada and ne_dopada:
                        st.info("Označi bar jednu pjesmu koja ti se dopada.")
                    else:
                        tfidf_model = ucitaj_tfidf()
                        tokeni = ucitaj_tokene_po_pesmi()
                        prikazani_ids = [doc_id for doc_id, skor in rezultati]
                        nova_lista, reci_profila, pretpostavljene = plejlista.napravi_plejlistu(
                            tfidf_model, ind, tokeni, df["porodica"],
                            prikazani_ids, dopada, ne_dopada
                        )

                        if pretpostavljene:
                            st.info("Nema oznaka: koristimo prve tri pronađene pjesme kao primjere dopadanja.")
                        if reci_profila:
                            st.write("Termini na osnovu kojih je napravljena plejlista: " + ", ".join(reci_profila))
                        if not nova_lista:
                            st.info("Nema dovoljno odgovarajućih kandidata za plejlistu.")
                        else:
                            st.caption(f"Broj pjesama u plejlisti: {len(nova_lista)}")
                            for mesto, (novi_id, skor) in enumerate(nova_lista, start=1):
                                prikaz.kartica(mesto, df.iloc[novi_id], skor=skor)
                
    else:
        st.info("Unesi dio stiha za pretragu.")


# --- Evaluacija --------------------------------------------------------

elif strana == "Evaluacija":
    st.title("Evaluacija pretrage")

    podaci_evaluacije = ucitaj_evaluaciju()
    df = ucitaj_katalog()
    porodice = df["porodica"].tolist()

    tabele = evaluacija.napravi_tabele(podaci_evaluacije["upiti"], porodice)

    for naziv, podaci in tabele.items():
        st.subheader(naziv)
        st.caption(f"Broj upita: {podaci['broj_upita']}")

        if podaci["broj_upita"] == 0:
            st.info("Nema upita u ovoj grupi.")
            continue

        tabela = pd.DataFrame(podaci["redovi"]).set_index("Model")
        st.dataframe(tabela.style.format("{:.4f}"))

        if naziv == "Tematski upiti":
            st.caption("Glavna mjera za ovu grupu: nDCG@5.")
        else:
            st.caption("Glavna mjera za ovu grupu: MRR.")

    st.divider()
    st.subheader("Pregled pojedinačnog upita")

    upiti = podaci_evaluacije["upiti"]
    if not upiti:
        st.info("Nema upita za pregled.")
    else:
        def opis_upita(indeks_upita):
            podaci = upiti[indeks_upita]

            if podaci["skup"] == "tema":
                grupa = "Tema"
            elif podaci["tipfeler"] == 1:
                grupa = "Poznata stavka sa tipfelerom"
            else:
                grupa = "Poznata stavka bez tipfelera"

            return f"{grupa} | {podaci['upit']}"

        izbor_upita = st.selectbox(
            "Izaberi upit",
            range(len(upiti)),
            format_func=opis_upita,
            key="evaluacija_izbor_upita"
        )

        podaci_upita = upiti[izbor_upita]
        ocene = podaci_upita["ocene"]

        st.caption("Zeleno: ocjena 2 · Plavo: ocjena 1 · Sivo: ocjena 0")

        if podaci_upita["skup"] == "poznata_stavka":
            st.caption("Za poznatu stavku samo ocjena 2 predstavlja pogodak u metrikama.")

        kolone = st.columns(3)
        boje = {2: "green", 1: "blue", 0: "gray"}

        for kolona, model in zip(kolone, ["TF-IDF", "Kosinus", "BM25"]):
            with kolona:
                st.subheader(model)

                rang_lista = podaci_upita["rang_liste"][model]

                if not rang_lista:
                    st.info("Nema rezultata.")
                else:
                    for mesto, (doc_id, skor) in enumerate(rang_lista[:5], start=1):
                        pesma = df.iloc[doc_id]
                        porodica = porodice[doc_id]
                        ocena = ocene.get(porodica, 0)
                        boja = boje[ocena]

                        st.markdown(f":{boja}[{mesto}. {pesma['track_name']}]")
                        st.caption(pesma["track_artist"])
                        st.caption(f"Ocjena: {ocena} | Skor: {skor:.4f}")

                rang_porodica = [
                    porodice[doc_id]
                    for doc_id, skor in rang_lista
                ]
                metrike = evaluacija.izmeri(
                    rang_porodica, ocene, podaci_upita["skup"]
                )
                st.divider()
                st.write(f"P@5: {metrike['P@5']:.4f}")
                st.write(f"RR: {metrike['RR']:.4f}")
                st.write(f"AP: {metrike['AP']:.4f}")
                st.write(f"nDCG@5: {metrike['nDCG@5']:.4f}")

    st.divider()
    st.subheader("Izbor BM25 parametara")

    podaci_grafika = pd.DataFrame(podaci_evaluacije["grafik_bm25"])
    grafik = podaci_grafika.pivot(index="k1", columns="b", values="MRR")
    grafik = grafik.sort_index()
    grafik.columns = [f"b={vrednost}" for vrednost in grafik.columns]

    st.line_chart(grafik, x_label="k1", y_label="MRR")
    parametri = podaci_evaluacije["bm25_parametri"]
    st.write(f"Izabrano: k1={parametri['k1']}, b={parametri['b']}")
    st.caption("Izbor prema najvećem MRR-u na upitima za poznatu stavku bez tipfelera.")

# --- Izvodjaci ---------------------------------------------------------

elif strana == "Izvodjaci":
    st.title("Uticaj izvodjaca")
    st.caption("Ko je najuticajniji izvodjac - PageRank nad grafom koji je "
               "napravio crawler, naspram prostog brojanja linkova.")

    podaci = ucitaj_rangove()
    rang_lista = podaci["izvodjaci"]

    levo, sredina, desno = st.columns(3)

    levo.metric("Stranica u grafu", len(podaci["rangovi"]))
    sredina.metric("Izvođača iz kataloga", len(rang_lista))
    desno.metric("PageRank iteracija", podaci["iteracije"])

    st.caption(
        f"PageRank je izračunat nad cijelim grafom, sa d = {podaci['d']}. "
        "Prikazani su samo izvođači iz kataloga."
    )

    broj = st.selectbox(
        "Broj izvođača za prikaz:",
        [10, 20, 50, 100],
        key="pagerank_broj"
    )

    if not rang_lista:
        st.info("U grafu nema prepoznatih izvođača iz kataloga.")

    for mesto, red in enumerate(rang_lista[:broj], start=1):
        prikaz.kartica_izvodjaca(
            mesto,
            red["ime"],
            red["skor"],
            red["dolaznih"]
        )

    st.subheader("Slični izvođači")
    st.caption(
        "Povezanost prema stranicama koje linkuju ka oba izvođača. "
        "Stranice sa mnogo izlaznih linkova daju manji doprinos."
    )
    imena = sorted(
        (red["ime"] for red in rang_lista),
        key=str.casefold
    )
    if imena:
        izabrano_ime = st.selectbox(
            "Izaberi izvođača:",
            imena,
            key="slicni_izvodjac"
        )

        slicni = slicni_izvodjaci(podaci, izabrano_ime)
        if not slicni:
            st.info("U prikupljenom grafu nema izvođača sa zajedničkim dolaznim vezama.")

        for mesto, red in enumerate(slicni, start=1):
            st.write(f"{mesto}. **{red['ime']}**")
            st.caption(
                f"Skor povezanosti: {red['skor']:.6f} · "
                f"Zajedničkih izvornih stranica: {len(red['zajednicke'])}"
            )
            with st.expander("Stranice koje linkuju ka oba izvođača"):
                for izvor in red["zajednicke"]:
                    st.write(izvor)


# --- Radio -------------------------------------------------------------

elif strana == "Radio":
    st.title("Radio — slicne pesme po zvuku")
    st.caption("Pretraga po audio-osobinama (tempo, energija, glasnoca...), "
               "ne po tekstu ni zanru. k-d stablo + k-NN nad 9 osobina.")

    # Koristi: ucitaj_kdrvo(), ucitaj_labele_pesama(), ucitaj_katalog_po_id(),
    #          porodice, prikaz.kartica_radio()


# --- Po smislu ---------------------------------------------------------

elif strana == "Po smislu":
    st.title("Pretraga po smislu")
    st.caption("Opisi raspolozenje obicnim jezikom - sistem razume smisao, "
               "ne samo tacne reci iz stihova.")

    # Koristi: ucitaj_semantiku(), ucitaj_sbert(), ucitaj_katalog_po_id(),
    #          prikaz.kartica_smisao()


# --- AI DJ Bot ---------------------------------------------------------

elif strana == "AI DJ Bot":
    st.title("AI DJ Bot")
    st.caption("Pitaj o izvodjacima - bot odgovara na osnovu Wikipedia "
               "clanaka i pokazuje odakle je uzeo odgovor.")

    # Koristi: ucitaj_rag_korpus(), ucitaj_sbert()


# --- Klasteri ----------------------------------------------------------

elif strana == "Klasteri":
    st.title("Klasteri — grupisanje bez unapred poznatih oznaka")
    st.caption("K-means nad dva razlicita prostora: zvuk (9 audio-osobina) "
               "naspram smisla teksta (SBERT).")

    # Koristi: ucitaj_audio_vektore(), ucitaj_sbert_vektore(), df


# --- Autoplay ----------------------------------------------------------

elif strana == "Autoplay":
    st.title("Autoplay — predvidjanje sledece pesme")
    st.caption("Markovljev lanac naspram Transformera, oba obucena na "
               "stvarnoj istoriji slusanja (data/music4all_istorija.csv).")

    # Koristi: ucitaj_autoplay(), ucitaj_labele_autoplay(),
    #          ucitaj_katalog_po_id(), prikaz.kartica()


# --- Hibridna pretraga -------------------------------------------------

elif strana == "Hibridna pretraga":
    st.title("Hibridna pretraga — BM25 + SBERT (RRF)")
    st.caption("Isti upit kroz tacne reci (BM25) i kroz smisao (SBERT), pa "
               "spojeno preko Reciprocal Rank Fusion.")

    # Koristi: ucitaj_bm25(), ucitaj_semantiku(), ind, porodice,
    #          ucitaj_hibrid_evaluaciju(), prikaz.kartica()


# --- Obrada teksta -----------------------------------------------------

else:
    st.title("Obrada teksta")
    st.caption("Kako se stihovi pretvaraju u reci kojima pretrazujemo.")
    unos = st.text_area(
        "Unesi tekst na engleskom:",
    )

    if unos.strip():
        mala = tekst.mala_slova(unos)
        tokeni = tekst.izdvoji_reci(mala)
        bez_stop = tekst.ukloni_stop_reci(tokeni)
        stemovani = tekst.stemuj(bez_stop)

        st.subheader("1. Mala slova")
        st.write(mala)

        st.subheader("2. Izdvojene riječi")
        st.write(tokeni)

        st.subheader("3. Bez stop-riječi")
        st.write(bez_stop)

        st.subheader("4. Stemovanje")
        st.write(stemovani)
    else:
        st.info("Unesi tekst da vidiš korake obrade.")
