package com.ideastockexchange.app.ui.detail

import androidx.compose.foundation.background
import androidx.compose.foundation.border
import androidx.compose.foundation.clickable
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.rememberScrollState
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.foundation.verticalScroll
import androidx.compose.material.icons.Icons
import androidx.compose.material.icons.filled.ChevronRight
import androidx.compose.material3.Button
import androidx.compose.material3.ButtonDefaults
import androidx.compose.material3.Icon
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.OutlinedButton
import androidx.compose.material3.SnackbarHost
import androidx.compose.material3.SnackbarHostState
import androidx.compose.material3.Text
import androidx.compose.runtime.Composable
import androidx.compose.runtime.LaunchedEffect
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.rememberCoroutineScope
import androidx.compose.runtime.setValue
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.clip
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.platform.LocalContext
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.unit.dp
import androidx.lifecycle.viewmodel.compose.viewModel
import com.ideastockexchange.app.BuildConfig
import com.ideastockexchange.app.data.LoginStore
import com.ideastockexchange.app.data.Row as TableRow
import com.ideastockexchange.app.data.Section
import com.ideastockexchange.app.data.SiteRepository
import com.ideastockexchange.app.model.Market
import com.ideastockexchange.app.ui.common.CenteredSpinner
import com.ideastockexchange.app.ui.common.ErrorView
import com.ideastockexchange.app.ui.common.Stat
import com.ideastockexchange.app.ui.common.money
import com.ideastockexchange.app.ui.common.openInBrowser
import com.ideastockexchange.app.ui.common.quantity
import com.ideastockexchange.app.ui.common.score
import com.ideastockexchange.app.ui.common.shares
import com.ideastockexchange.app.ui.common.toneColor
import com.ideastockexchange.app.ui.theme.ConRed
import com.ideastockexchange.app.ui.theme.ProGreen
import kotlinx.coroutines.launch
import java.util.Locale
import kotlin.math.roundToInt

@Composable
fun PageDetailScreen(
    pageId: Int,
    onRowClick: (pageId: Int) -> Unit,
    viewModel: PageDetailViewModel = viewModel(),
) {
    LaunchedEffect(pageId) { viewModel.load(pageId) }
    val context = LocalContext.current
    val login = LoginStore.get(context).login
    val snackbar = remember { SnackbarHostState() }
    val scope = rememberCoroutineScope()
    var pendingSide: Market.Side? by remember { mutableStateOf(null) }

    Box(modifier = Modifier.fillMaxSize()) {
        when (val state = viewModel.state) {
            is PageState.Loading -> CenteredSpinner()
            is PageState.Error -> ErrorView(state.message) { viewModel.load(pageId, force = true) }
            is PageState.Loaded -> {
                val page = state.page
                val accounts = viewModel.accounts
                val account = accounts?.accounts?.firstOrNull { it.login.equals(login, ignoreCase = true) }
                val cash = account?.cash ?: (accounts?.start ?: Market.START)
                val held = accounts?.holdings.orEmpty()
                    .filter { it.key == page.key && it.login.equals(login, ignoreCase = true) }

                Column(
                    modifier = Modifier.fillMaxSize().verticalScroll(rememberScrollState()).padding(16.dp),
                    verticalArrangement = Arrangement.spacedBy(18.dp),
                ) {
                    Column(verticalArrangement = Arrangement.spacedBy(6.dp)) {
                        Text(page.kind.replaceFirstChar { it.titlecase(Locale.US) }, style = MaterialTheme.typography.labelMedium, color = MaterialTheme.colorScheme.secondary)
                        Text(page.title, style = MaterialTheme.typography.titleLarge)
                        state.bottomLine?.let { Text(it, style = MaterialTheme.typography.bodySmall) }
                    }

                    ScoreCard(page.truth, page.confidence, viewModel)

                    page.truth?.let { truth ->
                        StakeCard(
                            truth = truth,
                            cash = cash,
                            haveLogin = login.isNotBlank(),
                            held = held.map { Triple(Market.Side.ofWire(it.side), it.shares, it.worth) },
                            onInvest = { pendingSide = it },
                            onSell = { side ->
                                val url = Market.stakeUrl(BuildConfig.REPO_URL, page.key, Market.Kind.SELL, side, page.title, "all")
                                if (!openInBrowser(context, url)) scope.launch { snackbar.showSnackbar("No browser to open GitHub with.") }
                            },
                        )
                    }

                    if (state.sections.isEmpty()) {
                        Text(
                            "Nothing is filed under this page yet. Add a reason or a finding on the site.",
                            style = MaterialTheme.typography.bodySmall,
                            color = MaterialTheme.colorScheme.secondary,
                        )
                    }
                    state.sections.forEach { section -> SectionTable(section, onRowClick) }

                    OutlinedButton(
                        onClick = { openInBrowser(context, SiteRepository.api.pageUrl(page)) },
                        modifier = Modifier.fillMaxWidth(),
                    ) { Text("Open the full page on the site") }
                }

                pendingSide?.let { side ->
                    StakeDialog(
                        statement = page.title,
                        side = side,
                        truth = page.truth ?: 0.5,
                        cash = cash,
                        onDismiss = { pendingSide = null },
                        onConfirm = { amount ->
                            pendingSide = null
                            val url = Market.stakeUrl(BuildConfig.REPO_URL, page.key, Market.Kind.INVEST, side, page.title, amount)
                            val opened = openInBrowser(context, url)
                            scope.launch {
                                snackbar.showSnackbar(
                                    if (opened) "Press Submit on GitHub. Your stake appears in Portfolio once the site files it."
                                    else "No browser to open GitHub with."
                                )
                            }
                        },
                    )
                }
            }
        }
        SnackbarHost(snackbar, modifier = Modifier.align(Alignment.BottomCenter).padding(12.dp))
    }
}

