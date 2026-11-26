import heapq
import json
import re
import time
import unicodedata

from collections import Counter
from itertools import count
from pathlib import Path
from urllib.parse import unquote, urlsplit

import requests

from mrvectorbeat.crawler import normalizuj_url

MUZICKE_RECI = {
    "music", "musical", "musician", "musicians",
    "singer", "songwriter", "rapper", "band",
    "album", "albums", "song", "songs",
    "recording", "vocals", "guitar", "drummer",
    "bassist", "discography", "concert", "tour"
}

def kljuc_imena(ime):
    ime = unicodedata.normalize("NFKC", ime)
    return " ".join(ime.casefold().split())

def ime_iz_naslova(naslov):
    return re.sub(
        r"\s+\((?:band|musician|singer|rapper|duo|musical group)\)$",
        "",
        naslov,
        flags=re.IGNORECASE
    )

def naslov_iz_url(url):
    putanja = urlsplit(url).path
    return unquote(putanja[len("/wiki/"):]).replace("_", " ")

def muzicki_signali(tekst):
    reci = re.findall(r"[a-z]+", tekst.lower())

    if not reci:
        return 0.0, False

    brojevi = Counter(reci)
    broj_pogodaka = sum(brojevi[rec] for rec in MUZICKE_RECI)
    gustina = broj_pogodaka / len(reci)
    raznovrsnost = sum(brojevi[rec] > 0 for rec in MUZICKE_RECI)

    skor = min(30.0, 1000 * gustina) + raznovrsnost
    muzicki = raznovrsnost >= 3 and gustina >= 0.003

    return skor, muzicki


