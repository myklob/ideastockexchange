package com.ideastockexchange.app.model

import kotlinx.serialization.SerialName
import kotlinx.serialization.Serializable
import kotlinx.serialization.json.JsonObject

// Mirrors of the published static site's exports (tools/static-site/render_site.py, build()). Only the fields the
// app prints are declared; everything else is ignored on decode.

/** data/pages_index.json: every page with the truth score and confidence the site computed. */
@Serializable
data class PagesIndex(
    @SerialName("built_from") val builtFrom: String? = null,
    @SerialName("built_on") val builtOn: String? = null,
    val pages: List<IndexedPage> = emptyList(),
)

@Serializable
data class IndexedPage(
    val key: String,
    val id: Int,
    val kind: String,
    val text: String = "",
    val standalone: String? = null,
    val truth: Double? = null,
    val confidence: Double? = null,
    val page: String? = null,
) {
    val title: String get() = standalone?.takeIf { it.isNotBlank() } ?: text
}

/** data/ise.json: the two tables. Pages carry words, edges carry the rows of every table on every page. */
@Serializable
data class GraphExport(
    val pages: List<GraphPage> = emptyList(),
    val edges: List<Edge> = emptyList(),
)

@Serializable
data class GraphPage(
    val id: Int,
    val kind: String,
    @SerialName("bottom_line") val bottomLine: String? = null,
)

@Serializable
data class Edge(
    val id: Int,
    @SerialName("page_id") val pageId: Int,
    val section: String,
    val side: String? = null,
    val position: Int = 0,
    @SerialName("claim_id") val claimId: Int? = null,
    @SerialName("link_id") val linkId: Int? = null,
    @SerialName("imp_id") val impId: Int? = null,
    @SerialName("who_id") val whoId: Int? = null,
    val category: String? = null,
    val magnitude: Double? = null,
    val deadline: String? = null,
    val text: String? = null,
    val attrs: JsonObject? = null,
)

/** p/<key>.json: one page's scorecard. */
@Serializable
data class PageScores(
    val key: String,
    val truth: Double? = null,
    val confidence: Double? = null,
    val complete: Boolean? = null,
    @SerialName("counting_every_reason") val tally: Tally? = null,
    val score: PageScore? = null,
)

/** The one number a page's heading leads with and the rule for its kind of debate that produced it (score_rules.py). */
@Serializable
data class PageScore(
    val value: Double? = null,
    val debate: String? = null,
    val rule: String? = null,
    @SerialName("rule_name") val ruleName: String? = null,
)

@Serializable
data class Tally(
    @SerialName("reasons_for") val reasonsFor: Double? = null,
    @SerialName("reasons_against") val reasonsAgainst: Double? = null,
    val share: Double? = null,
)

/** data/accounts.json: the play-money accounts the investing page prints, best first. */
@Serializable
data class AccountsExport(
    @SerialName("built_on") val builtOn: String? = null,
    val start: Double = Market.START,
    val accounts: List<Account> = emptyList(),
    val holdings: List<Holding> = emptyList(),
)

@Serializable
data class Account(
    val login: String,
    val cash: Double,
    @SerialName("holdings_cost") val holdingsCost: Double = 0.0,
    @SerialName("holdings_worth") val holdingsWorth: Double = 0.0,
    val realized: Double = 0.0,
    @SerialName("at_stake") val atStake: Double = 0.0,
    @SerialName("won_lost") val wonLost: Double = 0.0,
    val net: Double,
)

@Serializable
data class Holding(
    val login: String,
    val key: String,
    val side: String,
    val shares: Double,
    val cost: Double,
    val worth: Double,
)
