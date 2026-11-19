"""Toetst crap_jacoco.py tegen een handgemaakt JaCoCo-rapport.

WAAR DE VERWACHTE GETALLEN VANDAAN KOMEN (oracle-lens)
  Elke verwachte CRAP-waarde hieronder is met de hand uitgerekend uit de
  formule van Savoia & Evans, CRAP = comp² × (1 − dekking)³ + comp, en staat
  met zijn berekening in het commentaar. Geen enkele is uit de uitvoer van het
  script overgenomen.

DRAAIEN (alleen de standaardbibliotheek)
  python3 -m unittest discover -s werkplaats/lenzen -p 'test_*.py' -v
"""

from __future__ import annotations

import contextlib
import io
import sys
import tempfile
import unittest
from pathlib import Path
from xml.sax.saxutils import quoteattr

sys.path.insert(0, str(Path(__file__).parent))
import crap_jacoco  # noqa: E402


def _methode(naam: str, regel: int, comp: tuple[int, int] | None, lijn: tuple[int, int] | None) -> str:
    tellers = ""
    if lijn is not None:
        tellers += f'<counter type="LINE" missed="{lijn[0]}" covered="{lijn[1]}"/>'
    if comp is not None:
        tellers += f'<counter type="COMPLEXITY" missed="{comp[0]}" covered="{comp[1]}"/>'
    # quoteattr escapet < en > zoals JaCoCo dat doet: name="&lt;init&gt;".
    return f'<method name={quoteattr(naam)} desc="()V" line="{regel}">{tellers}</method>'


RAPPORT = f"""<?xml version="1.0" encoding="UTF-8"?>
<report name="proef">
  <package name="p/kern">
    <class name="p/kern/Rekenaar">
      {_methode("geheelGedekt", 10, (0, 5), (0, 12))}
      {_methode("ongedekt", 30, (5, 0), (9, 0))}
      {_methode("deels", 50, (3, 1), (2, 8))}
      {_methode("zonderTellers", 70, None, None)}
    </class>
    <class name="p/kern/MetLambdas">
      {_methode("<init>", 5, (0, 1), (0, 2))}
      {_methode("foo", 10, (1, 1), (2, 2))}
      {_methode("lambda$foo$0", 12, (3, 0), (3, 0))}
      {_methode("lambda$new$1", 6, (0, 2), (0, 1))}
      {_methode("bar", 20, (0, 1), (0, 1))}
      {_methode("bar", 25, (0, 1), (0, 1))}
      {_methode("lambda$bar$2", 26, (2, 0), (2, 0))}
    </class>
  </package>
  <package name="p/rand">
    <class name="p/rand/Buiten">
      {_methode("iets", 3, (6, 0), (4, 0))}
    </class>
  </package>
</report>
"""


