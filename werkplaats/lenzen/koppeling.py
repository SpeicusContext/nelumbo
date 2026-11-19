#!/usr/bin/env python3
"""Koppeling- en dekking-lens: lopen de lijsten die met de hand bijgehouden worden nog in de pas?

WAAROM DIT BESTAAT
  Nelumbo houdt een paar dingen met de hand synchroon. De CLAUDE.md van het
  project zegt het zelf: een nieuw voorbeeld moet in ExampleCatalog (mcp) én in
  ExamplesTest (kern) worden geregistreerd, en "neither auto-discovers files".
  Wat met de hand in de pas moet blijven, loopt uit de pas zonder dat iets het
  meldt. Deze controle meldt het.

DE EIGENSCHAPPEN DIE HIJ TOETST, ELK IN ÉÉN ZIN
  K1  Elk voorbeeld in examples/ wordt door een test uitgevoerd die niet uit staat.
  K2  Elk voorbeeld in examples/ staat in de MCP-catalogus.
  K3  Elke repro in bugs/ wordt door een test uitgevoerd.
  K4  Elk bestand in tests/ wordt door een test uitgevoerd.
  K5  Elke verwijzing vanuit een test of de catalogus wijst naar een bestand dat bestaat.
  D1  Elke stdlib-module heeft een .nl, een documentatiepagina en een testbestand.
  Bij K1 en K2 mag een leemte gedeclareerd zijn in koppeling.toml.

WAT ALS VERWIJZING TELT (de eigenschap, niet de tekenreeks)
  Niet "de naam komt ergens in het bestand voor" — dat is ook waar voor een
  naam in commentaar. Wel: een aanroep van exampleResource("x.nl"),
  testResource("x.nl") of bugResource("x.nl") in een testklasse, buiten
  commentaar, en voor de catalogus een tekenreeks "examples/x.nl". Een aanroep
  in een methode met @Disabled telt als verwijzing maar niet als uitvoering.

UITGANG (zelfde betekenis als scripts/check-toolchain.sh in de dotfiles)
  0  conform — inclusief gedeclareerde leemtes
  1  een ongedeclareerde leemte, een dode verwijzing, of drift (een leemte die
     gedeclareerd staat maar niet meer bestaat: dan is de declaratie verouderd)
  2  de declaratie of de bronnen zijn niet te lezen

GEBRUIK (vanuit de wortel van de repository)
  python3 werkplaats/lenzen/koppeling.py
  python3 werkplaats/lenzen/koppeling.py --wortel /pad/naar/nelumbo --declaratie pad/naar/koppeling.toml
"""

from __future__ import annotations

import argparse
import re
import sys
import tomllib
from dataclasses import dataclass, field
from pathlib import Path

_AANROEP = re.compile(r'\b(exampleResource|testResource|bugResource)\(\s*"([^"]+)"\s*\)')
_EVAL_NAAM = re.compile(r'\bString\s+name\s*=\s*"([^"]+\.nl)"')
_EVAL_SOORT = re.compile(r'NelumboConstants\.NELUMBO_(TESTS|BUGS)\s*\+\s*name')
_CATALOGUS = re.compile(r'"examples/([^"]+\.nl)"')
_METHODE = re.compile(r"\b(?:public|protected|private)?\s*void\s+\w+\s*\(")
_SOORT_MAP = {"exampleResource": "examples", "testResource": "tests", "bugResource": "bugs"}


def zonder_commentaar(bron: str) -> str:
    """Haalt // en /* */ weg, maar laat tekenreeksen en regelnummers intact."""
    uit: list[str] = []
    i, n = 0, len(bron)
    while i < n:
        c = bron[i]
        if c == '"':
            j = i + 1
            while j < n and bron[j] != '"':
                j += 2 if bron[j] == "\\" else 1
            uit.append(bron[i : j + 1])
            i = j + 1
        elif bron.startswith("//", i):
            while i < n and bron[i] != "\n":
                i += 1
        elif bron.startswith("/*", i):
            j = bron.find("*/", i + 2)
            j = n if j < 0 else j + 2
            uit.append("\n" * bron.count("\n", i, j))
            i = j
        else:
            uit.append(c)
            i += 1
    return "".join(uit)


@dataclass
class Verwijzing:
    soort: str  # examples | tests | bugs
    bestand: str
    klasse: str
    regel: int
    uitgeschakeld: bool


