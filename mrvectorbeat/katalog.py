import pandas as pd
import re

OZNAKE_VERZIJE = (
    r"\b(?:remaster(?:ed)?|remix(?:ed)?|live|"
    r"feat|featuring|ft|with|version|edit|acoustic|"
    r"instrumental|mix)\b"
)


def osnovni_naslov(naslov):
    naslov = naslov.lower()

    def obradi_zagradu(poklapanje):
        sadrzaj = poklapanje.group(0)

        if re.search(OZNAKE_VERZIJE, sadrzaj):
            return " "

        return sadrzaj

    naslov = re.sub(
        r"\([^()]*\)|\[[^\[\]]*\]",
        obradi_zagradu,
        naslov
    )
    delovi = re.split(r"\s+[-–—]\s+", naslov)
    while len(delovi) > 1:
        if re.search(OZNAKE_VERZIJE, delovi[-1]):
            delovi.pop()
        else:
            break
    naslov = " - ".join(delovi)

    return " ".join(naslov.split())


def kljuc_porodice(izvodjac, naslov):
    izvodjac = " ".join(izvodjac.lower().split())
    naslov = osnovni_naslov(naslov)

    return f"{izvodjac}::{naslov}"

def procisti_katalog(df):
    engleski = df["language"].eq("en")
    ima_stihove = df["lyrics"].fillna("").str.strip().ne("")
    katalog = df.loc[engleski & ima_stihove].copy()
    katalog["godina"] = pd.to_numeric(
        katalog["track_album_release_date"].str.extract(
            r"^(\d{4})(?:-|$)", expand=False
        ),
        errors="coerce"
    ).astype("Int64")
    katalog["porodica"] = [
        kljuc_porodice(izvodjac, naslov)
        for izvodjac, naslov in zip(
            katalog["track_artist"],
            katalog["track_name"]
        )
    ]

    return katalog