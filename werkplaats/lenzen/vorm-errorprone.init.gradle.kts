// Vorm-lens, compiler-kant: bekende bugpatronen tijdens het compileren (Error Prone)
//
// WAT DIT IS
//   Een Gradle init-script, met `-I` van buitenaf over de build gelegd. De
//   build-scripts van het project blijven ongewijzigd.
//
// ANDERS DAN DE ANDERE LENZEN: DIT HAAKT IN OP DE COMPILER
//   Error Prone is een plugin van javac. Met dit script aan compileert het
//   project dus mét die plugin, naar dezelfde build/classes als anders. Error
//   Prone controleert alleen en herschrijft geen code, maar Gradle ziet andere
//   compiler-opties en compileert opnieuw — bij het aanzetten én bij de
//   eerstvolgende gewone build daarna. Draai deze lens daarom niet tegelijk met
//   een andere.
//
// GEBRUIK (vanuit de wortel van de repository)
//   ./gradlew -I werkplaats/lenzen/vorm-errorprone.init.gradle.kts \
//       compileJava compileTestJava --continue --console=plain > errorprone.log 2>&1
//   python3 werkplaats/lenzen/errorprone_telling.py errorprone.log
//   Error Prone schrijft geen rapportbestand; de bevindingen staan als
//   compiler-waarschuwingen in de uitvoer.
//
// CODE VAN DERDEN, VASTGEPIND (herkomst nagelopen 2026-09-21)
//   gradle-errorprone-plugin 5.1.1    tbroyer, sinds 2018, Apache-2.0, Plugin Portal
//   error_prone_core         2.50.0   Google, sinds 2014, Apache-2.0, Maven Central
//
// MELDEND, NIET FALEND
//   allErrorsAsWarnings staat aan. Een deel van de controles van Error Prone
//   is standaard een FOUT en zou de compilatie afbreken; dit is een
//   meetinstrument op andermans code, geen poort. -Xmaxwarns staat hoog, want
//   javac kapt standaard af na 100 waarschuwingen en dan lijkt de telling
//   lager dan hij is.
//
// OOK DE TESTCODE
//   De vorm-lens vraagt eerst of de TEST zelf correct geschreven is; Error
//   Prone heeft daar eigen controles voor (JUnit-patronen). Daarom ook
//   compileTestJava.

import net.ltgt.gradle.errorprone.ErrorPronePlugin
import net.ltgt.gradle.errorprone.errorprone

initscript {
    repositories {
        gradlePluginPortal()
    }
    dependencies {
        classpath("net.ltgt.gradle:gradle-errorprone-plugin:5.1.1")
    }
}

allprojects {
    pluginManager.withPlugin("java") {
        apply<ErrorPronePlugin>()
        dependencies.add("errorprone", "com.google.errorprone:error_prone_core:2.50.0")

        tasks.withType<JavaCompile>().configureEach {
            options.errorprone {
                allErrorsAsWarnings.set(true)
                disableWarningsInGeneratedCode.set(true)
            }
            options.compilerArgs.addAll(listOf("-Xmaxwarns", "100000"))
            // Een meetinstrument hoort te meten. Error Prone haakt in op javac,
            // dus een taak die UP-TO-DATE staat controleert niets en levert nul
            // bevindingen — wat leest als schone code. Bij het AANzetten van
            // deze lens compileert Gradle toch al opnieuw (andere
            // compiler-opties); dit kost dus alleen bij een herhaalde run, en
            // dat is precies wanneer je een echte meting wilt.
            //   Erbij op 2026-09-22. `errorprone_telling.py` keurt zo'n log nu
            //   ook af; dit is de bewaker aan de bron, die daar de achtervang.
            outputs.upToDateWhen { false }
        }
    }
}
