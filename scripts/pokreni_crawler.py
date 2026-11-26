from pathlib import Path
from mrvectorbeat import pipeline
from mrvectorbeat.crawler import Preuzimac
from mrvectorbeat.obilazak import Crawler

KOREN = Path(__file__).resolve().parent.parent

POCETNE_STRANICE = [
    "https://en.wikipedia.org/wiki/The_Beatles",
    "https://en.wikipedia.org/wiki/Queen_(band)",
    "https://en.wikipedia.org/wiki/The_Rolling_Stones",
    "https://en.wikipedia.org/wiki/Pink_Floyd",
    "https://en.wikipedia.org/wiki/Led_Zeppelin",
    "https://en.wikipedia.org/wiki/David_Bowie",
    "https://en.wikipedia.org/wiki/Michael_Jackson",
    "https://en.wikipedia.org/wiki/Madonna",
    "https://en.wikipedia.org/wiki/Prince_(musician)",
    "https://en.wikipedia.org/wiki/Whitney_Houston",
    "https://en.wikipedia.org/wiki/Nirvana_(band)",
    "https://en.wikipedia.org/wiki/Radiohead",
    "https://en.wikipedia.org/wiki/Coldplay",
    "https://en.wikipedia.org/wiki/The_Killers",
    "https://en.wikipedia.org/wiki/Eminem",
    "https://en.wikipedia.org/wiki/Jay-Z",
    "https://en.wikipedia.org/wiki/Kanye_West",
    "https://en.wikipedia.org/wiki/Kendrick_Lamar",
    "https://en.wikipedia.org/wiki/Drake_(musician)",
    "https://en.wikipedia.org/wiki/Rihanna",
    "https://en.wikipedia.org/wiki/Beyonc%C3%A9",
    "https://en.wikipedia.org/wiki/Taylor_Swift",
    "https://en.wikipedia.org/wiki/Adele",
    "https://en.wikipedia.org/wiki/Daft_Punk",
    "https://en.wikipedia.org/wiki/Calvin_Harris",
    "https://en.wikipedia.org/wiki/David_Guetta",
    "https://en.wikipedia.org/wiki/Avicii",
    "https://en.wikipedia.org/wiki/Bob_Marley",
    "https://en.wikipedia.org/wiki/Johnny_Cash",
    "https://en.wikipedia.org/wiki/Aretha_Franklin"
]


def main():
    katalog = pipeline.ucitaj_katalog()
    imena = katalog["track_artist"].dropna().unique()

    preuzimac = Preuzimac(
        "MrVectorbeat/1.0",
        direktorijum=KOREN / "data" / "wiki_cache"
    )

    try:
        crawler = Crawler(
            preuzimac,
            imena,
            direktorijum=KOREN / "data" / "crawler"
        )

        statistika = crawler.pokreni(POCETNE_STRANICE, limit=2000)

        print("\nZavršeno:")
        print(f"Članaka: {statistika['broj_clanaka']}")
        print(f"Veza: {statistika['broj_veza']}")
        print(f"Muzičkih članaka: {statistika['broj_muzickih_clanaka']}")
        print(f"Udio muzičkih članaka: {statistika['udio_muzickih']:.1%}")
        print(f"Izvođača iz kataloga: {statistika['broj_izvodjaca_iz_kataloga']}")

    finally:
        preuzimac.zatvori()


if __name__ == "__main__":
    main()