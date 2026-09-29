# Eigen CI voor de werkplaats

**Status:** fase 1 in uitvoering, fase 2 en 3 voorgesteld
**Datum:** 2026-09-29
**Besluit eigenaar:** plan vastleggen en fase 1 uitvoeren (2026-09-29)

## Aanleiding

Op Forgejo stond elke run op de werkbranches als "build / build (push) Has
been cancelled". Gemeten via de Forgejo-API op 2026-09-29, 25 runs:

- Nelumbo heeft geen `.forgejo/workflows/`, dus Forgejo leest de workflow van
  het project, `.github/workflows/build.yaml`, met `runs-on: ubuntu-latest`.
- De enige runner van de organisatie draagt alleen het label `microvm`. Geen
  van de 25 runs is gestart (`started` = 1970).
- Forgejo annuleert een wachtende run bij een nieuwere push op dezelfde branch
  (standaard zonder `concurrency`), en na 24 uur wachten via
  `ABANDONED_JOB_TIMEOUT`. Gemeten: 22 runs na 0,1–9 uur, drie na 25–29 uur.

Het mechanisme staat uitgewerkt in de dotfiles:
`docs/research/20260923-ci-parallel-en-afbreken.md`.

## De scheidslijn die het plan draagt

Gereedschap (JDK, Python, shellcheck) verandert traag en is repo-overstijgend:
dat hoort in het gedeelde image `ci-kist` van de dotfiles. Projectdependencies
veranderen per commit: die horen in een cache of proxy, niet in een image. Voor
de JVM zijn onze lenzen zelf (PIT, JaCoCo, SpotBugs, jqwik, Jazzer)
Gradle-dependencies, dus dependency-inhoud. De klus-VM heeft geen internet;
wat ontbreekt is daarom een dependency-proxy, geen eigen nelumbo-image.
[bron:training|ongetoetst voor de praktijk-claims; synthese voor de toepassing]

## Fase 1 — de eigen tests van de lenzen (nu)

`.forgejo/workflows/werkplaats.yml`, alleen op `aiworkbench/**`,
`runs-on: microvm`, `cancel-in-progress: false`. Stappen naar het voorbeeld
van de poort van de dotfiles: klok toetsen, deze commit ophalen met het token
(geen `uses:`), `python3 -m unittest` over `werkplaats/lenzen/test_*.py`.

Bewaker: de uitvoer moet een geteld aantal tests tonen groter dan nul; nul of
geen telling keurt af. Lokaal gemeten 2026-09-29: 83 tests, OK.

Te verwachten, nog niet gemeten: met een `.forgejo/workflows/` in de boom leest
Forgejo de GitHub-workflow op die branches niet meer. Op `develop` blijft de
geannuleerde `build`-run bestaan; die branch krijgt deze map niet.

## Fase 2 — de build van nelumbo in CI (volgorde, besluit per stap)

1. **Onderzoek:** welke Maven-proxy (Forgejo zelf, Reposilite, Nexus), hoe
   licht op de Mac, wie beheert hem. Volgens `meta/research-methodology.md`.
2. **mvgplugin meten:** taggen of pushen zijn taken wanneer
   `GITHUB_ACTIONS=true` staat, zoals `forgejo-runner` dat zet? Lokaal, met
   `--dry-run`, vóór de eerste Gradle-run in CI.
3. **Proxy als organisatie-infrastructuur** (vermoedelijk `forgejo-infra` of
   `vm-fleet`); de pf-anchor krijgt precies één bestemming erbij.
4. **JDK 21 in `ci-kist`:** pin in `schemas/toolchain.cue`, route in
   `scripts/install-toolchain.sh` (HB-003).
5. Pas dan een Gradle-stap in deze workflow.

Verworpen als standaard: dependencies in het image bakken (veroudert per
upstream-merge), en de pf-anchor openzetten naar internet (verzwakt de
isolatie; hooguit een noodweg op besluit van de eigenaar).

Bijvangst: de proxy is ook een beveiligingspunt, de enige ingang voor code van
derden. Daar kan bijvoorbeeld jqwik ≥ 1.10.0 geweerd worden, naast de pin in
`inputruimte.init.gradle.kts` — een tweede, onafhankelijke laag (HB-005).

## Fase 3 — de zware lenzen

PIT, jqwik en Jazzer periodiek of met de hand (`workflow_dispatch`), niet per
push. PIT over de kern duurde 25 minuten. Afhankelijk van de proxy uit fase 2.

## Open voor de eigenaar

- De keuze in fase 2 stap 1 en de thuisrepo van de proxy.
- Of `develop` op Forgejo de geannuleerde `build`-runs mag houden.
