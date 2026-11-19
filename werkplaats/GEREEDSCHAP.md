# Het gereedschap van de werkplaats

Wat er gemeten wordt staat in `werkplaats/metingen/`. Dit bestand zegt
**waarmee**, en vooral: **onder welke vlaggen**. Dat laatste is geen
administratie maar de betekenis van de meting zelf.

## Waarom dit bestand bestaat

Drie keer in deze werkplaats bleek een uitkomst niet van de code af te hangen
maar van een instelling:

| wat het leek | wat het was |
|---|---|
| `map` rekent fout (B-015) | de vlag `PARALLEL_COLLECTIONS` stond aan, en dat is de standaard buiten de testklassen |
| de tokenizer crasht op onvoorspelbare momenten (B-045) | mijn losse proef draaide zonder `-ea`, Gradle zet assertions wél aan |
| PIT meet de zelfcontroles als ongetest | PIT zet `-ea` niet zelf aan; dat moest het init-script doen |

Een meting zonder haar vlaggen is daarom geen meting. Een lezer die deze
uitkomsten later gebruikt, moet kunnen zien waaronder ze tot stand kwamen.

## Wat op de machine staat

Gemeten 2026-09-21/22 op deze machine; `sh scripts/check-toolchain.sh` in de
dotfiles is de bron voor de eerste drie.

| | versie | herkomst |
|---|---|---|
| machine | Linux aarch64, 8 kernen, 7 GB | |
| JDK (standaard) | Temurin 21.0.12.1+1 | tarball met sha256-controle in `~/.local/jdk-21` |
| JDK (tweede) | Temurin 25.0.4.1+1 | idem, `~/.local/jdk-25`, geïnstalleerd 2026-09-21 voor de getrouwheid-lens |
| Gradle | 9.7.1 | de wrapper van het project |
| Python | standaardbibliotheek, geen venv | alle scripts van de werkplaats draaien zonder installatie |

`JAVA_HOME` is leeg; dat is bekend en Gradle heeft er geen last van.

## Gereedschap van derden, en waarom juist die versie

Alles hieronder draait **als code in de build**. De versies staan vast in de
init-scripts, zodat een run van morgen dezelfde code gebruikt als die van
vandaag. Herkomst nagelopen op 2026-09-21/22.

| lens | gereedschap | versie | licentie | sinds | bron |
|---|---|---|---|---|---|
| Breedte | JaCoCo | de kernplugin van Gradle 9.7.1 | EPL | 2009 | geen download |
| Diepte | gradle-pitest-plugin | 1.19.0 | Apache-2.0 | 2012 | Plugin Portal |
| Diepte | PIT | 1.30.0 | Apache-2.0 | 2014 | Maven Central |
| Diepte | pitest-junit5-plugin | 1.2.3 | Apache-2.0 | 2017 | Maven Central |
| Oracle | Descartes (PIT-engine) | 1.3.4 | LGPL-3.0 | 2017 | Maven Central |
| Vorm | spotbugs-gradle-plugin / SpotBugs | 6.5.11 / 4.10.4 | Apache-2.0 / LGPL-2.1 | 2017 / 2016 | Plugin Portal / Central |
| Vorm | gradle-errorprone-plugin / Error Prone | 5.1.1 / 2.50.0 | Apache-2.0 | 2018 / 2014 | Plugin Portal / Central |
| Input-ruimte | **jqwik** | **1.9.3** | EPL-2.0 | 2016 | Maven Central |
| Fuzzing | Jazzer (eigen driver, niet via JUnit) | 0.30.0 | Apache-2.0 | 2021 | Maven Central |

**De pin op jqwik is een afweer en geen voorkeur voor oud.**
`languages/java/toolchain.md` in de dotfiles: versie 1.10.0 (2026-05-25)
bevatte een door de maintainer ingebouwde prompt-injection, met
ANSI-wissequenties verborgen voor mensen maar leesbaar voor elk gereedschap
dat ruwe uitvoer vastlegt. 1.10.1 verzachtte de formulering maar liet de
instructie aan de agent staan. In een harnas waar een agent testuitvoer leest,
saboteert dat de lens zelf.

**Bewust niet gebruikt:** de Gradle-plugins `media.barney.crap-java` en
`com.larseckart.crappy-java` (gemeten 2026-09-21: drie en vijf dagen oud, één
maker, bijna geen gebruikers). Voor de CRAP-lezing is daarom een eigen script
van 150 regels geschreven dat alleen een XML leest. Heroverwegen zodra een van
beide rijpt.

