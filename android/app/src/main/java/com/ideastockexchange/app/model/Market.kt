package com.ideastockexchange.app.model

import java.net.URLEncoder

// The site's play-money rules (tools/static-site/market.py). The app never keeps a ledger of its own: a stake is
// filed through the site's stake form under the player's GitHub login, and every balance the app prints comes
// back from data/accounts.json.
object Market {
    const val START = 10_000.0
    const val MIN_STAKE = 1.0

    enum class Side(val wire: String, val form: String) {
        FOR("agree", "for"),
        AGAINST("disagree", "against");

        companion object {
            fun ofWire(wire: String): Side = if (wire == AGAINST.wire) AGAINST else FOR
        }
    }

    enum class Kind(val form: String, val verb: String) {
        INVEST("invest", "Invest"),
        SELL("sell", "Sell shares"),
    }

    /** One share for costs the truth score; one share against costs the rest of the dollar. */
    fun price(truth: Double, side: Side): Double = if (side == Side.FOR) truth else 1.0 - truth

    /** The prefilled stake issue, built the way render_site.stake_url builds it, plus the amount when known. */
    fun stakeUrl(repo: String, key: String, kind: Kind, side: Side, text: String?, amount: String? = null): String {
        val what = kind.verb + if (side == Side.FOR) " for" else " against"
        val params = listOf(
            "template" to "stake.yml",
            "labels" to "stake",
            "title" to "$what: ${clip(text?.takeIf { it.isNotBlank() } ?: key, 110)}",
            "page" to key,
            "kind" to kind.form,
            "side" to side.form,
            "amount" to amount,
        )
        return repo.trimEnd('/') + "/issues/new?" + params
            .filter { !it.second.isNullOrEmpty() }
            .joinToString("&") { (k, v) -> "$k=${encode(v!!)}" }
    }

    /** At most [n] characters, cut at a word (render_site.clip). */
    fun clip(text: String, n: Int): String {
        val t = text.trim().split(Regex("\\s+")).joinToString(" ")
        if (t.length <= n) return t
        val cut = t.substring(0, n)
        val atWord = cut.substringBeforeLast(' ', cut)
        return atWord.trimEnd(',', ';', ':') + "…"
    }

    private fun encode(v: String): String = URLEncoder.encode(v, "UTF-8").replace("+", "%20")
}
