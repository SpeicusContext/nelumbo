"""Toetst het instrument nl_mutatie.py: de beoordeling en de generatie.

WAAROM DIT BESTAAT, EN WAAROM PAS ACHTERAF
  Deze lens had vier fouten die de score vervalsten, en alle vier zijn ontdekt
  door ernaar te staren in plaats van door een toets. De vierde — de uitslag
  werd aan de TEKST van de uitvoer afgelezen in plaats van aan de exit-status —
  is op 2026-09-22 door een audit gevonden, nadat de meting al vastlag. Drie
  vastgelegde "overlevenden" waren er geen.

  Elke test hieronder pint één van die fouten vast, of één tak van de
  beoordeling. Ze draaien zonder JVM en zonder de stdlib: de beslissing zit in
  `beoordeel` en de generatie neemt haar bron als argument.

DRAAIEN
  python3 -m unittest discover -s werkplaats/lenzen -p 'test_*.py' -v
"""

from __future__ import annotations

import re
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
import nl_mutatie as nm  # noqa: E402


def _u(status: int, mismatches: int = 0, uitvoer: str = "") -> nm.Uitslag:
    return nm.Uitslag(status, mismatches, uitvoer)


class _Teller:
    """Een levensvatbaarheidstoets die bijhoudt of zij is aangeroepen.

    Of zij NIET wordt aangeroepen is een eigenschap die ertoe doet: elke
    aanroep is een extra JVM-start, en bij een duidelijke uitslag hoort er
    niets extra's te gebeuren.
    """

    def __init__(self, antwoord: nm.Uitslag | None) -> None:
        self.antwoord = antwoord
        self.aanroepen = 0

    def __call__(self) -> nm.Uitslag | None:
        self.aanroepen += 1
        return self.antwoord


class BeoordeelTest(unittest.TestCase):
    """De hele beslissing van deze lens, tak voor tak."""

    def test_schoon_is_overleefd(self) -> None:
        t = _Teller(None)
        self.assertEqual(nm.beoordeel(_u(0, 0), t), nm.OVERLEEFD)
        self.assertEqual(t.aanroepen, 0, "een schone run hoeft geen tweede meting")

    def test_mismatch_is_gedood(self) -> None:
        t = _Teller(None)
        self.assertEqual(nm.beoordeel(_u(1, 3), t), nm.GEDOOD)
        self.assertEqual(t.aanroepen, 0, "een gebroken verwachting is al uitsluitsel")

    def test_mismatch_telt_ook_zonder_foutstatus(self) -> None:
        # Zou niet moeten voorkomen, maar als de CLI ooit 0 teruggeeft bij een
        # mismatch, dan is de mutant nog steeds opgemerkt.
        self.assertEqual(nm.beoordeel(_u(0, 1), _Teller(None)), nm.GEDOOD)

    def test_val_zonder_mismatch_maar_los_levensvatbaar_is_gedood(self) -> None:
        """De kern van de correctie van 2026-09-22.

        integers.nl:26 laat de CLI met een IllegalArgumentException afbreken:
        exit 1, nul mismatches. Los van het orakel laadt diezelfde mutant
        schoon. De val komt dus van de testbestanden - een echte kill, die
        tot deze correctie als OVERLEEFD werd geteld.
        """
        t = _Teller(_u(0, 0))
        self.assertEqual(nm.beoordeel(_u(1, 0, "IllegalArgumentException"), t), nm.GEDOOD_CRASH)
        self.assertEqual(t.aanroepen, 1)

    def test_val_die_ook_zonder_orakel_optreedt_is_verworpen(self) -> None:
        """strings.nl:20: `a-b=c` op strings bestaat niet en het typesysteem
        verwerpt het bij het laden. Er is niets gemeten, dus telt hij niet mee."""
        t = _Teller(_u(1, 0, "ParseException: Node a of unexpected type"))
        self.assertEqual(nm.beoordeel(_u(1, 0, "ParseException"), t), nm.VERWORPEN)
        self.assertEqual(t.aanroepen, 1)

    def test_levensvatbaarheidstoets_die_vastloopt_telt_niet_mee(self) -> None:
        # Geen uitsluitsel is geen kill. Buiten de score laten is het enige
        # antwoord dat niets beweert.
        self.assertEqual(nm.beoordeel(_u(1, 0), _Teller(None)), nm.VERWORPEN)

    def test_deadline_is_geen_uitslag(self) -> None:
        t = _Teller(_u(0, 0))
        self.assertEqual(nm.beoordeel(None, t), nm.TIMEOUT)
        self.assertEqual(t.aanroepen, 0)

    def test_timeout_en_verworpen_tellen_niet_als_dood(self) -> None:
        for status in (nm.TIMEOUT, nm.VERWORPEN):
            self.assertNotIn(status, nm.DOOD)
            self.assertIn(status, nm.BUITEN_DE_SCORE)


