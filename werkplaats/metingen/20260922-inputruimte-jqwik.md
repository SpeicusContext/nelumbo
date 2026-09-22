# Input-ruimte-lens — eerste run met jqwik

Dit bestand legt vast wat gemeten is, zonder duiding.

## Wat er gedraaid is

| | |
|---|---|
| Datum | 2026-09-22 |
| Commando | `./gradlew -I werkplaats/lenzen/inputruimte.init.gradle.kts :test --tests 'werkplaats.*' --rerun-tasks` |
| Instrument | jqwik 1.9.3, van buitenaf aan het test-classpath toegevoegd; de eigenschappen staan in `werkplaats/lenzen/eigenschappen/` en worden via een extra bronmap meegecompileerd |
| Onderwerp | `org.modelingvalue.nelumbo.syntax.Tokenizer` |
| Code | `develop` `34b11881`; build-scripts van het project ongewijzigd |

Dit is het tweede instrument van de diepte-lens (`meta/testing/philosophy.md`,
dotfiles): mutatie-analyse verandert de code, generatieve tests verzinnen de
invoer.

**Waarom 1.9.3 en niet nieuwer:** `languages/java/toolchain.md` pint jqwik op
`<1.10.0` omdat 1.10.0 een prompt-injection tegen AI-agents bevatte en 1.10.1
die alleen verzachtte. Die pin is hier gevolgd.

## Werkt het instrument

- **jqwik 1.9.3 draait op JUnit 6.1.3.** Dat was vooraf onzeker: jqwik 1.9.3
  is gebouwd tegen JUnit Platform 1.13.1, en het project draait op de
  hernummerde 6.x. Gemeten: vier eigenschappen uitgevoerd, 5000 gegenereerde
  gevallen, geen fout in de engine-koppeling.
- Twee aannames van mijn kant bleken onjuist en zijn gecorrigeerd:
  `Tokenizer.tokenize()` declareert géén `ParseException` (een onbekend teken
  wordt gemeld via het tokentype `NOT_MATCHED`), en een losse proef zonder
  `-ea` reproduceerde de gevonden crash niet.

## Uitkomst

| eigenschap | gevallen | uitkomst |
|---|---|---|
| geen uitzondering op willekeurige tekst | 2000 | geslaagd |
| geen uitzondering op tekens uit `.nl`-bestanden | 5 | **gefaald** |
| de tokens achter elkaar zijn weer de invoer (rondreis) | 1000 | geslaagd |
| de grenzen (leeg, witruimte, unicode, losse aanhalingstekens, open commentaar) | 14 | geslaagd |

### De gevonden fout

jqwik faalde bij de vijfde poging en verkleinde het geval in 110 stappen tot
drie tekens: een aanhalingsteken, een regeleinde, een aanhalingsteken.

```
java.lang.StringIndexOutOfBoundsException: Range [0, 3) out of bounds for length 2
  at org.modelingvalue.nelumbo.syntax.Tokenizer$TokenizerResult.checkToken(Tokenizer.java:153)
```

Los nagemeten, met en zonder assertions:

| invoer | zonder `-ea` | met `-ea` |
|---|---|---|
| `"` regeleinde `"` | 3 tokens | **crash** |
| `"a` regeleinde `b"` | 3 tokens | **crash** |
| `"a"` | 3 tokens | 3 tokens |
| `"` regeleinde (niet afgesloten) | 4 tokens | 4 tokens |
| blok-commentaar over twee regels | 3 tokens | 3 tokens |
| een compleet `.nl`-bestand met een meerregelige tekenreeks | ok | **crash** |

De regel die crasht, `Tokenizer.java:149-155`:

```java
private void checkToken(Token token, String[] lines) {
    assert (token.fileName().equals(fileName));
    assert (input.substring(token.index(), token.indexEnd()).equals(token.text()));
    if (token.type() != TokenType.IN_LINE_COMMENT) {
        assert (lines[token.line()].substring(token.position(), token.position() + token.text().length())
                .equals(token.text()));
    }
}
```

`run-all-tests-with-CLI` regel 53 draait met `-ea`.

## Grenzen van deze meting

- Eén onderwerp: de tokenizer. De parser, de evaluator en de datatypes hebben
  nog geen eigenschappen.
- 5000 gegenereerde gevallen in één run. jqwik genereert willekeurig; een
  volgende run kan andere gevallen vinden of dit geval missen. Het zaad staat
  in de uitvoer.
- De rondreis-eigenschap slaat invoer over waarop de tokenizer een uitzondering
  geeft.
- Alleen met assertions aan is de fout zichtbaar; zonder `-ea` tokeniseert
  dezelfde invoer zonder klacht.
- **Deze meting is gedaan vóór de bewaker bestond.** Het init-script beloofde
  er een in zijn kop, maar onderaan stond een `println`; een audit vond dat op
  2026-09-22 en pas toen is hij gebouwd en gefalsifieerd. Voor déze uitslag
  maakt dat niets uit — de aantallen (vier eigenschappen, 5000 gevallen, één
  gevonden fout) zijn uit de uitvoer gelezen en niet uit een groene status
  afgeleid. Voor een volgende run wel: die wordt afgekeurd als er nul
  eigenschappen draaien.
