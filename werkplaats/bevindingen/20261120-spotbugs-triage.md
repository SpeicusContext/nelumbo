# SpotBugs-triage — 2026-11-20

Aanleiding: de herhaalde vorm-meting bevat 302 waarschuwingen. Dit bestand
duidt de 41 eerst gekozen waarschuwingen plus één extra controle van
`AppIcon`. De triage ging uit van `2dc4ecef` en de meetrapporten van
`f4127db8`. De eindcontrole is gedaan na de merge met upstream tot
`8e492e1e`.

De 41 zijn: 2 waarschuwingen met prioriteit 1, 12 in `MT_CORRECTNESS`, 20 van
`NP_NULL_ON_SOME_PATH_FROM_RETURN_VALUE` en 7 van
`EQ_DOESNT_OVERRIDE_EQUALS`. De extra beoordeling is
`USO_UNSAFE_STATIC_METHOD_SYNCHRONIZATION` in `AppIcon`.

Na de eerste triage zijn B-053 en B-054 opgelost. B-055 en B-056 zijn als
ontwerpbeperking vastgelegd. Er zijn geen uitsluitfilters toegevoegd.

## Uitkomst in het kort

De eerste beoordeling van de 42 gevallen was:

| duiding | aantal | vervolg |
|---|---:|---|
| concrete foutregel | 1 | B-053 opgelost |
| verdacht | 4 | B-054 opgelost; B-055 en B-056 zijn beperkingen |
| bewust ontwerp of acceptabel | 19 | geen fix |
| vals alarm | 18 | geen fix |
| **totaal** | **42** | |

Een hoge prioriteit van SpotBugs bleek geen hoge echte prioriteit te hebben.
`NP_GUARANTEED_DEREF` in debugcode is een vals alarm; de niet-short-circuit
`&` in `SequencePattern` is alleen een stijlpunt.

## B-053 — `findClasspath` miste een null-controle bij een rootpad

**Status: getoetst en opgelost.**

In `lsp/server/src/main/java/org/modelingvalue/nelumbo/lsp/U.java:146-153`
controleerde de lus wel `parent != null`, maar niet
`parent.getFileName() != null`. Voor filesystem-root `/` is de parent zelf
niet-null, maar de bestandsnaam is null. Regel 150 riep dan `toString()` op
null aan.

De repro draaide in een `bwrap`-namespace met een minimale root en alleen het
speciale pad `/java/main`. De echte VM-root werd niet veranderd.

```text
voor de fix: NullPointerException bij Path.getFileName().toString() op U.java:150
na de fix:  no exception
```

De nieuwe `hasFileName`-helper controleert beide nulls. De JUnit-test
`UFindClasspathTest` dekt null, root en een gewoon pad. De gerichte test en de
bouw van de shaded LSP-server-jar waren groen; daarna slaagde ook dezelfde
`bwrap`-repro.

## B-054 — Eclipse kon servercapabilities tussen twee lezingen verliezen

**Status: getoetst en opgelost.**

In
`lsp/plugins/eclipse/src/main/java/org/modelingvalue/nelumbo/lsp/eclipse/NelumboSemanticDamagerRepairer.java:138-154`
selecteerde een filter een server met semantic-token-capabilities. De code
vroeg die capabilities daarna opnieuw op bij de wrapper. LSP4E kan die waarde
null laten zijn, onder meer bij een mislukte initialisatie of herstart. Dit is
ook in de meegeleverde LSP4E-bytecode gecontroleerd.

De code leest de capabilities nu één keer en geeft ze aan
`semanticTokensProvider`. Null betekent nu “nog geen geschikte server”, zodat
de bestaande retry-route kan doorgaan in plaats van de future af te breken.

De nieuwe Eclipse-testopset gebruikt dezelfde JUnit-versie als de andere
modules. Twee tests zijn groen: null-capabilities en een echte provider. Een
volledige IDE-stop/herstart is niet uitgevoerd.

## SpotBugs na de fixes en de upstream-merge

Voor de merge daalde het totaal door de fixes van 302 naar 300. De volledige
`lensVormSpotbugs`-run op de geïntegreerde code was opnieuw **BUILD
SUCCESSFUL**. Het totaal is nu **302 bevindingen in 13 rapporten**: upstream
voegt twee nieuwe `EI_EXPOSE_REP`-waarschuwingen toe.
`NP_NULL_ON_SOME_PATH_FROM_RETURN_VALUE` blijft verlaagd van 20 naar 18. De
nieuwe Eclipse-test gaf een extra, leeg testrapport; de classpath-test
introduceerde geen nieuwe waarschuwingen.

## B-055 — twee settingspaden veronderstellen een parent

**Status: getoetst als ontwerpbeperking; geen fix.**

- `lsp/server/src/main/java/org/modelingvalue/nelumbo/lsp/Workspace.java:61`
- `lsp/server/src/main/java/org/modelingvalue/nelumbo/lsp/NlWorkspaceService.java:70`

