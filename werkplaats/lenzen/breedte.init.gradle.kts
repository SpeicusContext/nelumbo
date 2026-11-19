// Breedte-lens: hoeveel code raken de tests? (JaCoCo)
//
// WAT DIT IS
//   Een Gradle init-script. Het wordt met `-I` meegegeven en legt zich van
//   buitenaf over de build van het project heen. De build-scripts van het
//   project blijven ongewijzigd; zonder `-I` is er niets van te merken.
//
// GEBRUIK (vanuit de wortel van de repository)
//   ./gradlew -I werkplaats/lenzen/breedte.init.gradle.kts test lensBreedte --continue
//
// WAT HET OPLEVERT
//   build/reports/lenzen/breedte/html/index.html   voor mensen
//   build/reports/lenzen/breedte/breedte.xml       voor gereedschap
//   build/reports/lenzen/breedte/breedte.csv       per klasse, voor tellingen
//   Alles onder build/, dat het project zelf al negeert.
//
// WAAROM ÉÉN SAMENGEVOEGD RAPPORT
//   De kern wordt ook geraakt door de tests van cli, mcp, lsp/server en
//   website. Een rapport per module zou die dekking niet zien en de kern
//   slechter voorstellen dan hij is. `lensBreedte` telt de meetgegevens van
//   alle testtaken bij elkaar op tegen de klassen van alle modules.
//
// WAT DEZE LENS NIET ZEGT (meta/testing/philosophy.md in de dotfiles)
//   Dekking meet of code wordt UITGEVOERD, niet of de uitkomst wordt
//   GECONTROLEERD. Een geraakte regel zonder assertie telt hier mee. Dat gat
//   dekt de diepte-lens. En de semantiek van Nelumbo leeft voor een deel in
//   .nl-bestanden: welke REGELS daarin geraakt worden ziet JaCoCo niet, alleen
//   welke Java-code de interpreter doorloopt.

import org.gradle.testing.jacoco.plugins.JacocoPluginExtension
import org.gradle.testing.jacoco.plugins.JacocoTaskExtension
import org.gradle.testing.jacoco.tasks.JacocoReport

allprojects {
    // Alleen modules die Java bouwen. `withPlugin` wacht tot het project de
    // plugin zelf toepast, dus de volgorde van de build-scripts doet er niet toe.
    pluginManager.withPlugin("java") {
        apply(plugin = "jacoco")
    }
}

// Pas als ALLE projecten geëvalueerd zijn weten we welke testtaken en welke
// bronmappen er bestaan. Eerder vragen geeft een onvolledig beeld zonder
// foutmelding — precies de stille leemte die een lens niet mag hebben.
gradle.projectsEvaluated {
    val javaProjecten = rootProject.allprojects.filter { it.pluginManager.hasPlugin("java") }

    rootProject.tasks.register<JacocoReport>("lensBreedte") {
        group = "lenzen"
        description = "Breedte-lens: samengevoegde JaCoCo-dekking over alle modules."

        val testTaken = javaProjecten.flatMap { it.tasks.withType<Test>().toList() }
        // mustRunAfter en geen dependsOn: met --continue moet het rapport er
        // ook komen als een testtaak faalt. Zelfde redenering als het
        // allTestsReport van het project zelf.
        mustRunAfter(testTaken)

        // Alleen meetbestanden die er werkelijk zijn. Een module zonder tests
        // (eclipse, intellij) levert er geen; die telt dan mee als 0% gedekt
        // in plaats van de taak te laten struikelen.
        // `filter` op een FileCollection is lui: hij wordt pas bij uitvoering
        // geëvalueerd, als de tests hun meetbestand geschreven hebben.
        val alleMeetbestanden = rootProject.files(
            testTaken.map { t -> t.extensions.getByType<JacocoTaskExtension>().destinationFile }
        )
        executionData.setFrom(alleMeetbestanden.filter { it.exists() })

        javaProjecten.forEach { p ->
            val main = p.extensions.getByType<SourceSetContainer>().getByName("main")
            sourceDirectories.from(main.allJava.srcDirs)
            classDirectories.from(main.output.classesDirs)
        }

        val doel = rootProject.layout.buildDirectory.dir("reports/lenzen/breedte")
        reports {
            html.required.set(true)
            html.outputLocation.set(doel.map { it.dir("html") })
            xml.required.set(true)
            xml.outputLocation.set(doel.map { it.file("breedte.xml") })
            csv.required.set(true)
            csv.outputLocation.set(doel.map { it.file("breedte.csv") })
        }

        doFirst {
            // Luid falen: een rapport zonder meetgegevens ziet eruit als 0%
            // dekking, en dat is een andere uitspraak dan "er is niet gemeten".
            val gevonden = executionData.files
            if (gevonden.isEmpty()) {
                throw GradleException(
                    "lensBreedte: geen enkel JaCoCo-meetbestand gevonden. " +
                    "Draai de tests in dezelfde aanroep: ./gradlew -I <dit script> test lensBreedte --continue"
                )
            }
            println("lensBreedte: ${gevonden.size} meetbestand(en) uit ${testTaken.size} testtaken")
            gevonden.forEach { println("  ${it.relativeTo(rootProject.projectDir)}") }
        }
        doLast {
            println("Breedte-rapport: ${doel.get().asFile.resolve("html/index.html").toPath().toUri()}")
        }
    }
}
