package com.ideastockexchange.app.ui.detail

import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.setValue
import androidx.lifecycle.ViewModel
import androidx.lifecycle.viewModelScope
import com.ideastockexchange.app.data.AccountsRepository
import com.ideastockexchange.app.data.Section
import com.ideastockexchange.app.data.SiteRepository
import com.ideastockexchange.app.model.AccountsExport
import com.ideastockexchange.app.model.IndexedPage
import com.ideastockexchange.app.model.PageScores
import kotlinx.coroutines.launch

sealed interface PageState {
    data object Loading : PageState
    data class Loaded(val page: IndexedPage, val bottomLine: String?, val sections: List<Section>) : PageState
    data class Error(val message: String) : PageState
}

class PageDetailViewModel : ViewModel() {

    var state: PageState by mutableStateOf(PageState.Loading)
        private set
    var scores: PageScores? by mutableStateOf(null)
        private set
    var accounts: AccountsExport? by mutableStateOf(null)
        private set

    private var loadedId = -1

    fun load(id: Int, force: Boolean = false) {
        if (!force && loadedId == id && state is PageState.Loaded) return
        loadedId = id
        state = PageState.Loading
        viewModelScope.launch {
            state = try {
                val site = SiteRepository.site()
                val page = site.page(id) ?: error("No page #$id in this build of the site.")
                launch { scores = runCatching { SiteRepository.api.scores(page.key) }.getOrNull() }
                PageState.Loaded(page, site.bottomLine(id), site.sections(id))
            } catch (t: Throwable) {
                PageState.Error(t.message ?: "Network error")
            }
        }
        viewModelScope.launch { accounts = runCatching { AccountsRepository.accounts() }.getOrNull() }
    }
}
