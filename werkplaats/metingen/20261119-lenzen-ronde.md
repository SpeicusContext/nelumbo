# Lenzen-ronde 2026-11-19 — metingen

Dit bestand legt alleen vast wat gemeten is, geen duiding. Bevindingen en
conclusies staan in `werkplaats/bevindingen/20261119-lenzen-ronde.md`.

## Opzet

De eerste metingen zijn op 2026-11-19 gedaan op `develop`, met de B-006-,
B-045- en NPE-fixes erin. Op 2026-11-20 zijn SpotBugs, breedte en getrouwheid
opnieuw gedraaid op `f4127db8`. Daarvoor is Node 24.19.0 met npm/npx 11.17.0
via de gepinde dotfiles-route op de VM geïnstalleerd. Die drie onderdelen
hieronder beschrijven de nieuwe metingen; de andere cijfers komen uit de
eerste ronde.

Alle runs gebruiken Temurin 21.0.12.1 (dotfiles-toolchain), Linux aarch64 en
de bestaande commandos uit `werkplaats/lenzen/`, tenzij anders vermeld.

## Vorm (ErrorProne, SpotBugs)

- ErrorProne: `compileJava compileTestJava` met de init-script. **222
  waarschuwingen in 74 bestanden, 36 controles.** Grootste categorieën:
  ReferenceEquality (32), StreamToString (20), StringCaseLocaleUsage (17),
  BooleanLiteral (16).
- SpotBugs, herhaald op 2026-11-20 met `lensVormSpotbugs --continue`: **BUILD
  SUCCESSFUL**, nu met alle modules. **302 bevindingen in 12 rapporten**,
  waarvan 178 EI_EXPOSE_REP/EI_EXPOSE_REP2. Verder o.a. 20
  NP_NULL_ON_SOME_PATH_FROM_RETURN_VALUE, 8
  AT_STALE_THREAD_WRITE_OF_PRIMITIVE en 7 EQ_DOESNT_OVERRIDE_EQUALS.
  Website levert 12 bevindingen en IntelliJ 2; die modules ontbraken in de
  eerdere, ingeperkte meting van 288 bevindingen.
- Geen van de categorieën is nieuw ten opzichte van de september-metingen;
  de aantallen zijn hoger omdat de codebase groter is.

## Input-ruimte (jqwik)

`./gradlew -I werkplaats/lenzen/inputruimte.init.gradle.kts :test --tests 'werkplaats.*'`:
**4 eigenschappen uitgevoerd, BUILD SUCCESSFUL.** Geen vondsten; de
tokenizer-eigenschap die in september B-045 vond, slaagt nu.

## Koppeling

De lens moest eerst gerepareerd (docs-indeling veranderd, evaluate-stijl van
tests, hernoemde sudoku-voorbeelden, declaraties verouderd). Na reparatie
(commit `debdad52`):

- examples: 29 op schijf, 22 uitgevoerd (6 gedeclareerde leemtes + koningsdag)
- bugs: 23 op schijf, **23 uitgevoerd**
- tests: 59 op schijf, **59 uitgevoerd**
- MCP-catalogus: 23 van 29 (de 6 sudoku-voorbeelden zijn gedeclareerd)
- dode verwijzingen: **0**
- stdlib-modules: **7 van 7 compleet** (.nl + doc + test)
- enige resterende bevinding: `examples/koningsdag.nl` (al geregistreerd als
  B-016 in september)

## Diepte (PIT)

- `org.modelingvalue.nelumbo.logic.Equal*`: **44 mutanten, 44 gedood, 0
  overlevenden.** Ook de grensmutant die in september als B-004 stond
  ("overleeft, onverklaard") is daarmee weg. Een van de dodende tests is
  `RegressionTest.computedCollectionElementEquality` (upstream, nieuw).
