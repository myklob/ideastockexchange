package com.ideastockexchange.app.ui.portfolio

import androidx.compose.foundation.background
import androidx.compose.foundation.border
import androidx.compose.foundation.clickable
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.rememberScrollState
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.foundation.text.KeyboardOptions
import androidx.compose.foundation.verticalScroll
import androidx.compose.material3.Button
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.OutlinedButton
import androidx.compose.material3.OutlinedTextField
import androidx.compose.material3.Text
import androidx.compose.material3.TextButton
import androidx.compose.runtime.Composable
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.saveable.rememberSaveable
import androidx.compose.runtime.setValue
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.clip
import androidx.compose.ui.platform.LocalContext
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.text.input.KeyboardType
import androidx.compose.ui.unit.dp
import com.ideastockexchange.app.BuildConfig
import com.ideastockexchange.app.data.LoginStore
import com.ideastockexchange.app.model.Holding
import com.ideastockexchange.app.model.Market
import com.ideastockexchange.app.ui.common.CenteredSpinner
import com.ideastockexchange.app.ui.common.ErrorView
import com.ideastockexchange.app.ui.common.Stat
import com.ideastockexchange.app.ui.common.money
import com.ideastockexchange.app.ui.common.openInBrowser
import com.ideastockexchange.app.ui.common.shares
import com.ideastockexchange.app.ui.common.signedMoney
import com.ideastockexchange.app.ui.theme.ConRed
import com.ideastockexchange.app.ui.theme.ProGreen

@Composable
fun PortfolioScreen(viewModel: MarketViewModel, onOpenPage: (pageId: Int) -> Unit) {
    val context = LocalContext.current
    val store = LoginStore.get(context)
    val login = store.login

    if (login.isBlank()) {
        LoginForm(onSave = { store.save(it); viewModel.refresh() })
        return
    }

    when (val state = viewModel.state) {
        is MarketState.Loading -> CenteredSpinner()
        is MarketState.Error -> ErrorView(state.message) { viewModel.refresh() }
        is MarketState.Loaded -> {
            val start = state.accounts?.start ?: Market.START
            val account = state.accounts?.accounts?.firstOrNull { it.login.equals(login, ignoreCase = true) }
            val rank = state.accounts?.accounts?.indexOfFirst { it.login.equals(login, ignoreCase = true) }?.takeIf { it >= 0 }?.plus(1)
            val holdings = state.accounts?.holdings.orEmpty().filter { it.login.equals(login, ignoreCase = true) }
            val net = account?.net ?: start

            Column(
                modifier = Modifier.fillMaxSize().verticalScroll(rememberScrollState()).padding(12.dp),
                verticalArrangement = Arrangement.spacedBy(10.dp),
            ) {
                Column(
                    modifier = Modifier
                        .fillMaxWidth()
                        .clip(RoundedCornerShape(14.dp))
                        .background(MaterialTheme.colorScheme.surfaceVariant.copy(alpha = 0.4f))
                        .padding(14.dp),
                    verticalArrangement = Arrangement.spacedBy(8.dp),
                ) {
                    Row(verticalAlignment = Alignment.CenterVertically) {
                        Text("@$login", style = MaterialTheme.typography.titleMedium, fontWeight = FontWeight.SemiBold, modifier = Modifier.weight(1f))
                        TextButton(onClick = { store.save("") }) { Text("Change") }
                    }
                    Row(horizontalArrangement = Arrangement.spacedBy(12.dp)) {
                        Stat("Worth today", money(net), Modifier.weight(1f))
                        Stat("Made or lost", signedMoney(net - start), Modifier.weight(1f), if (net >= start) ProGreen else ConRed)
                    }
                    Row(horizontalArrangement = Arrangement.spacedBy(12.dp)) {
                        Stat("Cash", money(account?.cash ?: start), Modifier.weight(1f))
                        Stat("Shares, worth today", money(account?.holdingsWorth ?: 0.0), Modifier.weight(1f))
                    }
                    if (account != null) {
                        Row(horizontalArrangement = Arrangement.spacedBy(12.dp)) {
                            Stat("Made on shares sold", signedMoney(account.realized), Modifier.weight(1f))
                            Stat("Rank", rank?.let { "#$it" } ?: "", Modifier.weight(1f))
                        }
                    }
                    OutlinedButton(onClick = { viewModel.refresh() }, modifier = Modifier.fillMaxWidth()) { Text("Refresh") }
                }

                when {
                    state.accounts == null -> Note("The site has not published its accounts yet, so every account reads as the ${money(start)} it starts with.")
                    account == null -> Note(
                        "No stakes filed under @$login yet. Every GitHub account starts with ${money(start)} of play money. " +
                            "Open any belief in Browse and tap Underrated or Overrated to invest. A stake shows here once the site files it and rebuilds."
                    )
                    holdings.isEmpty() -> Note("No shares held right now.")
                }

                holdings.forEach { h ->
                    val page = state.site?.page(h.key)
                    HoldingCard(
                        holding = h,
                        title = page?.title ?: h.key,
                        onOpen = page?.let { p -> { onOpenPage(p.id) } },
                        onSell = {
                            openInBrowser(
                                context,
                                Market.stakeUrl(BuildConfig.REPO_URL, h.key, Market.Kind.SELL, Market.Side.ofWire(h.side), page?.title, "all"),
                            )
                        },
                    )
                }
                state.accounts?.builtOn?.let { Note("As published on $it.") }
            }
        }
    }
}

