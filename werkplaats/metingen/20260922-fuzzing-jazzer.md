# Fuzz-lens — eerste run met Jazzer

Dit bestand legt vast wat gemeten is, zonder duiding.

## Wat er gedraaid is

| | |
|---|---|
| Datum | 2026-09-22 |
| Commando | `./gradlew -I werkplaats/lenzen/fuzzing.init.gradle.kts lensFuzz -PlensFuzzDuur=45` |
| Instrument | Jazzer 0.30.0, via zijn eigen driver (`com.code_intelligence.jazzer.Jazzer`); de JUnit-weg werkt ook, zie hieronder |
| Doel | `werkplaats/lenzen/fuzzdoelen/TokenizerDoel.java` |
| Vlaggen | `-ea`, `--instrumentation_includes=org.modelingvalue.nelumbo.**` |
| Code | `develop` `34b11881`; build-scripts van het project ongewijzigd |

## Werkt het instrument

**Op dit platform: ja.** De jar van Jazzer 0.30.0 draagt native drivers voor
vijf platformen; `libjazzer_driver.so` voor linux/aarch64 zit erbij (1,7 MB,
gemeten in de jar). Dat was de open vraag.

**Via JUnit: ook ja** — na een rechtzetting.

| poging | `JAZZER_FUZZ` | uitkomst |
|---|---|---|
| 1 | niet gezet | 2 tests op lege invoer, 1,9 s, groen |
| 2 | `60s` als systeemeigenschap én omgevingsvariabele op de taak | 2 tests op lege invoer, 1,5 s, groen |
| 3 | `60s` op de Gradle-aanroep zelf | 2 tests op lege invoer, 1,6 s, groen |
| 4 | **`1`** | de test `Fuzzing...` draait en **vindt de crash** |

De eerste drie zijn juist gedrag en geen fout: `JAZZER_FUZZ` verwacht een
ja/nee-waarde (`true`, `1`, `yes` — nagekeken in de bytecode van
`Utils.permissivelyParseBoolean`). De waarde `60s` leest Jazzer als "nee",
waarna het het corpus afspeelt in plaats van te fuzzen. In poging 4 is met een
`System.getenv` in het fuzz-doel bevestigd dat de vlag aankwam
(`PROEF: JAZZER_FUZZ env=1`).

**Wat hier eerst stond, en waarom dat fout was.** De eerste versie van dit
bestand concludeerde uit de pogingen 1–3 dat `jazzer-junit` op JUnit 6.1.3
stil niets doet, en noemde als oorzaak dat het tegen Jupiter 5.9 gebouwd is.
Die binding is echt, maar zij verklaarde niets: de oorzaak was de waarde die
ik meegaf. Drie gemeten feiten pasten op een verzonnen oorzaak, en de
controle die het meteen had laten zien — draait de vlag wel door tot in de
test-JVM — was niet gedaan.

## Uitkomst

**Crash gevonden**, binnen enkele seconden van de 45 toegestane.

```
java.lang.StringIndexOutOfBoundsException: Range [0, 3) out of bounds for length 2
  at org.modelingvalue.nelumbo.syntax.Tokenizer$TokenizerResult.checkToken(Tokenizer.java:153)
  at org.modelingvalue.nelumbo.syntax.Tokenizer$TokenizerResult.checkAssertions(Tokenizer.java:144)
  at org.modelingvalue.nelumbo.syntax.Tokenizer$TokenizerResult.<init>(Tokenizer.java:102)
  at org.modelingvalue.nelumbo.syntax.Tokenizer.tokenize(Tokenizer.java:62)
```

De bewaarde invoer is 4 bytes: een regeleinde, een aanhalingsteken, een
regeleinde, een aanhalingsteken.

Dit is dezelfde fout als **B-045**, die jqwik dezelfde dag vond met een ander
minimaal geval (aanhalingsteken, regeleinde, aanhalingsteken). Twee
onafhankelijke instrumenten, twee verschillende kortste invoeren, dezelfde
regel.

In een eerdere losse run (Jazzers driver rechtstreeks, 60 s) was het gevonden
geval 11 bytes: `"0` gevolgd door drie regeleindes, `]`, twee verticale tabs,
een regeleinde, `"0`.

## Wat het achterlaat

`build/lenzen/fuzz/` bevat de crashende invoer, een Java-reproducerbestand en
het log. **Gemeten 2026-09-22:** zonder de vlaggen `--reproducer_path` en
`-artifact_prefix` schrijft Jazzer een `Crash_<hash>.java` in de **wortel** van
de repository. Dat is tijdens deze sessie één keer gebeurd en handmatig
opgeruimd; het init-script legt beide paden nu om.

## Grenzen van deze meting

- Eén doel (de tokenizer) en één run van 45 seconden. Een fuzzer vindt meer
  naarmate hij langer draait en naarmate het corpus groeit.
- Het corpus wordt niet bewaard tussen runs; elke run begint leeg.
- Alleen met `-ea` is deze klasse fouten zichtbaar.
- De parser, de evaluator en de datatypes hebben nog geen fuzz-doel.
