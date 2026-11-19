# Vorm-lens — SpotBugs over alle Java-modules

Dit bestand legt vast wat gemeten is, zonder duiding.

## Wat er gedraaid is

| | |
|---|---|
| Datum | 2026-09-21, 23:36:30 – 23:37:12 (+02:00) |
| Commando | `./gradlew -I werkplaats/lenzen/vorm-spotbugs.init.gradle.kts lensVormSpotbugs --continue --console=plain` |
| Versies | spotbugs-gradle-plugin 6.5.11, spotbugs 4.10.4; Gradle 9.7.1, Temurin 21.0.12.1+1 |
| Instellingen | de standaard van de plugin voor inspanning en betrouwbaarheid; `ignoreFailures` aan; hoofd- én testcode |
| Code | gelijk aan `develop` `34b11881`; build-scripts van het project ongewijzigd |

## Werkt het instrument

- Gradle exit-status 0. Alle twaalf SpotBugs-taken met broncode zijn
  uitgevoerd (de testtaken van `eclipse` en `intellij` meldden `NO-SOURCE`) en
  schreven elk een XML- en een HTML-rapport.
- De analyzer werd opgelost uit de repositories die het project zelf
  declareert; het script voegt er geen toe.
- `git status` na afloop: alleen de nog niet gecommitte scripts van de
  werkplaats.
- **Niet vast te stellen uit de rapporten:** hoeveel klassen er geanalyseerd
  zijn. Het element `FindBugsSummary` geeft in alle twaalf rapporten
  `total_classes="0"` en `total_size="0"`, ook in het rapport met 170
  bevindingen. De bevindingen zelf verwijzen naar bestaande klassen en
  regelnummers.

## Uitkomst

| rapport | bevindingen | hoog (1) | midden (2) | laag (3) |
|---|---|---|---|---|
| kern — hoofdcode | 170 | 0 | 170 | 0 |
| kern — testcode | 0 | 0 | 0 | 0 |
| `lsp/server` — hoofdcode | 46 | 1 | 45 | 0 |
| `lsp/server` — testcode | 0 | 0 | 0 | 0 |
| `lsp/plugins/eclipse` | 11 | 0 | 11 | 0 |
| `cli` — hoofdcode | 4 | 0 | 4 | 0 |
| `cli` — testcode | 2 | 0 | 2 | 0 |
| `lsp/plugins/intellij` | 2 | 0 | 2 | 0 |
| `mcp` — hoofdcode | 1 | 0 | 1 | 0 |
| `mcp` — testcode | 1 | 0 | 1 | 0 |
| `website` — hoofdcode | 1 | 0 | 1 | 0 |
| `website` — testcode | 0 | 0 | 0 | 0 |
| **totaal** | **238** | **1** | **237** | **0** |

### Per categorie

| aantal | categorie (naam van SpotBugs) |
|---|---|
| 167 | `MALICIOUS_CODE` |
| 30 | `BAD_PRACTICE` |
| 25 | `STYLE` |
| 7 | `MT_CORRECTNESS` |
| 4 | `SECURITY` |
| 2 | `EXPERIMENTAL` |
| 2 | `PERFORMANCE` |
| 1 | `CORRECTNESS` |

### Per patroon (de achttien meest voorkomende)

| aantal | patroon | één vindplaats |
|---|---|---|
| 110 | `EI_EXPOSE_REP` | `server.EvalService$Response:73` |
| 50 | `EI_EXPOSE_REP2` | `server.EvalService:86` |
| 12 | `NP_NULL_ON_SOME_PATH_FROM_RETURN_VALUE` | `lsp.eclipse.NelumboPreferences:67` |
| 10 | `SE_BAD_FIELD` | `KnowledgeBase$LogicTask` |
| 7 | `EQ_DOESNT_OVERRIDE_EQUALS` | `lang.Functor` |
| 5 | `MS_PKGPROTECT` | `logic.NBoolean` |
| 4 | `DE_MIGHT_IGNORE` | `tools.DialogBoundsUtil:103` |
| 4 | `VA_FORMAT_STRING_USES_NEWLINE` | `lsp.documentService.DocumentHoverService:69` |
| 3 | `USO_UNSAFE_STATIC_METHOD_SYNCHRONIZATION` | `tools.AppIcon:41` |
| 3 | `CT_CONSTRUCTOR_THROW` | `tools.DialogBoundsUtil:61` |
| 2 | `REC_CATCH_EXCEPTION` | `server.NelumboServer:251` |
| 2 | `OBL_UNSATISFIED_OBLIGATION` | `server.NelumboServerTest:129` |
| 2 | `OS_OPEN_STREAM` | `server.NelumboServerTest:129` |
| 2 | `AT_NONATOMIC_64BIT_PRIMITIVE` | `KnowledgeBase:326` |
| 2 | `AT_STALE_THREAD_WRITE_OF_PRIMITIVE` | `KnowledgeBase:340` |
| 2 | `NP_BOOLEAN_RETURN_NULL` | `logic.NBoolean:58` |
| 2 | `RCN_REDUNDANT_NULLCHECK_OF_NONNULL_VALUE` | `syntax.ParseState:766` |
| 2 | `IS2_INCONSISTENT_SYNC` | `tools.EditorWindow:1247` |

### De bevindingen in `CORRECTNESS`, `MT_CORRECTNESS` en met hoge prioriteit

| categorie | prioriteit | patroon | plek | veld |
|---|---|---|---|---|
| `CORRECTNESS` | 1 | `NP_GUARANTEED_DEREF` | `lsp.U:472` (`DEBUG_NODE`) | — |
| `MT_CORRECTNESS` | 2 | `AT_NONATOMIC_64BIT_PRIMITIVE` | `KnowledgeBase:326` | `deadlineNanos` |
| `MT_CORRECTNESS` | 2 | `AT_STALE_THREAD_WRITE_OF_PRIMITIVE` | `KnowledgeBase:340` | `worldScopedVariables` |
| `MT_CORRECTNESS` | 2 | `AT_NONATOMIC_64BIT_PRIMITIVE` | `lsp.Workspace:98` | `evalDeadlineMs` |
| `MT_CORRECTNESS` | 2 | `AT_STALE_THREAD_WRITE_OF_PRIMITIVE` | `lsp.Workspace:106` | `embedded` |
| `MT_CORRECTNESS` | 2 | `LI_LAZY_INIT_UPDATE_STATIC` | `lsp.Main$WsEmbedded:98` | `server` |
| `MT_CORRECTNESS` | 2 | `IS2_INCONSISTENT_SYNC` | `tools.EditorWindow:1247` | `refreshRequested` |
| `MT_CORRECTNESS` | 2 | `IS2_INCONSISTENT_SYNC` | `tools.EditorWindow:841` | `windowListListener` |

## Grenzen van deze meting

- Eén run, met de standaardinstellingen van SpotBugs. Een hogere inspanning of
  lagere betrouwbaarheidsdrempel geeft meer bevindingen.
- Een bevinding is een patroon dat SpotBugs herkent, geen vastgestelde fout.
- SpotBugs leest Java-bytecode. `.nl`, TypeScript, Lua en shell vallen erbuiten.
- De rapporten staan onder `build/` en zijn niet bewaard in versiebeheer.