@Composable
private fun ScoreCard(truth: Double?, confidence: Double?, viewModel: PageDetailViewModel) {
    Column(
        modifier = Modifier
            .fillMaxWidth()
            .clip(RoundedCornerShape(12.dp))
            .background(MaterialTheme.colorScheme.surfaceVariant.copy(alpha = 0.4f))
            .padding(12.dp),
        verticalArrangement = Arrangement.spacedBy(6.dp),
    ) {
        // The site's heading leads with one number, Score, by the rule for the page's kind of debate
        // (render_site.score_button); the truth score is what the page passes up, so it goes in the line under it.
        val scores = viewModel.scores
        val tally = scores?.tally
        val lead = scores?.score?.value ?: tally?.share
        Row(horizontalArrangement = Arrangement.spacedBy(12.dp)) {
            Stat(
                "Score",
                // a belief or claim's Score is a signed sum with no ceiling; a factor page's runs from 0 to 1
                lead?.let {
                    if (scores?.score?.rule == "count") String.format(java.util.Locale.US, "%+.2f", it)
                    else "${(it * 100).roundToInt()}%"
                }.orEmpty(),
                Modifier.weight(1f),
                MaterialTheme.colorScheme.primary,
            )
            Stat("Confidence", score(confidence), Modifier.weight(1f))
        }
        val how = buildList {
            scores?.score?.ruleName?.let { add("By ${it.replaceFirstChar { c -> c.lowercaseChar() }}") }
            if (scores?.score?.rule == "count" && tally?.reasonsFor != null && tally.reasonsAgainst != null) {
                add("${tally.reasonsFor.roundToInt()} for, ${tally.reasonsAgainst.roundToInt()} against")
            }
        }.joinToString(": ")
        val passed = truth?.let { "Truth score ${score(it)}, what this page passes up to any page that lists it as a reason." }
        val line = listOfNotNull(how.ifEmpty { null }?.let { "$it." }, passed).joinToString(" ")
        if (line.isNotEmpty()) {
            Text(
                line,
                style = MaterialTheme.typography.labelSmall,
                color = MaterialTheme.colorScheme.secondary,
            )
        }
    }
}

