// Diepte-lens: merken de tests het als de code verandert? (PIT, mutatie-analyse)
//
// WAT DIT IS
//   Een Gradle init-script, net als breedte.init.gradle.kts: met `-I` van
//   buitenaf over de build van het project gelegd. De build-scripts van het
//   project blijven ongewijzigd.
//
// GEBRUIK (vanuit de wortel van de repository)
//   ./gradlew -I werkplaats/lenzen/diepte.init.gradle.kts pitest \
//       -PlensDiepteDoel='org.modelingvalue.nelumbo.logic.Equal*'
//   Zonder -PlensDiepteDoel faalt de taak: de hele kern muteren in één keer is
//   een keuze die je bewust maakt, geen standaard.
//
// WAT HET OPLEVERT
//   build/reports/lenzen/diepte/index.html       voor mensen
//   build/reports/lenzen/diepte/mutations.xml    voor gereedschap
//
// CODE VAN DERDEN, VASTGEPIND (herkomst nagelopen 2026-09-21)
//   gradle-pitest-plugin 1.19.0   szpak, sinds 2012, Apache-2.0, Plugin Portal
//   pitest               1.30.0   hcoles, sinds 2014, Apache-2.0, Maven Central
//   pitest-junit5-plugin 1.2.3    pitest, sinds 2017, Apache-2.0, Maven Central
//   Dit is code die in de build meedraait. De versies staan hier vast zodat
//   een run van morgen dezelfde code gebruikt als die van vandaag.
//
// JUNIT 6: RISICO ONDERZOCHT, NIET OPGETREDEN
//   Het project draait op JUnit 6.1.3; pitest-junit5-plugin 1.2.3 is van mei
//   2025, van vóór JUnit 6. pitest/pitest-junit5-plugin#113 (open) meldt dat
//   PIT dan de tests wel vindt maar er geen uitvoert: 0 tests, 0 gedood.
//   GEMETEN 2026-09-21, in deze samenstelling (gradle-pitest 1.19.0, pitest
//   1.30.0, junit5-plugin 1.2.3, JUnit 6.1.3): het treedt NIET op. De run over
//   de kern deed 74.428 testuitvoeringen. Dat weerlegt #113 niet voor elke
//   opstelling — de melder gebruikte andere versies — maar wel voor deze.
//   De bewaker onderaan dit script blijft staan, want een run met nul
//   testuitvoeringen ziet eruit als een vernietigend oordeel over de tests en
//   is in werkelijkheid "er is niets gemeten".
//
// WAT ER BEWUST BUITEN BLIJFT
//   KnownBugsTest en SudokuExamplesTest. De eerste faalt met opzet (elke test
//   daarin documenteert een bekende fout), de tweede staat uit. Een test die
//   altijd faalt "doodt" elke mutant en maakt de score beter dan de suite is.
//
// WAT DEZE LENS NIET ZEGT (meta/testing/philosophy.md in de dotfiles)
//   Mutatie-analyse toetst of asserties VERANDERINGEN vangen, niet of die
//   asserties WAAR zijn. Een verwachting die van een eerdere run is
//   overgeschreven haalt een prima score en bewijst niets over juistheid.
//   En: PIT muteert Java-bytecode. De regels in .nl-bestanden muteert het niet.

import info.solidsoft.gradle.pitest.PitestPlugin
import info.solidsoft.gradle.pitest.PitestPluginExtension
import javax.xml.parsers.DocumentBuilderFactory

initscript {
    repositories {
        gradlePluginPortal()
    }
    dependencies {
        classpath("info.solidsoft.gradle.pitest:gradle-pitest-plugin:1.19.0")
    }
}

