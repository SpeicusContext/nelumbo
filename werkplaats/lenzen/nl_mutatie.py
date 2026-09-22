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
  tests/*.nl dragen queries met een verwachte uitkomst. Merkt de verzameling de
  wijziging op, dan is de mutant GEDOOD; merkt zij niets, dan is de regel te
  veranderen zonder dat iemand het ziet.

WAARAAN "GEMERKT" WORDT AFGELEZEN — EN WAAROM NIET AAN DE TEKST
  Tot 2026-09-22 keek deze lens alleen of het woord "Expected result" in de
  uitvoer stond. Dat is fout gebleken: `integers.nl:26` laat de CLI met een
  IllegalArgumentException afbreken, exit 1, NUL mismatches. Die mutant werd
  als overlevende geteld terwijl de tests hem juist vellen. Drie vastgelegde
  "overlevenden" waren er zo geen (audit 2026-09-22, nagemeten).
  Nu beslist de EXIT-STATUS, en bij een val zonder mismatch één extra meting:

    exit 0, geen mismatch ................. OVERLEEFD
    minstens één mismatch ................. GEDOOD       (een verwachting brak)
    exit != 0, geen mismatch .............. levensvatbaarheidstoets, zie onder

  De levensvatbaarheidstoets draait dezelfde mutant nog eens, met in plaats van
  het orakel een bron die niets doet dan de module importeren (`controlebron`).
  Laadt de gemuteerde stdlib dan schoon, dan is de val veroorzaakt door de
  testbestanden en is de mutant GEDOOD-CRASH. Valt hij ook zonder orakel om,
  dan is het geen programma en telt hij niet mee: VERWORPEN.
  Die import is geen detail. Met een LEEG bestand — de eerste poging — parseert
  de stdlib de module lui, dus helemaal niet, en slaagt de toets altijd: de
  hele run kwam toen op nul verworpen mutanten uit terwijl `strings.nl:20`
  aantoonbaar een typefout geeft. Dat cijfer was te mooi, en dat was het enige
  signaal.
  Gemeten 2026-09-22: `integers.nl:26` laadt los schoon en crasht alleen mét de
  testbestanden — een echte kill. `strings.nl:20` valt ook los om.

VERWORPEN IS MEESTAL EEN TYPEFOUT, GEEN ONTLEEDFOUT
  Deze bak heette tot 2026-09-22 "PARSEERT-NIET" en die naam was onjuist. De
  melding luidt `ParseException: Node a of unexpected type {String,Variable},
  expected List<Root> or Root`: het TYPESYSTEEM verwerpt de mutant bij het
  laden. `a-b=c` op twee strings bestaat niet, dus er valt niets te meten.
  Dat is de gebruikelijke omgang met mutanten die niet compileren, en het is
  tegelijk een uitspraak over de taal: wat de typecontrole vangt, hoeven de
  tests niet te vangen.

DE MUTATIES, EN WAAROM JUIST DEZE
  Alleen wijzigingen die de betekenis raken:
    argumenten omdraaien   gt(a,b) -> gt(b,a)   (asymmetrie testen)
    vergelijking spiegelen  >  -> <,  <  -> >   (richting testen)
    grens verschuiven      >= -> <=, <= -> >=   (randgeval testen)
    rekenteken wisselen     +  -> -,  *  -> /   (operatie testen)
  LET OP, dit is eenrichtingsverkeer en per regel eenmalig: `-` wordt niet naar
  `+` gemuteerd en `/` niet naar `*`, en van elk soort wordt alleen de EERSTE
  plek op een regel geraakt. Daardoor leveren regels die alleen `-` of `/`
  dragen niets op. Dat is ondergeneratie: de score gaat over de mutanten die
  gemaakt zijn, niet over alle denkbare.
  Niet gemuteerd: precedenties (#30), patroondeclaraties, @-bindingen naar
  Java-klassen, en de generieke typeargumenten in een variabeledeclaratie
  (`Lambda1<E,Boolean> leb` — daar zijn `<` en `>` syntaxis, geen vergelijking).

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
from collections.abc import Callable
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
    # `<-` uitsluiten om dezelfde reden als `<=>` hierboven: `<->` is de
    # bi-implicatie in logic.nl en werd zonder deze uitsluiting `>->`, wat niet
    # ontleedt (gemeten 2026-09-22, logic.nl:33 — dezelfde fout, andere
    # operator, en pas bij de audit gezien).
    (r"(?<![<>=!-])<(?![=<-])", ">", "richting < -> >"),
    (r"(?<=[\w)\s])\+(?=[\w(\s])", "-", "rekenteken + -> -"),
    (r"(?<=[\w)\s])\*(?=[\w(\s])", "/", "rekenteken * -> /"),
    # De omgekeerde richtingen, erbij op 2026-09-22. Zonder deze leverden
    # regels die alleen `-` of `/` dragen — `a-b=c`, `a/b=c`, `x-y=z` — geen
    # enkele mutant op. De operand-context aan beide kanten houdt de UNAIRE
    # min buiten schot (`b=-a`, waar `-` op een `=` volgt) en ook de
    # implicatiepijl `->` (waar een `>` op volgt).
    (r"(?<=[\w)\s])-(?=[\w(\s])", "+", "rekenteken - -> +"),
    (r"(?<=[\w)\s])/(?=[\w(\s])", "*", "rekenteken / -> *"),
    # Verzamelings- en logische operatoren, erbij op 2026-09-22. `logic.nl`
    # had tot dan ÉÉN mutant in het hele bestand, terwijl het de kern van de
    # taal is.
    #   `&&`/`||` zijn doorsnede en vereniging op verzamelingen;
    #   `&`/`|` zijn conjunctie en disjunctie.
    # De strepen van `|a|` (kardinaliteit) zijn hier het gevaar: die lijken op
    # een disjunctie. Gemeten 2026-09-22 staat een disjunctie in deze stdlib
    # altijd met spaties aan BEIDE kanten (`a<b | a=b`) of met woordtekens aan
    # beide kanten (`!p1|p2`), terwijl `|a|=b` een spatie vóór en een woord ná
    # de eerste streep heeft, en een `=` ná de tweede. Die twee contexten
    # scheiden het zonder uitzonderingslijst.
    (r"&&", "||", "verzameling && -> ||"),
    (r"\|\|", "&&", "verzameling || -> &&"),
    (r"(?<![&])&(?![&])", "|", "logisch & -> |"),
    (r"(?:(?<=\s)\|(?=\s)|(?<=\w)\|(?=\w))", "&", "logisch | -> &"),
]

# Draai de eerste twee argumenten van een aanroep om, ongeacht hoeveel er
# volgen. Tot 2026-09-22 eiste dit patroon er precies twee, waardoor elke
# drie-plaatsige regel — `add(a,b,c)`, `datetime_add(a,x,b)`, `sort(c,le2,l)`,
# `map(cf,lfe,l)` — ongemuteerd bleef. Dat is het leeuwendeel van de stdlib.
ARG_OMDRAAI = re.compile(r"\b([a-z]\w*)\(\s*([a-z]\w*)\s*,\s*([a-z]\w*)\s*(?=[,)])")


# De vijf uitslagen. GEDOOD en GEDOOD_CRASH tellen beide als gedood; ze staan
# apart omdat het verschil ertoe doet: bij de eerste brak een VERWACHTING, bij
# de tweede viel de machine om. Alleen de eerste is een test die zijn werk doet.
GEDOOD = "GEDOOD"
GEDOOD_CRASH = "GEDOOD-CRASH"
OVERLEEFD = "OVERLEEFD"
VERWORPEN = "VERWORPEN"
TIMEOUT = "TIMEOUT"
DOOD = (GEDOOD, GEDOOD_CRASH)
BUITEN_DE_SCORE = (VERWORPEN, TIMEOUT)


@dataclass(frozen=True)
class Uitslag:
    """Wat één CLI-run opleverde. `status` is de exit-status, los gemeten."""

    status: int
    mismatches: int
    uitvoer: str


@dataclass
class Mutant:
    module: str
    regelnr: int
    soort: str
    voor: str
    na: str
    status: str = "?"


def stdlib_modules() -> list[str]:
    return sorted(
        d.name for d in (RES / PAKKET).iterdir() if d.is_dir() and (d / f"{d.name}.nl").exists()
    )


def testbestanden() -> list[Path]:
    return sorted((RES / PAKKET / "tests").glob("*.nl"))


def _regels_om_te_muteren(bron: list[str]) -> list[tuple[int, str]]:
    """(regelnummer, tekst) van de regels die in aanmerking komen.

    LET OP bij het tellen: dit is niet hetzelfde als "regels die semantiek
    dragen". Variabeledeclaraties (`Integer a, b, c`, `Set<E> s, s1`) komen er
    wel uit maar leveren terecht nul mutanten op. Wie de ondergeneratie wil
    meten, telt alleen de regels met `<=>`. Gemeten 2026-09-22: 104 regels
    komen hieruit, waarvan 28 een variabeledeclaratie zijn.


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


# Een patroongat `<Naam>`, een generiek typeargument `Lambda1<E,Boolean>` en een
# letterlijke tekentekst `"<="` zijn syntaxis, geen semantiek. Ze worden
# gemaskeerd voordat er iets gemuteerd wordt.
#
# Het generieke typeargument kwam er op 2026-09-22 bij. Een variabeledeclaratie
# als `Lambda1<E,Boolean>   leb` draagt geen `::=` en werd daarom niet als
# declaratie herkend; de komma hield hem bovendien buiten het patroongat-masker.
# Gevolg: zes van de achttien `collections`-mutanten waren onzin (`Lambda1<E,
# Boolean<`) die als "parseert niet" meetelden. Het masker eist een HOOFDLETTER
# vooraf, zodat het een typenaam raakt en niet een vergelijking als `a<b, c>d`.
GAT_OF_TEKST = re.compile(
    r'\b[A-Z][\w.#]*<(?:[^<>]|<[^<>]*>)*>'  # Lambda1<E,Boolean>, ook één niveau nesting
    r'|<[A-Za-z][\w.#]*>'                   # patroongat <Integer>
    r'|<\([^)]*\)[*+?]?>'                   # patroongat <(...)+>
    r'|"[^"]*"'                             # letterlijke tekst
)


def _maskeer(regel: str) -> str:
    return GAT_OF_TEKST.sub(lambda m: "\x00" * len(m.group(0)), regel)


def maak_mutanten(module: str, bron: list[str] | None = None) -> list[Mutant]:
    """De mutanten voor één module. `bron` overschrijft het bestand op schijf,
    zodat de generatie te toetsen is zonder een stdlib en zonder een JVM."""
    if bron is None:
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
                # Let op: de match eindigt NA het tweede argument, vóór de `,`
                # of `)` die erop volgt. De staart van de regel komt er
                # onveranderd achter, zodat een derde argument blijft staan.
                uit.append(
                    Mutant(
                        module,
                        i,
                        "argumenten omgedraaid",
                        regel,
                        echt[: m.start()] + f"{m.group(1)}({m.group(3)},{m.group(2)}" + echt[m.end():],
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


def draai(schaduw: Path | None, bestanden: list[Path]) -> Uitslag | None:
    """Eén CLI-run. None bij een overschreden deadline.

    De exit-status wordt LOS gemeten — geen pipe ertussen, want een pipe
    rapporteert het laatste commando en niet het commando dat beoordeeld wordt.
    Tot 2026-09-22 stond die zin hier wel, maar las niemand `returncode`.
    """
    cmd = [
        "java", "-ea", "-DPARALLEL_COLLECTIONS=false", "-cp", classpath(schaduw),
        "org.modelingvalue.nelumbo.cli.NelumboCli", "-q", *[str(b) for b in bestanden],
    ]
    try:
        klaar = subprocess.run(cmd, capture_output=True, text=True, timeout=DEADLINE_S)
    except subprocess.TimeoutExpired:
        return None
    uit = klaar.stdout + klaar.stderr
    return Uitslag(klaar.returncode, uit.count("Expected result"), uit)


def beoordeel(uitslag: Uitslag | None, levensvatbaar: Callable[[], Uitslag | None]) -> str:
    """Welke uitslag hoort bij deze run — de hele beslissing van deze lens.

    `levensvatbaar` draait dezelfde mutant zónder orakel en wordt ALLEEN
    aangeroepen wanneer het antwoord ervan afhangt: bij een val zonder mismatch.
    Die luiheid is geen optimalisatie maar de meting zelf — zij scheidt "de
    tests lieten hem omvallen" van "deze mutant is geen programma".
    """
    if uitslag is None:
        return TIMEOUT
    if uitslag.mismatches > 0:
        return GEDOOD
    if uitslag.status == 0:
        return OVERLEEFD
    los = levensvatbaar()
    if los is None or los.status != 0:
        return VERWORPEN
    return GEDOOD_CRASH


def controlebron(module: str) -> str:
    """De bron voor de levensvatbaarheidstoets: laden en typeren, niets meer.

    Zij MOET de module importeren. De stdlib laadt LUI — een bron zonder import
    parseert de gemuteerde module helemaal niet, en dan slaagt de controle
    altijd. Gemeten 2026-09-22 met een leeg bestand: nul verworpen mutanten
    over de hele stdlib, terwijl `strings.nl:20` aantoonbaar een typefout geeft.
    Een controle die altijd slaagt controleert niet
    (meta/testing/philosophy.md in de dotfiles).
    """
    return f"import nelumbo.{module}\n// geen enkele query: alleen laden en typeren\n"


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

        zonder = Path(tmp) / "zonder-orakel.nl"
        zonder.write_text(controlebron(mutant.module), encoding="utf-8")
        return beoordeel(draai(Path(tmp), bestanden), lambda: draai(Path(tmp), [zonder]))


def _telling(mutanten: list[Mutant]) -> str:
    g = sum(1 for m in mutanten if m.status in DOOD)
    c = sum(1 for m in mutanten if m.status == GEDOOD_CRASH)
    o = sum(1 for m in mutanten if m.status == OVERLEEFD)
    v = sum(1 for m in mutanten if m.status in BUITEN_DE_SCORE)
    return f"{len(mutanten):>9}{g:>8}{c:>11}{o:>11}{v:>11}"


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
    # niet, dan meet elke uitslag hierna iets anders dan de mutant. Let op de
    # exit-status: een run die met nul mismatches omvalt is óók niet schoon.
    basis = draai(None, bestanden)
    if basis is None:
        print(f"FOUT: de controle-run haalde de deadline van {DEADLINE_S}s niet.", file=sys.stderr)
        return 2
    if basis.status != 0 or basis.mismatches != 0:
        print(f"FOUT: de testbestanden geven zonder mutant al exit {basis.status} met "
              f"{basis.mismatches} mismatch(es). Repareer eerst de opstelling; anders meet "
              "deze lens niet de mutant.", file=sys.stderr)
        return 2
    print(f"controle-run schoon: {len(bestanden)} testbestanden, exit 0, 0 mismatches\n")

    modules = args.module or stdlib_modules()
    alle: list[Mutant] = []
    print(f"{'module':<14}{'mutanten':>9}{'gedood':>8}{'w.v.crash':>11}{'overleefd':>11}{'verworpen':>11}")
    for module in modules:
        mutanten = maak_mutanten(module)
        for m in mutanten:
            m.status = toets(m, bestanden)
        alle.extend(mutanten)
        print(f"{module:<14}" + _telling(mutanten))

    print(f"{'TOTAAL':<14}" + _telling(alle))
    g = sum(1 for m in alle if m.status in DOOD)
    o = sum(1 for m in alle if m.status == OVERLEEFD)
    if g + o:
        print(f"\nvan de {g + o} betekenisvolle mutanten is {100 * g / (g + o):.0f}% gedood")
    if any(m.status == TIMEOUT for m in alle):
        print(f"LET OP: {sum(1 for m in alle if m.status == TIMEOUT)} mutant(en) haalden de "
              f"deadline van {DEADLINE_S}s niet en tellen nergens in mee.")

    if args.toon_overlevenden and o:
        print("\noverlevenden — de tests merken deze wijziging niet:")
        for m in alle:
            if m.status == OVERLEEFD:
                print(f"  {m.module}.nl:{m.regelnr}  [{m.soort}]")
                print(f"    was: {m.voor.strip()}")
                print(f"    nu:  {m.na.strip()}")
    return 1 if o else 0


if __name__ == "__main__":
    sys.exit(main())
