# Self-hosted dependency-proxies voor een JVM/Gradle-project

**Datum:** 2026-09-29
**Opgesteld door:** een research-sub-agent (`research-agent`, op verzoek van de
eigenaar), rapport inline opgeleverd en door de regisseur vastgelegd.
**Aanleiding:** fase 2 van `werkplaats/plannen/20260929-001-eigen-ci-voor-de-werkplaats.md`.
De CI-runner heeft geen internet; Gradle heeft een proxy nodig.
**Ook vastgelegd in:** `dotfiles/docs/research/20260929-dependency-proxy-voor-ci.md`
(de proxy wordt organisatie-infrastructuur). Beide kopieën zijn gelijk.

> **Door de regisseur nagelopen tegen de bron (2026-09-29, [bron:primair|zeker]):**
> de git-pkgs-README noemt letterlijk de terugval van `/maven/` op de Gradle
> Plugin Portal (r.272); `docs/configuration.md` zegt letterlijk "versions match
> exactly, not by range or glob" (r.456) en dat metadata-filtering npm, PyPI en
> Cargo dekt (r.473); GitHub-API: git-pkgs/proxy aangemaakt 2026-01-20, GPL-3.0,
> niet gearchiveerd; Reposilite Apache-2.0, laatste push 2026-09-28; Sonatype's
> CE-pagina noemt "40,000 total components". **Niet nagelopen:** de rest van
> de claims hieronder; die dragen de markers van de agent.

## Methodologie

| Aspect | Detail |
|---|---|
| Datum | 2026-09-29 |
| Tools | WebSearch, WebFetch, Bash (`curl` naar api.github.com en de Docker Hub-API). WebFetch-uitvoer komt van een kleiner model; waar mogelijk is de ruwe bron met `curl` gelezen (dan `primair`). |
| Queries (verbatim) | "Sonatype Nexus Repository Community Edition license limits 2026"; "Reposilite mirrored repositories Gradle Plugin Portal maven central proxy allowedGroups allowedExtensions"; "Sonatype Nexus Repository Community Edition docker arm64 support system requirements memory"; "Nexus Repository routing rules block matcher proxy repository help.sonatype.com"; "JFrog Artifactory Community Edition C/C++ only Maven proxy remote repository free Artifactory OSS discontinued"; "Gradle pluginManagement repositories mirror maven url dependencyResolutionManagement RepositoriesMode.FAIL_ON_PROJECT_REPOS init script allprojects mirror"; "Reposilite SSL HTTPS reverse proxy nginx configuration guide smart access tokens anonymous read" |
| API | GitHub-API (repo, releases/latest, commits sinds 2026-06-29, license, contributors) voor dzikoysk/reposilite, git-pkgs/proxy, sonatype/nexus-public, jfrog/artifactory-oss, apache/archiva, pulp/pulpcore, verdaccio/verdaccio, goproxy/goproxy |
| Niet gebruikt | Codeberg-API; geen installatie of meting; geen test tegen nelumbo of mvgplugin; Pulp's Maven-plugin niet onderzocht; Nexus-telemetrie niet vastgesteld |
| Eigen analyse | §Gradle-configuratie en §Top-3 |

