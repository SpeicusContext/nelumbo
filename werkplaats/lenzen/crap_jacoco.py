#!/usr/bin/env python3
"""CRAP-index per methode uit een JaCoCo-XML: welke ongedekte code is het riskantst?

WAAROM DIT BESTAAT
  Het breedte-rapport geeft een percentage per pakket of klasse. Dat zegt niet
  welke ongedekte regels ertoe doen: vier onbereikte regels in een rechte
  methode zijn iets anders dan vier onbereikte regels in een methode met acht
  takken. De CRAP-index (Change Risk Anti-Patterns, Savoia & Evans 2007) weegt
  dekking met cyclomatische complexiteit en rangschikt zo per methode:

      CRAP = comp² × (1 − dekking)³ + comp

  Volledig gedekt scoort de complexiteit zelf; ongedekt scoort comp² + comp.
  De gangbare drempel is 30.

TWEE DEKKINGSMATEN, BEIDE GETOOND (eigenaarsbesluit 2026-09-21)
  De formule zegt niet wélke dekking. Het origineel (crap4j) rekende met
  dekking van de onafhankelijke paden door een methode.
    pad%    JaCoCo's complexiteitsdekking: welk deel van de onafhankelijke
            paden is geraakt. Het dichtst bij het origineel, en strenger.
    regel%  Regeldekking. Dezelfde maat als scripts/crap-index.py in de
            dotfiles, dat niet anders kan omdat coverage.py alleen die levert.
  Elke maat geeft een eigen CRAP. Gesorteerd wordt op de hoogste van de twee,
  en de drempel geldt voor die hoogste: een methode die op één van beide maten
  riskant is, komt in beeld.

LAMBDA'S WORDEN OPGETELD BIJ HUN METHODE (eigenaarsbesluit 2026-09-21)
  javac compileert elke lambda tot een eigen methode `lambda$naam$0`. In de
  broncode hoort hij bij `naam`, dus de tellers worden daarbij opgeteld
  (`lambda$new$0` bij de constructor, `lambda$static$0` bij de statische
  initialisatie). Drie gevolgen om te kennen:
    - Elke lambda brengt zijn eigen basiscomplexiteit van 1 mee.
    - Staat een lambda op dezelfde regel als de aanroep eromheen, dan telt die
      regel twee keer in het regelaantal.
    - Zijn er in de klasse meerdere methoden met die naam (overloading), dan is
      niet te zeggen bij welke de lambda hoort. Dan wordt NIET gegokt: de
      lambda blijft een eigen rij, en het aantal wordt gemeld.

VERHOUDING TOT BESTAAND JAVA-GEREEDSCHAP (gemeten 2026-09-21)
  crap4j is dood; unclebob/crap4java is Maven-only; de Gradle-plugins
  media.barney.crap-java en com.larseckart.crappy-java zijn drie en vijf dagen
  oud. Een plugin draait als code in de build; dit script leest een XML. Dat
  is de uitzondering uit meta/testing/philosophy.md §native testen: geen
  volwassen equivalent in de doeltaal. Heroverwegen als een van beide rijpt.
  De pad%-maat en het optellen van lambda's zijn ontleend aan crappy-java.

WAT HET WEL EN NIET IS (meta/testing/philosophy.md §Breedte, in de dotfiles)
  Een gewogen LEZING van de breedte-lens, geen eigen lens. Het erft de blinde
  vlek van dekking: code die geraakt wordt zonder dat een assertie iets toetst,
  telt als gedekt. Een aanwijzing voor de volgende test, geen poort.
  Complexiteit is hier die van de BYTECODE: een `switch` op strings en een
  for-each tellen extra takken, een exception-pad telt niet.

GEBRUIK
  ./gradlew -I werkplaats/lenzen/breedte.init.gradle.kts test lensBreedte --continue
  python3 werkplaats/lenzen/crap_jacoco.py build/reports/lenzen/breedte/breedte.xml
  python3 werkplaats/lenzen/crap_jacoco.py breedte.xml --prefix org/modelingvalue/nelumbo/logic
  python3 werkplaats/lenzen/crap_jacoco.py breedte.xml --top 25
  python3 werkplaats/lenzen/crap_jacoco.py breedte.xml --streng      # exit 1 boven drempel
"""

from __future__ import annotations

import argparse
import re
import sys
import xml.etree.ElementTree as ET
from collections import Counter
from dataclasses import dataclass
from pathlib import Path