class CrapJacocoTest(unittest.TestCase):
    """De CRAP-lezing: formule, beide dekkingsmaten, lambda's, en luid falen."""

    def setUp(self) -> None:
        self._map = tempfile.TemporaryDirectory()
        self.addCleanup(self._map.cleanup)
        self.rapport = Path(self._map.name) / "breedte.xml"
        self.rapport.write_text(RAPPORT, encoding="utf-8")

    def _rij(self, klasse: str, methode: str, regel: int | None = None) -> crap_jacoco.Regel:
        rijen, _, _ = crap_jacoco.lees_rapport(self.rapport, "")
        treffers = [
            r for r in rijen
            if r.klasse == klasse and r.methode == methode and (regel is None or r.regelnummer == regel)
        ]
        self.assertEqual(len(treffers), 1, f"verwacht precies één rij voor {klasse}.{methode}")
        return treffers[0]

    def test_geheel_gedekt_scoort_de_complexiteit(self) -> None:
        # comp 5, dekking 1 op beide maten: 25 × 0³ + 5 = 5
        r = self._rij("p/kern/Rekenaar", "geheelGedekt")
        self.assertAlmostEqual(r.crap_pad, 5.0)
        self.assertAlmostEqual(r.crap_regel, 5.0)

    def test_ongedekt_scoort_comp_kwadraat_plus_comp(self) -> None:
        # comp 5, dekking 0: 25 × 1³ + 5 = 30 — precies op de drempel
        r = self._rij("p/kern/Rekenaar", "ongedekt")
        self.assertAlmostEqual(r.crap_pad, 30.0)
        self.assertAlmostEqual(r.crap_regel, 30.0)

    def test_de_twee_maten_lopen_uiteen_bij_deels_gedekt(self) -> None:
        # comp 4. pad: 1 van 4 = 0,25 → 16 × 0,75³ + 4 = 16 × 0,421875 + 4 = 10,75
        #         regel: 8 van 10 = 0,8 → 16 × 0,2³ + 4 = 16 × 0,008 + 4 = 4,128
        r = self._rij("p/kern/Rekenaar", "deels")
        self.assertAlmostEqual(r.crap_pad, 10.75)
        self.assertAlmostEqual(r.crap_regel, 4.128)
        self.assertAlmostEqual(r.crap_hoogste, 10.75)

    def test_lambda_telt_op_bij_zijn_methode(self) -> None:
        # foo comp 1+1, lambda comp 3+0 → comp 5, gedekt 1 → pad 0,2
        #   25 × 0,8³ + 5 = 25 × 0,512 + 5 = 17,8
        # regels 2+2 en 3+0 → 7 regels, 2 gedekt → 25 × (5/7)³ + 5 = 25 × 125/343 + 5
        r = self._rij("p/kern/MetLambdas", "foo")
        self.assertEqual(r.complexiteit, 5)
        self.assertEqual(r.regels, 7)
        self.assertEqual(r.lambdas, 1)
        self.assertAlmostEqual(r.crap_pad, 17.8)
        self.assertAlmostEqual(r.crap_regel, 25 * 125 / 343 + 5)

    def test_lambda_in_constructor_telt_op_bij_init(self) -> None:
        # <init> comp 1, lambda$new$1 comp 2 → 3, alles gedekt → 3
        r = self._rij("p/kern/MetLambdas", "<init>")
        self.assertEqual(r.complexiteit, 3)
        self.assertEqual(r.lambdas, 1)
        self.assertAlmostEqual(r.crap_pad, 3.0)

    def test_lambda_van_overloaded_methode_wordt_niet_gegokt(self) -> None:
        rijen, _, los = crap_jacoco.lees_rapport(self.rapport, "p/kern/MetLambdas")
        self.assertEqual(los, 1)
        namen = [r.methode for r in rijen]
        self.assertIn("lambda$bar$2", namen)
        for regel in (20, 25):
            bar = self._rij("p/kern/MetLambdas", "bar", regel)
            self.assertEqual(bar.complexiteit, 1, "een overloaded bar mag niets opgeteld krijgen")
            self.assertEqual(bar.lambdas, 0)

    def test_opgetelde_lambda_is_geen_eigen_rij_meer(self) -> None:
        rijen, _, _ = crap_jacoco.lees_rapport(self.rapport, "")
        namen = [r.methode for r in rijen]
        self.assertNotIn("lambda$foo$0", namen)
        self.assertNotIn("lambda$new$1", namen)

    def test_methode_zonder_tellers_wordt_geteld_en_niet_gewogen(self) -> None:
        rijen, zonder, _ = crap_jacoco.lees_rapport(self.rapport, "")
        self.assertEqual(zonder, 1)
        self.assertNotIn("zonderTellers", [r.methode for r in rijen])

    def test_prefix_beperkt_tot_het_pakket(self) -> None:
        rijen, _, _ = crap_jacoco.lees_rapport(self.rapport, "p/rand")
        self.assertEqual([r.methode for r in rijen], ["iets"])

    def test_streng_geeft_exit_1_boven_de_drempel(self) -> None:
        # p/rand/Buiten.iets: comp 6 ongedekt → 36 + 6 = 42 ≥ 30
        with contextlib.redirect_stdout(io.StringIO()):
            self.assertEqual(crap_jacoco.main([str(self.rapport), "--prefix", "p/rand", "--streng"]), 1)
            self.assertEqual(crap_jacoco.main([str(self.rapport), "--prefix", "p/rand"]), 0)

    def test_drempel_is_inclusief(self) -> None:
        # 'ongedekt' scoort exact 30; op/boven de drempel telt hij mee.
        uit = io.StringIO()
        with contextlib.redirect_stdout(uit):
            crap_jacoco.main([str(self.rapport), "--prefix", "p/kern/Rekenaar"])
        self.assertIn("Rekenaar.ongedekt:30", uit.getvalue())
        self.assertNotIn("Rekenaar.deels", uit.getvalue())

    def test_ontbrekend_rapport_faalt_luid(self) -> None:
        with self.assertRaises(SystemExit) as fout:
            crap_jacoco.main([str(Path(self._map.name) / "bestaat-niet.xml")])
        self.assertIn("bestaat niet", str(fout.exception))

    def test_verkeerd_soort_xml_faalt_luid(self) -> None:
        ander = Path(self._map.name) / "ander.xml"
        ander.write_text("<testsuite/>", encoding="utf-8")
        with self.assertRaises(SystemExit) as fout:
            crap_jacoco.lees_rapport(ander, "")
        self.assertIn("verwacht <report>", str(fout.exception))

    def test_leeg_voorvoegsel_resultaat_faalt_luid(self) -> None:
        with self.assertRaises(SystemExit) as fout:
            crap_jacoco.main([str(self.rapport), "--prefix", "bestaat/niet"])
        self.assertIn("geen methoden gevonden", str(fout.exception))


if __name__ == "__main__":
    unittest.main()
