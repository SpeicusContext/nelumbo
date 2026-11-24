# Semantische impact van het onderzoek en de fixes — voor de makers

Deze notitie maakt onderscheid tussen een reproduceerbare crash en de taalkeuze
die nodig is om die crash op te lossen. Voor het enkele typegat bieden we nu
alleen de bug en het onderzoek aan. De eerdere validatie is teruggedraaid. De
aparte fix voor gedeelde variabelen in conditionele expressies blijft behouden.

**Update van 24 november 2026:** upstream-commit `5ddae25e` heeft de
single-hole-NPE veranderd in een typefout. De declaratie wordt nog steeds
geaccepteerd, maar `k` en `3` worden als onverwacht type afgewezen. De
coercievraag blijft dus open. De crashanalyse hieronder is de ontwerp-historie;
ze is geen beschrijving meer van de actuele fout.

## 1. Een enkel typegat: historische crash, geen semantische fix gekozen

Een functoralternatief als `Cell ::= <Integer>` wordt geaccepteerd, maar kan de
parser later met een `NullPointerException` laten stoppen. De exacte repro en
technische oorzaak staan in `20261120-single-hole-functor.md`.

Er zijn twee hoofdroutes onderzocht:

1. **Het enkele typegat bij de declaratie afkeuren.** De proef gaf een vroege,
   duidelijke foutmelding en voorkwam de NPE. Toch is dit geen neutrale crashfix:
   het voegt een nieuwe taalregel toe en keurt ook het door de makers genoemde
   Sudoku-alternatief `Cell ::= ".", <Integer>` af. Daarom is de validatie
   teruggedraaid.
2. **Het enkele typegat als coercie ondersteunen.** Proeven met prefixroutes,
   het samenvoegen van precedences en het overslaan van incomplete overgangen
   gaven geen correcte coercie. Een proef verwijderde de NPE, maar gaf waarden
   van het type `{Cell,Function}` in plaats van `Literal`. Een latere proef
   accepteerde `k` en `3` nog steeds niet correct als `Cell`.

De twee routes beantwoorden dus elk een andere taalvraag. Zonder nadere
semantische specificatie kiezen we er niet één namens de makers. Het verslag
beschrijft alle proeven en de resterende ontwerpvragen. De oorspronkelijke
`@KnownBug`-repro is hersteld; er blijft geen experimentele parserwijziging
achter in deze branch.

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

## 3. Eerdere fixes op semantische impact getoetst

### B-006 — geneste generieke structs: semantisch en goed onderbouwd

Bij `box(box(c))=box(box(red))` werd eerst geen `c=red` gevonden. De fix in
`Functor.java:530-537` gebruikt voor de patroontypen van structs nu
`Type.toLiteralDeep` in plaats van alleen `Type.toLiteral`. Daardoor binden
geneste generieke structs wel op alle niveaus.

Dit verandert inferentieresultaten en is dus geen neutrale crashfix. De keuze is
wel consistent met de bestaande diepe omzetting van het resultaattype op de
volgende regel. Eén niveau en niet-generieke structs blijven onveranderd; de
regressietest dekt ook diepte drie en twee soorten geneste structs. We vinden
geen tegenstrijdigheid met de makersdocumentatie. De algemene reikwijdte van de
diepe omzetting voor alle structs blijft wel een expliciet beoordelingspunt.

### B-045 en de fuzz-crash: geen taalsemantische wijziging

De reparatie in `Tokenizer.checkToken` laat de interne controle over meerdere
regels kijken. Geldige meerregelige teksten werkten zonder assertions al; de fix
verandert geen grammatica of inferentie. Ook blokcommentaar over meerdere regels
wordt door de bestaande grammatica toegestaan.

De fuzz-fix in `Token.java` verandert alleen een resttoken dat eerst `null` als
type kreeg en daardoor crashte. Dat wordt nu een `ERROR`-token en dus een gewone
parsefout. Geldige tokens volgen dezelfde route als voorheen. Voor beide fixes is
geen conflict met de bedoelde taal gevonden.

## 4. Bewijs uit de makersdocumentatie

