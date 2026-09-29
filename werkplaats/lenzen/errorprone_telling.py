#!/usr/bin/env python3
"""Telt de bevindingen van Error Prone uit een Gradle-log.

WAAROM DIT BESTAAT
  Error Prone schrijft geen rapport; het meldt zich als compiler-waarschuwing:

      /pad/naar/Bestand.java:42: warning: [NaamVanDeControle] uitleg

  Dit script telt die regels per controle en per module. Alleen regels met een
  controlenaam tussen rechte haken tellen mee; gewone javac-waarschuwingen
  (`warning: [deprecation]`, kleine letter) worden apart geteld en niet
  verzwegen.

GEBRUIK
  python3 werkplaats/lenzen/errorprone_telling.py errorprone.log
  python3 werkplaats/lenzen/errorprone_telling.py errorprone.log --voorbeelden 3
"""

from __future__ import annotations

import argparse
import re
import sys
from collections import Counter, defaultdict
from pathlib import Path

# Error Prone-controles beginnen met een hoofdletter; javac's eigen lint-
# categorieën (deprecation, unchecked, removal) met een kleine.
_REGEL = re.compile(
    r"^(?P<pad>/\S+?\.java):(?P<regel>\d+): (?P<ernst>warning|error): \[(?P<controle>[A-Za-z][A-Za-z0-9_]*)\] (?P<tekst>.*)$"
)


def lees(pad: Path, wortel: Path) -> tuple[list[dict[str, str]], Counter[str]]:
    bevindingen: list[dict[str, str]] = []
    javac: Counter[str] = Counter()
    gezien: set[tuple[str, str, str]] = set()
    for lijn in pad.read_text(encoding="utf-8", errors="replace").splitlines():
        treffer = _REGEL.match(lijn.strip())
        if not treffer:
            continue
        d = treffer.groupdict()
        if d["controle"][0].islower():
            javac[d["controle"]] += 1
            continue
        # Gradle kan een bestand in één aanroep twee keer compileren; dezelfde
        # bevinding op dezelfde plek telt één keer.
        sleutel = (d["pad"], d["regel"], d["controle"])
        if sleutel in gezien:
            continue
        gezien.add(sleutel)
        try:
            d["relatief"] = str(Path(d["pad"]).relative_to(wortel))
        except ValueError:
            d["relatief"] = d["pad"]
        bevindingen.append(d)
    return bevindingen, javac


def overgeslagen_taken(tekst: str) -> list[str]:
    """De compileertaken die UP-TO-DATE stonden, en dus niet gecontroleerd zijn.

    Error Prone haakt in op javac. Compileert Gradle niet, dan controleert het
    niets — en een log zonder bevindingen is dan geen uitspraak over de code.
    """
    return sorted(set(re.findall(r"([:\w]*compile(?:Test)?Java) UP-TO-DATE", tekst)))


def module_van(relatief: str) -> str:
    """'cli/src/test/java/…' → 'cli:test'; 'src/main/java/…' (de wortel) → '(kern):main'."""
    module = "(kern)" if relatief.startswith("src/") else relatief.split("/src/")[0]
    soort = "test" if "/src/test/" in f"/{relatief}" else "main"
    return f"{module}:{soort}"


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=(__doc__ or "").split("\n\n")[0])
    parser.add_argument("log", type=Path)
    parser.add_argument("--wortel", type=Path, default=Path.cwd())
    parser.add_argument("--voorbeelden", type=int, default=0, help="toon per controle zoveel vindplaatsen")
    args = parser.parse_args(argv)

    if not args.log.exists():
        raise SystemExit(f"FOUT: {args.log} bestaat niet.")
    tekst = args.log.read_text(encoding="utf-8", errors="replace")
    if "compileJava" not in tekst:
        # Een log zonder compilatie geeft nul bevindingen, en dat is iets
        # anders dan "Error Prone vond niets".
        raise SystemExit(
            f"FOUT: in {args.log} komt geen compileJava-taak voor. Is dit het log van de Error Prone-run? "
            "Stond alles UP-TO-DATE, draai dan met --rerun-tasks."
        )

    # De bewaker, hard gemaakt 2026-09-22. Dit stond hier als `print` onderaan
    # de uitvoer, en daarmee was deze lens de enige zonder afkeuring: een taak
    # die UP-TO-DATE stond leverde nul bevindingen op, en dat leest als schone
    # code. Gemeld-maar-niet-afgekeurd is geen bewaker (`philosophy.md` §Een
    # controle die overslaat, controleert niet).
    overgeslagen = overgeslagen_taken(tekst)

    bevindingen, javac = lees(args.log, args.wortel.resolve())
    per_controle = Counter(b["controle"] for b in bevindingen)
    per_module: dict[str, Counter[str]] = defaultdict(Counter)
    for b in bevindingen:
        per_module[module_van(b["relatief"])][b["controle"]] += 1

    print(f"Error Prone-bevindingen: {len(bevindingen)} in {len({b['relatief'] for b in bevindingen})} bestanden, "
          f"{len(per_controle)} verschillende controles")
    print()
    print(f"{'aantal':>6}  controle")
    for controle, n in per_controle.most_common():
        print(f"{n:6d}  {controle}")
        for b in [x for x in bevindingen if x["controle"] == controle][: args.voorbeelden]:
            print(f"          {b['relatief']}:{b['regel']}  {b['tekst'][:90]}")
    print()
    print(f"{'aantal':>6}  module:soort")
    for module, teller in sorted(per_module.items(), key=lambda kv: -sum(kv[1].values())):
        print(f"{sum(teller.values()):6d}  {module}")
    print()
    print(f"gewone javac-waarschuwingen (geen Error Prone): {sum(javac.values())}  {dict(javac)}")
    if overgeslagen:
        print(
            "FOUT: deze compileertaken stonden UP-TO-DATE en zijn dus NIET door Error Prone\n"
            "      gecontroleerd: " + ", ".join(overgeslagen) + "\n"
            "      Nul bevindingen uit een taak die niet draaide leest als schone code.\n"
            "      Draai opnieuw met --rerun-tasks.",
            file=sys.stderr,
        )
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