rootProject {
    pluginManager.withPlugin("java") {
        apply<PitestPlugin>()

        val doel = (findProperty("lensDiepteDoel") as String?)?.trim().orEmpty()
        // Optioneel: klassen binnen het doel die buiten de run blijven, bv. een
        // pakket dat de tests nauwelijks raken en dat alleen "geen dekking" zou
        // opleveren. Wat hier staat hoort in het meetbestand genoemd te worden.
        val uitgesloten = (findProperty("lensDiepteUitgesloten") as String?)?.trim().orEmpty()
        // Optioneel: -PlensDiepteEngine=descartes wisselt de mutatie-engine. De
        // standaard-engine van PIT maakt kleine wijzigingen (een voorwaarde
        // omdraaien); Descartes haalt de HELE inhoud van een methode weg en
        // laat hem een vaste waarde teruggeven. Overleeft dat, dan merkt geen
        // enkele test wat die methode doet: een "pseudo-geteste" methode. Dat
        // is een vraag van de ORACLE-lens (controleren de tests de uitkomst
        // wel?), gesteld met het gereedschap van de diepte-lens. Het rapport
        // gaat daarom naar een eigen map.
        //   eu.stamp-project:descartes 1.3.4 — STAMP-project/pitest-descartes,
        //   sinds 2017, LGPL-3.0, Maven Central (herkomst nagelopen 2026-09-22)
        val engine = (findProperty("lensDiepteEngine") as String?)?.trim().orEmpty()
        if (engine.isNotEmpty() && engine != "descartes") {
            throw GradleException("diepte-lens: -PlensDiepteEngine='$engine' ken ik niet. Laat hem weg, of geef 'descartes'.")
        }
        if (engine == "descartes") {
            dependencies.add("pitest", "eu.stamp-project:descartes:1.3.4")
        }
        val rapportMap = layout.buildDirectory.dir(if (engine == "descartes") "reports/lenzen/oracle" else "reports/lenzen/diepte")

        configure<PitestPluginExtension> {
            pitestVersion.set("1.30.0")
            junit5PluginVersion.set("1.2.3")
            if (doel.isNotEmpty()) {
                targetClasses.set(doel.split(",").map { it.trim() })
            }
            if (uitgesloten.isNotEmpty()) {
                excludedClasses.set(uitgesloten.split(",").map { it.trim() })
            }
            if (engine == "descartes") {
                mutationEngine.set("descartes")
            }
            targetTests.set(listOf("org.modelingvalue.nelumbo.test.*"))
            excludedTestClasses.set(
                listOf(
                    "org.modelingvalue.nelumbo.test.KnownBugsTest",
                    "org.modelingvalue.nelumbo.test.SudokuExamplesTest",
                )
            )
            // Assertions AAN in de test-JVM's van PIT. Gradle zet ze voor een
            // gewone Test-taak standaard aan; PIT doet dat niet. Zonder deze
            // regel zijn de `assert`-statements in de kern (13 stuks, geteld
            // 2026-09-22) tijdens mutatie dood: een mutant die een assert zou
            // laten afgaan, overleeft dan ten onrechte. Het instrument hoort de
            // tests te draaien zoals de build dat doet.
            //   Ontbrak tot 2026-09-22; de metingen tot en met
            //   20260922-oracle-descartes.md zijn zónder -ea gedaan. Gemeten
            //   effect: klein. Geen enkele mutant van de kern-run zat op een
            //   assert-regel, en de zelfcontroles Tokenizer.checkToken en
            //   .checkAssertions blijven ook mét -ea pseudo-getest — een
            //   controle die nooit afgaat kun je weghalen zonder dat iets
            //   verandert. Dat -ea de minions bereikt is nagegaan met --info
            //   (`--jvmArgs=-ea` in de PIT-aanroep).
            jvmArgs.set(listOf("-ea"))
            // 8 kernen, maar bij de meting van 2026-09-21 slechts 2 GB vrij:
            // elke draad is een eigen test-JVM.
            threads.set(3)
            outputFormats.set(listOf("XML", "HTML"))
            timestampedReports.set(false)
            reportDir.set(rapportMap)
            // Geen mutanten is geen uitslag; laat PIT dat zelf ook luid zeggen.
            failWhenNoMutations.set(true)
        }

        tasks.named("pitest") {
            doFirst {
                if (doel.isEmpty()) {
                    throw GradleException(
                        "diepte-lens: geen doel opgegeven. Geef -PlensDiepteDoel='<pakket.Klasse*>' mee, " +
                        "bijvoorbeeld 'org.modelingvalue.nelumbo.logic.*'. De hele kern muteren is een bewuste keuze."
                    )
                }
                println(
                    "diepte-lens: doel = $doel" +
                    (if (uitgesloten.isNotEmpty()) ", uitgesloten = $uitgesloten" else "") +
                    ", engine = ${engine.ifEmpty { "gregor (standaard)" }}"
                )
            }
            // De bewaker: is er werkelijk gemeten?
            doLast {
                val xml = rapportMap.get().file("mutations.xml").asFile
                if (!xml.exists()) {
                    throw GradleException("diepte-lens: ${xml} ontbreekt. PIT heeft geen rapport geschreven; er is niets gemeten.")
                }
                val mutaties = DocumentBuilderFactory.newInstance().newDocumentBuilder()
                    .parse(xml).getElementsByTagName("mutation")
                var testsGedraaid = 0
                val perStatus = sortedMapOf<String, Int>()
                for (i in 0 until mutaties.length) {
                    val attrs = mutaties.item(i).attributes
                    testsGedraaid += attrs.getNamedItem("numberOfTestsRun")?.nodeValue?.toIntOrNull() ?: 0
                    val status = attrs.getNamedItem("status")?.nodeValue ?: "?"
                    perStatus[status] = (perStatus[status] ?: 0) + 1
                }
                println("diepte-lens: ${mutaties.length} mutanten, $testsGedraaid testuitvoeringen, per status: $perStatus")
                if (mutaties.length > 0 && testsGedraaid == 0) {
                    throw GradleException(
                        "diepte-lens: AFGEKEURD. ${mutaties.length} mutanten maar 0 testuitvoeringen. " +
                        "PIT heeft de tests niet kunnen draaien (zie de kop van dit script, §JUnit 6). " +
                        "Dit is geen mutatiescore van 0%, dit is geen meting."
                    )
                }
                println("Diepte-rapport: ${rapportMap.get().file("index.html").asFile.toPath().toUri()}")
            }
        }
    }
}
