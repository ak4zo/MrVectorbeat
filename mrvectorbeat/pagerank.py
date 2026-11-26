def izracunaj_pagerank(graf, d=0.85, tolerancija=1e-10, max_iteracija=200):
    if not 0 < d < 1:
        raise ValueError("Parametar d mora biti između 0 i 1.")
    if tolerancija <= 0 or max_iteracija <= 0:
        raise ValueError("Tolerancija i maksimalan broj iteracija moraju biti pozitivni.")

    cvorovi = list(graf["cvorovi"])
    broj_cvorova = len(cvorovi)
    if broj_cvorova == 0:
        return {}, 0

    poznati = set(cvorovi)
    veze = {}

    for url in cvorovi:
        odredista = set(graf["veze"].get(url, []))
        if not odredista.issubset(poznati):
            raise ValueError(f"Čvor ima vezu ka stranici izvan grafa: {url}")
        veze[url] = tuple(sorted(odredista))

    rangovi = {url: 1.0 / broj_cvorova for url in cvorovi}

    for iteracija in range(1, max_iteracija + 1):
        masa_bez_izlaza = sum(
            rangovi[url]
            for url in cvorovi
            if not veze[url]
        )
        osnovni_doprinos = (
            (1.0 - d) / broj_cvorova
            + d * masa_bez_izlaza / broj_cvorova
        )
        novi_rangovi = {
            url: osnovni_doprinos
            for url in cvorovi
        }

        for izvor in cvorovi:
            odredista = veze[izvor]

            if not odredista:
                continue

            doprinos = d * rangovi[izvor] / len(odredista)

            for odrediste in odredista:
                novi_rangovi[odrediste] += doprinos

        promena = sum(
            abs(novi_rangovi[url] - rangovi[url])
            for url in cvorovi
        )

        rangovi = novi_rangovi

        if promena < tolerancija:
            return rangovi, iteracija

    raise RuntimeError(
        f"PageRank nije konvergirao nakon {max_iteracija} iteracija. "
        f"Posljednja promjena: {promena:.3e}"
    )

def slicni_izvodjaci(podaci, ime, k=10):
    if k <= 0:
        return []

    izvodjaci = podaci["izvodjaci"]
    izabrani = next((red for red in izvodjaci if red["ime"] == ime), None)
    if izabrani is None:
        return []

    url = izabrani["url"]
    dolazne = podaci["dolazne"]
    izvori = dolazne[url]
    rezultati = []

    for kandidat in izvodjaci:
        kandidat_url = kandidat["url"]
        if kandidat_url == url:
            continue
        zajednicke = izvori & dolazne[kandidat_url]
        if not zajednicke:
            continue

        skor = sum(
            1.0 / podaci["izlaznih"][izvor]
            for izvor in sorted(zajednicke)
        )
        rezultati.append({
            "ime": kandidat["ime"],
            "url": kandidat_url,
            "skor": skor,
            "zajednicke": sorted(
                zajednicke,
                key=lambda izvor: (podaci["izlaznih"][izvor], izvor)
            )
        })

    rezultati.sort(
        key=lambda red: (-red["skor"], red["ime"].casefold())
    )

    return rezultati[:k]