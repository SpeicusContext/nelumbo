#!/usr/bin/env python3
"""Diepte-lens voor Nelumbo zelf: merken de tests het als de STDLIB verandert?

WAAROM DIT BESTAAT
  Elke andere lens in deze werkplaats meet Java. De taal Nelumbo is echter
  voor een deel in Nelumbo geschreven: de standaardbibliotheek onder
  src/main/resources/org/modelingvalue/nelumbo/<module>/<module>.nl bevat de
  typen, de functoren en de regels waarmee `a>b`, `x+y` en `l map f` hun
  betekenis krijgen. JaCoCo ziet daar niets van — dat meet de interpreter, niet
  het programma dat erin draait. PIT muteert bytecode, niet .nl.
  Deze lens vult dat gat: verander een regel in de stdlib en kijk of de eigen
  testbestanden van het project het merken.

HOE, EN WAAROM DAT GEEN SPOOR ACHTERLAAT
  De stdlib wordt als classpath-resource geladen. Een gemuteerde kopie in een
  eigen map, vóór de echte op het classpath, schaduwt het origineel. De boom
  van het project wordt niet aangeraakt; alles staat in build/.
  Gemeten 2026-09-22: `a>b <=> gt(a,b)` omgedraaid naar `gt(b,a)` geeft met de
  schaduw negen mismatches in tests/integersTest.nl en exit 1, zonder schaduw
  nul en exit 0.

HET ORAKEL ZIJN HUN EIGEN TESTBESTANDEN
  tests/*.nl dragen queries met een verwachte uitkomst. Faalt er één, dan heeft
  de testverzameling de wijziging opgemerkt: de mutant is GEDOOD. Faalt er
  geen, dan is de regel te veranderen zonder dat iemand het ziet.

DE MUTATIES, EN WAAROM JUIST DEZE
  Alleen wijzigingen die de betekenis raken en die een parser nog accepteert:
    argumenten omdraaien   gt(a,b)  -> gt(b,a)      (asymmetrie testen)
    vergelijking spiegelen  >  <-> <,  >= <-> <=    (richting testen)
    grens verschuiven       >  <-> >=, <  <-> <=    (randgeval testen)
    rekenteken wisselen     +  <-> -,  *  <-> /     (operatie testen)
  Niet gemuteerd: precedenties (#30), patroondeclaraties en @-bindingen naar
  Java-klassen. Die breken het ontleden in plaats van de betekenis, en een
  mutant die niet parseert meet niets.

GEBRUIK (vanuit de wortel; vereist een gebouwd project)
  python3 werkplaats/lenzen/nl_mutatie.py                 # alle stdlib-modules
  python3 werkplaats/lenzen/nl_mutatie.py --module integers
  python3 werkplaats/lenzen/nl_mutatie.py --module logic --toon-overlevenden

UITGANG
  0  elke mutant gedood
  1  minstens één mutant overleefde
  2  de opstelling deugt niet (geen klassen gebouwd, of de controle-run faalt)
"""

from __future__ import annotations

import argparse
import re
import shutil
import subprocess
import sys
import tempfile
from dataclasses import dataclass
from pathlib import Path

WORTEL = Path(__file__).resolve().parents[2]
RES = WORTEL / "src/main/resources"
PAKKET = "org/modelingvalue/nelumbo"
DEADLINE_S = 120

# (patroon, vervanging, korte naam). Woordgrenzen waar nodig, zodat `>=` niet
# per ongeluk als `>` wordt gelezen.
MUTATIES: list[tuple[str, str, str]] = [
    # `<=>` is de regeloperator en bevat `<=`. Zonder de uitsluiting van een
    # volgende `>` maakt de mutatie er `>=>` van: dat parseert niet en meet
    # niets (gemeten 2026-09-22: 31 van de 43 mutanten sneuvelden zo).
    (r"(?<![<>=!])>=(?![=>])", "<=", "grens >= -> <="),
    (r"(?<![<>=!])<=(?![=>])", ">=", "grens <= -> >="),
    (r"(?<![<>=!-])>(?![=>])", "<", "richting > -> <"),
    (r"(?<![<>=!-])<(?![=<])", ">", "richting < -> >"),
    (r"(?<=[\w)\s])\+(?=[\w(\s])", "-", "rekenteken + -> -"),
    (r"(?<=[\w)\s])\*(?=[\w(\s])", "/", "rekenteken * -> /"),
]

ARG_OMDRAAI = re.compile(r"\b([a-z]\w*)\(\s*([a-z]\w*)\s*,\s*([a-z]\w*)\s*\)")