## Eigen gereedschap

Geen afhankelijkheden buiten de standaardbibliotheek. Elk stuk is
gefalsifieerd: de schending die het hoort te vangen is ingevoerd, en de
uitkomst is nagekeken.

| bestand | taal | wat het doet | tests |
|---|---|---|---|
| `crap_jacoco.py` | Python | CRAP-index per methode uit JaCoCo-XML | 14 |
| `oracle_descartes.py` | Python | pseudo-geteste methoden uit een Descartes-rapport | 8 |
| `koppeling.py` | Python | de handmatig bijgehouden lijsten | 16 |
| `lees_overlevenden.py` | Python | leeshulp: bron per methode met de overlevenden erbij | — |
| `errorprone_telling.py` | Python | telt Error Prone-bevindingen uit een Gradle-log | 8 |
| `herhaalmeting.sh` | shell | de suite N keer, met de uitslagen per run | — |
| `VormTestcode.java` | Java | invarianten over de testcode, via javac's Tree API | valstrik-bestand |
| `OracleBuurman.java` | Java | hangt een antwoord af van zijn buren? | controle in twee richtingen |
| `nl_mutatie.py` | Python | diepte-lens op de Nelumbo-stdlib: muteert een regel en kijkt of de testbestanden het merken | 37 |

`nl_mutatie.py` is als enige eerst gebruikt en pas daarna getoetst, en dat is
te zien: **zes fouten die de score vervalsten**, geen ervan gevonden door een
toets. Drie kwamen aan het licht door ernaar te staren, drie door de audit van
2026-09-22 — en een zevende ontstond tijdens het herstel en verried zich alleen
doordat het cijfer te mooi was. De 37 tests pinnen ze nu stuk voor stuk vast.
De volgorde was de fout, niet de lens.

Taalkeuze volgens `philosophy.md` §native testen: Java waar de eigen parser of
de eigen API nodig is, Python waar het om een rapport omrekenen gaat.

## Alles wat in JUnit haakt, hangt aan het platform

JUnit bestaat uit twee delen: het deel waarin je tests schrijft en de motor die
ze uitvoert, het *platform*. Die hadden eigen nummers (5.x en 1.x); in JUnit 6
zijn ze gelijkgetrokken en sprong het platform van 1.13 naar 6.0. JUnit 6.0.0
kwam uit op 2025-09-30.

Elk meetinstrument hier haakt in dat platform en is gebouwd tegen de oude
nummering. Nelumbo draait op JUnit 6.1.3, en daar meten wij tegen — een lens
die het project in een andere opstelling draait, meet het project niet.

| instrument | gebouwd tegen | op 6.1.3 |
|---|---|---|
| PIT (`pitest-junit5-plugin` 1.2.3) | platform 1.x | werkt (gemeten) |
| jqwik 1.9.3 | platform 1.13.1 | werkt (gemeten) |
| `jazzer-junit` 0.30.0 | Jupiter 5.9 / platform 1.9 | werkt (gemeten) |

**Een rechtzetting, 2026-09-22.** In de eerste versie van dit bestand stond dat
`jazzer-junit` op JUnit 6 stil niets deed. Dat was onjuist en de fout was de
mijne: `JAZZER_FUZZ` verwacht een ja/nee-waarde (`true`, `1`, `yes`) en ik gaf
er een tijdsduur (`60s`) in. Jazzer las dat als "nee" en speelde het corpus af
in plaats van te fuzzen — precies wat het hoort te doen. Met `JAZZER_FUZZ=1`
fuzzt de integratie en vindt hij dezelfde fout als de eigen driver.

De les is niet "versies zijn lastig" maar: **een waarneming is nog geen
verklaring.** Drie gemeten feiten (de build was groen in 1,5 s, er werd niet
gefuzzd, jazzer-junit hangt aan Jupiter 5.9) pasten op een verzonnen oorzaak.
Wat ontbrak was de controle of de vlag wél aankwam — één regel `System.getenv`
in het fuzz-doel had het meteen laten zien.

**Wat wel geldt:** een run die niets deed ziet er groen uit, dus hoort elke
lens te melden hoevéél er gedraaid heeft en nul af te keuren (`philosophy.md`
§Een controle die overslaat, controleert niet). Die bewakers blijven, en niet
omdat JUnit verdacht is.