Beide regels doen `U.getLocation(Main.class).getParent().resolve(...)`. Als
de code direct vanuit de filesystem-root geladen wordt, is de parent null.

De gedocumenteerde plugin- en shaded-jar-indelingen hebben altijd een
bovenliggende map. Er is geen ondersteunde root-deployment gevonden. Daarom
is geen nieuw settingspad of rootgedrag verzonnen. Als zo'n deployment later
een eis wordt, moet eerst de gewenste settingslocatie worden vastgelegd en
getest.

## B-056 — gelijke `Type`-objecten kunnen zich verschillend gedragen

**Status: het gedragsverschil is getoetst; de productie-impact is niet
aangetoond. Dit blijft een ontwerpbeperking, geen fix.**

Een tijdelijke JUnit-test in een aparte worktree construeerde:

- `derived = Type.REPETITION.setArguments(List.of(Type.OBJECT))`;
- `direct = new Type(List.of(), "Repetition", Set.of(Type.OBJECT),
  Type.DEFAULT_GROUP, List.of(Type.OBJECT))`.

De test draaide groen op Java 21, zowel vóór als na de upstream-merge, en
bevestigde:

```text
derived.equals(direct) en direct.equals(derived)  -> true
derived.hashCode() == direct.hashCode()           -> true
derived.original()                                -> Type.REPETITION
direct.original()                                 -> direct
derived.nonRepetition()                           -> Type.OBJECT
direct.nonRepetition()                            -> direct
```

De oorzaak staat in
`src/main/java/org/modelingvalue/nelumbo/lang/Type.java:118-133` en
`src/main/java/org/modelingvalue/nelumbo/lang/Type.java:504-505`. `original`
doet niet mee aan `Node.equals`, maar stuurt `nonRepetition()` wel.

Alle herhalingstypes in de repository gaan via `toRepetition()` en
`setArguments()`; daarbij blijft `original == Type.REPETITION` behouden. De
directe vijfargument-constructor wordt gebruikt voor generieke declaraties,
waar `original == this` juist bedoeld is. Een productieroute die een direct,
concreet `Repetition<Object>` zoals in de test maakt, is niet gevonden.

Dit schendt niet het Java-contract van `equals` of `hashCode`. Alleen
handmatige Java-constructie toont het semantische verschil. Daarom blijft
`equals` ongewijzigd. `original` eraan toevoegen zou canonieke types kunnen
veranderen en is geen verantwoorde fix zonder productierepro.

## Volledige beoordeling: null (21)

| plek | duiding | bewijs in het kort |
|---|---|---|
| `TutorialTest.java:83` | vals alarm | pad komt uit de vaste tutorialresources en heeft een bestandsnaam |
| `TutorialTest.java:98` | vals alarm | suffixfilter en resourcepad geven een bestandsnaam |
| `TutorialTest.java:115` | vals alarm | `Files.walk` start niet op een filesystem-root |
| `TutorialTest.java:124` | vals alarm | alle aanroepers geven geneste tutorialpaden met parent |
| `NelumboPreferences.java:64` | vals alarm | vaste parent `nelumbo-lsp` onder `user.home` |
| `NelumboSemanticDamagerRepairer.java:139` | **opgelost: B-054** | capabilities worden opnieuw opgehaald na de filter |
| `SettingConfigurable.java:90` | vals alarm | state wordt direct en via `loadState(@NotNull ...)` gezet |
| `BundledFileCache.java:61` | vals alarm | containment onder een tijdelijke root garandeert een parent |
| `NlWorkspaceService.java:70` | **beperking: B-055** | alleen root-`CodeSource` maakt de parent null |
| `U.DEBUG_NODE:486,495` | vals alarm | `case null` vangt null; typepatronen leveren niet-null nodes |
| `U.findClasspath:133` | vals alarm | direct kind van `File.listFiles()` heeft een naam |
| `U.findClasspath:134` | vals alarm | dezelfde invariant als regel 133 |
| `U.findClasspath:146` | vals alarm | een direct kind heeft een bestandsnaam |
| `U.findClasspath:150` | **opgelost: B-053** | root heeft geen `getFileName()`; parentcontrole alleen was niet genoeg |
| `U.findClassNames:206` | vals alarm | short-circuit voorkomt het rootgeval |
| `Workspace.java:61` | **beperking: B-055** | alleen root-`CodeSource` maakt de parent null |
| `Workspace.java:260` | vals alarm | vaste, geneste Gradle-cachepaden hebben een bestandsnaam |
| `SlideDeck.java:81` | acceptabel | alleen `/` als ongeldig uitvoerbestand geeft een vroege NPE |
| `SolutionStore.java:159` | vals alarm | `Files.list(dir)` levert directe kinderen met een naam |
| `StatsHistory.java:200` | vals alarm | eerdere filter heeft de bestandsnaam al gematcht |
| `StatsHistory.java:184` | vals alarm | direct kind van `Files.list`; I/O-fouten worden afgehandeld |

## Volledige beoordeling: threads en synchronisatie (14)

