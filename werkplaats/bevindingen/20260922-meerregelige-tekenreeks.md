# Een tekenreeks over twee regels laat de tokenizer crashen

Aanleiding: de eerste run van de input-ruimte-lens
(`werkplaats/metingen/20260922-inputruimte-jqwik.md`). Alles hieronder is
duiding, tenzij er "gemeten" bij staat.

---

## B-045 — de zelfcontrole van de tokenizer neemt aan dat een token op één regel past

**Status: getoetst** (2026-09-22) — *de eerste fout die een lens uit zichzelf
heeft gevonden in plaats van bevestigd*

**Gemeten.** Met assertions aan crasht
`new Tokenizer(bron, naam).tokenize()` op een tekenreeks die een regeleinde
bevat, met een `StringIndexOutOfBoundsException` uit
`Tokenizer$TokenizerResult.checkToken` (`Tokenizer.java:153`). Zonder `-ea`
gebeurt er niets bijzonders: dezelfde invoer levert gewoon drie tokens.
Kleinste geval: `"`, regeleinde, `"`. Ook een volledig, geldig `.nl`-bestand
met een meerregelige tekenreeks crasht.

**Wat er misgaat.** De controle luidt:

```java
lines[token.line()].substring(token.position(), token.position() + token.text().length())
```

Die uitdrukking zoekt de tekst van het token terug op de regel waar het
begint. Dat werkt zolang een token binnen één regel past. Een tekenreeks met
een regeleinde erin is langer dan de regel waarop hij begint, en dan wijst
`position() + text().length()` voorbij het einde van die regel. Een
blok-commentaar over twee regels gaat wél goed — dat is klaarblijkelijk een
ander tokentype, en de `if` sluit `IN_LINE_COMMENT` uit.

**Is het de controle of de code die fout is?** Dat is de vraag die het project
moet beantwoorden, en beide antwoorden zijn verdedigbaar:

- *De controle.* Meerregelige tekenreeksen zijn bedoeld — de lexer maakt er
  netjes één token van, en `Token` heeft velden `lineEnd`, `lastLine` en
  `positionEnd` die juist voor meerregelige tokens bestaan. Dan is de controle
  simpelweg te naïef geschreven en moet hij over de regels heen kijken.
- *De taal.* Bedoelt Nelumbo geen meerregelige tekenreeksen, dan hoort de
  lexer hem af te wijzen met een diagnostiek, niet met een assertie die
  ontspoort.

In beide gevallen is de uitkomst nu verkeerd: een `StringIndexOutOfBounds` is
geen assertiefout en geen diagnostiek, en zegt de gebruiker niets.

**Wie dit raakt.**

1. **`run-all-tests-with-CLI`** (regel 53) draait met `-ea`. Een `.nl` met een
   meerregelige tekenreeks slaat daar om in een onverklaarbare crash.
2. **De testsuite van het project**: Gradle zet assertions aan voor testtaken,
   en de submodules doen het nog eens uitdrukkelijk. Zou iemand een test
   schrijven met een meerregelige tekenreeks, dan faalt die met dezelfde
   onbegrijpelijke fout in plaats van met een verwachtingsverschil.
3. **De website en de MCP-server** draaien vermoedelijk zonder `-ea` en zijn
   dus niet geraakt — anders dan bij B-042. **Niet gemeten.**

**Verband met eerdere bevindingen.** Drie draden komen hier samen:

- **B-018 groep C** noemde `checkToken` pseudo-getest: je kunt hem in zijn
  geheel weghalen zonder dat een test het merkt. Nu is duidelijk waarom hij
  nooit iets vangt: op het enige soort invoer waar hij iets te zeggen zou
  hebben, ontspoort hij voordat hij een oordeel velt.
- **B-032** stelde dat de positieberekening van een token vrijwel ongetest is:
  9 van de 12 mutanten in `Token.<init>` overleven, waaronder juist de tak die
  onderscheid maakt tussen een token binnen één regel en een token dat over
  regels heen loopt. Dit is dezelfde tak, van de andere kant bekeken.
- **B-019** noemde de zelfcontroles een controle die met de code meedraait in
  plaats van ertegenin. Hier blijkt dat letterlijk.

**Hoe te toetsen wat er hoort te gebeuren.** Voeg aan `tests/stringsTest.nl`
een tekenreeks met een regeleinde toe en draai met `-ea`. Crasht hij, dan is
dit reproduceerbaar binnen het project zelf, zonder enig gereedschap van ons.
Dat is meteen de vorm waarin het voorgelegd kan worden.

**Waarom dit de moeite waard is om voor te leggen.** Het is klein, exact, met
`-ea` in één regel te reproduceren, en het raakt het gereedschap dat het
project zelf gebruikt om zijn bug-repro's te draaien.

---

## Wat deze lens als instrument liet zien

De vorige lenzen wezen plekken aan waar *niet gekeken* werd. Deze vond uit
zichzelf invoer waar de code op breekt: drie tekens, in de vijfde poging,
verkleind in 110 stappen tot het minimum. Dat is precies het verschil dat de
testfilosofie tussen de twee diepte-instrumenten beschrijft — mutatie-analyse
heeft tests nodig om mutanten mee te doden, generatieve tests maken hun eigen
invoer.

Het instrument leidde me ook twee keer een verkeerde kant op, en dat hoort
erbij: de verkleinde invoer reproduceerde niet in mijn losse proef, en ik
zocht een half uur naar gedeelde toestand die er niet was. De oorzaak was dat
Gradle assertions aanzet en mijn losse `java`-aanroep niet. Een verkleind
geval reproduceert alleen onder dezelfde vlaggen.

---

**Hertoets 2026-11-19** (develop 125c2976, CLI met `-ea`, zie
`20261119-hertoets-develop.md`): **B-045 nog actueel** — ook een *geldige*
tekenreeks over twee regels crasht met `StringIndexOutOfBoundsException`
uit `checkToken`; zonder `-ea` antwoordt de query correct. Inmiddels al
geregistreerd upstream als `@KnownBug("multi-line STRING token crashes
checkToken with -ea")` (`bugs/multiline-string-assert.nl`); onze gesloten
tekenreeks is een tweede invoer voor dezelfde bekende bug en behoeft dus
geen nieuwe melding.
