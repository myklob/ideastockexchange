package com.ideastockexchange.app.ui.portfolio

import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.setValue
import androidx.lifecycle.ViewModel
import androidx.lifecycle.viewModelScope
import com.ideastockexchange.app.data.AccountsRepository
import com.ideastockexchange.app.data.Site
import com.ideastockexchange.app.data.SiteRepository
import com.ideastockexchange.app.model.AccountsExport
import kotlinx.coroutines.launch

sealed interface MarketState {
    data object Loading : MarketState
    /** [accounts] is null while the site has not yet published data/accounts.json. */
    data class Loaded(val accounts: AccountsExport?, val site: Site?) : MarketState
    data class Error(val message: String) : MarketState
}

/** Shared by the Portfolio and Top 10 tabs: both print the accounts the site published. */
class MarketViewModel : ViewModel() {

    var state: MarketState by mutableStateOf(MarketState.Loading)
        private set

    init { refresh(force = false) }

    fun refresh(force: Boolean = true) {
        state = MarketState.Loading
        viewModelScope.launch {
            state = try {
                val accounts = AccountsRepository.accounts(refresh = force)
                val site = runCatching { SiteRepository.site() }.getOrNull()
                MarketState.Loaded(accounts, site)
            } catch (t: Throwable) {
                MarketState.Error(t.message ?: "Network error")
            }
        }
    }
}
