"""Tests: wandelingen en rondleidingen."""


from tests.helpers import VENUES, Basis


class Wandelingen(Basis):
    def blok(self, nr, plek="Museum De Dageraad"):
        return (f'<li class="rs_event_detail" id="e{nr}"><img src="https://www.hetschip.nl/a.jpg" /><div itemprop="name" class="rsepro-title-block"> '
                f'<a itemprop="url" href="/tickets/evenement/{nr}-w" class="" title="t">Wandeling {nr}</a></div>'
                f'<span itemprop="location" itemscope><a href="/l"><span itemprop="name">{plek}</span></a></span>'
                '<div class="rsepro-small-description-block"> Plan Zuid. </div>'
                '<meta content="2027-01-02 13:00:00" itemprop="startDate" /> <meta content="2027-01-02 15:00:00" itemprop="endDate" /></li>')

    def test_hetschip(self):
        a, b = VENUES["hetschip"]["paginas"]
        out = self.draai("hetschip", {a: self.blok(1) + self.blok(2), b: self.blok(2) + self.blok(3, "Onbekend")})
        self.assertEqual([(e["title"], e["start"], e["end"], e["cat"]) for e in out],
                         [(f"Wandeling {n}", "2027-01-02T13:00+01:00", "2027-01-02T15:00+01:00", "tour") for n in (1, 2)])
        with self.assertRaises(RuntimeError):
            self.draai("hetschip", {a: "<p>niets</p>", b: "<p>niets</p>"})