@dataclass
class Mutant:
    module: str
    regelnr: int
    soort: str
    voor: str
    na: str
    status: str = "?"  # GEDOOD | OVERLEEFD | PARSEERT-NIET


def stdlib_modules() -> list[str]:
    return sorted(
        d.name for d in (RES / PAKKET).iterdir() if d.is_dir() and (d / f"{d.name}.nl").exists()
    )


def testbestanden() -> list[Path]:
    return sorted((RES / PAKKET / "tests").glob("*.nl"))


def _regels_om_te_muteren(bron: list[str]) -> list[tuple[int, str]]:
    """(regelnummer, tekst) van de regels die semantiek dragen.

    Een declaratie (`::=`) loopt over meerdere regels: de vervolgregels eindigen
    op een komma. Die vervolgregels bevatten zelf geen `::=`, dus een filter dat
    alleen naar die ene regel kijkt laat ze door — en dan muteert het
    patroongaten als `<Integer>` tot `<Integer<`. Gemeten 2026-09-22: 22 van de
    34 mutanten sneuvelden daarop. Daarom wordt het hele blok overgeslagen.
    """
    uit: list[tuple[int, str]] = []
    in_declaratie = False
    for i, regel in enumerate(bron, start=1):
        kaal = regel.split("//")[0].strip()
        if in_declaratie:
            in_declaratie = kaal.endswith(",")
            continue
        if not kaal:
            continue
        if any(teken in kaal for teken in ("::=", "::", "pattern ", "import ", "@nelumbo")):
            in_declaratie = kaal.endswith(",")
            continue
        uit.append((i, regel))
    return uit


# Een patroongat `<Naam>` en een letterlijke tekentekst `"<="` zijn syntaxis,
# geen semantiek. Ze worden gemaskeerd voordat er iets gemuteerd wordt.
GAT_OF_TEKST = re.compile(r'<[A-Za-z][\w.#]*>|<\([^)]*\)[*+?]?>|"[^"]*"')


def _maskeer(regel: str) -> str:
    return GAT_OF_TEKST.sub(lambda m: "\x00" * len(m.group(0)), regel)


def maak_mutanten(module: str) -> list[Mutant]:
    bron = (RES / PAKKET / module / f"{module}.nl").read_text(encoding="utf-8").splitlines()
    uit: list[Mutant] = []
    for i, regel in _regels_om_te_muteren(bron):
        kaal = _maskeer(regel.split("//")[0])
        echt = regel.split("//")[0]
        for patroon, vervang, naam in MUTATIES:
            m = re.search(patroon, kaal)
            if m:
                # Positioneel vervangen, niet opnieuw zoeken: de patronen
                # dragen een lookbehind, en die vindt niets meer wanneer je
                # de zoekactie precies op dat teken laat beginnen. Gemeten
                # 2026-09-22: acht "mutanten" waren zo ongewijzigde kopieën
                # die als overlevend telden en de score drukten.
                na = echt[: m.start()] + vervang + echt[m.end():]
                if na == echt:
                    continue
                uit.append(Mutant(module, i, naam, regel, na))
        for m in ARG_OMDRAAI.finditer(kaal):
            if m.group(2) != m.group(3):
                uit.append(
                    Mutant(
                        module,
                        i,
                        "argumenten omgedraaid",
                        regel,
                        echt[: m.start()] + f"{m.group(1)}({m.group(3)},{m.group(2)})" + echt[m.end():],
                    )
                )
    return uit


def classpath(schaduw: Path | None) -> str:
    delen = []
    if schaduw is not None:
        delen.append(str(schaduw))
    # Alleen de mappen die verplicht zijn; cli/build/resources/main bestaat
    # niet altijd (die module heeft geen resources) en is dan geen fout.
    for p, verplicht in (("cli/build/classes/java/main", True),
                         ("cli/build/resources/main", False),
                         ("build/classes/java/main", True),
                         ("build/resources/main", True)):
        pad = WORTEL / p
        if pad.is_dir():
            delen.append(str(pad))
        elif verplicht:
            raise SystemExit(
                f"FOUT: {pad} bestaat niet. Bouw het project eerst: ./gradlew classes testClasses"
            )
    jars = list(Path.home().glob(".gradle/caches/modules-2/**/immutable-collections-*.jar"))
    jars = [j for j in jars if "sources" not in j.name and "javadoc" not in j.name]
    if not jars:
        raise SystemExit("FOUT: immutable-collections niet in de Gradle-cache gevonden.")
    delen.append(str(jars[0]))
    return ":".join(delen)


