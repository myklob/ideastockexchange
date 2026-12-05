package com.ideastockexchange.app.ui.list

import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.setValue
import androidx.lifecycle.ViewModel
import androidx.lifecycle.viewModelScope
import com.ideastockexchange.app.data.Site
import com.ideastockexchange.app.data.SiteRepository
import kotlinx.coroutines.launch

sealed interface BeliefsListState {
    data object Loading : BeliefsListState
    data class Loaded(val site: Site) : BeliefsListState
    data class Error(val message: String) : BeliefsListState
}

class BeliefsListViewModel : ViewModel() {

    var state: BeliefsListState by mutableStateOf(BeliefsListState.Loading)
        private set

    init { reload(refresh = false) }

    fun reload(refresh: Boolean = true) {
        state = BeliefsListState.Loading
        viewModelScope.launch {
            state = try {
                BeliefsListState.Loaded(SiteRepository.site(refresh))
            } catch (t: Throwable) {
                BeliefsListState.Error(t.message ?: "Network error")
            }
        }
    }
}
