package com.cryptowatch.app

import android.app.Activity
import android.content.Context
import android.content.Intent
import android.net.Uri
import android.os.Bundle
import android.webkit.WebChromeClient
import android.webkit.WebView
import android.webkit.WebViewClient

/**
 * Hosts the official BitLabs web offerwall.
 * The launch URL must come from the authenticated backend /v1/integrations/bitlabs/launch endpoint.
 */
class BitLabsOfferwallActivity : Activity() {
    private var offerwall: WebView? = null

    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        val launchUrl = intent.getStringExtra(EXTRA_LAUNCH_URL) ?: run {
            finish()
            return
        }
        val uri = Uri.parse(launchUrl)
        if (uri.scheme != "https" || uri.host != "web.bitlabs.ai" ||
            uri.getQueryParameter("uid").isNullOrBlank() ||
            uri.getQueryParameter("token").isNullOrBlank() ||
            uri.getQueryParameter("in_app") != "true") {
            finish()
            return
        }

        val webView = WebView(this)
        offerwall = webView
        webView.settings.javaScriptEnabled = true
        webView.settings.domStorageEnabled = true
        webView.settings.allowFileAccess = false
        webView.settings.allowContentAccess = false
        webView.settings.javaScriptCanOpenWindowsAutomatically = false
        webView.settings.setSupportMultipleWindows(false)
        webView.webViewClient = WebViewClient()
        webView.webChromeClient = WebChromeClient()
        setContentView(webView)
        webView.loadUrl(launchUrl)
    }

    override fun onDestroy() {
        offerwall?.apply {
            stopLoading()
            loadUrl("about:blank")
            removeAllViews()
            destroy()
        }
        offerwall = null
        super.onDestroy()
    }

    companion object {
        private const val EXTRA_LAUNCH_URL = "com.cryptowatch.app.BITLABS_LAUNCH_URL"

        /**
         * Call only with launchUrl returned by the authenticated CryptoWatch backend.
         * Never accept a UID or a provider URL directly from an untrusted deep link.
         */
        fun launch(context: Context, launchUrl: String) {
            val uri = Uri.parse(launchUrl)
            require(uri.scheme == "https" && uri.host == "web.bitlabs.ai")
            require(uri.getQueryParameter("uid").isNullOrBlank().not())
            require(uri.getQueryParameter("token").isNullOrBlank().not())
            require(uri.getQueryParameter("in_app") == "true")
            context.startActivity(
                Intent(context, BitLabsOfferwallActivity::class.java)
                    .putExtra(EXTRA_LAUNCH_URL, launchUrl)
            )
        }
    }
}