def verwijzingen_in(pad: Path) -> list[Verwijzing]:
    """Aanroepen van de resource-helpers in één testklasse, met of ze onder @Disabled vallen."""
    tekst = zonder_commentaar(pad.read_text(encoding="utf-8"))
    klasse_uit = bool(re.search(r"@Disabled\b[^;{]*\bclass\b", tekst, re.S))
    uit: list[Verwijzing] = []
    for m in _AANROEP.finditer(tekst):
        # De methode waarin de aanroep staat begint bij de laatste 'void naam('
        # ervoor; @Disabled hoort bij die methode als het tussen de vorige
        # sluitaccolade en die kop staat.
        koppen = list(_METHODE.finditer(tekst, 0, m.start()))
        uitgeschakeld = klasse_uit
        if koppen:
            kop = koppen[-1].start()
            vorige = max(tekst.rfind("}", 0, kop), tekst.rfind("{", 0, kop))
            uitgeschakeld = uitgeschakeld or "@Disabled" in tekst[vorige + 1 : kop]
        uit.append(
            Verwijzing(_SOORT_MAP[m.group(1)], m.group(2), pad.stem, tekst.count("\n", 0, m.start()) + 1, uitgeschakeld)
        )
    # Methodes die een resource via `String name = "x.nl"` en NelumboEvaluator
    # evalueren in plaats van een resource-helper: zelfde verwijzing, andere vorm.
    for m in _EVAL_NAAM.finditer(tekst):
        soort_m = _EVAL_SOORT.search(tekst, m.end())
        if soort_m is not None:
            uit.append(
                Verwijzing(soort_m.group(1).lower(), m.group(1), pad.stem, tekst.count("\n", 0, m.start()) + 1, klasse_uit)
            )
    return uit


@dataclass
class Uitslag:
    bevindingen: list[str] = field(default_factory=list)
    gedeclareerd: list[str] = field(default_factory=list)
    tellingen: list[str] = field(default_factory=list)


def _gedeclareerd(declaratie: dict, sleutel: str) -> dict[str, str]:
    uit: dict[str, str] = {}
    for blok in declaratie.get(sleutel, []):
        if not blok.get("bron") or not blok.get("reden"):
            raise SystemExit(f"FOUT: een [[{sleutel}]]-blok mist 'bron' of 'reden'. Een uitzondering zonder bron is een aanname.")
        for naam in blok.get("bestanden", []):
            uit[naam] = blok["reden"]
    return uit


