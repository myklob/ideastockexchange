package com.ideastockexchange.app

import com.ideastockexchange.app.api.SiteJson
import com.ideastockexchange.app.model.AccountsExport
import com.ideastockexchange.app.model.Market
import org.junit.Assert.assertEquals
import org.junit.Test
import java.net.URI
import java.net.URLDecoder

class MarketTest {

    @Test
    fun aShareForAndAShareAgainstCostOneDollarTogether() {
        for (t in listOf(0.05, 0.37, 0.5, 0.62, 0.95)) {
            assertEquals(t, Market.price(t, Market.Side.FOR), 1e-12)
            assertEquals(1.0, Market.price(t, Market.Side.FOR) + Market.price(t, Market.Side.AGAINST), 1e-12)
        }
    }

    @Test
    fun theStakeLinkCarriesTheSameFieldsAsTheSitesOwn() {
        // render_site.stake_url('trees-cool-streets', 'invest', 'agree', <text>) decoded, plus the amount the app adds.
        val text = "Trees cool the streets beneath them, by several degrees on a summer afternoon, which matters most where people walk and wait for buses"
        val url = Market.stakeUrl("https://github.com/myklob/ideastockexchange", "trees-cool-streets", Market.Kind.INVEST, Market.Side.FOR, text, "100")
        assertEquals("https://github.com/myklob/ideastockexchange/issues/new", url.substringBefore('?'))
        assertEquals(
            listOf(
                "template" to "stake.yml",
                "labels" to "stake",
                "title" to "Invest for: Trees cool the streets beneath them, by several degrees on a summer afternoon, which matters most where…",
                "page" to "trees-cool-streets",
                "kind" to "invest",
                "side" to "for",
                "amount" to "100",
            ),
            query(url),
        )
    }

    @Test
    fun aSaleAgainstNamesTheHoldingAndSellsAll() {
        val got = query(Market.stakeUrl("https://github.com/x/y/", "k", Market.Kind.SELL, Market.Side.AGAINST, null, "all")).toMap()
        assertEquals("Sell shares against: k", got["title"])
        assertEquals("sell", got["kind"])
        assertEquals("against", got["side"])
        assertEquals("all", got["amount"])
    }

    @Test
    fun theAccountsFileDecodesAsMarketPyWritesIt() {
        // market.as_json(Book([alice 100 for at 0.50, bob 50 against at 0.50]), truth 0.62)
        val raw = """{"built_from": "abc1234", "built_on": "2026-12-05", "start": 10000.0, "accounts": [{"login": "alice", "cash": 9900.0, "holdings_cost": 100.0, "holdings_worth": 124.0, "realized": 0.0, "at_stake": 0.0, "won_lost": 0.0, "net": 10024.0}, {"login": "bob", "cash": 9950.0, "holdings_cost": 50.0, "holdings_worth": 38.0, "realized": 0.0, "at_stake": 0.0, "won_lost": 0.0, "net": 9988.0}], "holdings": [{"login": "alice", "key": "a", "side": "agree", "shares": 200.0, "cost": 100.0, "worth": 124.0}, {"login": "bob", "key": "a", "side": "disagree", "shares": 100.0, "cost": 50.0, "worth": 38.0}]}"""
        val got = SiteJson.decodeFromString<AccountsExport>(raw)
        assertEquals(listOf("alice", "bob"), got.accounts.map { it.login })
        assertEquals(10024.0, got.accounts[0].net, 1e-9)
        assertEquals(124.0, got.accounts[0].holdingsWorth, 1e-9)
        assertEquals(Market.Side.AGAINST, Market.Side.ofWire(got.holdings[1].side))
        assertEquals(38.0, got.holdings[1].worth, 1e-9)
    }

    private fun query(url: String): List<Pair<String, String>> =
        URI(url).rawQuery.split('&').map { kv ->
            val (k, v) = kv.split('=', limit = 2)
            k to URLDecoder.decode(v, "UTF-8")
        }
}
