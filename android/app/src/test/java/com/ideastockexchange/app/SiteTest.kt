package com.ideastockexchange.app

import com.ideastockexchange.app.api.SiteJson
import com.ideastockexchange.app.data.Site
import com.ideastockexchange.app.model.AccountsExport
import com.ideastockexchange.app.model.GraphExport
import com.ideastockexchange.app.model.PageScores
import com.ideastockexchange.app.model.PagesIndex
import org.junit.Assert.assertEquals
import org.junit.Assert.assertNull
import org.junit.Assert.assertTrue
import org.junit.Assume.assumeTrue
import org.junit.Test
import java.io.File

class SiteTest {

    private val index = """{"built_from":"abc","built_on":"2026-12-05","count":6,"pages":[
        {"key":"b","id":1,"kind":"belief","text":"B text","standalone":"B standalone","truth":0.6,"confidence":0.5,"page":"b.html","json":"p/b.json"},
        {"key":"c2","id":2,"kind":"claim","text":"Second reason","standalone":"Second reason","truth":0.7,"confidence":0.4,"page":"p/c2.html"},
        {"key":"c3","id":3,"kind":"claim","text":"First reason","standalone":"First reason","truth":0.4,"confidence":0.4,"page":"p/c3.html"},
        {"key":"l4","id":4,"kind":"linkage","text":"Linkage page","standalone":"Linkage page","truth":0.8,"confidence":0.3,"page":"p/l4.html"},
        {"key":"i5","id":5,"kind":"interest","text":"Voters","standalone":"Voters","truth":0.5,"confidence":0.1,"page":"p/i5.html"},
        {"key":"c6","id":6,"kind":"claim","text":"Fewer conflicted votes","standalone":"Fewer conflicted votes","truth":0.9,"confidence":0.2,"page":"p/c6.html"}]}"""

    private val graph = """{"constants":[],"pages":[{"id":1,"kind":"belief","text":"B text","bottom_line":"The open question."},{"id":2,"kind":"claim","text":"x","value":3}],
        "edges":[
        {"id":10,"page_id":1,"section":"argument","side":"agree","position":2,"claim_id":2,"link_id":4,"imp_id":null},
        {"id":11,"page_id":1,"section":"argument","side":"agree","position":1,"claim_id":3},
        {"id":12,"page_id":1,"section":"argument","side":"disagree","position":1,"claim_id":3},
        {"id":13,"page_id":1,"section":"cba","side":"agree","position":1,"claim_id":6,"who_id":5,"category":"percentage-point reduction","magnitude":30.0},
        {"id":14,"page_id":1,"section":"evidence","side":"agree","position":1,"claim_id":2,"attrs":{"source":"A journal (2004)","url":"https://example.org","n":12}},
        {"id":15,"page_id":1,"section":"assumption","side":"agree","position":1,"claim_id":3},
        {"id":16,"page_id":1,"section":"short_term","side":null,"position":1,"text":"A row with no page of its own"}]}"""

    private val site = Site(SiteJson.decodeFromString<PagesIndex>(index), SiteJson.decodeFromString<GraphExport>(graph))

    @Test
    fun theTablesComeInTheSitesOrderAndRowsInTheirFiledOrder() {
        val sections = site.sections(1)
        assertEquals(
            listOf("Reasons to agree", "Reasons to disagree", "Evidence for", "Benefits", "Short-term (0 to 2 years)"),
            sections.map { it.title },
        )
        assertEquals(listOf("First reason", "Second reason"), sections[0].rows.map { it.text })
        assertEquals("The open question.", site.bottomLine(1))
    }

    @Test
    fun aRowPrintsOnlyNumbersTheSiteComputed() {
        val agree = site.sections(1)[0].rows
        assertEquals(0.4, agree[0].truth!!, 1e-12)
        assertNull("no linkage page, so no linkage number", agree[0].linkage)
        assertEquals(0.8, agree[1].linkage!!, 1e-12)
        assertNull(agree[1].importance)
    }

    @Test
    fun aBenefitCarriesItsMagnitudeUnitLikelihoodAndWho() {
        val benefit = site.sections(1).first { it.title == "Benefits" }.rows.single()
        assertEquals(30.0, benefit.magnitude!!, 1e-12)
        assertEquals("percentage-point reduction", benefit.unit)
        assertEquals(0.9, benefit.truth!!, 1e-12)
        assertEquals("Voters", benefit.who)
        assertEquals(6, benefit.pageId)
    }

    @Test
    fun evidenceKeepsItsSourceAndARowWithoutAPageKeepsItsWords() {
        val ev = site.sections(1).first { it.title == "Evidence for" }.rows.single()
        assertEquals("A journal (2004)", ev.source)
        assertEquals("https://example.org", ev.url)
        val short = site.sections(1).first { it.title.startsWith("Short-term") }.rows.single()
        assertEquals("A row with no page of its own", short.text)
        assertNull(short.pageId)
    }

    @Test
    fun searchPutsBeliefsFirstAndABlankQueryListsBeliefs() {
        assertEquals(listOf("B standalone"), site.search("").map { it.title })
        assertEquals(listOf(2, 3), site.search("reason").map { it.id }.sorted())
        assertEquals(1, site.search("b").first().id)
    }

    @Test
    fun aPageLeadsWithTheScoreItsRuleGaveAndAnOlderExportStillReads() {
        val page = SiteJson.decodeFromString<PageScores>(
            """{"key":"b","truth":0.55,"confidence":0.4,"counting_every_reason":{"reasons_for":3,"reasons_against":2,"share":0.56},
            "score":{"value":0.56,"debate":"empirical","rule":"count","rule_name":"Counting every reason"}}""",
        )
        assertEquals(0.56, page.score!!.value!!, 1e-12)
        assertEquals("count", page.score!!.rule)
        assertEquals("Counting every reason", page.score!!.ruleName)
        assertNull(SiteJson.decodeFromString<PageScores>("""{"key":"b","truth":0.55}""").score)
    }

    /** Decodes the live exports when ISE_EXPORT_DIR points at a folder of them; skipped otherwise. */
    @Test
    fun theLiveExportsDecode() {
        val dir = System.getProperty("ise.export.dir").orEmpty()
        assumeTrue("set ISE_EXPORT_DIR to run against the published site's exports", dir.isNotBlank())
        val live = Site(
            SiteJson.decodeFromString<PagesIndex>(File(dir, "pages_index.json").readText()),
            SiteJson.decodeFromString<GraphExport>(File(dir, "ise.json").readText()),
        )
        assertTrue("no beliefs in the live index", live.beliefs.size > 100)
        val withRows = live.beliefs.count { b -> live.sections(b.id).any { it.title == "Reasons to agree" } }
        assertTrue("almost no belief has reasons to agree: the section names have drifted", withRows > live.beliefs.size / 2)
        val costs = live.beliefs.flatMap { b -> live.sections(b.id).filter { it.title == "Costs" }.flatMap { it.rows } }
        assertTrue("no costs with a magnitude anywhere", costs.any { it.magnitude != null && it.truth != null })
        File(dir, "accounts.json").takeIf { it.exists() }?.let { SiteJson.decodeFromString<AccountsExport>(it.readText()) }
    }
}