@Composable
private fun LoginForm(onSave: (String) -> Unit) {
    var text by rememberSaveable { mutableStateOf("") }
    Column(
        modifier = Modifier.fillMaxSize().padding(24.dp),
        verticalArrangement = Arrangement.spacedBy(12.dp, Alignment.CenterVertically),
    ) {
        Text("Your play-money account", style = MaterialTheme.typography.titleMedium, fontWeight = FontWeight.SemiBold)
        Text(
            "Every GitHub account starts with ${money(Market.START)} of play money. Stakes are filed as GitHub issues under your login, " +
                "so the leaderboard ranks real people. Enter the GitHub username you will submit stakes with.",
            style = MaterialTheme.typography.bodySmall,
        )
        OutlinedTextField(
            value = text,
            onValueChange = { text = it.trim() },
            label = { Text("GitHub username") },
            singleLine = true,
            keyboardOptions = KeyboardOptions(keyboardType = KeyboardType.Ascii),
            modifier = Modifier.fillMaxWidth(),
        )
        Button(onClick = { onSave(text) }, enabled = text.isNotBlank(), modifier = Modifier.fillMaxWidth()) { Text("Save") }
    }
}

@Composable
private fun HoldingCard(holding: Holding, title: String, onOpen: (() -> Unit)?, onSell: () -> Unit) {
    val forSide = Market.Side.ofWire(holding.side) == Market.Side.FOR
    val tint = if (forSide) ProGreen else ConRed
    val gain = holding.worth - holding.cost
    Column(
        modifier = Modifier
            .fillMaxWidth()
            .clip(RoundedCornerShape(12.dp))
            .border(1.dp, tint.copy(alpha = 0.3f), RoundedCornerShape(12.dp))
            .background(tint.copy(alpha = 0.06f))
            .then(if (onOpen != null) Modifier.clickable { onOpen() } else Modifier)
            .padding(12.dp),
        verticalArrangement = Arrangement.spacedBy(6.dp),
    ) {
        Text(
            (if (forSide) "FOR" else "AGAINST") + " · ${shares(holding.shares)} shares",
            style = MaterialTheme.typography.labelSmall,
            color = tint,
            fontWeight = FontWeight.Bold,
        )
        Text(title, style = MaterialTheme.typography.bodyMedium)
        Row(horizontalArrangement = Arrangement.spacedBy(12.dp)) {
            Stat("Paid", money(holding.cost), Modifier.weight(1f))
            Stat("Worth today", money(holding.worth), Modifier.weight(1f))
            Stat("Gain", signedMoney(gain), Modifier.weight(1f), if (gain >= 0) ProGreen else ConRed)
        }
        OutlinedButton(onClick = onSell, modifier = Modifier.fillMaxWidth()) { Text("Sell all on GitHub") }
    }
}

@Composable
private fun Note(text: String) {
    Text(text, style = MaterialTheme.typography.bodySmall, color = MaterialTheme.colorScheme.secondary)
}