def draai(schaduw: Path | None, bestanden: list[Path]) -> tuple[int, str]:
    """(aantal mismatches, ruwe uitvoer). Exit-status los gemeten, niet achter een pipe."""
    cmd = [
        "java", "-ea", "-DPARALLEL_COLLECTIONS=false", "-cp", classpath(schaduw),
        "org.modelingvalue.nelumbo.cli.NelumboCli", "-q", *[str(b) for b in bestanden],
    ]
    try:
        klaar = subprocess.run(cmd, capture_output=True, text=True, timeout=DEADLINE_S)
    except subprocess.TimeoutExpired:
        return -1, "TIMEOUT"
    uit = klaar.stdout + klaar.stderr
    return uit.count("Expected result"), uit


def toets(mutant: Mutant, bestanden: list[Path]) -> str:
    if mutant.na.strip() == mutant.voor.split("//")[0].strip():
        raise SystemExit(
            f"FOUT: mutant {mutant.module}.nl:{mutant.regelnr} [{mutant.soort}] verandert niets. "
            "Een ongewijzigde kopie overleeft altijd en zou de score drukken."
        )

    with tempfile.TemporaryDirectory() as tmp:
        doel = Path(tmp) / PAKKET / mutant.module
        doel.mkdir(parents=True)
        bron = RES / PAKKET / mutant.module / f"{mutant.module}.nl"
        regels = bron.read_text(encoding="utf-8").splitlines()
        regels[mutant.regelnr - 1] = mutant.na
        (doel / f"{mutant.module}.nl").write_text("\n".join(regels) + "\n", encoding="utf-8")
        aantal, uitvoer = draai(Path(tmp), bestanden)
        if aantal < 0:
            return "TIMEOUT"
        if "ParseException" in uitvoer and aantal == 0:
            return "PARSEERT-NIET"
        return "GEDOOD" if aantal > 0 else "OVERLEEFD"


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=(__doc__ or "").split("\n\n")[0])
    parser.add_argument("--module", action="append", help="alleen deze stdlib-module (herhaalbaar)")
    parser.add_argument("--toon-overlevenden", action="store_true")
    args = parser.parse_args(argv)

    if not shutil.which("java"):
        raise SystemExit("FOUT: java niet op PATH.")
    bestanden = testbestanden()
    if not bestanden:
        raise SystemExit(f"FOUT: geen testbestanden onder {RES / PAKKET / 'tests'}.")

    # Controle-run: zonder mutant moet de verzameling schoon zijn. Is zij dat
    # niet, dan meet elke uitslag hierna iets anders dan de mutant.
    basis, _ = draai(None, bestanden)
    if basis != 0:
        print(f"FOUT: de testbestanden geven zonder mutant al {basis} mismatch(es). "
              "Repareer eerst de opstelling; anders meet deze lens niet de mutant.", file=sys.stderr)
        return 2
    print(f"controle-run schoon: {len(bestanden)} testbestanden, 0 mismatches\n")

    modules = args.module or stdlib_modules()
    alle: list[Mutant] = []
    print(f"{'module':<14}{'mutanten':>9}{'gedood':>8}{'overleefd':>11}{'parseert niet':>15}")
    for module in modules:
        mutanten = maak_mutanten(module)
        for m in mutanten:
            m.status = toets(m, bestanden)
        alle.extend(mutanten)
        g = sum(1 for m in mutanten if m.status == "GEDOOD")
        o = sum(1 for m in mutanten if m.status == "OVERLEEFD")
        p = sum(1 for m in mutanten if m.status in ("PARSEERT-NIET", "TIMEOUT"))
        print(f"{module:<14}{len(mutanten):>9}{g:>8}{o:>11}{p:>15}")

    g = sum(1 for m in alle if m.status == "GEDOOD")
    o = sum(1 for m in alle if m.status == "OVERLEEFD")
    p = sum(1 for m in alle if m.status in ("PARSEERT-NIET", "TIMEOUT"))
    print(f"{'TOTAAL':<14}{len(alle):>9}{g:>8}{o:>11}{p:>15}")
    if g + o:
        print(f"\nvan de {g + o} betekenisvolle mutanten is {100 * g / (g + o):.0f}% gedood")

    if args.toon_overlevenden and o:
        print("\noverlevenden — de tests merken deze wijziging niet:")
        for m in alle:
            if m.status == "OVERLEEFD":
                print(f"  {m.module}.nl:{m.regelnr}  [{m.soort}]")
                print(f"    was: {m.voor.strip()}")
                print(f"    nu:  {m.na.strip()}")
    return 1 if o else 0


if __name__ == "__main__":
    sys.exit(main())
