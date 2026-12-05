package com.ideastockexchange.app.ui.list

import androidx.compose.foundation.background
import androidx.compose.foundation.clickable
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.PaddingValues
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.lazy.LazyColumn
import androidx.compose.foundation.lazy.items
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.material3.HorizontalDivider
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.OutlinedTextField
import androidx.compose.material3.Text
import androidx.compose.runtime.Composable
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.saveable.rememberSaveable
import androidx.compose.runtime.setValue
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.clip
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.unit.dp
import androidx.lifecycle.viewmodel.compose.viewModel
import com.ideastockexchange.app.model.IndexedPage
import com.ideastockexchange.app.model.Market
import com.ideastockexchange.app.ui.common.CenteredSpinner
import com.ideastockexchange.app.ui.common.ErrorView
import com.ideastockexchange.app.ui.common.score

@Composable
fun BeliefsListScreen(
    onPageClick: (IndexedPage) -> Unit,
    viewModel: BeliefsListViewModel = viewModel(),
) {
    var search by rememberSaveable { mutableStateOf("") }

    Column(modifier = Modifier.fillMaxSize().padding(horizontal = 12.dp)) {
        OutlinedTextField(
            value = search,
            onValueChange = { search = it },
            placeholder = { Text("Search beliefs and claims") },
            singleLine = true,
            modifier = Modifier.fillMaxWidth().padding(vertical = 8.dp),
        )

        when (val state = viewModel.state) {
            is BeliefsListState.Loading -> CenteredSpinner()
            is BeliefsListState.Error -> ErrorView(state.message) { viewModel.reload() }
            is BeliefsListState.Loaded -> {
                val rows = remember(state.site, search) { state.site.search(search) }
                if (search.isBlank()) {
                    Text(
                        "${state.site.beliefs.size} beliefs" + (state.site.builtOn?.let { ", as published on $it" } ?: ""),
                        style = MaterialTheme.typography.labelSmall,
                        color = MaterialTheme.colorScheme.secondary,
                    )
                }
                LazyColumn(contentPadding = PaddingValues(vertical = 8.dp)) {
                    items(rows, key = { it.id }) { page ->
                        PageRow(page, onClick = { onPageClick(page) })
                        HorizontalDivider(color = Color(0x14000000))
                    }
                }
            }
        }
    }
}

@Composable
private fun PageRow(page: IndexedPage, onClick: () -> Unit) {
    Column(
        modifier = Modifier
            .fillMaxWidth()
            .clickable { onClick() }
            .padding(vertical = 12.dp, horizontal = 4.dp)
    ) {
        Text(page.title, style = MaterialTheme.typography.bodyLarge)
        Row(
            horizontalArrangement = Arrangement.spacedBy(8.dp),
            verticalAlignment = Alignment.CenterVertically,
            modifier = Modifier.padding(top = 4.dp),
        ) {
            if (page.kind != "belief") Pill(page.kind)
            page.truth?.let { t ->
                Text(
                    "Truth ${score(t)} · a share for ${score(Market.price(t, Market.Side.FOR))}, against ${score(Market.price(t, Market.Side.AGAINST))}",
                    style = MaterialTheme.typography.labelSmall,
                    color = MaterialTheme.colorScheme.secondary,
                )
            }
        }
    }
}

@Composable
private fun Pill(text: String) {
    Text(
        text = text,
        style = MaterialTheme.typography.labelSmall,
        modifier = Modifier
            .clip(RoundedCornerShape(8.dp))
            .background(Color(0x1F000000))
            .padding(horizontal = 8.dp, vertical = 2.dp),
    )
}
