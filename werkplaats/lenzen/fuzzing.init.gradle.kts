// Fuzz-lens: breekt de code op invoer die een fuzzer zelf leert vinden? (Jazzer)
//
// WAT DIT IS
//   Een Gradle init-script dat een taak `lensFuzz` toevoegt. Die draait
//   Jazzers eigen driver over een fuzz-doel uit werkplaats/lenzen/fuzzdoelen/.
//   De build-scripts en de testcode van het project blijven ongewijzigd.
//
// HOE DIT VERSCHILT VAN JQWIK (philosophy.md §Testdimensies, dotfiles)
//   jqwik genereert invoer uit een beschrijving die je zelf opgeeft. Jazzer
//   kijkt tijdens het draaien welke takken een invoer bereikt en muteert juist
//   de bytes die naar nieuwe takken leiden (coverage-guided). Het vindt daardoor
//   invoer die je niet had kunnen beschrijven.
//   Ze mengen niet in één proces: Jazzer instrumenteert bytecode. Draai deze
//   lens niet tegelijk met de diepte-lens (PIT doet hetzelfde).
//
// WAAROM DE EIGEN DRIVER EN NIET @FuzzTest
//   jazzer-junit 0.30.0 heeft een JUnit-integratie en die WERKT hier
//   (gemeten 2026-09-22, met JAZZER_FUZZ=1: het fuzzt en vindt dezelfde fout).
//   RECHTZETTING: een eerdere versie van deze kop beweerde dat zij op JUnit 6
//   stil niets deed. Dat was onjuist; de fout was een verkeerde waarde in
//   JAZZER_FUZZ (een tijdsduur waar een ja/nee-waarde hoort). Zie
//   werkplaats/GEREEDSCHAP.md §Alles wat in JUnit haakt.
//   De eigen driver blijft de keuze, om twee redenen die wél gemeten zijn:
//   (1) de looptijd is per aanroep te sturen zonder de testcode te wijzigen,
//       en het doel hoeft geen JUnit-klasse te zijn;
//   (2) de lens raakt de testtaak van het project niet en zet Jazzer niet op
//       hun test-classpath.
//   Wie de JUnit-weg wil: JAZZER_FUZZ=1 en @FuzzTest(maxDuration = "..").
//
// GEBRUIK (vanuit de wortel van de repository)
//   ./gradlew -I werkplaats/lenzen/fuzzing.init.gradle.kts lensFuzz
//   ./gradlew -I werkplaats/lenzen/fuzzing.init.gradle.kts lensFuzz \
//       -PlensFuzzDoel=TokenizerDoel -PlensFuzzDuur=300
//
// CODE VAN DERDEN, VASTGEPIND (herkomst nagelopen 2026-09-22)
//   com.code-intelligence:jazzer 0.30.0 + jazzer-api 0.30.0 — Code
//   Intelligence, Apache-2.0, Maven Central. De jar draagt native drivers voor
//   vijf platformen; linux/aarch64 zit erbij (gemeten: libjazzer_driver.so,
//   1,7 MB). Dat was de open vraag op deze machine.
//
// ASSERTIONS AAN
//   Met `-ea`, zoals de testtaken van het project en run-all-tests-with-CLI.
//   Zonder die vlag zijn de 13 assert-regels in de kern dood en vindt de
//   fuzzer een hele klasse fouten niet (zie werkplaats/GEREEDSCHAP.md).
//
// WAT HET ACHTERLAAT
//   Niets in de boom van het project. Zowel de crashende invoer
//   (-artifact_prefix) als het Java-reproducerbestand (--reproducer_path) gaan
//   naar build/lenzen/fuzz/. Gemeten 2026-09-22: zonder die twee vlaggen
//   schrijft Jazzer een Crash_<hash>.java in de WORTEL van de repository.

val FUZZDOELEN = "werkplaats/lenzen/fuzzdoelen"