**Waar ze staan — nagelopen 2026-09-22, want "elke lens heeft er een" stond
hier en was onwaar:**

| lens | bewaker | afgekeurd bij |
|---|---|---|
| diepte (PIT) | in het init-script | rapport ontbreekt, of mutanten zonder testuitvoeringen |
| input-ruimte (jqwik) | in het init-script | nul eigenschappen uit `werkplaats.` uitgevoerd |
| vorm (SpotBugs) | in het init-script | geen enkel XML-rapport |
| `.nl`-mutatie | in het script | vervuilde controle-run, mutant zonder verschil, en per mutant een levensvatbaarheidstoets |
| breedte, getrouwheid, fuzzing | in het init-script | ontbrekend of leeg rapport |
| koppeling, CRAP, oracle | in het leesscript | leeg of onvindbaar rapport |
| vorm (Error Prone) | in het init-script én in het telscript | de compilatie wordt afgedwongen; het telscript keurt af bij een log zonder `compileJava` of met een taak die UP-TO-DATE stond |

Die laatste stond hier op 2026-09-22 nog als open gat: "alles stond
UP-TO-DATE" was er een `print` onderaan een lang log in plaats van een
exit-status. Nu keurt het telscript zo'n log af (exit 2, met de naam van elke
overgeslagen taak erbij) én dwingt het init-script hercompilatie af, zodat het
geval zich niet eens voordoet. Gemeld-maar-niet-afgekeurd is geen bewaker.

**Een andere testrunner kiezen helpt niet** (gemeten 2026-09-22): Spock 2.4 en
Kotest 6.2 zijn zélf JUnit-Platform-engines. TestNG 7.12 is de enige die dat
niet is, en die kost PIT, jqwik en Jazzer tegelijk. Dat staat ook zo in
`languages/java/toolchain.md` van de dotfiles: "Wie een andere runner kiest,
verliest drie lenzen tegelijk."

### "JUnit 6 breekt X" is een claim die je moet toetsen, niet overnemen

Drie keer is die claim deze week langsgekomen, en drie keer hield hij geen
stand:

| claim | herkomst | uitkomst |
|---|---|---|
| PIT draait 0 tests onder JUnit Platform 6 | pitest/pitest-junit5-plugin#113, één account, door de maintainer om verificatie gevraagd en niet gekregen | in onze samenstelling niet opgetreden: 74.428 testuitvoeringen (2026-09-21) |
| idem, met een PR erbij | pitest/pitest-junit5-plugin#114, hetzelfde account; de maintainer vermoedde LLM-werk zonder menselijke controle en sloot hem | ongetoetst gebleven |
| `jazzer-junit` fuzzt niet onder JUnit 6 | **deze werkplaats**, 2026-09-22 | onjuist; het was een verkeerde waarde in `JAZZER_FUZZ` |

De vorm is steeds dezelfde: een echte versie-discrepantie (het gereedschap is
tegen een oudere JUnit gebouwd) plus een echte waarneming (er draaide niets),
en daartussen een oorzaak die niemand heeft nagelopen. De claim klinkt
plausibel, is duur om te toetsen, en past op te veel waarnemingen.

Het onderscheidende feit is telkens hetzelfde en kost één regel code: **draaide
er werkelijk iets?** Niet "was de build groen". Daarom staan de bewakers uit de
tabel hierboven er, en daarom blijven ze staan nu het risico niet is opgetreden.

**En de werkplaats liep er zelf in.** De kop van `inputruimte.init.gradle.kts`
beloofde zo'n bewaker vanaf 2026-09-21; onderaan stond een `println`. Een audit
vond dat op 2026-09-22, en pas toen is hij gebouwd en gefalsifieerd (een run
die alleen projecttests draait wordt nu afgekeurd in plaats van groen gemeld).
Dat is dezelfde fout als de drie in de tabel, op de plek waar hij het meest
kost: in het instrument dat hem bij anderen meet.

**Jazzer ligt wel stil** (gemeten 2026-09-22): laatste release 0.30.0 van
2026-02-24, laatste commit 2026-03-05, nul commits in de laatste 90 dagen, en
acht open PR's van buitenstaanders waarvan de oudste van maart. Geen enkel
issue of PR over JUnit 6 — wat achteraf klopt, want er is niets stuk. Voor de
werkplaats betekent dit: wat hier vastgepind staat, blijft voorlopig staan.