De makers beschrijven de geblokkeerde Sudoku-DSL in `CLAUDE.md:126` expliciet
met `Cell ::= ".", <Integer>`. Die vorm heeft twee alternatieven: de literal `.`
en een enkel typegat. Onder de verworpen validatie krijgt het typegat een
foutmelding. De bestaande DSL kan dan niet ongewijzigd blijven.

`docs/reference/lang/built-in-tokens.md:74-84` beschrijft een typegat juist als
een patroon dat ook een complexe expressie kan bevatten. Er staat niet dat zo'n
enkel gat als compleet functoralternatief altijd ongeldig is. De bestaande repro
laat twee correcte uitkomsten toe: coercie óf een declaratiefout. Dit laat een
keuze open; het bewijst niet dat beide oplossingen dezelfde taalsemantiek hebben.

`CLAUDE.md:150-151` maakt ook duidelijk waarom een simpele coerceerroute niet
volstaat: `Function` en `Literal` hebben verschillende betekenissen. Een proef die
waarden van het type `{Cell,Function}` gaf in plaats van `Literal` was daarom geen
geldige oplossing.

In `plans.md` staat geen nadere verklaring voor deze specifieke keuze. De
beslissing kan dus niet uit een algemene intentie worden afgeleid. De makers
moeten de concrete coercie- en typeregels specificeren of het enkele typegat
expliciet ongeldig verklaren.

## 5. Geen taalsemantische wijziging in B-053, B-054 en de docs-bundels

De twee eerdere LSP-fixes raken geen parser of inferentie:

- `findClasspath` controleert ook of `parent.getFileName()` null kan zijn;
- de Eclipse-code behandelt verdwenen servercapabilities als “server nog niet
  klaar” en gebruikt de bestaande retry-route.

Deze wijzigingen zijn op zichzelf geen taalwijziging. Ze veranderen alleen hoe de
editor- en classpath-code met een nog niet klaar of geldig pad omgaat.

Het uitsluiten van `transcripts/**` uit de website- en MCP-bundels verandert evenmin
Nelumbo-syntax of -inferentie. Het is bewust een publicatiekeuze voor onze eigen
ontwerp-historie en hoort niet als taalfix bij de makers te worden gepresenteerd.

## Bewijs van 20 november 2026 en resterende onzekerheid

De oorspronkelijke single-hole-crash is na de terugdraaiing opnieuw exact
gereproduceerd. De gerichte regressietests voor conditionelen en de herstelde
known-bug-test zijn groen. Het volledige CLI-harnas telde toen **20 bekende bugs**.
SpotBugs bleef op **302 bevindingen in 13 rapporten**. De volledige JUnit-suite
was **BUILD SUCCESSFUL in 15 min**: **1.312 tests, 0 mislukt, 0 fouten en 23
overgeslagen**.

Een groene testuitslag bewijst het geteste gedrag, niet dat de semantische keuze
van de makers daarmee vaststaat.

## Verificatie na de upstream-sync van 24 november 2026

- Mergecommit `0c97eef5` combineert onze `develop` met upstream `5ddae25e`.
- De single-hole-repro geeft nu typefouten voor `k` en `3`, geen NPE meer.
- De gerichte tests op de nieuwe upstream-fix, onze eerdere fixes en de
  known-bug-suite zijn groen.
- Het volledige CLI-harnas telt nu **19 bekende bugs**; de nieuwe upstream-fix
  voor `type-variable-name-prefix-split` is naar `RegressionTest` verplaatst.
- De volledige JUnit-suite is **BUILD SUCCESSFUL in 14 min 26 s**: **1.331 tests,
  0 mislukt, 0 fouten en 22 overgeslagen**.

## Te beoordelen door de makers

1. Is een enkel typegat ongeldig, of moet Nelumbo het als coercie ondersteunen?
   Bij coercie: wat zijn de regels voor parsevorm, precedence en resultaattype?
2. Is de diepe literalomzetting van alle struct-patroontypen de juiste algemene
   regel, ook buiten de geteste geneste gelijkheden?
3. Is het retroactief hernoemen van eerdere bindings de juiste algemene regel,
   of moet die alleen voor conditionele expressies gelden?
4. Is de correcte `a=0`-falsehood acceptabel als bewijs dat de inferentie nu
   vollediger en niet alleen anders is?

Deze vragen horen bij de beoordeling van de wijzigingen, niet in een voetnoot.