rootProject {
    pluginManager.withPlugin("java") {
        val bron = rootProject.layout.projectDirectory.dir(FUZZDOELEN).asFile
        if (!bron.isDirectory) {
            throw GradleException("fuzz-lens: $FUZZDOELEN bestaat niet.")
        }

        val fuzzConf = configurations.create("lensFuzz")
        dependencies {
            add("lensFuzz", "com.code-intelligence:jazzer:0.30.0")
            add("lensFuzz", "com.code-intelligence:jazzer-api:0.30.0")
        }

        // Buiten de register-blokken opgehaald: binnen `tasks.register { }` is
        // `this` de TAAK, en `extensions` dus die van de taak — die kent alleen
        // ExtraProperties. Gemeten 2026-09-22: "Extension of type
        // 'SourceSetContainer' does not exist".
        val hoofdSet = extensions.getByType<SourceSetContainer>().getByName("main")

        val doelKlassen = layout.buildDirectory.dir("lenzen/fuzzdoelen")
        val vondsten = layout.buildDirectory.dir("lenzen/fuzz")

        val compileer = tasks.register<JavaCompile>("lensFuzzCompileer") {
            group = "lenzen"
            description = "Compileert de fuzz-doelen uit $FUZZDOELEN."
            source = fileTree(bron)
            classpath = files(hoofdSet.output, hoofdSet.compileClasspath, fuzzConf)
            destinationDirectory.set(doelKlassen)
        }

        tasks.register<JavaExec>("lensFuzz") {
            group = "lenzen"
            description = "Fuzz-lens: Jazzer over een doel uit $FUZZDOELEN."
            dependsOn(compileer)
            classpath = files(doelKlassen, hoofdSet.output, hoofdSet.runtimeClasspath, fuzzConf)
            mainClass.set("com.code_intelligence.jazzer.Jazzer")
            jvmArgs("-ea")

            val doel = (findProperty("lensFuzzDoel") as String?)?.trim().orEmpty().ifEmpty { "TokenizerDoel" }
            val seconden = (findProperty("lensFuzzDuur") as String?)?.trim().orEmpty().ifEmpty { "60" }
            val log = layout.buildDirectory.file("lenzen/fuzz/$doel.log")

            doFirst {
                vondsten.get().asFile.mkdirs()
                args(
                    "--target_class=$doel",
                    "--instrumentation_includes=org.modelingvalue.nelumbo.**",
                    "--reproducer_path=${vondsten.get().asFile.path}",
                    "-artifact_prefix=${vondsten.get().asFile.path}/",
                    "-max_total_time=$seconden",
                    "-print_final_stats=1"
                )
                println("fuzz-lens: Jazzer 0.30.0, doel $doel, $seconden s, assertions aan")
                // De uitvoer gaat naar een bestand, want de bewaker hieronder
                // leest hem terug. Een Tee naar zowel console als bestand zou
                // een hulpstuk vragen dat een init-script niet op zijn
                // classpath heeft; de samenvatting komt in doLast.
                standardOutput = java.io.FileOutputStream(log.get().asFile)
                errorOutput = standardOutput
            }
            // Een fuzz-run die geen enkel geval uitvoerde is geen schone run
            // maar een lege; dat onderscheid moet zichtbaar zijn.
            isIgnoreExitValue = true
            doLast {
                val tekst = log.get().asFile.takeIf { it.isFile }?.readText().orEmpty()
                val uitgevoerd = Regex("stat::number_of_executed_units:\\s*(\\d+)")
                    .find(tekst)?.groupValues?.get(1)?.toIntOrNull()
                val crash = tekst.contains("== Java Exception") || tekst.contains("ERROR: libFuzzer")
                if (uitgevoerd == null && !crash) {
                    throw GradleException(
                        "fuzz-lens: geen eindstatistiek en geen crash in de uitvoer. "
                                + "Jazzer heeft vermoedelijk niets gefuzzd; behandel dit niet als een schone run. "
                                + "Log: ${log.get().asFile}")
                }
                if (crash) {
                    println("fuzz-lens: CRASH gevonden. Invoer en reproducer staan in ${vondsten.get().asFile}")
                } else {
                    println("fuzz-lens: $uitgevoerd gevallen uitgevoerd, geen crash.")
                }
            }
        }
    }
}
