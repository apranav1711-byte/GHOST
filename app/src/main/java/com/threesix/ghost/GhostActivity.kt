package com.threesix.ghost

import android.annotation.SuppressLint
import android.app.Activity
import android.content.Intent
import android.graphics.Color
import android.net.Uri
import android.os.Bundle
import android.webkit.ValueCallback
import android.webkit.WebChromeClient
import android.webkit.WebResourceRequest
import android.webkit.WebResourceResponse
import android.webkit.WebView
import android.webkit.WebViewClient
import android.widget.FrameLayout
import androidx.activity.ComponentActivity
import androidx.activity.OnBackPressedCallback
import androidx.activity.result.contract.ActivityResultContracts
import androidx.webkit.WebViewAssetLoader
import androidx.webkit.WebViewCompat
import androidx.webkit.WebViewFeature
import org.json.JSONObject

/** Packaged Ghost UI and offline examples, backed by the user's Wi-Fi laptop. */
class GhostActivity : ComponentActivity() {
    private lateinit var browser: WebView
    private var picker: ValueCallback<Array<Uri>>? = null
    private var pendingLesson: String? = null
    private val pickFile = registerForActivityResult(ActivityResultContracts.StartActivityForResult()) { result ->
        val files = if (result.resultCode == Activity.RESULT_OK) {
            WebChromeClient.FileChooserParams.parseResult(result.resultCode, result.data)
        } else null
        picker?.onReceiveValue(files)
        picker = null
    }

    @SuppressLint("SetJavaScriptEnabled")
    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        val root = FrameLayout(this).apply {
            setBackgroundColor(Color.rgb(247, 246, 241))
            setOnApplyWindowInsetsListener { view, insets ->
                @Suppress("DEPRECATION")
                view.setPadding(insets.systemWindowInsetLeft, insets.systemWindowInsetTop,
                    insets.systemWindowInsetRight, insets.systemWindowInsetBottom)
                insets
            }
        }
        browser = WebView(this)
        root.addView(browser)
        setContentView(root)
        val loader = WebViewAssetLoader.Builder()
            .addPathHandler("/app/", assetDirectory("app"))
            .addPathHandler("/assets/", assetDirectory("assets"))
            .addPathHandler("/demos/", assetDirectory("demos")).build()
        browser.settings.apply {
            javaScriptEnabled = true
            domStorageEnabled = true
            allowFileAccess = false
            allowContentAccess = true
            // The submission server runs over HTTP on the user's local Wi-Fi.
            mixedContentMode = android.webkit.WebSettings.MIXED_CONTENT_ALWAYS_ALLOW
            mediaPlaybackRequiresUserGesture = true
        }
        WebView.setWebContentsDebuggingEnabled(
            applicationInfo.flags and android.content.pm.ApplicationInfo.FLAG_DEBUGGABLE != 0)
        browser.webViewClient = object : WebViewClient() {
            override fun shouldInterceptRequest(view: WebView, request: WebResourceRequest): WebResourceResponse? =
                loader.shouldInterceptRequest(request.url)

            override fun shouldOverrideUrlLoading(view: WebView, request: WebResourceRequest): Boolean {
                if (!request.isForMainFrame) return false
                val url = request.url
                if (url.host == "appassets.androidplatform.net") return false
                if (url.scheme == "ghost") {
                    openLesson(url)
                    return true
                }
                if (url.scheme in listOf("https", "http")) {
                    runCatching { startActivity(Intent(Intent.ACTION_VIEW, url)) }
                }
                return true
            }

            override fun onPageFinished(view: WebView, url: String) {
                pendingLesson?.let { browser.evaluateJavascript("window.receiveLesson($it)", null) }
                pendingLesson = null
            }
        }
        browser.webChromeClient = object : WebChromeClient() {
            override fun onShowFileChooser(view: WebView, callback: ValueCallback<Array<Uri>>,
                                           params: FileChooserParams): Boolean {
                picker?.onReceiveValue(null)
                picker = callback
                return try {
                    pickFile.launch(params.createIntent().apply {
                        putExtra(Intent.EXTRA_ALLOW_MULTIPLE, params.mode == FileChooserParams.MODE_OPEN_MULTIPLE)
                    })
                    true
                } catch (_: Exception) {
                    picker = null
                    false
                }
            }
        }
        if (WebViewFeature.isFeatureSupported(WebViewFeature.WEB_MESSAGE_LISTENER)) {
            WebViewCompat.addWebMessageListener(browser, "GhostNative",
                setOf("https://appassets.androidplatform.net")) { _, message, _, isMainFrame, _ ->
                if (isMainFrame) {
                    runCatching {
                        val data = JSONObject(message.data ?: "{}")
                        if (data.optString("action") == "share") {
                            val text = data.getString("text").take(2000)
                            startActivity(Intent.createChooser(Intent(Intent.ACTION_SEND).apply {
                                type = "text/plain"
                                putExtra(Intent.EXTRA_TEXT, text)
                            }, "Share Ghost lesson"))
                        }
                    }
                }
            }
        }
        onBackPressedDispatcher.addCallback(this, object : OnBackPressedCallback(true) {
            override fun handleOnBackPressed() {
                browser.evaluateJavascript("window.ghostBack ? window.ghostBack() : false") { handled ->
                    if (handled != "true") {
                        isEnabled = false
                        onBackPressedDispatcher.onBackPressed()
                        isEnabled = true
                    }
                }
            }
        })
        browser.loadUrl("https://appassets.androidplatform.net/app/index.html")
        intent.data?.let { openLesson(it) }
    }

    private fun assetDirectory(directory: String) = WebViewAssetLoader.PathHandler { path ->
        if (path.split('/').any { it == ".." }) {
            WebResourceResponse("text/plain", "utf-8", null)
        } else {
            val mime = when (path.substringAfterLast('.', "")) {
                "html" -> "text/html"
                "css" -> "text/css"
                "js" -> "application/javascript"
                "svg" -> "image/svg+xml"
                "webp" -> "image/webp"
                "jpg" -> "image/jpeg"
                "woff2" -> "font/woff2"
                else -> "application/octet-stream"
            }
            runCatching { WebResourceResponse(mime, null, assets.open("$directory/${path.ifEmpty { "index.html" }}")) }
                .getOrElse { WebResourceResponse("text/plain", "utf-8", null) }
        }
    }

    private fun openLesson(uri: Uri) {
        val web = uri.scheme == "https" && uri.host == "ghost-threesix.vercel.app" &&
            uri.pathSegments.size == 2 && uri.pathSegments.first() == "lesson"
        if (!web && (uri.scheme != "ghost" || uri.host != "lesson")) return
        val id = uri.pathSegments.lastOrNull() ?: return
        if (!Regex("[a-zA-Z0-9-]{1,64}").matches(id)) return
        val payload = JSONObject().put("id", id).put("server", if (web) "https://ghost-threesix.vercel.app" else uri.getQueryParameter("server") ?: "").toString()
        pendingLesson = payload
        if (browser.progress == 100) {
            browser.evaluateJavascript("window.receiveLesson && window.receiveLesson($payload)", null)
            pendingLesson = null
        }
    }

    override fun onNewIntent(intent: Intent) {
        super.onNewIntent(intent)
        setIntent(intent)
        intent.data?.let { openLesson(it) }
    }

    override fun onPause() {
        browser.onPause()
        super.onPause()
    }

    override fun onResume() {
        super.onResume()
        browser.onResume()
    }

    override fun onDestroy() {
        picker?.onReceiveValue(null)
        browser.destroy()
        super.onDestroy()
    }
}
