class PozicioniIndeks:
    def __init__(self, tokeni_po_pesmi):
        self.postings = {}
        self.broj_dokumenata = len(tokeni_po_pesmi)

        for doc_id, tokeni in enumerate(tokeni_po_pesmi):
            pozicije_po_terminu = {}
            for pozicija, termin in enumerate(tokeni):
                if termin not in pozicije_po_terminu:
                    pozicije_po_terminu[termin] = []
                pozicije_po_terminu[termin].append(pozicija)

            for termin, pozicije in pozicije_po_terminu.items():
                if termin not in self.postings:
                    self.postings[termin] = []
                self.postings[termin].append(
                    (doc_id, pozicije)
                )

    def dohvati_postings(self, termin):
        return self.postings.get(termin, [])

    def dohvati_pozicije(self, termin, doc_id):
        postings = self.dohvati_postings(termin)

        levo = 0
        desno = len(postings) - 1

        while levo <= desno:
            sredina = (levo + desno) // 2
            trenutni_id, pozicije = postings[sredina]

            if trenutni_id == doc_id:
                return pozicije

            if trenutni_id < doc_id:
                levo = sredina + 1
            else:
                desno = sredina - 1

        return []