// Getrouwheid-lens: werkt de code ook onder ándere omstandigheden?
//
// WAT DIT IS
//   Een Gradle init-script, met `-I` van buitenaf over de build gelegd. Het
//   verandert niets aan wat er getest wordt, alleen aan de omgeving waarin de
//   tests draaien: een andere JDK, andere omgevingsvariabelen, andere
//   systeemeigenschappen. De build-scripts van het project blijven ongewijzigd.
//
// WAAROM DEZE LENS HIER DEZE VORM HEEFT (meta/testing/philosophy.md, dotfiles)
//   De kern van Nelumbo heeft geen externe services; er valt niets te mocken of
//   in een container te zetten. Dan verschuift de vraag naar
//   omgevings-resistentie: draait de code op elke beoogde JDK, en in een
//   andere taal-, tijdzone- en tekenset-instelling dan die van de ontwikkelaar.
//
// GEBRUIK (vanuit de wortel van de repository; combineer naar behoefte)
//   ./gradlew -I werkplaats/lenzen/getrouwheid.init.gradle.kts cleanTest test --continue \
//       -PlensJdk=25 \
//       -Porg.gradle.java.installations.paths=$HOME/.local/jdk-25 \
//       -Porg.gradle.java.installations.auto-download=false
//   … -PlensEnv=RANDOM_NELUMBO=false,REVERSE_NELUMBO=true
//   … -PlensSysProps=user.language=tr,user.country=TR
//   Met herhaalmeting.sh erbij krijg je per variant de tellingen en de namen
//   van de mislukte tests.
//
// DE JDK: ALLEEN DE TESTS, NIET DE COMPILER
//   -PlensJdk verandert waar de tests op DRAAIEN. Het project compileert nog
//   steeds met zijn eigen toolchain (21). Dat is het geval dat ertoe doet: een
//   gebruiker draait het uitgebrachte jar op een nieuwere JDK.
//
// OMGEVINGSVARIABELEN, GEEN -D, VOOR DE KNOPPEN VAN NELUMBO
//   De testklassen van het project zetten RANDOM_NELUMBO, REVERSE_NELUMBO en
//   PARALLEL_COLLECTIONS zelf, via NelumboTestBase.setProp. Die methode geeft
//   voorrang aan een omgevingsvariabele met dezelfde naam. Een -D op de
//   Gradle-aanroep bereikt de test-JVM niet (het project geeft hem niet door),
//   en een systeemeigenschap op de test-JVM wordt pas gelezen nadat de eerste
//   testklasse hem al gezet kan hebben. De omgevingsvariabele is de weg die het
//   project zelf biedt.
//
// DE BEWAKER
//   Elke testtaak drukt af op welke JDK en met welke instellingen hij draait.
//   Zonder die regel in het log is niet aan te tonen dat de variant werkelijk
//   gold, en dan is een groene run geen uitspraak over die variant.

fun paren(naam: String, waarde: String?): Map<String, String> =
    waarde.orEmpty().split(",").map { it.trim() }.filter { it.isNotEmpty() }.associate {
        val delen = it.split("=", limit = 2)
        if (delen.size != 2 || delen[0].isBlank()) {
            throw GradleException("getrouwheid-lens: '$it' in -P$naam is geen naam=waarde.")
        }
        delen[0].trim() to delen[1].trim()
    }

allprojects {
    pluginManager.withPlugin("java") {
        val jdk = (findProperty("lensJdk") as String?)?.trim().orEmpty()
        val env = paren("lensEnv", findProperty("lensEnv") as String?)
        val sysProps = paren("lensSysProps", findProperty("lensSysProps") as String?)

        tasks.withType<Test>().configureEach {
            if (jdk.isNotEmpty()) {
                val versie = jdk.toIntOrNull()
                    ?: throw GradleException("getrouwheid-lens: -PlensJdk='$jdk' is geen geheel getal.")
                val toolchains = project.extensions.getByType<JavaToolchainService>()
                javaLauncher.set(toolchains.launcherFor { languageVersion.set(JavaLanguageVersion.of(versie)) })
            }
            env.forEach { (naam, waarde) -> environment(naam, waarde) }
            sysProps.forEach { (naam, waarde) -> systemProperty(naam, waarde) }

            doFirst {
                val launcher = javaLauncher.orNull?.metadata
                println(
                    "getrouwheid-lens [$path]: JDK ${launcher?.javaRuntimeVersion ?: "onbekend"} " +
                    "(${launcher?.installationPath?.asFile ?: "?"}), env=$env, sysProps=$sysProps"
                )
            }
        }
    }
}