def controleer(wortel: Path, declaratie: dict) -> Uitslag:
    bronnen = declaratie.get("bronnen", {})
    try:
        res = wortel / bronnen["resources"]
        testmap = wortel / bronnen["testklassen"]
        catalogus = wortel / bronnen["catalogus"]
        docs = wortel / bronnen["stdlib_docs"]
    except KeyError as fout:
        raise SystemExit(f"FOUT: [bronnen] mist de sleutel {fout}.") from fout
    for pad in (res, testmap, catalogus, docs):
        if not pad.exists():
            raise SystemExit(f"FOUT: {pad} bestaat niet. Verkeerde --wortel, of de structuur van het project is veranderd.")

    op_schijf = {s: sorted(p.name for p in (res / s).glob("*.nl")) for s in ("examples", "tests", "bugs")}
    verwijzingen = [v for p in sorted(testmap.glob("*.java")) for v in verwijzingen_in(p)]
    in_catalogus = set(_CATALOGUS.findall(zonder_commentaar(catalogus.read_text(encoding="utf-8"))))
    niet_getest = _gedeclareerd(declaratie, "niet_getest")
    niet_in_cat = _gedeclareerd(declaratie, "niet_in_catalogus")

    u = Uitslag()
    uitgevoerd = {s: {v.bestand for v in verwijzingen if v.soort == s and not v.uitgeschakeld} for s in op_schijf}
    alleen_uit = {s: {v.bestand for v in verwijzingen if v.soort == s and v.uitgeschakeld} - uitgevoerd[s] for s in op_schijf}

    # K1, K3, K4 — uitgevoerd door een test
    for soort, code in (("examples", "K1"), ("bugs", "K3"), ("tests", "K4")):
        ontbreekt = [b for b in op_schijf[soort] if b not in uitgevoerd[soort]]
        u.tellingen.append(f"{code}  {soort + '/':<10} {len(op_schijf[soort]):>3} op schijf, {len(op_schijf[soort]) - len(ontbreekt):>3} uitgevoerd door een test")
        for b in ontbreekt:
            toelichting = " (er is wel een verwijzing, maar onder @Disabled)" if b in alleen_uit[soort] else ""
            if soort == "examples" and b in niet_getest:
                u.gedeclareerd.append(f"{code}  {soort}/{b} draait in geen test{toelichting} — gedeclareerd: {niet_getest[b]}")
            else:
                u.bevindingen.append(f"{code}  {soort}/{b} wordt door geen enkele test uitgevoerd{toelichting}")
    # drift: gedeclareerd als niet-getest, maar inmiddels wél uitgevoerd of verdwenen
    for b in niet_getest:
        if b not in op_schijf["examples"]:
            u.bevindingen.append(f"K1  drift: examples/{b} staat als 'niet_getest' gedeclareerd maar bestaat niet meer")
        elif b in uitgevoerd["examples"]:
            u.bevindingen.append(f"K1  drift: examples/{b} staat als 'niet_getest' gedeclareerd maar wordt inmiddels uitgevoerd")

    # K2 — in de catalogus
    ontbreekt = [b for b in op_schijf["examples"] if b not in in_catalogus]
    u.tellingen.append(f"K2  {'examples/':<10} {len(op_schijf['examples']):>3} op schijf, {len(op_schijf['examples']) - len(ontbreekt):>3} in de MCP-catalogus")
    for b in ontbreekt:
        if b in niet_in_cat:
            u.gedeclareerd.append(f"K2  examples/{b} staat niet in de catalogus — gedeclareerd: {niet_in_cat[b]}")
        else:
            u.bevindingen.append(f"K2  examples/{b} staat niet in de MCP-catalogus")
    for b in niet_in_cat:
        if b in in_catalogus:
            u.bevindingen.append(f"K2  drift: examples/{b} staat als 'niet_in_catalogus' gedeclareerd maar staat er inmiddels in")

    # K5 — dode verwijzingen
    dood = 0
    for v in verwijzingen:
        if v.bestand not in op_schijf[v.soort]:
            dood += 1
            u.bevindingen.append(f"K5  {v.klasse}.java:{v.regel} verwijst naar {v.soort}/{v.bestand}, dat niet bestaat")
    for b in sorted(in_catalogus - set(op_schijf["examples"])):
        dood += 1
        u.bevindingen.append(f"K5  de catalogus verwijst naar examples/{b}, dat niet bestaat")
    u.tellingen.append(f"K5  {len(verwijzingen) + len(in_catalogus):>3} verwijzingen gelezen, {dood} dood")

    # D1 — elke stdlib-module compleet
    modules = sorted(d.name for d in res.iterdir() if d.is_dir() and (d / f"{d.name}.nl").exists())
    onvolledig = 0
    for m in modules:
        # De doc-indeling is veranderd (2026): modules staan onder packages/,
        # of in een eigen map met een index.md (lang/index.md, logic/index.md).
        docpad = docs / f"{m}.md"
        if not docpad.exists():
            alternatief = wortel / "docs/reference" / m / "index.md"
            if alternatief.exists():
                docpad = alternatief
        mist = [naam for naam, pad in (("documentatiepagina", docpad), ("testbestand", res / "tests" / f"{m}Test.nl")) if not pad.exists()]
        if mist:
            onvolledig += 1
            u.bevindingen.append(f"D1  stdlib-module '{m}' mist: {', '.join(mist)}")
    u.tellingen.append(f"D1  {len(modules):>3} stdlib-modules, {len(modules) - onvolledig} compleet (.nl + doc + test)")
    if not modules:
        raise SystemExit(f"FOUT: geen enkele stdlib-module gevonden onder {res}. Dat is geen conforme uitslag maar een kapotte meting.")
    return u


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=(__doc__ or "").split("\n\n")[0])
    parser.add_argument("--wortel", type=Path, default=Path.cwd())
    parser.add_argument("--declaratie", type=Path, default=Path(__file__).with_name("koppeling.toml"))
    args = parser.parse_args(argv)

    if not args.declaratie.exists():
        print(f"FOUT: {args.declaratie} bestaat niet. Zonder declaratie is niet te zeggen welke leemtes bewust zijn.", file=sys.stderr)
        return 2
    try:
        declaratie = tomllib.loads(args.declaratie.read_text(encoding="utf-8"))
        uitslag = controleer(args.wortel.resolve(), declaratie)
    except tomllib.TOMLDecodeError as fout:
        print(f"FOUT: {args.declaratie} is geen geldige TOML: {fout}", file=sys.stderr)
        return 2
    except SystemExit as fout:
        print(fout, file=sys.stderr)
        return 2

    print("Tellingen")
    for t in uitslag.tellingen:
        print(f"  {t}")
    print(f"\nGedeclareerde leemtes (conform): {len(uitslag.gedeclareerd)}")
    for g in uitslag.gedeclareerd:
        print(f"  {g}")
    print(f"\nBevindingen: {len(uitslag.bevindingen)}")
    for b in uitslag.bevindingen:
        print(f"  {b}")
    return 1 if uitslag.bevindingen else 0


if __name__ == "__main__":
    sys.exit(main())
