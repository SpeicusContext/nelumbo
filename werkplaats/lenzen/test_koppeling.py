"""Toetst koppeling.py op een nagebouwde projectboom.

OPZET (falsificatie, meta/testing/philosophy.md in de dotfiles)
  Elke test voert één schending in die de controle hoort te vangen en eist dat
  de melding de oorzaak noemt. De boom begint conform; een test die een
  schending invoert en groen blijft, zou betekenen dat de controle blind is.

DRAAIEN (alleen de standaardbibliotheek)
  python3 -m unittest discover -s werkplaats/lenzen -p 'test_*.py' -v
"""

from __future__ import annotations

import contextlib
import io
import sys
import tempfile
import tomllib
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
import koppeling  # noqa: E402

RES = "src/main/resources/org/modelingvalue/nelumbo"
TESTS = "src/test/java/org/modelingvalue/nelumbo/test"
CAT = "mcp/ExampleCatalog.java"
DOCS = "docs/reference/stdlib"

DECLARATIE = f"""
[bronnen]
resources   = "{RES}"
testklassen = "{TESTS}"
catalogus   = "{CAT}"
stdlib_docs = "{DOCS}"

[[niet_getest]]
bestanden = ["oefening.nl"]
reden     = "oefensjabloon"
bron      = "de catalogus zegt het"
"""

EXAMPLES_TEST = """
public class ExamplesTest {
    @RepeatedTest(10)
    public void family() {
        exampleResource("family.nl");
    }
    // exampleResource("alleen-in-commentaar.nl");
}
"""

OVERIG_TEST = """
public class NelumboTest {
    @Test
    public void logic() {
        testResource("logicTest.nl");
    }
    @KnownBug("x")
    public void bug() {
        bugResource("een-bug.nl");
    }
}
"""

CATALOGUS = """
class ExampleCatalog {
    static { ENTRIES.put("family", new Entry(BASE + "examples/family.nl", "x"));
             ENTRIES.put("oefening", new Entry(BASE + "examples/oefening.nl", "exercise template")); }
}
"""


