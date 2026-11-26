from urllib.parse import urljoin, urlsplit, unquote, quote, parse_qs
from bs4 import BeautifulSoup
import hashlib
import json
import time
from pathlib import Path
from urllib.robotparser import RobotFileParser
import requests

OSNOVNI_URL = "https://en.wikipedia.org"
PROSTORI_IMENA = {
    "media",
    "special",
    "talk",
    "user",
    "user talk",
    "wikipedia",
    "wikipedia talk",
    "file",
    "file talk",
    "mediawiki",
    "mediawiki talk",
    "template",
    "template talk",
    "help",
    "help talk",
    "category",
    "category talk",
    "portal",
    "portal talk",
    "draft",
    "draft talk",
    "timedtext",
    "timedtext talk",
    "module",
    "module talk",
    "topic",
    "image",
    "image talk",
    "project",
    "project talk"
}

def normalizuj_url(link, trenutni_url=OSNOVNI_URL):
    if not link:
        return None

    puna_adresa = urljoin(trenutni_url, link)
    delovi = urlsplit(puna_adresa)

    if delovi.scheme not in ("http", "https"):
        return None
    if delovi.netloc.lower() != "en.wikipedia.org":
        return None
    if not delovi.path.startswith("/wiki/"):
        return None

    parametri = parse_qs(delovi.query)
    if parametri.get("action", ["view"])[0] != "view":
        return None
    if parametri.get("redlink", ["0"])[0] == "1":
        return None

    naslov = unquote(delovi.path[len("/wiki/"):])
    naslov = naslov.replace(" ", "_")

    if not naslov:
        return None
    if ":" in naslov:
        prefiks = naslov.split(":", 1)[0].replace("_", " ").casefold()
        if prefiks in PROSTORI_IMENA:
            return None

    kodiran_naslov = quote(naslov, safe="/()_,-.!~'")

    return f"{OSNOVNI_URL}/wiki/{kodiran_naslov}"

PRESKOCI_SELEKTORE = (
    "script, style, nav, aside, footer, "
    ".navbox, .vertical-navbox, .sidebar, .infobox, "
    ".reflist, .references, .mw-editsection, "
    ".hatnote, .metadata, .toc"
)

def obradi_html(html, url):
    soup = BeautifulSoup(html, "html.parser")

    kanonski_element = soup.find("link", rel="canonical")
    kanonski_url = None

    if kanonski_element is not None:
        kanonski_url = normalizuj_url(kanonski_element.get("href"), url)

    kanonski_url = kanonski_url or normalizuj_url(url)

    if kanonski_url is None:
        raise ValueError(f"Neispravna adresa članka: {url}")

    sadrzaj = soup.select_one("#mw-content-text .mw-parser-output")

    if sadrzaj is None:
        raise ValueError(f"Nije pronađen sadržaj članka: {url}")

    for element in sadrzaj.select(PRESKOCI_SELEKTORE):
        if element.parent is not None:
            element.decompose()

    linkovi = set()

    for element in sadrzaj.find_all("a", href=True):
        link = normalizuj_url(element["href"], url)

        if link is not None:
            linkovi.add(link)

    linkovi.discard(kanonski_url)
    linkovi.discard(normalizuj_url(url))

    naslov_element = soup.find("h1", id="firstHeading")

    if naslov_element is not None:
        naslov = naslov_element.get_text(" ", strip=True)
    else:
        naslov = unquote(urlsplit(kanonski_url).path[len("/wiki/"):])
        naslov = naslov.replace("_", " ")

    tekst = " ".join(sadrzaj.get_text(" ", strip=True).split())

    return {
        "url": kanonski_url,
        "naslov": naslov,
        "tekst": tekst,
        "linkovi": sorted(linkovi)
    }

