package com.ideastockexchange.app.ui.leaderboard

import androidx.compose.foundation.background
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.PaddingValues
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.layout.size
import androidx.compose.foundation.lazy.LazyColumn
import androidx.compose.foundation.lazy.itemsIndexed
import androidx.compose.foundation.shape.CircleShape
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.OutlinedButton
import androidx.compose.material3.Text
import androidx.compose.runtime.Composable
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.clip
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.platform.LocalContext
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.unit.dp
import com.ideastockexchange.app.data.LoginStore
import com.ideastockexchange.app.model.Account
import com.ideastockexchange.app.model.Market
import com.ideastockexchange.app.ui.common.CenteredSpinner
import com.ideastockexchange.app.ui.common.ErrorView
import com.ideastockexchange.app.ui.common.money
import com.ideastockexchange.app.ui.common.signedMoney
import com.ideastockexchange.app.ui.portfolio.MarketState
import com.ideastockexchange.app.ui.portfolio.MarketViewModel
import com.ideastockexchange.app.ui.theme.ConRed
import com.ideastockexchange.app.ui.theme.ProGreen

/** The ten accounts worth the most today, as the site's investing page ranks them. Only real accounts: a player
 *  appears once the site has filed a stake under their GitHub login. */
@Composable
fun LeaderboardScreen(viewModel: MarketViewModel) {
    val login = LoginStore.get(LocalContext.current).login

    Column(modifier = Modifier.fillMaxSize().padding(horizontal = 12.dp)) {
        Row(modifier = Modifier.fillMaxWidth().padding(top = 12.dp), verticalAlignment = Alignment.CenterVertically) {
            Column(modifier = Modifier.weight(1f)) {
                Text("Top 10 players", style = MaterialTheme.typography.titleMedium, fontWeight = FontWeight.SemiBold)
                Text(
                    "Ranked by what each account is worth today: cash, plus shares at today's price, plus open bets.",
                    style = MaterialTheme.typography.labelSmall,
                    color = MaterialTheme.colorScheme.secondary,
                )
            }
            OutlinedButton(onClick = { viewModel.refresh() }) { Text("Refresh") }
        }

        when (val state = viewModel.state) {
            is MarketState.Loading -> CenteredSpinner()
            is MarketState.Error -> ErrorView(state.message) { viewModel.refresh() }
            is MarketState.Loaded -> {
                val start = state.accounts?.start ?: Market.START
                val top = state.accounts?.accounts.orEmpty().take(10)
                if (top.isEmpty()) {
                    Text(
                        "Nobody has staked yet. Every GitHub account starts with ${money(start)} of play money; " +
                            "invest in a belief you think is underrated, or against one you think is overrated, and you will be on this board " +
                            "once the site files your stake.",
                        style = MaterialTheme.typography.bodySmall,
                        modifier = Modifier.padding(vertical = 24.dp),
                    )
                } else {
                    LazyColumn(
                        contentPadding = PaddingValues(vertical = 12.dp),
                        verticalArrangement = Arrangement.spacedBy(6.dp),
                    ) {
                        itemsIndexed(top, key = { _, a -> a.login }) { i, account ->
                            LeaderboardRow(i + 1, account, start, account.login.equals(login, ignoreCase = true))
                        }
                        state.accounts?.builtOn?.let { on ->
                            item {
                                Text("As published on $on.", style = MaterialTheme.typography.labelSmall, color = MaterialTheme.colorScheme.secondary)
                            }
                        }
                    }
                }
            }
        }
    }
}

@Composable
private fun LeaderboardRow(rank: Int, account: Account, start: Double, isYou: Boolean) {
    val made = account.net - start
    Row(
        modifier = Modifier
            .fillMaxWidth()
            .clip(RoundedCornerShape(10.dp))
            .background(
                if (isYou) MaterialTheme.colorScheme.primary.copy(alpha = 0.10f)
                else MaterialTheme.colorScheme.surfaceVariant.copy(alpha = 0.35f)
            )
            .padding(horizontal = 12.dp, vertical = 10.dp),
        verticalAlignment = Alignment.CenterVertically,
        horizontalArrangement = Arrangement.spacedBy(12.dp),
    ) {
        RankBadge(rank)
        Column(modifier = Modifier.weight(1f)) {
            Text(
                "@${account.login}" + if (isYou) " (you)" else "",
                style = MaterialTheme.typography.bodyLarge,
                fontWeight = if (isYou) FontWeight.SemiBold else FontWeight.Normal,
            )
            Text("${signedMoney(made)} made", style = MaterialTheme.typography.labelSmall, color = if (made >= 0) ProGreen else ConRed)
        }
        Text(money(account.net), style = MaterialTheme.typography.titleSmall, fontWeight = FontWeight.SemiBold)
    }
}

@Composable
private fun RankBadge(rank: Int) {
    val fill = when (rank) {
        1 -> Color(0xFFFFD700)
        2 -> Color(0xFFC0C0C0)
        3 -> Color(0xFFCD7F32)
        else -> MaterialTheme.colorScheme.surfaceVariant
    }
    Box(modifier = Modifier.size(32.dp).clip(CircleShape).background(fill), contentAlignment = Alignment.Center) {
        Text(
            "$rank",
            style = MaterialTheme.typography.labelMedium,
            fontWeight = FontWeight.Bold,
            color = if (rank <= 3) Color.Black else MaterialTheme.colorScheme.onSurface,
        )
    }
}
