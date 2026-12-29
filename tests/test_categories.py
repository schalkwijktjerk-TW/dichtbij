"""Tests: de categorie van een evenement."""
import unittest

from crawler import categories
from tests.helpers import dag, ev


class Categorie(unittest.TestCase):
    def check(self, verwacht, title, **kw):
        self.assertEqual(categories.cat_of(ev(title, **kw)), verwacht, title)

    def test_soort_van_i_amsterdam(self):
        self.check("muziek", "Beethoven! 'Waldstein' en 'Les adieux'", kind="Concert")
        self.check("theater", "Christian van Eijkelenburg - Small Talk", kind="Voorstelling", place="Theater De Landing")
        self.check("film", "Persona (re-release)", kind="Voorstelling", place="LAB111")
        self.check("overig", "Vrijheid", kind="Voorstelling", place="Pakhuis De Zwijger")
        self.check("film", "Time and Water", kind="Voorstelling", place="De Balie", desc="In de documentaire neemt hij je mee")
        self.check("theater", "Enkidu Khaled", kind="Voorstelling", place="Brakke Grond", tags=["debate"])
        self.check("expo", "Yayoi Kusama", kind="Expositie")
        self.check("uitgaan", "Techno Tuesday", kind="Nachtleven")

    def test_tours_en_festivalpad(self):
        self.check("tour", "Avondwandeling", kind="Tour")
        self.check("tour", "De Klanken van Dudok", kind="Tour", desc="Wandel met een gids door het raadhuis")
        self.check("overig", "Workshop Pottenbakken", kind="Tour")
        self.check("overig", "HIIT Workout", kind="Festival")
        self.check("festival", "Amsterdam Light Festival", kind="Festival")
        self.check("markt", "Art, Design & Vintage Markt", kind="Festival")
        self.check("overig", "Kerst bij Landmarkt", kind="Festival")

    def test_zonder_soort(self):
        self.check("film", "Fjord", src="visitamstelveen", place="Cinema Amstelveen - De Landing")
        self.check("markt", "De Boerenmarkt op dinsdag", src="visitamstelveen", place="Stadshart Amstelveen")
        self.check("muziek", "Jett Rebel", src="paradiso", start=dag(5, "18:30"))
        self.check("uitgaan", "ICONIC", src="paradiso", start=dag(5, "22:59"))
        self.check("muziek", "ADULIS w/ ADA RAVE", src="occii")
        self.check("film", "Cinemanita", src="anita")
        self.check("overig", "De Republiek", src="debalie", place="De Balie")
        self.check("overig", "Tuinvogeltelling", src="visitamstelveen", place="Amsterdamse Bos")
