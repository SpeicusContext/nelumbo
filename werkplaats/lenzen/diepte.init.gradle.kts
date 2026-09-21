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
// BEKEND RISICO: JUNIT 6
//   Het project draait op JUnit 6.1.3; pitest-junit5-plugin 1.2.3 is van mei
//   2025, van vóór JUnit 6. pitest/pitest-junit5-plugin#113 (open, onbevestigd)
//   meldt dat PIT dan de tests wel vindt maar er geen uitvoert: 0 tests, 0
//   gedood. Dat ziet eruit als een vernietigend oordeel over de tests en is in
//   werkelijkheid "er is niets gemeten". De bewaker onderaan dit script keurt
//   zo'n run daarom AF in plaats van hem te rapporteren.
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
        val rapportMap = layout.buildDirectory.dir("reports/lenzen/diepte")

        configure<PitestPluginExtension> {
            pitestVersion.set("1.30.0")
            junit5PluginVersion.set("1.2.3")
            if (doel.isNotEmpty()) {
                targetClasses.set(doel.split(",").map { it.trim() })
            }
            if (uitgesloten.isNotEmpty()) {
                excludedClasses.set(uitgesloten.split(",").map { it.trim() })
            }
            targetTests.set(listOf("org.modelingvalue.nelumbo.test.*"))
            excludedTestClasses.set(
                listOf(
                    "org.modelingvalue.nelumbo.test.KnownBugsTest",
                    "org.modelingvalue.nelumbo.test.SudokuExamplesTest",
                )
            )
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
                println("diepte-lens: doel = $doel" + if (uitgesloten.isNotEmpty()) ", uitgesloten = $uitgesloten" else "")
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