## De vlaggen die de uitkomst bepalen

Dit is het deel dat je bij het lezen van een meting nodig hebt.

### `-ea` (assertions)

| context | staat aan? |
|---|---|
| Gradle-testtaak | ja, standaard; de submodules zetten hem nog eens uitdrukkelijk |
| `run-all-tests-with-CLI` | ja (regel 53) |
| PIT en Descartes | **nee** van zichzelf; sinds 2026-09-22 zet ons init-script hem aan |
| een losse `java -cp …` | nee, tenzij je hem meegeeft |
| de website en de MCP-server | vermoedelijk niet — **niet gemeten** |

De kern bevat 13 `assert`-regels. B-045 is alleen met `-ea` zichtbaar.

### `PARALLEL_COLLECTIONS`

| context | waarde |
|---|---|
| de testklassen van het project | `false` (in een `static`-blok) |
| de evaluator, de MCP-server, de website, een losse run | de standaard, en die is parallel |

Onder de standaard rekent `map` fout (B-015, B-043). De sudoku-voorbeelden
dragen de instructie om de vlag uit te zetten in een commentaarregel.

### `RANDOM_NELUMBO` en `REVERSE_NELUMBO`

Per testklasse gezet, maar de engine leest ze één keer per JVM in een
`static final`. De klasse die het eerst laadt bepaalt de waarde voor alle
andere (B-014). Wie ze voor een run wil zetten gebruikt een
**omgevingsvariabele**: `NelumboTestBase.setProp` geeft die voorrang, en een
`-D` op de Gradle-aanroep bereikt de test-JVM niet.

### Welke tests meedraaien

PIT en Descartes zijn gedraaid met alleen de tests van de kern
(`org.modelingvalue.nelumbo.test.*`), zonder `KnownBugsTest` en
`SudokuExamplesTest`. De modules `cli`, `lsp/server`, `mcp` en `website`
draaiden **niet** mee. Daardoor lijkt code die alleen door die modules getest
wordt ongetest (B-018 groep E, B-036). Dat is een grens van de meting en geen
uitspraak over het project.

## Wat het gereedschap in hun boom achterlaat

Niets, en dat is opzet.

- Alle rapporten gaan naar `build/`, dat het project zelf al negeert.
- De init-scripts wijzigen geen enkel build-script; zonder `-I` is er niets
  van te merken.
- jqwik schreef standaard `.jqwik-database` in de **wortel** van hun repo, en
  hun `.gitignore` noemt dat bestand niet. Het init-script legt dat pad om
  naar `build/`.
- De JUnit-weg van Jazzer doet hetzelfde, en erger: de proef van 2026-09-22
  liet `.cifuzz-corpus/` en een `crash-<hash>`-bestand in de wortel achter,
  beide ongenoemd in hun `.gitignore`. Handmatig opgeruimd. Dat is, naast de
  stuurbare looptijd, een tweede gemeten reden om de eigen driver te
  gebruiken: daar wijzen `--reproducer_path` en `-artifact_prefix` naar
  `build/`.
- `.claude/settings.local.json` staat op `skip-worktree`, zodat de harness het
  niet per ongeluk in een commit meeneemt.
- Uitzondering: `mvgcorrector` draait bij elke build van het project mee en zet
  de LGPL-kop in bronbestanden die hem missen. Wat dat met een Java-bestand
  van ons doet is niet gemeten.

## Wat er niet is

| lens | ontbreekt |
|---|---|
| Diepte | fuzz-doelen voor de parser, de evaluator en de datatypes; er is er nu één, voor de tokenizer |
| Input-ruimte | eigenschappen voor de parser, de evaluator en de datatypes; er is er nu één, voor de tokenizer |
| alle | TypeScript (638 regels), Gradle-Kotlin (965), Lua (117). Alleen shell is met shellcheck aangeraakt. `.nl` is sinds 2026-09-22 wél gemeten, met mutatie in plaats van dekking. |
| Breedte | dekking van `.nl`-regels; JaCoCo meet de interpreter, niet het programma dat erin draait. De diepte-lens voor `.nl` (`nl_mutatie.py`) omzeilt dat: die vraagt niet welke regels geraakt worden maar of de tests een wijziging merken. |