**Status: getoetst door levenscyclus en publicatie te lezen, niet door een
stresstest.** Geen van deze waarschuwingen verklaart een actuele inferentie-
of testfout. De conclusie geldt alleen zolang configuratie vóór publicatie en
start van de taken blijft.

| plek | duiding | bewijs in het kort |
|---|---|---|
| `KnowledgeBase.setInitialUsageCount:405` | acceptabel | geen externe schrijver; child kopieert vóór workergebruik |
| `KnowledgeBase.setMaxLogicDepth:382` | acceptabel | configuratie gaat vóór inferentietaken |
| `KnowledgeBase.setMaxLogicMemoiz:393` | acceptabel | testsettings gaan vóór executor-submission |
| `KnowledgeBase.setRandomOrder:358` | acceptabel | alleen testconfiguratie vóór inferentie |
| `KnowledgeBase.setReverseOrder:370` | acceptabel | alleen testconfiguratie vóór inferentie |
| `KnowledgeBase.setWorldScopedVariables:442` | acceptabel | REPL zet dit vóór evaluatie; child kopieert daarna |
| `EditorWindow.windowListListener:915` | vals alarm | gesynchroniseerde en andere toegangen lopen op de Swing-EDT |
| `Main.WsEmbedded.server:94-105` | acceptabel | één bootstrapthread in de huidige levenscyclus |
| `Workspace.evalDeadlineMs:97` | acceptabel | alleen constructorwrite vóór publicatie; geen latere write |
| `Workspace.embedded:126` | acceptabel | constructorwrite vóór publicatie via de sessiemap |
| `Workspace.maxParallelQueries:118` | acceptabel | testsettings gaan vóór `Thread.start()` van drivers |
| `SolutionStore.totalBytes:167` | vals alarm | constructor-only write vóór publicatie; later gesynchroniseerd |
| `AppIcon.install:38` | acceptabel | één class-monitor beschermt zowel `loaded` als `icon` |
| `SequencePattern.args:170` | acceptabel/stijl | beide booleanvormen hebben hier dezelfde semantiek |

Voor de KnowledgeBase- en Workspace-setters is de belangrijke randvoorwaarde:
**configure-before-publication**. Live setters tijdens inferentie of meerdere
gelijktijdige serverstarts vragen een nieuwe beoordeling.

## Volledige beoordeling: equals (7)

`Node.equals` gebruikt exacte concrete klasse, `functorOrTypeForEquals()` en
de struct-inhoud. `Node.hashCode` gebruikt dezelfde onderdelen. Zes gemelde
klassen voegen alleen caches of runtimegegevens toe; die veranderen gelijkheid
en hash niet.

| klasse | duiding | toegevoegde velden |
|---|---|---|
| `lang.Functor` | acceptabel | lazy afgeleiden; semantische delen zitten in de struct |
| `lang.Type` | **beperking: B-056** | `original` is geen cache en stuurt `nonRepetition()` |
| `logic.BooleanVariable` | acceptabel | lazy inferentiecache |
| `logic.Lambda` | acceptabel | lazy evaluatiehulpobjecten |
| `logic.NBoolean` | acceptabel | afgeleide resultaatcache |
| `logic.Predicate` | acceptabel | caches voor variabelen en binding |
| `logic.Query` | acceptabel | evaluatie-uitkomst en tijdmeting |

## Tests en CLI na de fixes en de upstream-merge

- `cleanTest test --continue`: **BUILD SUCCESSFUL in 13 min 5 s**. De telling
  omvat **1.301 tests**: 0 mislukt, 0 fouten en 24 overgeslagen. De nieuwe
  upstream-tests en de drie regressietests uit deze triage doen alle mee.
- `./run-all-tests-with-CLI`: **0 opgelost, 21 nog aanwezig**. Upstream heeft
  twee van de 23 eerdere bugrepro's opgelost en uit de known-bug-set verwijderd.
  Onze fixes veroorzaken geen nieuwe afwijking.

## Afgerond vervolg

1. B-053 is veilig gereproduceerd en gericht opgelost.
2. B-054 is met de LSP4E-code en twee unit-tests vastgelegd en opgelost.
3. Voor B-056 is geen ondersteunde productieroute gevonden; het is een
   gedocumenteerde ontwerpbeperking.
4. Voor B-055 is geen root-deploymenteis gevonden; de beperking blijft.
5. Er zijn geen globale suppressies of massale fixes voor de overige 37
   gevallen toegepast.

## Grenzen van deze triage

- Alle 42 gevallen zijn in code beoordeeld. B-053 en B-054 hebben nieuwe
  regressietests; B-056 heeft een tijdelijke semantische test gehad.
- De `Type`-test staat bewust alleen in de tijdelijke worktree
  `~/DevAI/nelumbo-triage`; zij is geen regressietest in `develop`.
- Voor B-054 is geen volledige Eclipse-IDE-stop/herstart uitgevoerd.
- B-055 en B-056 hebben bewust geen productiewijziging gekregen.