class GeneratieTest(unittest.TestCase):
    """Wat er wel en niet gemuteerd wordt. Elke test pint een echte fout vast."""

    def _na(self, *regels: str) -> list[str]:
        return [m.na for m in nm.maak_mutanten("proef", list(regels))]

    def _soorten(self, *regels: str) -> list[str]:
        return [m.soort for m in nm.maak_mutanten("proef", list(regels))]

    def test_regeloperator_blijft_heel(self) -> None:
        """Fout 1: `<=` -> `>=` maakte van `<=>` een `>=>`. 31 van de 43
        mutanten sneuvelden daarop."""
        for na in self._na("a<=b  <=>  a<b | a=b"):
            self.assertNotIn(">=>", na)
            self.assertIn("<=>", na)

    def test_biimplicatie_blijft_heel(self) -> None:
        """Audit-bevinding H3: dezelfde fout, andere operator. `p1<->p2` werd
        `p1>->p2`, wat niet ontleedt."""
        for na in self._na("p1<->p2 <=>  (p1->p2)&(p2->p1)"):
            self.assertNotIn(">->", na)

    def test_implicatie_blijft_heel(self) -> None:
        for na in self._na("p1->p2 <=>  ~p1 | p2"):
            self.assertNotIn("-<", na)

    def test_generiek_typeargument_wordt_niet_gemuteerd(self) -> None:
        """Audit-bevinding: `Lambda1<E,Boolean>   leb` is een
        variabeledeclaratie. Zes van de achttien collections-mutanten waren
        onzin als `Lambda1<E,Boolean<`."""
        self.assertEqual(self._na("Lambda1<E,Boolean>   leb"), [])
        self.assertEqual(self._na("Lambda2<E,E,Boolean> le2"), [])

    def test_geneste_generiek_wordt_niet_gemuteerd(self) -> None:
        self.assertEqual(self._na("Lambda1<List<E>,Boolean> lle"), [])

    def test_vergelijking_met_komma_blijft_wel_muteerbaar(self) -> None:
        """Het masker eist een hoofdletter, zodat het een typenaam raakt en
        niet een vergelijking. Zonder die eis zou `a<b, c>d` verdwijnen."""
        self.assertTrue(self._na("r=1 if a<b, c>d"), "deze regel draagt wel semantiek")

    def test_patroongat_wordt_niet_gemuteerd(self) -> None:
        """Fout 2: vervolgregels van een declaratie lieten `<Integer>` tot
        `<Integer<` muteren.

        De vervolgregel wordt hier mét zijn kop aangeboden, want zo staat hij
        in een bestand. Een losse `<,>`-regel toetsen zou iets toetsen dat in
        de stdlib niet voorkomt: gemeten 2026-09-22 draagt GEEN enkele
        semantiekdragende regel een tokengat - de gaten staan uitsluitend in
        declaraties, en daar komt het blokfilter aan zet.
        """
        self.assertEqual(
            self._na("Foo ::= bar(<Integer>,", "        <,> <Integer>) #0"), []
        )

    def test_letterlijke_tekst_wordt_niet_gemuteerd(self) -> None:
        self.assertEqual(self._na('s="a<b"'), [])

    def test_geen_enkele_mutant_is_ongewijzigd(self) -> None:
        """Fout 3: acht "mutanten" waren ongewijzigde kopieën die altijd
        overleven en de score drukten."""
        for module in nm.stdlib_modules():
            for m in nm.maak_mutanten(module):
                self.assertNotEqual(
                    m.na.strip(), m.voor.split("//")[0].strip(),
                    f"{module}.nl:{m.regelnr} [{m.soort}] verandert niets",
                )

    def test_geen_mutant_beschadigt_een_gat_in_de_echte_stdlib(self) -> None:
        """De sterkste bewaker die er zonder JVM in zit.

        Een gat of operator tussen punthaken - `<=>`, `<->`, `<E,Boolean>` -
        moet in de mutant ONVERANDERD terugkomen. Drie van de vier fouten die
        deze lens gehad heeft, beschadigden precies zo'n gat: `<=>` werd
        `>=>`, `<->` werd `>->`, `<E,Boolean>` werd `<E,Boolean<`. Deze toets
        vangt die klasse in één keer, over de hele stdlib.
        """
        gat = re.compile(r"<[^<>\s]+>")
        for module in nm.stdlib_modules():
            for m in nm.maak_mutanten(module):
                self.assertEqual(
                    gat.findall(m.na), gat.findall(m.voor.split("//")[0]),
                    f"{module}.nl:{m.regelnr} [{m.soort}] beschadigt een gat: {m.na.strip()!r}",
                )

    def test_argumenten_omdraaien_slaat_gelijke_namen_over(self) -> None:
        self.assertNotIn("argumenten omgedraaid", self._soorten("f(a,a)=b <=>  g(a,a,b)"))
        self.assertIn("argumenten omgedraaid", self._soorten("f(a,b)=c <=>  g(a,b,c)"))

    def test_argumenten_omdraaien_laat_de_rest_staan(self) -> None:
        """Tot 2026-09-22 eiste het patroon precies twee argumenten, waardoor
        elke drie-plaatsige regel ongemuteerd bleef — het leeuwendeel van de
        stdlib."""
        self.assertIn("a+b=c <=>  add(b,a,c)", self._na("a+b=c <=>  add(a,b,c)"))
        self.assertIn("r=f(b,a,c,d)", self._na("r=f(a,b,c,d)"))

    def test_binaire_min_wordt_gemuteerd(self) -> None:
        self.assertIn("rekenteken - -> +", self._soorten("a-b=c <=>  add(c,b,a)"))
        self.assertIn("-a=b  <=>  0+a=b", self._na("-a=b  <=>  0-a=b"))

    def test_unaire_min_blijft_staan(self) -> None:
        """`b=-a` naar `b=+a` is geen semantische mutatie maar een ontleedfout:
        de operand-context aan beide kanten houdt hem buiten schot."""
        self.assertNotIn("rekenteken - -> +", self._soorten("b=-a if a<0"))

    def test_implicatiepijl_wordt_niet_als_min_gelezen(self) -> None:
        self.assertNotIn("rekenteken - -> +", self._soorten("p1->p2  <=>  !p1|p2"))

    def test_deling_wordt_gemuteerd(self) -> None:
        self.assertIn("a*b=c <=>  mult(c,b,a)", self._na("a/b=c <=>  mult(c,b,a)"))

    def test_verzamelingsoperatoren(self) -> None:
        self.assertIn("s1 || s2 = s3", self._na("s1 && s2 = s3     <=>  intersection(s1, s2, s3)")[0])
        self.assertIn("s1 && s2 = s3", self._na("s1 || s2 = s3     <=>  union(s1, s2, s3)")[0])

    def test_disjunctie_met_spaties_en_zonder(self) -> None:
        self.assertIn("a<=b  <=>  a<b & a=b", self._na("a<=b  <=>  a<b | a=b"))
        self.assertIn("p1->p2  <=>  !p1&p2", self._na("p1->p2  <=>  !p1|p2"))

    def test_conjunctie_wordt_gemuteerd(self) -> None:
        self.assertIn("(p1->p2)|(p2->p1)", self._na("p1<->p2 <=>  (p1->p2)&(p2->p1)")[0])

    def test_kardinaliteitsstrepen_zijn_geen_disjunctie(self) -> None:
        """`|a|=b` is de absolute waarde. Zou de disjunctie-mutatie hem raken,
        dan werd het `&a|=b` — onzin die als "verworpen" zou meetellen.
        De twee contexten (spatie-spatie of woord-woord) scheiden ze."""
        for na in self._na("|a|=b <=>  b=a  if a>=0,"):
            self.assertNotIn("&a|", na)
            self.assertNotIn("|a&", na)
        for na in self._na("|c|=i             <=>  size(c,i)"):
            self.assertNotIn("&c|", na)

    def test_dubbele_operator_wordt_niet_half_gemuteerd(self) -> None:
        for na in self._na("s1 && s2 = s3 <=> f(s1,s2,s3)"):
            self.assertNotIn("|&", na)
            self.assertNotIn("&|", na)
        for na in self._na("s1 || s2 = s3 <=> f(s1,s2,s3)"):
            self.assertNotIn("|&", na)
            self.assertNotIn("&|", na)

    def test_commentaar_telt_niet_mee(self) -> None:
        self.assertEqual(self._na("// a>b is hier maar commentaar"), [])

    def test_alleen_de_eerste_plek_per_soort(self) -> None:
        """Gedocumenteerde ondergeneratie: `re.search` vindt er één per regel.
        Deze test bewaakt dat de beschrijving en het gedrag gelijk blijven."""
        soorten = self._soorten("r=a+b+c")
        self.assertEqual(soorten.count("rekenteken + -> -"), 1)


