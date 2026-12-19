plugins {
    id("com.android.application")
    id("org.jetbrains.kotlin.android")
}
android {
    namespace = "com.threesix.ghost"
    compileSdk = 36
    defaultConfig {
        applicationId = "com.threesix.ghost"
        minSdk = 26
        targetSdk = 36
        versionCode = 5
        versionName = "0.4-multiple-uploads"
        testInstrumentationRunner = "androidx.test.runner.AndroidJUnitRunner"
    }
    compileOptions {
        sourceCompatibility = JavaVersion.VERSION_17
        targetCompatibility = JavaVersion.VERSION_17
    }
    sourceSets["main"].assets.apply {
        srcDir("../website")
        include("app/**", "assets/**", "demos/**")
    }
}
kotlin { compilerOptions { jvmTarget.set(org.jetbrains.kotlin.gradle.dsl.JvmTarget.JVM_17) } }
dependencies {
    implementation("androidx.webkit:webkit:1.14.0")
    implementation("androidx.activity:activity-ktx:1.10.1")
    val cameraVersion = "1.5.3"
    for (module in listOf("core", "camera2", "lifecycle", "view")) {
        implementation("androidx.camera:camera-$module:$cameraVersion")
    }
    implementation("org.opencv:opencv:4.12.0")
    testImplementation("junit:junit:4.13.2")
    androidTestImplementation("androidx.test:runner:1.6.2")
    androidTestImplementation("androidx.test.ext:junit:1.2.1")
}