@Composable
private fun StakeCard(
    truth: Double,
    cash: Double,
    haveLogin: Boolean,
    held: List<Triple<Market.Side, Double, Double>>,
    onInvest: (Market.Side) -> Unit,
    onSell: (Market.Side) -> Unit,
) {
    Column(
        modifier = Modifier
            .fillMaxWidth()
            .clip(RoundedCornerShape(12.dp))
            .background(MaterialTheme.colorScheme.surfaceVariant.copy(alpha = 0.5f))
            .padding(12.dp),
        verticalArrangement = Arrangement.spacedBy(8.dp),
    ) {
        Text("Play money", style = MaterialTheme.typography.titleSmall, fontWeight = FontWeight.SemiBold)
        Row(horizontalArrangement = Arrangement.spacedBy(12.dp)) {
            Stat("A share for", score(Market.price(truth, Market.Side.FOR)), Modifier.weight(1f), ProGreen)
            Stat("A share against", score(Market.price(truth, Market.Side.AGAINST)), Modifier.weight(1f), ConRed)
            Stat("Your cash", money(cash), Modifier.weight(1f))
        }
        Row(horizontalArrangement = Arrangement.spacedBy(8.dp)) {
            Button(
                onClick = { onInvest(Market.Side.FOR) },
                colors = ButtonDefaults.buttonColors(containerColor = ProGreen),
                modifier = Modifier.weight(1f),
            ) { Text("Underrated") }
            Button(
                onClick = { onInvest(Market.Side.AGAINST) },
                colors = ButtonDefaults.buttonColors(containerColor = ConRed),
                modifier = Modifier.weight(1f),
            ) { Text("Overrated") }
        }
        held.forEach { (side, n, worth) ->
            Row(verticalAlignment = Alignment.CenterVertically) {
                Text(
                    "You hold ${shares(n)} shares ${side.form}, worth ${money(worth)} today.",
                    style = MaterialTheme.typography.bodySmall,
                    modifier = Modifier.weight(1f),
                )
                OutlinedButton(onClick = { onSell(side) }) { Text("Sell") }
            }
        }
        Text(
            "A share costs the truth score, so money never moves the price: a holding gains only when the argument does." +
                if (haveLogin) "" else " Set your GitHub username on the Portfolio tab to see your own cash here.",
            style = MaterialTheme.typography.labelSmall,
            color = MaterialTheme.colorScheme.secondary,
        )
    }
}

@Composable
private fun SectionTable(section: Section, onRowClick: (Int) -> Unit) {
    val tint = toneColor(section.tone)
    Column(verticalArrangement = Arrangement.spacedBy(8.dp)) {
        Text(
            "${section.title} (${section.rows.size})",
            style = MaterialTheme.typography.titleSmall,
            color = tint,
            fontWeight = FontWeight.SemiBold,
        )
        section.rows.forEach { row -> RowCard(row, tint, onRowClick) }
    }
}

@Composable
private fun RowCard(row: TableRow, tint: Color, onRowClick: (Int) -> Unit) {
    val target = row.pageId
    Row(
        verticalAlignment = Alignment.Top,
        modifier = Modifier
            .fillMaxWidth()
            .clip(RoundedCornerShape(10.dp))
            .border(1.dp, tint.copy(alpha = 0.3f), RoundedCornerShape(10.dp))
            .background(tint.copy(alpha = 0.06f))
            .then(if (target != null) Modifier.clickable { onRowClick(target) } else Modifier)
            .padding(12.dp)
    ) {
        Column(modifier = Modifier.weight(1f), verticalArrangement = Arrangement.spacedBy(3.dp)) {
            Text(row.text, style = MaterialTheme.typography.bodyMedium)
            val facts = buildList {
                if (row.magnitude != null) {
                    add(quantity(row.magnitude) + (row.unit?.let { " $it" } ?: ""))
                    row.truth?.let { add("likelihood ${score(it)}") }
                } else {
                    row.truth?.let { add("truth ${score(it)}") }
                }
                row.linkage?.let { add("linkage ${score(it)}") }
                row.importance?.let { add("importance ${score(it)}") }
            }
            if (facts.isNotEmpty()) Detail(facts.joinToString(" · "))
            row.who?.let { Detail("For: $it") }
            row.deadline?.let { Detail("When: $it") }
            row.source?.let { Detail("Source: $it") }
        }
        if (target != null) {
            Icon(Icons.Filled.ChevronRight, contentDescription = null, tint = MaterialTheme.colorScheme.secondary)
        }
    }
}

@Composable
private fun Detail(text: String) {
    Text(text, style = MaterialTheme.typography.labelSmall, color = MaterialTheme.colorScheme.secondary)
}
