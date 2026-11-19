"""Toetst de bewaker van errorprone_telling.py.

WAAROM DIT BESTAAT
  Error Prone haakt in op javac. Compileert Gradle niet — omdat de taak
  UP-TO-DATE staat — dan controleert het niets, en levert het log nul
  bevindingen op. Nul bevindingen leest als schone code.

  Tot 2026-09-22 was dat onderscheid hier een `print` onderaan de uitvoer.
  Daarmee was deze lens de enige zonder afkeuring, en dus de enige die een
  ongemeten run groen kon melden. Deze tests pinnen de bewaker vast.

DRAAIEN
  python3 -m unittest discover -s werkplaats/lenzen -p 'test_*.py' -v
"""

from __future__ import annotations

import contextlib
import io
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
import errorprone_telling as et  # noqa: E402

GEDRAAID = "> Task :compileJava\n> Task :compileTestJava\n"


class OvergeslagenTakenTest(unittest.TestCase):
    def test_een_gedraaide_taak_levert_niets_op(self) -> None:
        self.assertEqual(et.overgeslagen_taken(GEDRAAID), [])

    def test_de_hoofdtaak_wordt_herkend(self) -> None:
        self.assertEqual(et.overgeslagen_taken("> Task :compileJava UP-TO-DATE\n"), [":compileJava"])

    def test_de_testtaak_wordt_herkend(self) -> None:
        self.assertEqual(
            et.overgeslagen_taken("> Task :compileTestJava UP-TO-DATE\n"), [":compileTestJava"]
        )

    def test_submodules_worden_apart_genoemd(self) -> None:
        # Het hele taakpad moet erin, niet alleen het laatste segment: de
        # LSP-server heet `:lsp:server:compileJava`, en wie alleen
        # `:server:compileJava` leest weet niet welke module ongemeten bleef.
        tekst = "> Task :cli:compileJava UP-TO-DATE\n> Task :lsp:server:compileJava UP-TO-DATE\n"
        self.assertEqual(
            et.overgeslagen_taken(tekst), [":cli:compileJava", ":lsp:server:compileJava"]
        )

    def test_dubbelen_worden_samengevoegd(self) -> None:
        tekst = "> Task :compileJava UP-TO-DATE\n> Task :compileJava UP-TO-DATE\n"
        self.assertEqual(et.overgeslagen_taken(tekst), [":compileJava"])


class UitgangTest(unittest.TestCase):
    """De bewaker moet zich in de EXIT-STATUS uiten, niet alleen in de uitvoer."""

    def _draai(self, log: str) -> int:
        # De uitvoer wordt afgevangen: een bewust uitgelokte "FOUT" hoort niet
        # als schrikregel in het log van een groene run te staan.
        self.uitvoer = io.StringIO()
        with tempfile.TemporaryDirectory() as map_:
            pad = Path(map_) / "errorprone.log"
            pad.write_text(log, encoding="utf-8")
            with contextlib.redirect_stdout(self.uitvoer), contextlib.redirect_stderr(self.uitvoer):
                return et.main([str(pad)])

    def test_een_schoon_log_slaagt(self) -> None:
        self.assertEqual(self._draai(GEDRAAID), 0)

    def test_een_overgeslagen_taak_wordt_afgekeurd(self) -> None:
        self.assertEqual(self._draai("> Task :compileJava UP-TO-DATE\n"), 2)
        # De melding moet de overgeslagen taak noemen, niet alleen afkeuren.
        self.assertIn(":compileJava", self.uitvoer.getvalue())

    def test_een_log_zonder_compilatie_wordt_afgekeurd(self) -> None:
        with self.assertRaises(SystemExit):
            self._draai("> Task :test\nBUILD SUCCESSFUL\n")


if __name__ == "__main__":
    unittest.main()
