# B-057 — een enkel typegat als functoralternatief: van parser-NPE naar typefout

**Huidige status: upstream heeft de NPE veranderd in een typefout. De semantische
keuze blijft open.** Onze eerdere validatie was al teruggedraaid. De repro staat
nog steeds bij de bekende bugs.

## Update van 24 november 2026

Upstream-commit `5ddae25e` verandert de parsecontexten. Op die versie crasht de
oorspronkelijke repro niet meer. De actuele CLI-uitvoer is:

```text
Node k of unexpected type {Integer,Variable}, expected Cell or {Cell,Literal}
Node 3 of unexpected type {Integer,Literal}, expected Cell or {Cell,Literal}
```

Er is dus geen parsercrash meer, maar de coercie werkt nog niet. Ook is niet
bewezen dat afkeuren de bedoelde taalkeuze is. Het onderzoek naar de twee
oplossingsroutes blijft daardoor relevant, maar een bugmelding moet nu over de
typefout gaan en niet meer beweren dat de huidige upstream een NPE heeft.

De verificatie op de gesynchroniseerde code is volledig groen: **1.331 JUnit-tests,
0 mislukt, 0 fouten en 22 overgeslagen**. Het CLI-harnas telt **19 bekende bugs**;
deze single-hole-repro blijft daarvan onderdeel.

De rest van dit verslag is de ontwerp-historie van de oorspronkelijke crash en
van onze proeven op 20 november 2026.

## Oorspronkelijke melding van 20 november 2026

Een functoralternatief dat alleen uit een typegat bestaat, wordt bij de declaratie
geaccepteerd. Een latere expressie laat de parser crashen met een
`NullPointerException`. Dat is geen nette parsefout.

De repro staat in:

```text
src/main/resources/org/modelingvalue/nelumbo/bugs/single-hole-functor-parser-npe.nl
```

De kern is:

```nl
import nelumbo.integers

Cell    :: Object
Cell    ::= blank, <Integer>
Integer ::= num(<Cell>)
Integer k, v

num(blank)=v <=> v=0
num(k)=v     <=> v=k

1+1=v        ? [(v=2)][..]
num(blank)=v ? [(v=0)][..]
num(3)=v     ? [(v=3)][..]
```

## Feitelijk resultaat

Na het terugdraaien van de validatie is de crash opnieuw deterministisch
vastgelegd:

```text
Caused by: java.lang.NullPointerException:
Cannot invoke "java.lang.Integer.intValue()" because "this.leftPrecedence" is null
  at org.modelingvalue.nelumbo.syntax.PatternResult.leftPrecedence(PatternResult.java:104)
  at org.modelingvalue.nelumbo.syntax.Parser.preParse(Parser.java:157)
```

De fout ontstaat al tijdens een regel die `num(blank)` gebruikt. De crash zit dus
in de parser en niet alleen in de verwachting van de laatste query.

## Technische oorzaak

Het alternatief `<Integer>` heeft geen tokenprefix. In de huidige
implementatie heeft het daardoor geen complete prefixroute. Er is wel een
postfixroute, maar die kan zonder geldige precedence eindigen.

Bij het samenvoegen van parsestates kan `leftPrecedence == null` ontstaan.
`PatternResult.leftPrecedence()` geeft een `int` terug. Java moet de ontbrekende
`Integer` dus naar een gewoon getal omzetten. Dat kan niet en veroorzaakt de NPE
in `Parser.preParse`.

Een null-controle kan de uitzondering verbergen, maar beslist niet welke parse en
welk resultaat daarna correct zijn.

## Wat de bestaande specificatie wel en niet zegt

De bron laat twee mogelijke bedoelingen zien:

- De oorspronkelijke repro accepteert als correcte uitkomst een werkende coercie
  **of**, als een enkel typegat ongeldig is, een foutmelding bij de declaratie.
- `docs/reference/lang/built-in-tokens.md:74-84` beschrijft typegaten die ook
  complexe expressies kunnen bevatten. Er staat niet expliciet dat een enkel
  typegat als compleet functoralternatief verboden is.
- `CLAUDE.md:126` gebruikt `Cell ::= ".", <Integer>` in de geplande Sudoku-DSL.
  Een algemeen verbod op het enkele typegat keurt ook dit alternatief af.
- `CLAUDE.md:150-151` maakt onderscheid tussen `Function` en `Literal`. Een
  technische omzetting die dit onderscheid verandert, is daarom geen neutrale
  crashfix.

Hiermee is de crash duidelijk, maar de bedoelde taalkeuze niet volledig
vastgelegd. Die keuze kunnen we niet uit alleen een groene test afleiden.

