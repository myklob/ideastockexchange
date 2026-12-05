package com.ideastockexchange.app.api

import com.ideastockexchange.app.BuildConfig
import com.ideastockexchange.app.model.AccountsExport
import com.ideastockexchange.app.model.GraphExport
import com.ideastockexchange.app.model.IndexedPage
import com.ideastockexchange.app.model.PageScores
import com.ideastockexchange.app.model.PagesIndex
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.withContext
import kotlinx.serialization.json.Json
import java.net.HttpURLConnection
import java.net.URL
import java.net.URLEncoder

val SiteJson = Json {
    ignoreUnknownKeys = true
    coerceInputValues = true
    isLenient = true
}

/** Reads the published static site's JSON exports. Android's HttpURLConnection asks for gzip and inflates it,
 *  so the two large exports (about 10 MB of JSON) cost about 2 MB on the wire. */
class SiteApi(baseUrl: String = BuildConfig.BASE_URL) {
    val base: String = baseUrl.trimEnd('/') + "/"

    suspend fun index(): PagesIndex = get("data/pages_index.json") { SiteJson.decodeFromString<PagesIndex>(it) }

    suspend fun graph(): GraphExport = get("data/ise.json") { SiteJson.decodeFromString<GraphExport>(it) }

    suspend fun scores(key: String): PageScores =
        get("p/${URLEncoder.encode(key, "UTF-8")}.json") { SiteJson.decodeFromString<PageScores>(it) }

    /** Null until the site publishes data/accounts.json. */
    suspend fun accounts(): AccountsExport? = try {
        get("data/accounts.json") { SiteJson.decodeFromString<AccountsExport>(it) }
    } catch (e: HttpException) {
        if (e.code == 404) null else throw e
    }

    fun pageUrl(page: IndexedPage): String = base + (page.page ?: "p/${page.key}.html")

    private suspend fun <T> get(path: String, decode: (String) -> T): T = withContext(Dispatchers.IO) {
        val conn = (URL(base + path).openConnection() as HttpURLConnection).apply {
            requestMethod = "GET"
            connectTimeout = 15_000
            readTimeout = 60_000
            setRequestProperty("Accept", "application/json")
        }
        try {
            val code = conn.responseCode
            if (code !in 200..299) throw HttpException(code, "HTTP $code for $path")
            decode(conn.inputStream.bufferedReader().use { it.readText() })
        } finally {
            conn.disconnect()
        }
    }
}

class HttpException(val code: Int, message: String) : RuntimeException(message)
