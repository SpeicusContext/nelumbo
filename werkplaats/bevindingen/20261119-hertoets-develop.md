# Hertoets van de bevindingen op develop 125c2976 (2026-11-19)

Aanleiding: develop is 372 commits verder dan waar de lenzen in september
2026 op draaiden (34b11881). De vraag: welke bevindingen kloppen nog, en
welke passen nu in de known-bug-suite van het project zelf.

**Hoe getoetst.** De `.nl`-proeven opnieuw gedraaid met de CLI van develop
125c2976 (`./java-ci -ea -jar cli/build/libs/nelumbo-cli-dev.jar`), Temurin
21.0.12.1 (dotfiles-toolchain), Linux aarch64, op een Ubuntu-VM. Twee
proeven moesten eerst naar de nieuwe syntax: `X :: Struct` is nu
`X :: Object` + `struct X ::= ...`.

| bevinding | uitkomst hertoets | nieuwe status |
|---|---|---|
| B-003 (geneste struct-gelijkheid) | onveranderd correct: `d(w(c))=d(w(red))` → `[(c=red)][..]` | getoetst, gedrag goed; dekkingsvraag blijft |
| B-005 (Object-termen nooit gelijk) | **veranderd**: `w(red)=w(red)` geeft nu `[..][..]` (onbekend) in plaats van `[][()]` (onwaar) | weerlegd als fout: het antwoord is nu precies het "eerlijke antwoord" dat de bevinding riep |
| B-006 (generieke struct bindt niet) | **deels opgelost**: één niveau bindt nu (`box(c)=box(red)` → `[(c=red)][..]`); twee niveaus nog steeds niet (`box(box(c))=box(box(red))` → `[][..]`) | getoetst, nog actueel in geneste vorm |
| B-015 (`map` onder parallelle collecties) | **niet meer reproduceerbaar**: 5 van 5 runs correct met `PARALLEL_COLLECTIONS=true`, via de CLI | weerlegd via de engine; klopt met CLAUDE.md (sinds 2026-10-06 sequentieel binnen `KnowledgeBase`) |
| B-042 (`1/0` crasht evaluator) | **de trigger is weg**: `1/0=x ?` geeft nu de diagnostiek "BigInteger divide by zero"; `bugs/integers-div-zero.nl` is gepromoveerd uit `bugs/` | weerlegd voor deze trigger; de algemene opmerking dat `EvalService` elke `RuntimeException` doorgeeft (regel 251) blijft een code-lezing, geen repro |
| B-045 (meerregelige tekenreeks, `-ea`) | **nog actueel**: een *geldige* tekenreeks over twee regels crasht met `StringIndexOutOfBoundsException` uit `checkToken`; zonder `-ea` antwoordt de query correct | getoetst, nog actueel — maar **al geregistreerd** upstream: `@KnownBug("multi-line STRING token crashes checkToken with -ea")`, `bugs/multiline-string-assert.nl` |

**Niet hertoetst:** de bevindingen over testdekking, statische analyse en
buildlogica (B-001/B-002/B-004, B-008 t/m B-014, B-016 t/m B-044 voor zover
niet hierboven, B-046 t/m B-051). Die vragen om de lenzen zelf opnieuw te
draaien (PIT, SpotBugs, jqwik), niet om een CLI-proef.

## Wat dit heeft opgeleverd in het format van het project

Eén nieuwe repro op branch `aiworkbench/hertoets-20261119` in de nelumbo-fork:

- `bugs/generic-struct-nested-equality-binding.nl` (B-006, geneste vorm) met
  `@KnownBug`-methode `genericStructNestedEqualityBinding` in `KnownBugsTest`.
- JUnit: afgebroken zoals ontworpen, build groen (`:test --tests
  '*KnownBugsTest.genericStructNestedEqualityBinding'`).
- CLI: `...:15:29: Expected result [(c=red)][..], found [][..]`, exit 1.
- Gecheckt dat `nested-argument-variable-not-navigated.nl` dit geval niet
  dekt: die gaat over een niet-generieke fact-lookup, niet over gelijkheid
  op generieke struct-termen.

B-045 behoeft geen nieuwe repro: de bestaande upstream-repro dekt dezelfde
`checkToken`-naïviteit; onze gesloten meerregelige tekenreeks is een tweede
invoer voor dezelfde bekende bug.

**Voorleggen blijft een beslissing van de eigenaar** (zie LEES-MIJ): B-006 in
geneste vorm is klaar in het format van het project, maar is nog niet met de
maintainer besproken.