## Oplossingsroute 1 — het enkele typegat bij de declaratie afkeuren

### Wat is geprobeerd

In `Functor.createFunctor` werd een alternatief dat alleen uit een
`NodeTypePattern` bestond niet geregistreerd. De declaratie kreeg deze melding:

```text
A functor alternative cannot be only a type hole; add a token or another pattern
```

Een regressietest controleerde de melding en controleerde ook dat het geldige
alternatief `blank` daarna nog werkte.

### Resultaat

Deze route voorkomt de NPE en geeft een begrijpelijke fout op een vaste plek.
De technische uitvoering is daarmee controleerbaar.

### Waarom deze route is teruggedraaid

Dit is geen bewezen juiste oplossing, maar een nieuwe taalregel. Een vorm die
eerst werd geaccepteerd, wordt nu verboden. Ook het door de makers genoemde
Sudoku-alternatief `<Integer>` wordt afgewezen.

De bestaande specificatie zegt onvoldoende duidelijk dat dit verbod de bedoeling
is. Daarom blijft de crash gemeld, maar wordt deze validatie niet als fix
aangeboden.

## Oplossingsroute 2 — het enkele typegat door de parser laten ondersteunen

Hier betekent coercie: een waarde van bijvoorbeeld `Integer` als een `Cell`
gebruiken, volgens de declaratie `Cell ::= <Integer>`.

### Wat is geprobeerd

Binnen deze route zijn meerdere kleine proeven gedaan:

1. **De bestaande postfixstart ook als prefixroute aanbieden.** De incomplete
   postfixroute bleef actief en dezelfde NPE bleef mogelijk.
2. **Alleen een complete prefixroute voor het enkele typegat maken.** Dit gaf
   nog geen correcte coercie. De parser kon een incomplete overgang als geldig
   resultaat aanbieden.
3. **Bij het samenvoegen van parsestates een ontbrekende precedence als neutraal
   behandelen.** Twee verschillende bekende precedences bleven daarbij ambigu.
   De NPE verdween, maar waarden kregen het type `{Cell,Function}` in plaats van
   `Literal`. Dit verandert de betekenis en is geen geldige fix.
4. **Een overgang zonder precedence overslaan en opnieuw een prefixroute
   aanbieden.** De NPE verdween opnieuw, maar de coercie werd niet correct
   gekozen. In de proef werden `k` en `3` niet als een geldige `Cell` geaccepteerd.

Een standaardprecedence verzinnen is geen afzonderlijke oplossing. Daarmee kan de
NPE verdwijnen terwijl de parse nog steeds incompleet of ambigu is.

### Waarom deze route geen fix heeft opgeleverd

Sommige proeven nemen de crash weg, maar geen enkele bewijst de bedoelde
coercie. Voor een echte oplossing moet eerst duidelijk zijn:

- of het enkele typegat prefix, postfix of beide mag vormen;
- welke precedence die route heeft;
- wanneer het resultaat `Function`, `Literal` of een ander type moet zijn;
- hoe literale waarden en variabelen als `Cell` moeten worden gebonden.

Zonder die semantische specificatie zou een volgende codewijziging opnieuw een
taalkeuze gokken. De experimentele parserwijzigingen zijn daarom verwijderd.

## Besluit voor de makers

Er zijn inderdaad **twee hoofdroutes**:

1. **Declaratiefout:** een enkel typegat is ongeldig. Dan is validatie een
   passende oplossing, maar moeten de makers ook het Sudoku-ontwerp aanpassen.
2. **Werkende coercie:** een enkel typegat is geldig. Dan is een ontwerp voor de
   parser- en typesemantiek nodig; alleen de NPE afvangen is niet voldoende.

We bieden nu geen van beide routes als definitieve fix aan. De repro en de
`@KnownBug`-registratie blijven behouden. Zo blijft de echte parsercrash zichtbaar
zonder onbewezen taalgedrag in Nelumbo toe te voegen.

## Verificatie van de terugdraaiing

- De oorspronkelijke CLI-repro geeft opnieuw de exacte NPE hierboven.
- De validatie in `Functor.createFunctor` en zijn regressietest zijn verwijderd.
- De volledige repro en `@KnownBug`-methode zijn hersteld.
- SpotBugs blijft op **302 bevindingen in 13 rapporten**, zonder extra
  waarschuwingen door deze terugdraaiing.
- Het volledige CLI-harnas telt weer **20 bekende bugs**, inclusief deze crash.
- De volledige JUnit-suite is **BUILD SUCCESSFUL in 15 min**: **1.312 tests,
  0 mislukt, 0 fouten en 23 overgeslagen**.
