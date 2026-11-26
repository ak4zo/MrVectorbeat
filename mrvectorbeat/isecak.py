def napravi_isecak(stihovi, rasponi, pozicije, okolnih_tokena=8, kraj_pogotka=None):
    if not pozicije or not rasponi:
        return ""

    pogodak = min(pozicije)

    if kraj_pogotka is None:
        kraj_pogotka = pogodak

    prvi_token = max(0, pogodak - okolnih_tokena)
    poslednji_token = min(len(rasponi) - 1, kraj_pogotka + okolnih_tokena)

    pocetak = rasponi[prvi_token][0]
    kraj = rasponi[poslednji_token][1]

    isecak = stihovi[pocetak:kraj]

    if pocetak > 0:
        isecak = "… " + isecak

    if kraj < len(stihovi):
        isecak += " …"

    return isecak