class Crawler:
    def __init__(self, preuzimac, imena_izvodjaca, direktorijum):
        self.preuzimac = preuzimac
        self.direktorijum = Path(direktorijum)
        self.stranice_dir = self.direktorijum / "stranice"
        self.stranice_dir.mkdir(parents=True, exist_ok=True)

        self.izvodjaci = {}

        for ime in imena_izvodjaca:
            self.izvodjaci.setdefault(kljuc_imena(ime), set()).add(ime)

        self.stranice = {}
        self.aliasi = {}
        self.red = []
        self.prioriteti = {}
        self.brojac = count()
        self.neuspeli = set()

        self._ucitaj_sacuvane_stranice()

    def _zapisi_json(self, putanja, podaci):
        privremena = putanja.with_suffix(".tmp")

        with privremena.open("w", encoding="utf-8") as fajl:
            json.dump(podaci, fajl, ensure_ascii=False)

        privremena.replace(putanja)

    def _metadata(self, clanak):
        return {
            "url": clanak["url"],
            "naslov": clanak["naslov"],
            "linkovi": clanak["linkovi"],
            "muzicki_skor": clanak["muzicki_skor"],
            "muzicki": clanak["muzicki"],
            "adrese": clanak["adrese"]
        }

    def _ucitaj_sacuvane_stranice(self):
        for putanja in self.stranice_dir.glob("*.json"):
            with putanja.open(encoding="utf-8") as fajl:
                clanak = json.load(fajl)

            url = clanak["url"]
            self.stranice[url] = self._metadata(clanak)

            for adresa in clanak["adrese"]:
                self.aliasi[adresa] = url

        print(f"Učitano ranije sačuvanih članaka: {len(self.stranice)}")

    def _izvodjaci_za_naslov(self, naslov):
        ime = ime_iz_naslova(naslov)
        return sorted(self.izvodjaci.get(kljuc_imena(ime), set()))

    def _dodaj_u_red(self, url, prioritet):
        url = normalizuj_url(url)

        if url is None:
            return

        url = self.aliasi.get(url, url)

        if url in self.stranice or url in self.neuspeli:
            return

        if prioritet <= self.prioriteti.get(url, float("-inf")):
            return

        self.prioriteti[url] = prioritet
        heapq.heappush(self.red, (-prioritet, next(self.brojac), url))

    def _dodaj_linkove(self, clanak):
        for link in clanak["linkovi"]:
            naslov = naslov_iz_url(link)
            bonus = 40.0 if self._izvodjaci_za_naslov(naslov) else 0.0
            prioritet = clanak["muzicki_skor"] + bonus
            self._dodaj_u_red(link, prioritet)

    def sacuvaj_rezultate(self, trajanje=0.0):
        cvorovi = {}
        veze = {}

        for url, clanak in self.stranice.items():
            izvodjaci = []

            if clanak["muzicki"]:
                izvodjaci = self._izvodjaci_za_naslov(clanak["naslov"])

            cvorovi[url] = {
                "naslov": clanak["naslov"],
                "muzicki": clanak["muzicki"],
                "izvodjaci": izvodjaci
            }

            odredista = {
                self.aliasi.get(link, link)
                for link in clanak["linkovi"]
            }

            veze[url] = sorted(
                link for link in odredista
                if link in self.stranice and link != url
            )

        broj_muzickih = sum(cvor["muzicki"] for cvor in cvorovi.values())

        zastupljeni = {
            ime
            for cvor in cvorovi.values()
            for ime in cvor["izvodjaci"]
        }

        broj_stranica = len(cvorovi)

        statistika = {
            "broj_clanaka": broj_stranica,
            "broj_veza": sum(len(lista) for lista in veze.values()),
            "broj_muzickih_clanaka": broj_muzickih,
            "udio_muzickih": broj_muzickih / broj_stranica if broj_stranica else 0.0,
            "broj_izvodjaca_iz_kataloga": len(zastupljeni),
            "neuspeli_urlovi_ovog_pokretanja": sorted(self.neuspeli),
            "trajanje_ovog_pokretanja_s": round(trajanje, 2)
        }

        graf = {
            "cvorovi": cvorovi,
            "veze": veze,
            "aliasi": self.aliasi
        }

        self._zapisi_json(self.direktorijum / "graf.json", graf)
        self._zapisi_json(self.direktorijum / "statistika.json", statistika)

        return statistika

    def pokreni(self, pocetni_urlovi, limit=2000):
        for clanak in self.stranice.values():
            self._dodaj_linkove(clanak)

        for url in pocetni_urlovi:
            self._dodaj_u_red(url, 1000.0)

        pocetak = time.monotonic()
        novih = 0
        uzastopne_greske = 0

        try:
            while self.red and len(self.stranice) < limit:
                negativni_prioritet, _, url = heapq.heappop(self.red)

                if url in self.stranice or url in self.neuspeli:
                    continue

                if -negativni_prioritet != self.prioriteti.get(url):
                    continue

                kanonski = self.aliasi.get(url, url)

                if kanonski in self.stranice:
                    continue

                try:
                    clanak = self.preuzimac.preuzmi(url)

                except requests.HTTPError as greska:
                    status = greska.response.status_code
                    self.neuspeli.add(url)
                    uzastopne_greske += 1
                    print(f"HTTP {status}: {url}")

                    if status in (403, 429):
                        print("Obilazak se zaustavlja zbog odgovora servera.")
                        break

                    if uzastopne_greske >= 10:
                        print("Obilazak se zaustavlja nakon 10 uzastopnih grešaka.")
                        break

                    continue

                except (requests.RequestException, ValueError, RuntimeError, PermissionError) as greska:
                    self.neuspeli.add(url)
                    uzastopne_greske += 1
                    print(f"Preskočeno: {url} — {greska}")

                    if uzastopne_greske >= 10:
                        print("Obilazak se zaustavlja nakon 10 uzastopnih grešaka.")
                        break

                    continue

                uzastopne_greske = 0
                kanonski = clanak["url"]
                self.aliasi[url] = kanonski
                self.aliasi[kanonski] = kanonski

                if kanonski in self.stranice:
                    postojeci = self.stranice[kanonski]

                    if url not in postojeci["adrese"]:
                        postojeci["adrese"].append(url)

                        putanja = self.preuzimac._putanja_kesa(kanonski)
                        putanja = self.stranice_dir / putanja.name

                        with putanja.open(encoding="utf-8") as fajl:
                            sacuvani = json.load(fajl)

                        sacuvani["adrese"] = postojeci["adrese"]
                        self._zapisi_json(putanja, sacuvani)

                    continue

                skor, muzicki = muzicki_signali(clanak["tekst"])

                clanak["muzicki_skor"] = skor
                clanak["muzicki"] = muzicki
                clanak["adrese"] = sorted({url, kanonski})

                putanja = self.preuzimac._putanja_kesa(kanonski)
                putanja = self.stranice_dir / putanja.name

                self._zapisi_json(putanja, clanak)
                self.stranice[kanonski] = self._metadata(clanak)
                self._dodaj_linkove(clanak)

                novih += 1
                ukupno = len(self.stranice)

                print(f"[{ukupno}/{limit}] {clanak['naslov']} | muzički: {muzicki}")

                if novih % 50 == 0:
                    self.sacuvaj_rezultate(time.monotonic() - pocetak)
                    print("Graf i statistika sačuvani.")

        except KeyboardInterrupt:
            print("\nObilazak prekinut. Čuvam dosadašnje rezultate.")

        finally:
            statistika = self.sacuvaj_rezultate(time.monotonic() - pocetak)

        return statistika