Reeds vastgesteld vóór dit onderzoek: Forgejo's pakketregister host alleen
geüploade pakketten, geen pull-through cache
([Forgejo docs, Maven Package Registry v16.0](https://forgejo.org/docs/latest/user/packages/maven/);
[gist forgejo-proxy-cache.md](https://gist.github.com/andrew/8f87fcdd67a4c7dd7ed336c19cb7f72c)).

## Bevindingen per kandidaat

### Reposilite
- Actief: laatste release 3.6.3 op 2026-08-30, laatste push 2026-09-28, Apache-2.0 ([repo-API](https://api.github.com/repos/dzikoysk/reposilite), [releases/latest](https://api.github.com/repos/dzikoysk/reposilite/releases/latest)) [bron:primair|zeker].
- Eén dominante maintainer: 37 van ~46 commits sinds 2026-06-29 van `dzikoysk` ([commits-API](https://api.github.com/repos/dzikoysk/reposilite/commits?since=2026-06-29T00:00:00Z&per_page=100)) [bron:primair|zeker]; bus-factor-duiding [eigen analyse].
- Docker-image `latest`/`3.6.3` voor amd64 en arm64 ([Docker Hub-API](https://hub.docker.com/v2/repositories/dzikoysk/reposilite/tags?page_size=5)) [bron:primair|zeker].
- Mirrors ([mirrors-doc](https://raw.githubusercontent.com/dzikoysk/reposilite/main/reposilite-site/data/guides/features/mirrors.md)) [bron:primair|zeker]: per mirror een URL, optioneel `Store` (standaard "proxied artifacts are not stored"), storage policy `STRICT` ("full offline mode"), Allowed/Blocked groups. Blokkeren per groep; versie- of bereikblokkering niet gevonden in de doc (niet aangetoond, geen bewijs van afwezigheid). Upstream-auth: Basic, Header, Loopback.
- Reposilite noemt de Plugin Portal niet zelf; Gradle zegt dat elke Maven2-compatibele mirror volstaat ([Gradle: Mirroring the Plugin Portal](https://plugins.gradle.org/docs/mirroring)) [bron:primair|zeker].
- [Issue #1641](https://github.com/dzikoysk/reposilite/issues/1641): `maven-metadata.xml` via Reposilite mist een plugin-entry; gesloten zonder aangetoonde oplossing. Of dit Gradle-marker-resolutie raakt: onbekend [bron:secundair|partieel].
- TLS via reverse proxy ([nginx-guide](https://reposilite.com/guide/nginx)) [bron:secundair|partieel]. Geen npm/PyPI [bron:training|ongetoetst].

### git-pkgs/proxy
- Jong: aangemaakt 2026-01-20, laatste release v0.8.1 op 2026-09-04, laatste push 2026-09-26, GPL-3.0 ([repo-API](https://api.github.com/repos/git-pkgs/proxy), [releases/latest](https://api.github.com/repos/git-pkgs/proxy/releases/latest)) [bron:primair|zeker].
- Sinds 2026-06-29: 39 commits van Andrew Nesbitt, ~20 van anderen plus dependabot ([commits-API](https://api.github.com/repos/git-pkgs/proxy/commits?since=2026-06-29T00:00:00Z&per_page=100)) [bron:primair|zeker].
- Release-assets `darwin_arm64` en `linux_arm64` (één Go-binary) [bron:primair|zeker]; geheugengebruik niet gemeten.
- Ecosystemen volgens de [README](https://raw.githubusercontent.com/git-pkgs/proxy/main/README.md): "npm, Cargo, RubyGems, Go proxy, Hex, pub.dev, PyPI, Maven, Gradle Build Cache, …" [bron:primair|zeker].
- Maven: "The `/maven/` endpoint uses Maven Central as primary upstream and falls back to the Gradle Plugin Portal for Gradle plugin marker metadata and related artifacts when the primary upstream returns not found." Met een `pluginManagement`-voorbeeld [bron:primair|zeker]. De enige kandidaat met gedocumenteerd Central + Plugin Portal op één endpoint; niet getest met onze plugins.
- Weren ([configuration.md](https://raw.githubusercontent.com/git-pkgs/proxy/main/docs/configuration.md)): `denylist` met geversioneerde PURLs; "versions match exactly, not by range or glob"; "Metadata filtering currently covers npm, PyPI, and Cargo" [bron:primair|zeker]. Of `pkg:maven/...` in het download-pad een 403 geeft: niet vastgesteld.
- Cooldown lijkt voor Maven niet ondersteund (lege kolom in de README-tabel) [bron:primair|partieel].
- Audit: optioneel JSONL-`access_log` [bron:primair|zeker]. Scanning via trivy/ClamAV kan met 403 blokkeren [bron:primair|zeker].
- TLS/auth: README adviseert een reverse proxy; `/metrics` en `/health` zonder auth; eigen inkomende auth niet gevonden [bron:primair|partieel]. Telemetrie: geen verplichting gevonden, niet uitputtend [bron:primair|partieel].

### Sonatype Nexus Repository Community Edition
- "No license required", EULA-acceptatie wel; limiet 40.000 componenten en 100.000 requests/dag, daarboven pauzeert het toevoegen ([CE onboarding](https://help.sonatype.com/en/ce-onboarding.html)) [bron:primair|zeker].
- Limieten zouden ingaan op 2026-10-02 ([issue #1057](https://github.com/sonatype/nexus-public/issues/1057)) [bron:secundair|partieel].
- CE-binary volgens Sonatype niet open source ([blog](https://www.sonatype.com/blog/sonatype-nexus-repository-community-edition)) [bron:secundair|partieel].
- [nexus-public README](https://raw.githubusercontent.com/sonatype/nexus-public/main/README.md): "This contains functionality for maven, raw, and APT repository formats, and uses an embedded H2 database that is appropriate for small workloads." npm/PyPI zitten in de CE-binary [bron:primair|zeker].
- Actief, teamonderhoud; release-3.96.3-01 op 2026-09-22 ([releases-API](https://api.github.com/repos/sonatype/nexus-public/releases/latest)) [bron:primair|zeker]. Image arm64 ([Docker Hub-API](https://hub.docker.com/v2/repositories/sonatype/nexus3/tags/latest)) [bron:primair|zeker].
- Geheugen: 16 GiB per node voor het kleinste profiel ([systeemeisen](https://help.sonatype.com/en/sonatype-nexus-repository-system-requirements.html)) [bron:secundair|partieel]; kleinere opstelling niet gemeten.
- Weren: [routing rules](https://help.sonatype.com/en/routing-rules.html) met BLOCK-modus en Java-regex op het pad, één regel per proxy [bron:secundair|partieel]. Audit/auth/TLS niet onderzocht.

### Overige
- **JFrog Artifactory OSS:** feature-matrix noemt "OSS: Maven, Gradle, Ivy, SBT, Generic" ([JFrog](https://docs.jfrog.com/installation/docs/feature-comparison-matrix-for-self-mangaged-jpds)) [bron:secundair|partieel]; `jfrog/artifactory-oss` geeft 404 via de GitHub-API [bron:primair|zeker]. Status onduidelijk.
- **Apache Archiva:** gearchiveerd, laatste release 2.2.10 op 2023-03-21 ([repo-API](https://api.github.com/repos/apache/archiva)) [bron:primair|zeker]. Valt af.
- **Pulp:** pulpcore actief (3.120.0, GPL-2.0, [repo-API](https://api.github.com/repos/pulp/pulpcore)) [bron:primair|zeker]; Maven-plugin niet onderzocht; multi-service-stack (Postgres, Redis) [bron:hypothese|partieel].
- **Verdaccio** (npm): MIT, v6.10.4 op 2026-09-20 ([repo-API](https://api.github.com/repos/verdaccio/verdaccio)) [bron:primair|zeker]; alleen relevant als aanvulling voor npm.

## Gradle-configuratie [eigen analyse tenzij gemarkeerd]

- Gradle adviseert zowel Plugin Portal als Maven Central te mirroren en beide in `pluginManagement` te zetten; plugin-artifacts komen via een 303-redirect ([Gradle](https://plugins.gradle.org/docs/mirroring)) [bron:secundair|partieel]. Of een kandidaat die redirect volgt: niet getest.
- Een Gradle-PR van september 2026 ([#39251](https://github.com/gradle/gradle/pull/39251)) beschrijft dat een init-script-mirror de repositories in `dependencyResolutionManagement` niet herschreef, en included builds miste [bron:secundair|partieel]. Gevolg: zet de proxy-URL expliciet in `settings.gradle.kts`, in `pluginManagement.repositories` én `dependencyResolutionManagement.repositories`. Zonder internet in de VM wordt een gemiste repository een harde fout — een detector, geen lek.
- GitHub Packages (mvgplugin): voor geen enkele kandidaat vastgesteld; na te gaan of mvgplugin nog via GitHub Packages komt.
- De proxy-host heeft internet nodig; de pf-anchor moet een tweede bestemming naast poort 3000 toelaten. Een lege cache vraagt de eerste keer internet op de host.

## Vergelijkingstabel

| Eis | Reposilite | git-pkgs/proxy | Nexus CE | Artifactory OSS | Archiva | Pulp |
|---|---|---|---|---|---|---|
| Central + Plugin Portal | twee mirrors | één endpoint met fallback | ja (niet apart geverifieerd) | onzeker | nee | niet onderzocht |
| npm / PyPI | nee | ja / ja | ja | onzeker | nee | niet onderzocht |
| macOS/arm64, licht | Java, arm64-image | Go-binary darwin_arm64 | arm64-image, zwaar | niet onderzocht | n.v.t. | zwaar |
| Onderhoud | actief, 1 maintainer | actief, jong, 1 hoofdauteur | actief, team | repo weg | gearchiveerd | actief |
| Licentie | Apache-2.0 | GPL-3.0 | kern EPL-1.0; CE-binary EULA + limieten | onzeker | Apache-2.0 | GPL-2.0 |
| Versies weren | alleen groepen | exacte versies; geen Maven-metadatafilter | regex-routing | onzeker | n.v.t. | niet onderzocht |
| Audit | niet vastgesteld | JSONL access-log | niet onderzocht | onzeker | n.v.t. | niet onderzocht |
| TLS / auth | reverse proxy; tokens | reverse proxy; eigen auth niet gevonden | niet onderzocht | onzeker | n.v.t. | niet onderzocht |

## Top-3 [eigen analyse]

1. **git-pkgs/proxy** — één binary op macOS/arm64, gedocumenteerd Central + Plugin Portal op één endpoint, plus npm/PyPI, JSONL-audit en denylist. **Sterkste bezwaar:** half jaar oud, één hoofdauteur; denylist alleen exacte versies, geen Maven-metadatafilter; geen eigen inkomende auth gevonden; niet getest met onze plugins.
2. **Reposilite** — volwassen, Apache-2.0, kleine Java-dienst, arm64-image. **Sterkste bezwaar:** één maintainer, alleen groepsblokkering, geen npm/PyPI, metadata-issue #1641 onduidelijk voor Gradle.
3. **Nexus CE** — meest volledig (regex-routing, npm/PyPI, teamonderhoud). **Sterkste bezwaar:** zwaar voor één eigenaar, proprietary CE-binary met EULA en gebruikslimieten.

## Niet vastgesteld

- Geheugen en opstarttijd op arm64.
- Of marker-resolutie van de Plugin Portal met onze plugins via een kandidaat werkt.
- GitHub Packages (mvgplugin) via een kandidaat.
- Telemetrie bij Reposilite en git-pkgs; bij Nexus CE alleen de EULA vastgesteld.
- Actuele status van Artifactory OSS.

## Volgende stap (voorstel regisseur)

Een proef met twee kandidaten naast elkaar — git-pkgs/proxy en Reposilite —
met één echte Gradle-build van nelumbo, en een toets of de git-pkgs-denylist
een `pkg:maven/...`-versie werkelijk blokkeert.