DREMPEL_STANDAARD = 30.0

# javac: lambda$<omhullende methode>$<volgnummer>
_LAMBDA = re.compile(r"^lambda\$(?P<eigenaar>.+)\$\d+$")
_EIGENAAR_ALIAS = {"new": "<init>", "static": "<clinit>"}


def crap(complexiteit: int, dekking: float) -> float:
    return complexiteit * complexiteit * (1.0 - dekking) ** 3 + complexiteit


@dataclass
class Regel:
    klasse: str  # met schuine strepen, zoals JaCoCo hem schrijft
    methode: str
    regelnummer: int
    comp_gemist: int
    comp_gedekt: int
    regels_gemist: int
    regels_gedekt: int
    lambdas: int = 0

    @property
    def complexiteit(self) -> int:
        return self.comp_gemist + self.comp_gedekt

    @property
    def regels(self) -> int:
        return self.regels_gemist + self.regels_gedekt

    @property
    def paddekking(self) -> float:
        return self.comp_gedekt / self.complexiteit

    @property
    def regeldekking(self) -> float:
        return self.regels_gedekt / self.regels

    @property
    def crap_pad(self) -> float:
        return crap(self.complexiteit, self.paddekking)

    @property
    def crap_regel(self) -> float:
        return crap(self.complexiteit, self.regeldekking)

    @property
    def crap_hoogste(self) -> float:
        return max(self.crap_pad, self.crap_regel)


def _teller(methode: ET.Element, soort: str) -> tuple[int, int] | None:
    """(gemist, gedekt) voor één JaCoCo-teller, of None als hij ontbreekt."""
    for c in methode.findall("counter"):
        if c.get("type") == soort:
            return int(c.get("missed", "0")), int(c.get("covered", "0"))
    return None


def _vouw_lambdas(methoden: list[Regel]) -> tuple[list[Regel], int]:
    """Telt lambda's op bij hun omhullende methode. Geeft (rijen, niet toe te wijzen)."""
    namen = Counter(m.methode for m in methoden if not _LAMBDA.match(m.methode))
    op_naam = {m.methode: m for m in methoden if namen[m.methode] == 1}
    uit: list[Regel] = []
    los = 0
    for m in methoden:
        treffer = _LAMBDA.match(m.methode)
        if not treffer:
            uit.append(m)
            continue
        eigenaar = treffer.group("eigenaar")
        doel = op_naam.get(_EIGENAAR_ALIAS.get(eigenaar, eigenaar))
        if doel is None:
            # Overloaded, of de omhullende methode staat niet in het rapport.
            los += 1
            uit.append(m)
            continue
        doel.comp_gemist += m.comp_gemist
        doel.comp_gedekt += m.comp_gedekt
        doel.regels_gemist += m.regels_gemist
        doel.regels_gedekt += m.regels_gedekt
        doel.lambdas += 1
    return uit, los


def lees_rapport(pad: Path, prefix: str) -> tuple[list[Regel], int, int]:
    """Geeft (rijen, methoden zonder tellers, lambda's die niet toe te wijzen waren).

    Een methode zonder LINE- of COMPLEXITY-teller heeft geen regelinformatie in
    de bytecode. Die kan niet gewogen worden; het aantal wordt gemeld in plaats
    van verzwegen.
    """
    try:
        wortel = ET.parse(pad).getroot()
    except ET.ParseError as fout:
        raise SystemExit(f"FOUT: {pad} is geen leesbare XML: {fout}") from fout
    if wortel.tag != "report":
        raise SystemExit(
            f"FOUT: {pad} heeft wortelelement <{wortel.tag}>, verwacht <report>. "
            "Is dit wel een JaCoCo-XML?"
        )

    rijen: list[Regel] = []
    zonder_tellers = 0
    losse_lambdas = 0
    for klasse in wortel.iter("class"):
        naam = klasse.get("name", "")
        if not naam.startswith(prefix):
            continue
        methoden: list[Regel] = []
        for methode in klasse.findall("method"):
            comp = _teller(methode, "COMPLEXITY")
            lijn = _teller(methode, "LINE")
            if comp is None or lijn is None or sum(comp) == 0 or sum(lijn) == 0:
                zonder_tellers += 1
                continue
            methoden.append(
                Regel(
                    klasse=naam,
                    methode=methode.get("name", "?"),
                    regelnummer=int(methode.get("line", "0")),
                    comp_gemist=comp[0],
                    comp_gedekt=comp[1],
                    regels_gemist=lijn[0],
                    regels_gedekt=lijn[1],
                )
            )
        gevouwen, los = _vouw_lambdas(methoden)
        rijen.extend(gevouwen)
        losse_lambdas += los
    return rijen, zonder_tellers, losse_lambdas