class KoppelingTest(unittest.TestCase):
    """De koppelingscontrole: conform blijft stil, elke schending wordt bij naam genoemd."""

    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)
        self.w = Path(self._tmp.name)
        for pad, inhoud in {
            f"{RES}/examples/family.nl": "",
            f"{RES}/examples/oefening.nl": "",
            f"{RES}/tests/logicTest.nl": "",
            f"{RES}/bugs/een-bug.nl": "",
            f"{RES}/logic/logic.nl": "",
            f"{DOCS}/logic.md": "",
            f"{TESTS}/ExamplesTest.java": EXAMPLES_TEST,
            f"{TESTS}/NelumboTest.java": OVERIG_TEST,
            CAT: CATALOGUS,
        }.items():
            self._schrijf(pad, inhoud)
        self.declaratie = tomllib.loads(DECLARATIE)

    def _schrijf(self, pad: str, inhoud: str) -> None:
        doel = self.w / pad
        doel.parent.mkdir(parents=True, exist_ok=True)
        doel.write_text(inhoud, encoding="utf-8")

    def _bevindingen(self) -> list[str]:
        return koppeling.controleer(self.w, self.declaratie).bevindingen

    def test_de_uitgangsboom_is_conform(self) -> None:
        uitslag = koppeling.controleer(self.w, self.declaratie)
        self.assertEqual(uitslag.bevindingen, [])
        self.assertEqual(len(uitslag.gedeclareerd), 1, "de gedeclareerde oefening hoort als conforme leemte gemeld te worden")

    def test_voorbeeld_zonder_test_wordt_gemeld(self) -> None:
        self._schrijf(f"{RES}/examples/nieuw.nl", "")
        self.assertTrue(any("K1" in b and "nieuw.nl" in b for b in self._bevindingen()))

    def test_voorbeeld_buiten_de_catalogus_wordt_gemeld(self) -> None:
        self._schrijf(f"{RES}/examples/nieuw.nl", "")
        self.assertTrue(any("K2" in b and "nieuw.nl" in b for b in self._bevindingen()))

    def test_naam_in_commentaar_telt_niet_als_verwijzing(self) -> None:
        # De naam staat in ExamplesTest, maar alleen achter //. Een controle op
        # de tekenreeks zou dit voorbeeld als getest aanmerken.
        self._schrijf(f"{RES}/examples/alleen-in-commentaar.nl", "")
        self.assertTrue(any("K1" in b and "alleen-in-commentaar.nl" in b for b in self._bevindingen()))

    def test_verwijzing_onder_disabled_telt_niet_als_uitvoering(self) -> None:
        self._schrijf(f"{RES}/examples/uit.nl", "")
        self._schrijf(
            f"{TESTS}/UitTest.java",
            'public class UitTest {\n    @Disabled("kapot")\n    @Test\n    public void uit() {\n        exampleResource("uit.nl");\n    }\n}\n',
        )
        treffers = [b for b in self._bevindingen() if "K1" in b and "uit.nl" in b]
        self.assertEqual(len(treffers), 1)
        self.assertIn("@Disabled", treffers[0])

    def test_disabled_op_de_ene_methode_raakt_de_andere_niet(self) -> None:
        self._schrijf(f"{RES}/examples/aan.nl", "")
        self._schrijf(f"{RES}/examples/uit.nl", "")
        self._schrijf(
            f"{TESTS}/TweeTest.java",
            'public class TweeTest {\n    @Disabled\n    @Test\n    public void uit() {\n        exampleResource("uit.nl");\n    }\n'
            '    @Test\n    public void aan() {\n        exampleResource("aan.nl");\n    }\n}\n',
        )
        k1 = [b for b in self._bevindingen() if b.startswith("K1")]
        self.assertTrue(any("uit.nl" in b for b in k1))
        self.assertFalse(any("aan.nl" in b for b in k1), "aan.nl wordt uitgevoerd en hoort niet gemeld te worden")

    def test_repro_zonder_test_wordt_gemeld(self) -> None:
        self._schrijf(f"{RES}/bugs/vergeten.nl", "")
        self.assertTrue(any("K3" in b and "vergeten.nl" in b for b in self._bevindingen()))

    def test_testbestand_zonder_test_wordt_gemeld(self) -> None:
        self._schrijf(f"{RES}/tests/weesTest.nl", "")
        self.assertTrue(any("K4" in b and "weesTest.nl" in b for b in self._bevindingen()))

    def test_dode_verwijzing_uit_een_test_wordt_gemeld_met_plek(self) -> None:
        (self.w / RES / "bugs" / "een-bug.nl").unlink()
        treffers = [b for b in self._bevindingen() if b.startswith("K5")]
        self.assertEqual(len(treffers), 1)
        self.assertIn("NelumboTest.java:", treffers[0])
        self.assertIn("een-bug.nl", treffers[0])

    def test_dode_verwijzing_uit_de_catalogus_wordt_gemeld(self) -> None:
        (self.w / RES / "examples" / "oefening.nl").unlink()
        bevindingen = self._bevindingen()
        self.assertTrue(any(b.startswith("K5") and "oefening.nl" in b for b in bevindingen))

    def test_drift_een_gedeclareerde_leemte_die_niet_meer_bestaat(self) -> None:
        # De oefening krijgt alsnog een test; de declaratie is dan verouderd.
        self._schrijf(
            f"{TESTS}/OefeningTest.java",
            'public class OefeningTest {\n    @Test\n    public void o() {\n        exampleResource("oefening.nl");\n    }\n}\n',
        )
        self.assertTrue(any("drift" in b and "oefening.nl" in b for b in self._bevindingen()))

    def test_stdlib_module_zonder_doc_of_test_wordt_gemeld(self) -> None:
        self._schrijf(f"{RES}/integers/integers.nl", "")
        treffers = [b for b in self._bevindingen() if b.startswith("D1")]
        self.assertEqual(len(treffers), 1)
        self.assertIn("documentatiepagina", treffers[0])
        self.assertIn("testbestand", treffers[0])

    def test_uitzondering_zonder_bron_wordt_geweigerd(self) -> None:
        self.declaratie["niet_getest"].append({"bestanden": ["family.nl"], "reden": "zomaar"})
        with self.assertRaises(SystemExit) as fout:
            koppeling.controleer(self.w, self.declaratie)
        self.assertIn("bron", str(fout.exception))

    def test_ontbrekende_bronmap_is_exit_2_en_geen_conforme_uitslag(self) -> None:
        decl = self.w / "koppeling.toml"
        decl.write_text(DECLARATIE.replace(RES, "bestaat/niet"), encoding="utf-8")
        with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
            self.assertEqual(koppeling.main(["--wortel", str(self.w), "--declaratie", str(decl)]), 2)

    def test_ontbrekende_declaratie_is_exit_2(self) -> None:
        with contextlib.redirect_stderr(io.StringIO()):
            self.assertEqual(koppeling.main(["--wortel", str(self.w), "--declaratie", str(self.w / "geen.toml")]), 2)

    def test_exit_status_volgt_de_bevindingen(self) -> None:
        decl = self.w / "koppeling.toml"
        decl.write_text(DECLARATIE, encoding="utf-8")
        with contextlib.redirect_stdout(io.StringIO()):
            self.assertEqual(koppeling.main(["--wortel", str(self.w), "--declaratie", str(decl)]), 0)
            self._schrijf(f"{RES}/examples/nieuw.nl", "")
            self.assertEqual(koppeling.main(["--wortel", str(self.w), "--declaratie", str(decl)]), 1)


if __name__ == "__main__":
    unittest.main()
