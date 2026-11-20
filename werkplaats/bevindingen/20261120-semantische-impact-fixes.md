# Semantische impact van de fixes — voor de makers

Dit is geen neutrale crashfix. De wijzigingen veranderen bewust gedrag op twee
plekken. Deze notitie maakt die keuzes en hun beperkingen expliciet, zodat de
makers ze kunnen beoordelen in plaats van alleen de uitzondering te zien.

## 1. Een enkel typegat wordt bij de declaratie afgewezen

### Wat er verandert

Voorheen werd een functoralternatief als `Cell ::= <Integer>` geaccepteerd en
kon de parser later met een `NullPointerException` stoppen. Nu krijgt de
declaratie direct een foutmelding:

```text
A functor alternative cannot be only a type hole; add a token or another pattern
```

Dit is een semantische verandering: een vorm die eerst werd geaccepteerd, wordt
nu afgewezen. Het is geen onderdrukking van een bestaande foutmelding.

### Waarom deze keuze

De oorspronkelijke repro liet twee uitkomsten toe: een werkende coercie of een
duidelijke declaratiefout. Een nieuwe coerceerroute bleek waarden van het type
`{Cell,Function}` in plaats van `Literal` te geven. Dat is geen correcte fix.
De declaratiefout is kleiner en controleerbaar.

### Wat de makers moeten beslissen

Is een enkel typegat als complete functoralternatief ongeldig, of moet Nelumbo
het juist als coercie ondersteunen? Als de tweede keuze de bedoeling is, is deze
validatie niet de gewenste oplossing. Dan is een afzonderlijk ontwerp voor de
coerciesemantiek nodig in plaats van een extra parsevoorwaarde.

## 2. Gedeelde variabelen krijgen opnieuw één identiteit

### Wat er verandert

Bij een conditionele expressie zoals:

```nl
(a<0 then a else 2)=-1
```

werd een variabele die eerst in de match was gebonden niet bijgewerkt toen een
latere variabelehernoeming plaatsvond. Daardoor kon de inferentie geen geldige
binding maken en ontstond een onmogelijke falsehood en uiteindelijk een NPE.

`Node.getBinding` werkt nu ook de al bestaande bindings in `vars` bij zodra een
nieuwe hernoeming wordt vastgelegd. Daarmee volgt `p1 -> a -> n1` dezelfde
variabele-identiteit.

De oorspronkelijke query levert nu:

```text
[(a=-1)][(a=0),..]
```

De `a=0` is geen nieuwe fout in de fix: bij `a=0` is de conditie onwaar en is
`2=-1` eveneens onwaar. De oude verwachting was dus te beperkt.

### Waarom dit geen parser-hack is

De wijziging zit in de unificatie, niet in de grammatica. Toch is het een echte
semantische verandering: uitkomsten die eerder onbekend of ongeldig waren,
kunnen nu wel een binding opleveren. Daarom is brede verificatie nodig en is
alleen bewijzen dat de NPE weg is niet voldoende.

### Verworpen alternatieven

- Null-resultaten van `getBinding` gewoon filteren. Dat verbergt het symptoom en
  kan geldige inferentie weglaten.
- Precedence standaardiseren zonder de incomplete overgang te bewijzen.
- `consequence` en `condition` in `Rule.infer` achteraf normaliseren. Dat brak
  recursieve regels zoals Fibonacci en is volledig verworpen.
- Alleen `condition` normaliseren. Ook dat bleek de bestaande regelsemantiek te
  veranderen en is geen oplossing.

De uiteindelijke wijziging zit alleen in de matching zelf en laat de
regeluitvoering ongemoeid.

## 3. Geen semantische wijziging in B-053 en B-054

De twee eerdere LSP-fixes raken geen parser of inferentie:

- `findClasspath` controleert ook of `parent.getFileName()` null kan zijn;
- de Eclipse-code behandelt verdwenen servercapabilities als “server nog niet
  klaar” en gebruikt de bestaande retry-route.

Deze wijzigingen zijn op zichzelf geen taalwijziging.

## Bewijs en resterende onzekerheid

De gerichte regressietests voor conditionelen, Fibonacci, evaluator, webserver
en LSP zijn groen. Het volledige CLI-harnas telt op de geïntegreerde branch
**19 bekende bugs**. SpotBugs blijft op **302 bevindingen in 13 rapporten**.

De volledige JUnit-suite op diezelfde integratie is **BUILD SUCCESSFUL in 15 min
15 s**: **1.321 tests, 0 mislukt, 0 fouten en 22 overgeslagen**. Dat is sterk
bewijs voor de bedoelde correctie, maar geen garantie dat alle semantische
bijwerkingen bekend zijn. De tests bewijzen de bedoelde correctie, niet dat de
wijziging geen invloed heeft.

## Te beoordelen door de makers

1. Is de declaratiefout voor een enkel typegat de gewenste taalkeuze?
2. Is het retroactief hernoemen van eerdere bindings de juiste algemene regel,
   of moet die alleen voor conditionele expressies gelden?
3. Is de correcte `a=0`-falsehood acceptabel als bewijs dat de inferentie nu
   vollediger en niet alleen anders is?

Deze vragen horen bij de beoordeling van de wijzigingen, niet in een voetnoot.