class Preuzimac:
    def __init__(self, user_agent, direktorijum="data/wiki_cache", pauza=1.0):
        self.sesija = requests.Session()
        self.sesija.headers.update({"User-Agent": user_agent})

        self.user_agent = user_agent
        self.direktorijum = Path(direktorijum)
        self.direktorijum.mkdir(parents=True, exist_ok=True)

        self.pauza = max(1.0, pauza)
        self.poslednji_zahtev = None
        self.robots = None

    def _zahtev(self, url):
        if self.poslednji_zahtev is not None:
            proteklo = time.monotonic() - self.poslednji_zahtev
            cekanje = self.pauza - proteklo

            if cekanje > 0:
                time.sleep(cekanje)

        try:
            odgovor = self.sesija.get(url, timeout=(10, 30), allow_redirects=False)
        finally:
            self.poslednji_zahtev = time.monotonic()

        return odgovor

    def _ucitaj_robots(self):
        if self.robots is not None:
            return

        putanja = self.direktorijum / "robots.txt"

        if putanja.exists() and time.time() - putanja.stat().st_mtime < 86400:
            tekst = putanja.read_text(encoding="utf-8")
        else:
            with self._zahtev(OSNOVNI_URL + "/robots.txt") as odgovor:
                if odgovor.status_code == 404:
                    tekst = ""
                elif odgovor.status_code in (401, 403):
                    tekst = "User-agent: *\nDisallow: /"
                else:
                    odgovor.raise_for_status()

                    if odgovor.status_code != 200:
                        raise RuntimeError("Nije uspješno učitan robots.txt.")

                    odgovor.encoding = "utf-8"
                    tekst = odgovor.text

            putanja.write_text(tekst, encoding="utf-8")

        self.robots = RobotFileParser()
        self.robots.parse(tekst.splitlines())

        trazena_pauza = self.robots.crawl_delay(self.user_agent)

        if trazena_pauza is not None:
            self.pauza = max(self.pauza, trazena_pauza)

    def _putanja_kesa(self, url):
        naziv = hashlib.sha256(url.encode("utf-8")).hexdigest()
        return self.direktorijum / f"{naziv}.json"

    def preuzmi(self, url):
        url = normalizuj_url(url)

        if url is None:
            raise ValueError("Adresa nije podržani članak engleske Vikipedije.")

        putanja = self._putanja_kesa(url)

        if putanja.exists():
            sacuvano = json.loads(putanja.read_text(encoding="utf-8"))
            return obradi_html(sacuvano["html"], sacuvano["url"])

        self._ucitaj_robots()

        trenutni_url = url
        posecene_adrese = []

        for _ in range(6):
            if trenutni_url in posecene_adrese:
                raise RuntimeError("Otkriven krug preusmjerenja.")

            posecene_adrese.append(trenutni_url)

            if not self.robots.can_fetch(self.user_agent, trenutni_url):
                raise PermissionError(f"Robots.txt ne dozvoljava: {trenutni_url}")

            with self._zahtev(trenutni_url) as odgovor:
                if odgovor.status_code in (301, 302, 303, 307, 308):
                    sledeci_url = normalizuj_url(
                        odgovor.headers.get("Location"), trenutni_url
                    )

                    if sledeci_url is None:
                        raise ValueError("Preusmjerenje vodi izvan podržanih članaka.")

                    trenutni_url = sledeci_url
                    continue

                odgovor.raise_for_status()

                if odgovor.status_code != 200:
                    raise RuntimeError(f"Neočekivan HTTP status: {odgovor.status_code}")

                tip_sadrzaja = odgovor.headers.get("Content-Type", "").lower()

                if "text/html" not in tip_sadrzaja:
                    raise ValueError("Odgovor nije HTML stranica.")

                odgovor.encoding = "utf-8"
                html = odgovor.text

            clanak = obradi_html(html, trenutni_url)
            sacuvano = {"url": clanak["url"], "html": html}
            zapis = json.dumps(sacuvano, ensure_ascii=False)

            adrese = set(posecene_adrese)
            adrese.add(clanak["url"])

            for adresa in adrese:
                self._putanja_kesa(adresa).write_text(zapis, encoding="utf-8")

            return clanak

        raise RuntimeError("Previše preusmjerenja.")

    def zatvori(self):
        self.sesija.close()