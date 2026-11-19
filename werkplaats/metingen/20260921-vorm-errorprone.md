# Vorm-lens — Error Prone over alle Java-modules

Dit bestand legt vast wat gemeten is, zonder duiding.

## Wat er gedraaid is

| | |
|---|---|
| Datum | 2026-09-21, 23:38:54 – 23:39:21 (+02:00) |
| Commando | `./gradlew -I werkplaats/lenzen/vorm-errorprone.init.gradle.kts compileJava compileTestJava --continue --console=plain`, daarna `python3 werkplaats/lenzen/errorprone_telling.py <log>` |
| Versies | gradle-errorprone-plugin 5.1.1, error_prone_core 2.50.0; Gradle 9.7.1, Temurin 21.0.12.1+1 |
| Instellingen | de standaardcontroles van Error Prone; `allErrorsAsWarnings` aan; `-Xmaxwarns 100000`; hoofd- én testcode |
| Code | gelijk aan `develop` `34b11881`; build-scripts van het project ongewijzigd |

## Werkt het instrument

- Gradle exit-status 0, `BUILD SUCCESSFUL in 27s`.
- Alle twaalf compileertaken met broncode zijn werkelijk uitgevoerd (geen
  `UP-TO-DATE`); de testcompilatie van `eclipse` en `intellij` meldde
  `NO-SOURCE`.
- Het project compileert met Error Prone erbij zonder fouten.
- Gewone javac-waarschuwingen (geen Error Prone) in het log: 0.
- `git status` na afloop: alleen nog niet gecommitte bestanden van de werkplaats.

## Uitkomst

178 bevindingen in 70 bestanden, 35 verschillende controles. Een bevinding op
dezelfde plek die twee keer in het log staat is één keer geteld.

### Per module

| aantal | module | soort |
|---|---|---|
| 104 | kern | hoofdcode |
| 41 | `lsp/server` | hoofdcode |
| 9 | `cli` | hoofdcode |
| 7 | `mcp` | hoofdcode |
| 5 | `mcp` | testcode |
| 3 | `website` | hoofdcode |
| 3 | kern | testcode |
| 3 | `lsp/server` | testcode |
| 2 | `lsp/plugins/intellij` | hoofdcode |
| 1 | `lsp/plugins/eclipse` | hoofdcode |

### Per controle

| aantal | controle | één vindplaats |
|---|---|---|
| 27 | `ReferenceEquality` | `Node.java:490` |
| 18 | `StringCaseLocaleUsage` | `tools/NelumboEditor.java:648` |
| 14 | `StreamToString` | `lang/Functor.java:283` |
| 11 | `EffectivelyPrivate` | `KnowledgeBase.java:88` |
| 10 | `EnumOrdinal` | `tools/NelumboEditor.java:373` |
| 9 | `JdkObsolete` | `lang/Functor.java:295` |
| 9 | `StringSplitter` | `tools/WindowManager.java:236` |
| 8 | `UnnecessaryBreakInSwitch` | `Node.java:640` |
| 8 | `FutureReturnValueIgnored` | `lsp/QueryResultCache.java:120` |
| 6 | `ProtectedMembersInFinalClass` | `lang/Type.java:185` |
| 6 | `UnusedVariable` | `syntax/ParseState.java:736` |
| 5 | `BooleanLiteral` | `test/NelumboEvaluatorTest.java:50` |
| 4 | `PatternMatchingInstanceof` | `Node.java:112` |
| 4 | `UnnecessaryParentheses` | `syntax/Tokenizer.java:150` |
| 4 | `SystemConsoleNull` | `cli/NelumboCli.java:95` |
| 3 | `EqualsGetClass` | `Node.java:153` |
| 3 | `NonApiType` | `tools/EditorWindow.java:1268` |
| 3 | `AssignmentExpression` | `tools/TreeViewerDialog.java:110` |
| 3 | `StatementSwitchToExpressionSwitch` | `cli/NelumboCli.java:109` |
| 3 | `EmptyCatch` | `lsp/Main.java:106` |
| 2 | `TypeParameterUnusedInFormals` | `Node.java:314` |
| 2 | `BadInstanceof` | `logic/Predicate.java:423` |
| 2 | `DefaultCharset` | `syntax/Parser.java:46` |
| 2 | `MissingSummary` | `mcp/ExampleCatalog.java:87` |
| 2 | `UnrecognisedJavadocTag` | `lsp/documentService/DocumentFormattingService.java:257` |
| 1 | `OperatorPrecedence` | `syntax/Token.java:281` |
| 1 | `ExposedPrivateType` | `syntax/Token.java:342` |
| 1 | `ComplexBooleanConstant` | `syntax/ParserResult.java:98` |
| 1 | `WaitNotInLoop` | `tools/EditorWindow.java:1123` |
| 1 | `JavaPeriodGetDays` | `datetime/GreaterThan.java:72` |
| 1 | `JavaDurationGetSecondsToToSeconds` | `datetime/GreaterThan.java:73` |
| 1 | `ClosingStandardOutputStreams` | `cli/NelumboCli.java:277` |
| 1 | `ArrayRecordComponent` | `lsp/LspTokenMapping.java:56` |
| 1 | `AnnotateFormatMethod` | `lsp/U.java:454` |
| 1 | `ImmutableEnumChecker` | `lsp/CommandType.java:32` |

De vier plekken van `SystemConsoleNull`, met `rg 'System\.console\(\)'`
bevestigd: `cli/NelumboCli.java:95` en `:275`, `server/ServerGui.java:54`,
`mcp/Main.java:116`.

## Grenzen van deze meting

- Eén run, met de standaardcontroles. Error Prone kent er meer die standaard
  uit staan.
- Een bevinding is een patroon dat Error Prone herkent, geen vastgestelde fout.
- Error Prone schrijft geen rapportbestand; de telling komt uit het Gradle-log
  en hangt af van de herkenning van regels van de vorm
  `pad.java:regel: warning: [Controle] tekst`.
- Alleen Java. `.nl`, TypeScript, Lua en shell vallen erbuiten.
- Het log staat onder `build/` en is niet bewaard in versiebeheer.
