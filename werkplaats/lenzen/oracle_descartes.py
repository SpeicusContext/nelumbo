#!/usr/bin/env python3
"""Oracle-lens, eerste lezing: welke methoden zijn pseudo-getest?

WAAROM DIT BESTAAT
  De oracle-lens vraagt of de tests de UITKOMST wel controleren. Dekking zegt
  alleen dat een methode is uitgevoerd. Descartes (een engine voor PIT) stelt
  de grofst mogelijke vraag: haal de hele inhoud van een methode weg, laat hem
  een vaste waarde teruggeven (null, true, false, 0, 1, leeg, of niets bij
  void), en kijk of één test dat merkt. Merkt geen enkele test het, dan wordt
  de methode wel uitgevoerd maar controleert niemand wat ze oplevert.

DE INDELING (naar Vera-Pérez e.a., "Descartes", ASE 2018)
  pseudo-getest   gedekt, en ALLE extreme mutanten overleven
  deels getest    gedekt, en een deel overleeft (bv. "geef true terug" wordt
                  gemerkt, "geef false terug" niet)
  getest          gedekt, en alle mutanten worden opgemerkt
  niet gedekt     geen test voert de methode uit; dat meet de breedte-lens al
  Een TIMED_OUT, MEMORY_ERROR of RUN_ERROR telt als opgemerkt, zoals bij PIT.

WAT DIT NIET ZEGT
  Een pseudo-geteste methode is geen bewezen gat. Een `toString`, een
  `hashCode`, een methode die alleen logt of een cache vult: weghalen verandert
  het waarneembare gedrag niet, en dan is er niets te controleren. De lijst
  zegt waar je moet kijken. En de omgekeerde vraag — is de verwachte waarde in
  de test zelf juist? — beantwoordt geen mutatie-instrument.

GEBRUIK
  ./gradlew -I werkplaats/lenzen/diepte.init.gradle.kts pitest \
      -PlensDiepteDoel='org.modelingvalue.nelumbo.*' -PlensDiepteEngine=descartes
  python3 werkplaats/lenzen/oracle_descartes.py build/reports/lenzen/oracle/mutations.xml
  python3 werkplaats/lenzen/oracle_descartes.py mutations.xml --toon deels
"""

from __future__ import annotations

import argparse
import sys
import xml.etree.ElementTree as ET
from collections import Counter, defaultdict
from dataclasses import dataclass, field
from pathlib import Path

_OPGEMERKT = {"KILLED", "TIMED_OUT", "MEMORY_ERROR", "RUN_ERROR"}
_VOORVOEGSEL = "org.modelingvalue.nelumbo."


@dataclass
class Methode:
    klasse: str
    naam: str
    beschrijving: str
    regel: int
    statussen: dict[str, str] = field(default_factory=dict)  # mutator → status

    @property
    def soort(self) -> str:
        gedekt = {m: s for m, s in self.statussen.items() if s != "NO_COVERAGE"}
        if not gedekt:
            return "niet gedekt"
        overleefd = [m for m, s in gedekt.items() if s == "SURVIVED"]
        if len(overleefd) == len(gedekt):
            return "pseudo-getest"
        return "deels getest" if overleefd else "getest"


def lees(pad: Path) -> list[Methode]:
    try:
        wortel = ET.parse(pad).getroot()
    except ET.ParseError as fout:
        raise SystemExit(f"FOUT: {pad} is geen leesbare XML: {fout}") from fout
    if wortel.tag != "mutations":
        raise SystemExit(f"FOUT: {pad} heeft wortelelement <{wortel.tag}>, verwacht <mutations>. Is dit een PIT-rapport?")
    methoden: dict[tuple[str, str, str], Methode] = {}
    for m in wortel.iter("mutation"):
        sleutel = (m.findtext("mutatedClass") or "?", m.findtext("mutatedMethod") or "?", m.findtext("methodDescription") or "")
        methode = methoden.setdefault(
            sleutel, Methode(sleutel[0], sleutel[1], sleutel[2], int(m.findtext("lineNumber") or 0))
        )
        methode.statussen[m.findtext("mutator") or "?"] = m.get("status") or "?"
    return list(methoden.values())


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=(__doc__ or "").split("\n\n")[0])
    parser.add_argument("rapport", type=Path, help="mutations.xml van een Descartes-run")
    parser.add_argument("--toon", choices=["pseudo", "deels", "beide"], default="pseudo")
    args = parser.parse_args(argv)
    if not args.rapport.exists():
        raise SystemExit(f"FOUT: {args.rapport} bestaat niet.")

    methoden = lees(args.rapport)
    if not methoden:
        raise SystemExit(f"FOUT: geen mutaties in {args.rapport}. Dat is geen schone uitslag maar een lege meting.")
    mutatoren = Counter(m for x in methoden for m in x.statussen)
    # De engine van PIT zelf heet gregor en heeft mutatornamen als
    # '…mutators.NegateConditionalsMutator'. Op zo'n rapport is de indeling
    # hieronder betekenisloos, en dat hoort luid te falen.
    if any("." in m for m in mutatoren):
        raise SystemExit(
            f"FOUT: {args.rapport} lijkt van de standaard-engine van PIT te komen (mutator '{next(iter(mutatoren))}'). "
            "Deze lezing geldt alleen voor een Descartes-run (-PlensDiepteEngine=descartes)."
        )

    per_soort = Counter(x.soort for x in methoden)
    per_pakket: dict[str, Counter[str]] = defaultdict(Counter)
    for x in methoden:
        delen = x.klasse.removeprefix(_VOORVOEGSEL).split(".")
        per_pakket[delen[0] if len(delen) > 1 else "(wortelpakket)"][x.soort] += 1

    print(f"methoden met een extreme mutant: {len(methoden)}   (mutatoren: {dict(mutatoren)})")
    for soort in ("getest", "deels getest", "pseudo-getest", "niet gedekt"):
        print(f"  {per_soort[soort]:>5}  {soort}")
    gedekt = len(methoden) - per_soort["niet gedekt"]
    if gedekt:
        print(f"  van de {gedekt} gedekte methoden is {100 * per_soort['pseudo-getest'] / gedekt:.1f}% pseudo-getest "
              f"en {100 * per_soort['deels getest'] / gedekt:.1f}% deels getest")

    print(f"\n{'pakket':<16}{'getest':>8}{'deels':>7}{'pseudo':>8}{'ongedekt':>10}")
    for pakket, t in sorted(per_pakket.items(), key=lambda kv: -(kv[1]["pseudo-getest"] + kv[1]["deels getest"])):
        print(f"{pakket:<16}{t['getest']:>8}{t['deels getest']:>7}{t['pseudo-getest']:>8}{t['niet gedekt']:>10}")

    gevraagd = {"pseudo": ["pseudo-getest"], "deels": ["deels getest"], "beide": ["pseudo-getest", "deels getest"]}[args.toon]
    for soort in gevraagd:
        print(f"\n{soort}:")
        for x in sorted((x for x in methoden if x.soort == soort), key=lambda x: (x.klasse, x.regel)):
            overleefd = ",".join(m for m, s in x.statussen.items() if s == "SURVIVED")
            print(f"  {x.klasse.removeprefix(_VOORVOEGSEL)}.{x.naam}:{x.regel}   [{overleefd}]")
    return 0


if __name__ == "__main__":
    sys.exit(main())
