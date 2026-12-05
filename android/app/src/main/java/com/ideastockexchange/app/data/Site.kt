package com.ideastockexchange.app.data

import com.ideastockexchange.app.model.Edge
import com.ideastockexchange.app.model.GraphExport
import com.ideastockexchange.app.model.IndexedPage
import com.ideastockexchange.app.model.PagesIndex
import kotlinx.serialization.json.JsonPrimitive
import kotlinx.serialization.json.contentOrNull

enum class Tone { FOR, AGAINST, NEUTRAL }

/** One table on a page, with the rows the site filed under it, in the site's order. */
data class Section(val title: String, val tone: Tone, val rows: List<Row>)

/** A row prints only numbers the site computed: the truth score of the claim it names, and of its linkage and
 *  importance pages when it has them. A factor with no page of its own is left blank, never filled with a
 *  constant. A cost or benefit also carries the magnitude and unit it was filed with; its likelihood is the
 *  truth score of the claim that it happens. */
data class Row(
    val edgeId: Int,
    val pageId: Int?,
    val text: String,
    val truth: Double?,
    val linkage: Double?,
    val importance: Double?,
    val magnitude: Double? = null,
    val unit: String? = null,
    val who: String? = null,
    val source: String? = null,
    val url: String? = null,
    val deadline: String? = null,
)

class Site(index: PagesIndex, graph: GraphExport) {
    val builtOn: String? = index.builtOn
    val pages: List<IndexedPage> = index.pages
    private val byId: Map<Int, IndexedPage> = index.pages.associateBy { it.id }
    private val byKey: Map<String, IndexedPage> = index.pages.associateBy { it.key }
    private val bottomLines: Map<Int, String> =
        graph.pages.mapNotNull { p -> p.bottomLine?.takeIf { it.isNotBlank() }?.let { p.id to it } }.toMap()
    private val edgesByPage: Map<Int, List<Edge>> = graph.edges.groupBy { it.pageId }

    val beliefs: List<IndexedPage> = index.pages.filter { it.kind == "belief" }.sortedBy { it.title.lowercase() }

    fun page(id: Int): IndexedPage? = byId[id]
    fun page(key: String): IndexedPage? = byKey[key]
    fun bottomLine(id: Int): String? = bottomLines[id]

    /** Beliefs first, then every other page whose words contain the query. */
    fun search(query: String, limit: Int = 200): List<IndexedPage> {
        val q = query.trim()
        if (q.isEmpty()) return beliefs
        val hits = pages.filter { it.title.contains(q, ignoreCase = true) }
        return hits.sortedWith(compareBy({ it.kind != "belief" }, { it.title.length })).take(limit)
    }

    fun sections(pageId: Int): List<Section> {
        val edges = edgesByPage[pageId].orEmpty()
        return SECTIONS.mapNotNull { spec ->
            val rows = edges
                .filter { it.section == spec.section && (spec.side == null || it.side == spec.side) }
                .sortedBy { it.position }
                .map(::row)
            if (rows.isEmpty()) null else Section(spec.title, spec.tone, rows)
        }
    }

    private fun row(e: Edge): Row {
        val claim = e.claimId?.let(byId::get)
        return Row(
            edgeId = e.id,
            pageId = claim?.id,
            text = claim?.text ?: e.text.orEmpty(),
            truth = claim?.truth,
            linkage = e.linkId?.let(byId::get)?.truth,
            importance = e.impId?.let(byId::get)?.truth,
            magnitude = e.magnitude,
            unit = e.category,
            who = e.whoId?.let(byId::get)?.text,
            source = (e.attrs?.get("source") as? JsonPrimitive)?.contentOrNull,
            url = (e.attrs?.get("url") as? JsonPrimitive)?.contentOrNull,
            deadline = e.deadline,
        )
    }

    private data class Spec(val section: String, val side: String?, val title: String, val tone: Tone)

    companion object {
        // The tables a belief page leads with (tools/static-site/ise_tables.py SECTIONS). Everything else on a page
        // is a tap away on the site itself.
        private val SECTIONS = listOf(
            Spec("argument", "agree", "Reasons to agree", Tone.FOR),
            Spec("argument", "disagree", "Reasons to disagree", Tone.AGAINST),
            Spec("evidence", "agree", "Evidence for", Tone.FOR),
            Spec("evidence", "disagree", "Evidence against", Tone.AGAINST),
            Spec("cba", "agree", "Benefits", Tone.FOR),
            Spec("cba", "disagree", "Costs", Tone.AGAINST),
            Spec("short_term", null, "Short-term (0 to 2 years)", Tone.NEUTRAL),
            Spec("long_term", null, "Long-term (5 years and beyond)", Tone.NEUTRAL),
            Spec("prediction", "agree", "Follows if the belief is true", Tone.FOR),
            Spec("prediction", "disagree", "Follows if the belief is false", Tone.AGAINST),
            Spec("falsify", "agree", "Evidence that would strengthen", Tone.FOR),
            Spec("falsify", "disagree", "Evidence that would weaken", Tone.AGAINST),
        )
    }
}
