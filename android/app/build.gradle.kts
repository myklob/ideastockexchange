import java.util.Properties

plugins {
    id("com.android.application")
    id("org.jetbrains.kotlin.android")
    id("org.jetbrains.kotlin.plugin.compose")
    id("org.jetbrains.kotlin.plugin.serialization")
}

// The published site the app reads: the static site's pages and JSON exports
// (tools/static-site). Override with ise.base.url in local.properties or
// -PiseBaseUrl=... to point at a local build of the site.
val baseUrl: String = run {
    val local = rootProject.file("local.properties")
    val props = Properties()
    if (local.exists()) local.inputStream().use { props.load(it) }
    val fromProp = (project.findProperty("iseBaseUrl") as String?)
        ?: props.getProperty("ise.base.url")
    fromProp ?: "https://myklob.github.io/ideastockexchange/beliefs/"
}

android {
    namespace = "com.ideastockexchange.app"
    compileSdk = 35

    defaultConfig {
        applicationId = "com.ideastockexchange.app"
        minSdk = 24
        targetSdk = 35
        versionCode = 2
        versionName = "0.2.0"

        buildConfigField("String", "BASE_URL", "\"$baseUrl\"")
        // Stakes are filed through this repository's stake form (.github/ISSUE_TEMPLATE/stake.yml).
        buildConfigField("String", "REPO_URL", "\"https://github.com/myklob/ideastockexchange\"")
    }

    buildTypes {
        release {
            isMinifyEnabled = false
            proguardFiles(getDefaultProguardFile("proguard-android-optimize.txt"))
        }
    }

    compileOptions {
        sourceCompatibility = JavaVersion.VERSION_17
        targetCompatibility = JavaVersion.VERSION_17
    }

    kotlinOptions {
        jvmTarget = "17"
    }

    buildFeatures {
        compose = true
        buildConfig = true
    }

    testOptions {
        unitTests.all { test ->
            // Set ISE_EXPORT_DIR to a folder holding pages_index.json, ise.json and accounts.json downloaded from the
            // site to also decode the live exports (SiteExportTest); without it that test is skipped.
            test.systemProperty("ise.export.dir", System.getenv("ISE_EXPORT_DIR") ?: "")
        }
    }

    packaging {
        resources.excludes += "/META-INF/{AL2.0,LGPL2.1}"
    }
}

dependencies {
    val composeBom = platform("androidx.compose:compose-bom:2024.09.03")
    implementation(composeBom)
    androidTestImplementation(composeBom)

    implementation("androidx.core:core-ktx:1.13.1")
    implementation("androidx.activity:activity-compose:1.9.2")
    implementation("androidx.lifecycle:lifecycle-runtime-ktx:2.8.6")
    implementation("androidx.lifecycle:lifecycle-viewmodel-compose:2.8.6")

    implementation("androidx.compose.ui:ui")
    implementation("androidx.compose.ui:ui-tooling-preview")
    implementation("androidx.compose.material3:material3")
    implementation("androidx.compose.material:material-icons-extended")

    implementation("androidx.navigation:navigation-compose:2.8.1")

    implementation("org.jetbrains.kotlinx:kotlinx-coroutines-android:1.9.0")
    implementation("org.jetbrains.kotlinx:kotlinx-serialization-json:1.7.3")

    debugImplementation("androidx.compose.ui:ui-tooling")

    testImplementation("junit:junit:4.13.2")
}