class RegelkeuzeTest(unittest.TestCase):
    """Welke regels semantiek dragen."""

    def _nrs(self, *regels: str) -> list[int]:
        return [nr for nr, _ in nm._regels_om_te_muteren(list(regels))]

    def test_declaratie_over_meerdere_regels_wordt_overgeslagen(self) -> None:
        self.assertEqual(
            self._nrs("Foo ::= bar(<Integer>,", "        <Integer>) #0", "a>b <=> gt(a,b)"),
            [3],
        )

    def test_typedeclaratie_wordt_overgeslagen(self) -> None:
        self.assertEqual(self._nrs("Person :: Object", "a>b <=> gt(a,b)"), [2])

    def test_lege_regels_tellen_niet_mee(self) -> None:
        self.assertEqual(self._nrs("", "   ", "a>b <=> gt(a,b)"), [3])


class ControlebronTest(unittest.TestCase):
    """De levensvatbaarheidstoets moet de module werkelijk laden."""

    def test_de_module_wordt_geimporteerd(self) -> None:
        """Zonder import laadt de stdlib de gemuteerde module niet — lui — en
        slaagt de controle altijd. Gemeten 2026-09-22: dat gaf nul verworpen
        mutanten over de hele stdlib, en dus dertien kills die er geen waren."""
        for module in nm.stdlib_modules():
            self.assertIn(f"import nelumbo.{module}", nm.controlebron(module))

    def test_de_controlebron_draagt_geen_query(self) -> None:
        # Een query zou zelf kunnen falen en de toets betekenisloos maken.
        self.assertNotIn("?", nm.controlebron("integers"))


class ToetsTest(unittest.TestCase):
    def test_ongewijzigde_mutant_wordt_hard_afgekeurd(self) -> None:
        stil = nm.Mutant("proef", 1, "geen", "a>b <=> gt(a,b)", "a>b <=> gt(a,b)")
        with self.assertRaises(SystemExit):
            nm.toets(stil, [])


if __name__ == "__main__":
    unittest.main()
