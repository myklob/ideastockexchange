package com.ideastockexchange.app.data

import android.content.Context
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.setValue
import com.ideastockexchange.app.api.SiteApi
import com.ideastockexchange.app.model.AccountsExport
import kotlinx.coroutines.async
import kotlinx.coroutines.coroutineScope
import kotlinx.coroutines.sync.Mutex
import kotlinx.coroutines.sync.withLock

/** The site's two big exports, loaded once per process and shared by every screen. */
object SiteRepository {
    val api = SiteApi()
    private val mutex = Mutex()
    @Volatile private var cached: Site? = null

    suspend fun site(refresh: Boolean = false): Site = mutex.withLock {
        if (!refresh) cached?.let { return@withLock it }
        coroutineScope {
            val index = async { api.index() }
            val graph = async { api.graph() }
            Site(index.await(), graph.await()).also { cached = it }
        }
    }
}

/** data/accounts.json, re-read whenever a screen asks for fresh numbers. Null while the site has not published it. */
object AccountsRepository {
    @Volatile private var cached: AccountsExport? = null

    suspend fun accounts(refresh: Boolean = false): AccountsExport? {
        if (!refresh) cached?.let { return it }
        return SiteRepository.api.accounts().also { cached = it }
    }
}

/** The player's GitHub login: the site files every stake under the account that opens the issue. */
class LoginStore private constructor(context: Context) {
    private val prefs = context.applicationContext.getSharedPreferences("ise", Context.MODE_PRIVATE)

    var login: String by mutableStateOf(prefs.getString(KEY, "").orEmpty())
        private set

    fun save(value: String) {
        val clean = value.trim().removePrefix("@")
        prefs.edit().putString(KEY, clean).apply()
        login = clean
    }

    companion object {
        private const val KEY = "github_login"
        @Volatile private var instance: LoginStore? = null

        fun get(context: Context): LoginStore =
            instance ?: synchronized(this) { instance ?: LoginStore(context).also { instance = it } }
    }
}