def rapporteer(
    rijen: list[Regel], drempel: float, alles: bool, top: int, zonder_tellers: int, losse_lambdas: int
) -> int:
    gesorteerd = sorted(rijen, key=lambda r: (-r.crap_hoogste, r.klasse, r.methode, r.regelnummer))
    boven = [r for r in gesorteerd if r.crap_hoogste >= drempel]
    kandidaten = gesorteerd if alles else boven
    getoond = kandidaten[:top] if top else kandidaten

    print(f"{'CRAP-pad':>9} {'CRAP-rgl':>9}  {'comp':>4}  {'pad%':>4}  {'rgl%':>4}  {'regels':>6}  {'λ':>2}  methode")
    for r in getoond:
        merk = "!" if r.crap_hoogste >= drempel else " "
        korte_klasse = r.klasse.replace("org/modelingvalue/nelumbo/", "")
        print(
            f"{r.crap_pad:9.1f} {r.crap_regel:9.1f}{merk} {r.complexiteit:4d}  "
            f"{r.paddekking * 100:3.0f}%  {r.regeldekking * 100:3.0f}%  {r.regels:6d}  "
            f"{r.lambdas:2d}  {korte_klasse}.{r.methode}:{r.regelnummer}"
        )
    if not kandidaten:
        print("  (geen methode op of boven de drempel)")
    if top and len(kandidaten) > top:
        print(f"  ... ingekort: {top} van {len(kandidaten)} getoond")

    alleen_pad = sum(1 for r in boven if r.crap_regel < drempel)
    alleen_regel = sum(1 for r in boven if r.crap_pad < drempel)
    print()
    print(f"methoden gewogen:             {len(rijen)}")
    print(f"op/boven drempel {drempel:g}:         {len(boven)}")
    print(f"  op beide maten:             {len(boven) - alleen_pad - alleen_regel}")
    print(f"  alleen op pad-dekking:      {alleen_pad}")
    print(f"  alleen op regeldekking:     {alleen_regel}")
    print(f"  waarvan geheel ongedekt:    {sum(1 for r in boven if r.regels_gedekt == 0)}")
    print(f"lambda's opgeteld:            {sum(r.lambdas for r in rijen)}")
    print(f"lambda's niet toe te wijzen:  {losse_lambdas}  (eigen rij; overloading)")
    print(f"methoden zonder tellers:      {zonder_tellers}  (niet te wegen)")
    return len(boven)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=(__doc__ or "").split("\n\n")[0])
    parser.add_argument("rapport", type=Path, help="JaCoCo-XML (breedte.xml)")
    parser.add_argument("--drempel", type=float, default=DREMPEL_STANDAARD)
    parser.add_argument("--alles", action="store_true", help="toon ook methoden onder de drempel")
    parser.add_argument("--streng", action="store_true", help="exit 1 als iets op/boven de drempel staat")
    parser.add_argument("--top", type=int, default=0, help="toon hooguit zoveel rijen (0 = alle)")
    parser.add_argument(
        "--prefix",
        default="",
        help="alleen klassen waarvan de JaCoCo-naam zo begint, bv. org/modelingvalue/nelumbo/logic",
    )
    args = parser.parse_args(argv)

    if not args.rapport.exists():
        raise SystemExit(
            f"FOUT: {args.rapport} bestaat niet. Maak het eerst:\n"
            "  ./gradlew -I werkplaats/lenzen/breedte.init.gradle.kts test lensBreedte --continue"
        )

    rijen, zonder_tellers, losse_lambdas = lees_rapport(args.rapport, args.prefix)
    if not rijen:
        raise SystemExit(
            f"FOUT: geen methoden gevonden onder '{args.prefix}' in {args.rapport}. "
            "Verkeerd voorvoegsel (schuine strepen, geen punten), of een leeg rapport."
        )

    aantal_boven = rapporteer(rijen, args.drempel, args.alles, args.top, zonder_tellers, losse_lambdas)
    return 1 if args.streng and aantal_boven else 0


if __name__ == "__main__":
    sys.exit(main())
