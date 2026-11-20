# Lenzen-ronde 2026-11-19 — metingen

Dit bestand legt alleen vast wat gemeten is, geen duiding. Bevindingen en
conclusies staan in `werkplaats/bevindingen/20261119-lenzen-ronde.md`.

## Opzet

Alle lenzen op `develop` (met de B-006-, B-045- en NPE-fixes erin), Temurin
21.0.12.1 (dotfiles-toolchain), Linux aarch64, Ubuntu-VM. Commandos zijn de
bestaande uit `werkplaats/lenzen/`, tenzij anders vermeld.

## Vorm (ErrorProne, SpotBugs)

- ErrorProne: `compileJava compileTestJava` met de init-script. **222
  waarschuwingen in 74 bestanden, 36 controles.** Grootste categorieën:
  ReferenceEquality (32), StreamToString (20), StringCaseLocaleUsage (17),
  BooleanLiteral (16).
- SpotBugs op kern + cli + mcp + lsp-server (de website- en
  intellij-modules zijn op deze VM niet te bouwen: `npm` ontbreekt en de
  JetBrains-downloads worden geweigerd). **288 bevindingen**, waarvan 177
  EI_EXPOSE_REP/EI_EXPOSE_REP2. Verder o.a. 15
  NP_NULL_ON_SOME_PATH_FROM_RETURN_VALUE, 8
  AT_STALE_THREAD_WRITE_OF_PRIMITIVE, 7 EQ_DOESNT_OVERRIDE_EQUALS.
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

`test lensBreedte`: de kern-taken draaien groen; de build als geheel faalt op
`:website:npmBundle` (npm ontbreekt op deze VM). De JaCoCo-data is er wel.

- Totaal: instructies 41.031 gedekt / 33.794 gemist (54,8%), lijnen 52,2%,
  branches 56,6%.
- Kernpackages: lang 93,5%, patterns 94,6%, syntax 89,5%, collections 92,4%,
  integers 90,8%.
- Periferie 0%: website (1.183 lijnen), lsp/eclipse, lsp/intellij,
  lsp/workspaceService.
- CRAP-top (`crap_jacoco.py`): de hoogste scores staan allemaal in die
  ongeteste periferie (website/NelumboHttpServer.start 4032,
  cli/NelumboCli.main 1980, cli/NelumboCli.runInteractively 1260). Geen
  enkele CRAP-hotspot in de engine-kern.

## Getrouwheid

- `REVERSE_NELUMBO=true`: de kern-suite is groen (geen enkele testfout in de
  JUnit-XML's); de build faalt alleen op `:website:npmBundle`. Omgekeerde
  regelvolgorde maakt dus geen verschil in uitslag.
- `PARALLEL_COLLECTIONS=true`: idem — de kern-suite is groen, alleen
  `:website:npmBundle` faalt. De B-015-conclusie ("niet meer reproduceerbaar
  via de engine") houdt dus stand op de huidige develop.
