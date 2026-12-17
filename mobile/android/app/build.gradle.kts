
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

// Tên biến phải KHÁC tên thuộc tính của SigningConfig: trong khối create("release")
// mà trùng tên thì `keyAlias = keyAlias` tự gán chính nó (null), keystore bị coi là thiếu.
val releaseKeyAlias = keystoreProperties.getProperty("keyAlias")
val releaseKeyPassword = keystoreProperties.getProperty("keyPassword")
val releaseStorePassword = keystoreProperties.getProperty("storePassword")
val releaseStoreFilePath = keystoreProperties.getProperty("storeFile")

val releaseKeystoreFile = releaseStoreFilePath?.let { file(it) }

val releaseSigningConfigured =
    !releaseKeyAlias.isNullOrBlank() &&
    !releaseKeyPassword.isNullOrBlank() &&
    !releaseStorePassword.isNullOrBlank() &&
    releaseKeystoreFile != null &&
    releaseKeystoreFile.exists()

// Chỉ kiểm tra keystore khi thực sự build Release.
val validateReleaseSigning by tasks.registering {
    doLast {
        if (!keystorePropertiesFile.exists()) {
            throw GradleException(
                "Không tìm thấy android/key.properties. Không thể build Release."
            )
        }

        val requiredProperties = listOf(
            "keyAlias",
            "keyPassword",
            "storeFile",
            "storePassword"
        )

        val missingProperties = requiredProperties.filter {
            keystoreProperties.getProperty(it).isNullOrBlank()
        }

        if (missingProperties.isNotEmpty()) {
            throw GradleException(
                "Thiếu thông tin trong android/key.properties: " +
                    missingProperties.joinToString(", ")
            )
        }

        if (releaseKeystoreFile == null || !releaseKeystoreFile.exists()) {
            throw GradleException(
                "Không tìm thấy file keystore được khai báo trong key.properties."
            )
        }
    }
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
        // Phải đổi tên gói trước khi nộp CH Play: Play từ chối tên bắt đầu bằng com.example.
        applicationId = "com.example.lexguard_mobile"
        minSdk = flutter.minSdkVersion
        targetSdk = flutter.targetSdkVersion
        versionCode = flutter.versionCode
        versionName = flutter.versionName
    }

    signingConfigs {
        if (releaseSigningConfigured) {
            create("release") {
                keyAlias = releaseKeyAlias
                keyPassword = releaseKeyPassword
                storeFile = releaseKeystoreFile
                storePassword = releaseStorePassword
            }
        }
    }

    buildTypes {
        getByName("release") {
            if (releaseSigningConfigured) {
                signingConfig = signingConfigs.getByName("release")
            }
        }
    }
}

// Bắt buộc kiểm tra keystore khi chạy các tác vụ đóng gói Release.
tasks.configureEach {
    val taskName = name.lowercase()

    val isReleasePackagingTask =
        taskName.contains("release") &&
        (
            taskName.startsWith("assemble") ||
            taskName.startsWith("bundle") ||
            taskName.startsWith("package")
        )

    if (isReleasePackagingTask) {
        dependsOn(validateReleaseSigning)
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
