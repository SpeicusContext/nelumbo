# B-057 — een enkel typegat als functoralternatief veroorzaakt een parser-NPE

**Status: getoetst en opgelost.**

## De fout

`src/main/resources/org/modelingvalue/nelumbo/bugs/single-hole-functor-parser-npe.nl`
bevatte onder meer:

```nl
Cell :: Object
Cell ::= blank, <Integer>
Integer ::= num(<Cell>)

1+1=v ? [(v=2)][..]
num(blank)=v ? [(v=0)][..]
num(3)=v ? [(v=3)][..]
```

De declaratie werd geaccepteerd. Daarna crashte de CLI met:

```text
NullPointerException: this.leftPrecedence is null
  at org.modelingvalue.nelumbo.syntax.PatternResult.leftPrecedence
  at org.modelingvalue.nelumbo.syntax.Parser.preParse
```

De fout ontstond al tijdens een regel die `num(blank)` gebruikte, dus niet pas bij
de laatste query.

## Oorzaak

Een alternatief dat alleen uit een typegat bestaat, heeft geen tokenprefix.
Daardoor heeft het geen complete prefixroute. Het alternatief krijgt wel een
postfixroute, maar die kan zonder geldige precedence eindigen.

De merge van parsestates kan dan `leftPrecedence == null` opleveren.
`Parser.preParse` gebruikt die waarde daarna als een gewoon getal. Zo ontstaat de
NPE in plaats van een parsefout.

## Gekozen oplossing

Een alternatief dat alleen uit een typegat bestaat is ongeldig en krijgt nu bij
de declaratie deze foutmelding:

```text
A functor alternative cannot be only a type hole; add a token or another pattern
```

De controle staat in
`src/main/java/org/modelingvalue/nelumbo/lang/Functor.java` in `createFunctor`.
Het ongeldige alternatief wordt niet geregistreerd. Andere alternatieven van
dezelfde functor blijven behouden.

## Waarom geen nieuwe coerceerroute?

Een enkel typegat kán geen zelfstandige route vormen zoals een operator die wel
uit meerdere delen bestaat. Toevoegen van een nieuwe route veranderde niet alleen
de crash in een ander gedrag, maar gaf ook verkeerde waardetypes. In een proef
werd `2` een `{Cell,Function}` in plaats van een `Literal`.

Ook het zomaar kiezen van een standaardprecedence is geen oplossing: daarmee kan
een ambigu patroon er geldig uitzien terwijl de parse onvolledig is. De repro liet
een declaratiefout als een van de twee correcte uitkomsten toe. Die is hier de
kleine en controleerbare oplossing.

## Regressietest

De repro is verplaatst van `bugs/` naar `tests/`. Het bestand heeft nu bewust
alleen de ongeldige declaratie, zodat het CLI-harnas de fout als verwachte fout
kan beoordelen.

`RegressionTest.singleHoleFunctorDiagnostic` controleert dat de uitvoer de
specifieke melding `only a type hole` bevat. De oude `@KnownBug`-methode is uit
`KnownBugsTest` verwijderd. De test gebruikt try-with-resources voor het
resourcebestand en voegt daardoor zelf geen SpotBugs-waarschuwingen toe.

Een tweede evaluatie in dezelfde test bewijst dat de geldige `blank`-route na
de afgekeurde declaratie nog steeds `1+1=2` en `num(blank)=0` oplevert. Zo blijft
niet alleen de crash weg, maar blijft ook het geldige alternatief werken.

## Integratie met transcriptarchieven

De eerste volledige JUnit-suite faalde niet op de parserfix, maar op twee
website-tests. De nieuwe transcriptarchieven in `docs/transcripts/` werden als
gewone documentatie gebundeld en op interne links en codeblokken gecontroleerd.

Dat is niet de bedoeling: transcripten zijn ontwerp-historie, geen publieke
website- of MCP-documentatie. `website/build.gradle.kts` en
`mcp/build.gradle.kts` sluiten `transcripts/**` daarom nu uit. De archieven
blijven gewoon in de repository. `DocsSiteTest` en `DocIndexTest` bewaken dat
ze niet in de publieke indexen komen. De gerichte tests op beide modules zijn
groen.

## Verificatie

- De volledige JUnit-suite is **BUILD SUCCESSFUL in 12 min 17 s**: 1.312 tests,
  0 mislukt, 0 fouten en 23 overgeslagen.
- De gerichte regressietest is groen.
- Het volledige CLI-harnas daalt van 21 naar **20 bekende bugs**.
- SpotBugs blijft op **302 bevindingen in 13 rapporten**, zonder extra
  resource- of null-waarschuwingen van deze wijziging.
- De tijdelijke diagnose-instrumentatie en de verworpen parse-experimenten zijn
  niet in de fix achtergebleven.