- `org.modelingvalue.nelumbo.lang.Functor*`: **182 gedood, 32 overlevenden,
  18 zonder dekking, 1 time-out** (51 minuten). De 32 overlevenden zijn
  vooral kleine conditionals (o.a. in `mostSpecific`, `overridesInfer`,
  `activate`, `createRule`). Onze fix-regel (het `litPattern` in
  `toLiteral`) wordt volledig gedood; de twee overlevenden in `toLiteral`
  zitten in de `original()`-afhandeling eromheen. Dat zijn testgaten,
  geen aanwijzingen voor nieuwe bugs.
- `org.modelingvalue.nelumbo.syntax.Token*` (Token, Tokenizer, TokenType):
  **87 gedood, 33 overlevenden, 97 zonder dekking, 7 time-out, 1
  geheugenfout** (58 minuten). De overlevenden zitten o.a. in de
  positie-arithmetic van `Token.<init>` (ook in september als B-032
  opgemerkt) en in `checkToken`: de IN_LINE_COMMENT-uitsluiting had geen
  meerregelig blokcommentaar in de tests. Dat laatste gat is gedicht met
  een extra geval in `tests/multiline-string-spanning-lines.nl`
  (commit `09c049c4`).

## Oracle (Descartes)

`pitest -PlensDiepteEngine=descartes` over de hele kern (7 uur 46 minuten,
build succesvol):

- 1.041 methoden met een extreme mutant: **766 getest, 41 deels getest, 79
  pseudo-getest, 155 niet gedekt.** Van de 886 gedekte methoden is 8,9%
  pseudo-getest en 4,6% deels getest.
- Pseudo-getest (extreme mutanten overleven alles): o.a.
  `KnowledgeBase.run/cleanup/register`, `ResourceImportResolver.resolve`,
  de Finder-methodes van NelumboConstructor/NelumboMethod/
  NelumboFunctorField.
- Geen nieuwe crash of onverwachte uitzondering in de run zelf; de meting
  geeft dus vooral een kaart van testkwaliteit, geen nieuwe bug.

## Breedte (JaCoCo) en CRAP

Herhaald op 2026-11-20 met `test lensBreedte --continue`: **BUILD SUCCESSFUL
in 14 min 8 s**. De telling omvat 1.270 tests: 0 mislukt, 0 fouten en 26
overgeslagen. Er zijn vijf JaCoCo-meetbestanden uit acht testtaken
samengevoegd.

- Totaal: instructies 47.164 gedekt / 27.693 gemist (**63,0%**), lijnen
  **60,1%**, branches **62,3%**.
- Kernpackages, lijndekking: lang 93,5%, patterns 95,7%, syntax 89,7%,
  collections 92,4%, integers 90,8%.
- Website is nu getest en komt op **83,1% lijndekking** (983 van 1.183
  lijnen). `lsp/workspaceService` komt op 11,4%. `lsp/eclipse` en
  `lsp/intellij` blijven op 0%: die modules hebben geen testbroncode.
- CRAP-top (`crap_jacoco.py`): cli/NelumboCli.main 1980,
  cli/NelumboCli.runInteractively 1260, lsp/Workspace.findConfiguration 1056
  en website/Main.main 756. De oude topmethode
  website/NelumboHttpServer.start daalt van 4032 naar 63,1: nu is 97% van
  haar regels en 86% van haar paden gedekt.

## Getrouwheid

Elke variant is op 2026-11-20 één keer gedraaid via `herhaalmeting.sh`, met
`cleanTest test --continue` en het getrouwheid-init-script. De logs tonen dat
de bedoelde omgevingsvariabele bij elke testtaak werkelijk aan stond.

- `REVERSE_NELUMBO=true`: **BUILD SUCCESSFUL in 12 min 19 s**; 1.270 tests, 0
  mislukt, 0 fouten, 26 overgeslagen.
- `PARALLEL_COLLECTIONS=true`: **BUILD SUCCESSFUL in 10 min 43 s**; 1.270
  tests, 0 mislukt, 0 fouten, 26 overgeslagen.

Beide runs bouwen ook `:website:npmBundle`; er is geen npm- of
JetBrains-downloadfout meer. De B-015-conclusie ("niet meer reproduceerbaar
via de engine") houdt stand op `f4127db8`.
