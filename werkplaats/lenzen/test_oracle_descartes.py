"""Toetst de indeling van oracle_descartes.py op een handgemaakt rapport.

De indeling is de hele inhoud van de lens: zet het script een methode in het
verkeerde vakje, dan klopt geen enkel getal. Elke test hieronder legt één vakje
of één grensgeval vast.

DRAAIEN
  python3 -m unittest discover -s werkplaats/lenzen -p 'test_*.py' -v
"""

from __future__ import annotations

import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
import oracle_descartes as od  # noqa: E402


def _m(methode: str, mutator: str, status: str, regel: int = 10, desc: str = "()Z") -> str:
    return (
        f"<mutation detected='x' status='{status}'><mutatedClass>org.modelingvalue.nelumbo.logic.K</mutatedClass>"
        f"<mutatedMethod>{methode}</mutatedMethod><methodDescription>{desc}</methodDescription>"
        f"<lineNumber>{regel}</lineNumber><mutator>{mutator}</mutator></mutation>"
    )


class IndelingTest(unittest.TestCase):
    """Welke methode valt in welk vakje."""

    def _soorten(self, *mutaties: str) -> dict[str, str]:
        with tempfile.TemporaryDirectory() as map_:
            pad = Path(map_) / "mutations.xml"
            pad.write_text(f"<mutations>{''.join(mutaties)}</mutations>", encoding="utf-8")
            return {x.naam + x.beschrijving: x.soort for x in od.lees(pad)}

    def test_alles_overleeft_is_pseudo_getest(self) -> None:
        s = self._soorten(_m("a", "true", "SURVIVED"), _m("a", "false", "SURVIVED"))
        self.assertEqual(s["a()Z"], "pseudo-getest")

    def test_een_deel_overleeft_is_deels_getest(self) -> None:
        s = self._soorten(_m("a", "true", "KILLED"), _m("a", "false", "SURVIVED"))
        self.assertEqual(s["a()Z"], "deels getest")

    def test_niets_overleeft_is_getest(self) -> None:
        s = self._soorten(_m("a", "true", "KILLED"), _m("a", "false", "KILLED"))
        self.assertEqual(s["a()Z"], "getest")

    def test_geen_dekking_is_niet_pseudo_getest(self) -> None:
        # Een ongedekte methode wordt door geen test uitgevoerd; dat is een
        # andere uitspraak dan "uitgevoerd maar niet gecontroleerd".
        s = self._soorten(_m("a", "null", "NO_COVERAGE"))
        self.assertEqual(s["a()Z"], "niet gedekt")

    def test_time_out_en_geheugenfout_tellen_als_opgemerkt(self) -> None:
        s = self._soorten(_m("a", "void", "TIMED_OUT"), _m("b", "void", "MEMORY_ERROR"))
        self.assertEqual(s["a()Z"], "getest")
        self.assertEqual(s["b()Z"], "getest")

    def test_overloads_zijn_aparte_methoden(self) -> None:
        s = self._soorten(_m("eq", "null", "SURVIVED", desc="(LObject;)L"), _m("eq", "null", "KILLED", desc="(LNode;)L"))
        self.assertEqual(s["eq(LObject;)L"], "pseudo-getest")
        self.assertEqual(s["eq(LNode;)L"], "getest")

    def test_rapport_van_de_standaard_engine_wordt_geweigerd(self) -> None:
        with tempfile.TemporaryDirectory() as map_:
            pad = Path(map_) / "mutations.xml"
            pad.write_text(
                f"<mutations>{_m('a', 'org.pitest.mutationtest.engine.gregor.mutators.MathMutator', 'SURVIVED')}</mutations>",
                encoding="utf-8",
            )
            with self.assertRaises(SystemExit) as fout:
                od.main([str(pad)])
            self.assertIn("Descartes-run", str(fout.exception))

    def test_leeg_rapport_faalt_luid(self) -> None:
        with tempfile.TemporaryDirectory() as map_:
            pad = Path(map_) / "mutations.xml"
            pad.write_text("<mutations/>", encoding="utf-8")
            with self.assertRaises(SystemExit) as fout:
                od.main([str(pad)])
            self.assertIn("lege meting", str(fout.exception))


if __name__ == "__main__":
    unittest.main()
