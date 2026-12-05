package com.ideastockexchange.app.ui.common

import android.content.ActivityNotFoundException
import android.content.Context
import android.content.Intent
import android.net.Uri
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.padding
import androidx.compose.material3.Button
import androidx.compose.material3.CircularProgressIndicator
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.Text
import androidx.compose.runtime.Composable
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.text.style.TextAlign
import androidx.compose.ui.unit.dp
import com.ideastockexchange.app.data.Tone
import com.ideastockexchange.app.ui.theme.ConRed
import com.ideastockexchange.app.ui.theme.ProGreen
import java.util.Locale

fun money(v: Double): String = "$" + String.format(Locale.US, "%,.2f", v)

fun signedMoney(v: Double): String = (if (v < 0) "-" else "+") + money(kotlin.math.abs(v))

fun score(v: Double?): String = v?.let { String.format(Locale.US, "%.2f", it) } ?: ""

fun shares(v: Double): String = String.format(Locale.US, "%,.2f", v)

/** A filed magnitude as written: whole numbers without decimals, others to two places. */
fun quantity(v: Double): String =
    if (v == kotlin.math.floor(v) && kotlin.math.abs(v) < 1e15) String.format(Locale.US, "%,.0f", v)
    else String.format(Locale.US, "%,.2f", v)

@Composable
fun toneColor(tone: Tone): Color = when (tone) {
    Tone.FOR -> ProGreen
    Tone.AGAINST -> ConRed
    Tone.NEUTRAL -> MaterialTheme.colorScheme.primary
}

fun openInBrowser(context: Context, url: String): Boolean = try {
    context.startActivity(Intent(Intent.ACTION_VIEW, Uri.parse(url)).addFlags(Intent.FLAG_ACTIVITY_NEW_TASK))
    true
} catch (_: ActivityNotFoundException) {
    false
}

@Composable
fun CenteredSpinner(modifier: Modifier = Modifier) {
    Box(modifier = modifier.fillMaxSize(), contentAlignment = Alignment.Center) { CircularProgressIndicator() }
}

@Composable
fun ErrorView(message: String, onRetry: () -> Unit) {
    Column(
        modifier = Modifier.fillMaxSize().padding(24.dp),
        horizontalAlignment = Alignment.CenterHorizontally,
        verticalArrangement = Arrangement.Center,
    ) {
        Text("Couldn't load", style = MaterialTheme.typography.titleMedium)
        Text(message, style = MaterialTheme.typography.bodySmall, textAlign = TextAlign.Center)
        Button(onClick = onRetry, modifier = Modifier.padding(top = 12.dp)) { Text("Try again") }
    }
}

@Composable
fun Stat(label: String, value: String, modifier: Modifier = Modifier, tint: Color? = null) {
    Column(modifier = modifier) {
        Text(label, style = MaterialTheme.typography.labelSmall, color = MaterialTheme.colorScheme.secondary)
        Text(
            value.ifEmpty { "—" },
            style = MaterialTheme.typography.titleSmall,
            fontWeight = FontWeight.SemiBold,
            color = tint ?: MaterialTheme.colorScheme.onSurface,
        )
    }
}
