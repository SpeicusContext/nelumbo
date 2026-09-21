// Vorm-lens, bytecode-kant: bekende bugpatronen in de gebouwde code (SpotBugs)
//
// WAT DIT IS
//   Een Gradle init-script, met `-I` van buitenaf over de build gelegd. De
//   build-scripts van het project blijven ongewijzigd. SpotBugs leest de
//   gecompileerde klassen; het verandert niets aan hoe het project compileert.
//
// GEBRUIK (vanuit de wortel van de repository)
//   ./gradlew -I werkplaats/lenzen/vorm-spotbugs.init.gradle.kts lensVormSpotbugs --continue
//
// WAT HET OPLEVERT
//   build/reports/lenzen/vorm/spotbugs/<module>-<main|test>.xml   voor gereedschap
//   build/reports/lenzen/vorm/spotbugs/<module>-<main|test>.html  voor mensen
//
// CODE VAN DERDEN, VASTGEPIND (herkomst nagelopen 2026-09-21)
//   spotbugs-gradle-plugin 6.5.11   sinds 2017, Apache-2.0, Plugin Portal
//   spotbugs               4.10.4   sinds 2016, LGPL-2.1, Maven Central
//
// MELDEND, NIET FALEND
//   ignoreFailures staat aan: een bevinding laat de build niet falen. Dit is
//   een meetinstrument op andermans code, geen poort. Dat SpotBugs zelf niet
//   kon draaien is iets anders dan dat het iets vond; dat eerste faalt wél.
//
// OOK DE TESTCODE
//   De vorm-lens vraagt volgens meta/testing/philosophy.md (dotfiles) eerst of
//   de TEST zelf correct geschreven is. Daarom draaien zowel spotbugsMain als
//   spotbugsTest.
//
// WAT DEZE LENS NIET ZEGT
//   SpotBugs kent patronen, geen bedoeling. Een bevinding is een plek om te
//   kijken; of het een fout is volgt uit de code eromheen. En het kent alleen
//   Java-bytecode: .nl, TypeScript en Lua vallen erbuiten.

import com.github.spotbugs.snom.SpotBugsExtension
import com.github.spotbugs.snom.SpotBugsPlugin
import com.github.spotbugs.snom.SpotBugsTask

initscript {
    repositories {
        gradlePluginPortal()
    }
    dependencies {
        classpath("com.github.spotbugs.snom:spotbugs-gradle-plugin:6.5.11")
    }
}

allprojects {
    pluginManager.withPlugin("java") {
        apply<SpotBugsPlugin>()

        // Bewust GEEN eigen repository toegevoegd: dat zou de volgorde kunnen
        // veranderen waarin het project zijn eigen afhankelijkheden oplost. De
        // analyzer wordt opgelost uit wat het project zelf al declareert.

        configure<SpotBugsExtension> {
            toolVersion.set("4.10.4")
            ignoreFailures.set(true)
        }

        val doel = rootProject.layout.buildDirectory.dir("reports/lenzen/vorm/spotbugs")
        val moduleNaam = if (path == ":") "kern" else path.trim(':').replace(':', '-')
        tasks.withType<SpotBugsTask>().configureEach {
            val soort = name.removePrefix("spotbugs").lowercase()
            reports.create("xml") {
                required.set(true)
                outputLocation.set(doel.map { it.file("$moduleNaam-$soort.xml") })
            }
            reports.create("html") {
                required.set(true)
                outputLocation.set(doel.map { it.file("$moduleNaam-$soort.html") })
            }
        }
    }
}

gradle.projectsEvaluated {
    rootProject.tasks.register("lensVormSpotbugs") {
        group = "lenzen"
        description = "Vorm-lens: SpotBugs over de hoofd- en testcode van alle Java-modules."
        dependsOn(rootProject.allprojects.flatMap { it.tasks.withType<SpotBugsTask>().toList() })
        doLast {
            val map = rootProject.layout.buildDirectory.dir("reports/lenzen/vorm/spotbugs").get().asFile
            val rapporten = map.listFiles { f -> f.name.endsWith(".xml") }?.sortedBy { it.name }.orEmpty()
            if (rapporten.isEmpty()) {
                throw GradleException("lensVormSpotbugs: geen enkel XML-rapport in $map. SpotBugs heeft niet gedraaid; er is niets gemeten.")
            }
            println("lensVormSpotbugs: ${rapporten.size} rapport(en) in ${map.toPath().toUri()}")
        }
    }
}
