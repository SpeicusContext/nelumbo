# De tokenizer-reparatie en de set-vraag (19 november 2026)

Dit bestand legt twee dingen uit in gewone taal: de reparatie van de
tokenizer (B-045) en waarom de set-kwestie géén fout is. Het sluit aan bij
`20261119-query-lijm.md`.

## B-045 is nu gerepareerd

**Wat was er aan de hand?** In Nelumbo mag een tekst over twee regels
lopen, zoals:

```
a = "eerste regel
tweede regel" ?
```

Dat werkte alleen als de interne zelfcontrole (de "assertions") uit stond.
Met die controle aan — en juist dáár draait het project zijn eigen tests
mee — kreeg je een vage crash in plaats van een antwoord.

**Waarom ging het mis?** De tokenizer (dat is het onderdeel dat de tekst in
kleine stukjes knipt) heeft een ingebouwde controle. Die kijkt of elk stukje
tekst terug te vinden is op de regel waar het begint. Dat gaat goed zolang
een stukje op één regel past. Een tekst over twee regels past niet op zijn
beginregel. De controle keek daarom voorbij het einde van de regel en de
controle zélf stortte in — niet de tekst van de gebruiker.

**Wat is de reparatie?** De controle kijkt nu over de regels heen: hij plakt
de regels van het stukje aan elkaar en kijkt of de tekst daar klopt. Eén
regel of tien regels, dat maakt nu niets meer uit. De wijziging is vier
regels in `Tokenizer.java`, met uitleg erbij in de code.

**Hoe weten we dat het werkt?** Twee proeven, precies zoals het project ze
graag heeft:

- Een *goede* tekst over twee regels geeft nu gewoon een antwoord
  (`tests/multiline-string-spanning-lines.nl`).
- Een *kapotte* tekst (aanhalingsteken vergeten) geeft nu een nette
  foutmelding in plaats van een crash (`tests/multiline-string-assert.nl`).

Beide zijn vastgelegd als regressietest: als de fout ooit terugkomt, gaat de
testsuite rood. De hele suite van 894 tests blijft groen, en de fuzzer (een
programma dat willekeurige invoer probeert) vond deze fout voor de reparatie
opnieuw. Na de reparatie heeft dezelfde fuzzer 255.305 invoeren geprobeerd
in drie minuten, zonder één nieuwe crash. Dat is geen bewijs dat de
tokenizer foutvrij is, maar hij is wel een stuk steviger geworden.

## De set-vraag is géén fout

**Wat zagen we?** `{n,1}={1}` geeft "onbekend" en niet `n=1`. Op het eerste
gezicht lijkt dat vreemd: als n 1 is, zijn de twee sets toch hetzelfde?

**Waarom is dat toch goed?** Het project kiest bewust voor *structurele*
gelijkheid: twee dingen zijn gelijk als ze er precies hetzelfde uitzien, niet
als ze hetzelfde betekenen. Dat staat zo in de documentatie
(`docs/reference/packages/collections.md`, regel 55). En kijk wat er dan
geldt:

- Is `n` gelijk aan 1? Dan is `{n,1}` precies `{1}`: de vergelijking is waar.
- Is `n` gelijk aan 2? Dan is `{n,1}` iets anders dan `{1}`: onwaar.

Zolang `n` nog niets is, kan het dus alle kanten uit. "Onbekend" is dan het
eerlijke antwoord. De engine doet het ook consequent: `{n,n}={1}` geeft wél
`n=1`, want daar is het antwoord altijd hetzelfde, welke `n` je ook kiest.

**Conclusie:** dit gedrag is bedoeld en gedocumenteerd. Geen melding nodig.
We hebben het hier toch vastgelegd, zodat niemand het later opnieuw als
verdachte hoeft te onderzoeken.
