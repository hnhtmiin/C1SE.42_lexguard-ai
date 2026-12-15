import java.io.FileInputStream
import java.util.Properties

plugins {
    id("com.android.application")
    // The Flutter Gradle Plugin must be applied after the Android and Kotlin Gradle plugins.
    id("dev.flutter.flutter-gradle-plugin")
}

val keystoreProperties = Properties()
val keystorePropertiesFile = rootProject.file("key.properties")
if (keystorePropertiesFile.exists()) {
    keystoreProperties.load(FileInputStream(keystorePropertiesFile))
}

android {
    namespace = "com.example.lexguard_mobile"
    compileSdk = 36
    ndkVersion = flutter.ndkVersion

    androidResources {
        // Keep Flutter's .env asset by omitting the default .* exclusion.
        ignoreAssetsPattern = "!.svn:!.git:!.ds_store:!*.scc:<dir>_*:!CVS:!thumbs.db:!picasa.ini:!*~"
    }

    compileOptions {
        sourceCompatibility = JavaVersion.VERSION_17
        targetCompatibility = JavaVersion.VERSION_17
    }

    defaultConfig {
        // TODO: Specify your own unique Application ID (https://developer.android.com/studio/build/application-id.html).
        applicationId = "com.example.lexguard_mobile"
        // You can update the following values to match your application needs.
        // For more information, see: https://flutter.dev/to/review-gradle-config.
        minSdk = flutter.minSdkVersion
        targetSdk = flutter.targetSdkVersion
        versionCode = flutter.versionCode
        versionName = flutter.versionName
    }

    signingConfigs {
        create("release") {
            keyAlias = keystoreProperties.getProperty("keyAlias")
                ?: error("Thiếu keyAlias trong android/key.properties — không ký release bằng khóa debug.")
            keyPassword = keystoreProperties.getProperty("keyPassword")
                ?: error("Thiếu keyPassword trong android/key.properties.")
            storeFile = keystoreProperties.getProperty("storeFile")?.let { file(it) }
                ?: error("Thiếu storeFile trong android/key.properties.")
            storePassword = keystoreProperties.getProperty("storePassword")
                ?: error("Thiếu storePassword trong android/key.properties.")
        }
    }

    buildTypes {
        release {
            // Ký bằng keystore release riêng (android/key.properties) — KHÔNG dùng khóa debug.
            signingConfig = signingConfigs.getByName("release")
        }
    }
}

kotlin {
    compilerOptions {
        jvmTarget = org.jetbrains.kotlin.gradle.dsl.JvmTarget.JVM_17
    }
}

flutter {
    source = "../.."
}
