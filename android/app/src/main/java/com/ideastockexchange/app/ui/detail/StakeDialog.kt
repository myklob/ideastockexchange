package com.ideastockexchange.app.ui.detail

import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.text.KeyboardOptions
import androidx.compose.material3.AlertDialog
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.OutlinedTextField
import androidx.compose.material3.Text
import androidx.compose.material3.TextButton
import androidx.compose.runtime.Composable
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.setValue
import androidx.compose.ui.Modifier
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.text.input.KeyboardType
import androidx.compose.ui.unit.dp
import com.ideastockexchange.app.model.Market
import com.ideastockexchange.app.ui.common.Stat
import com.ideastockexchange.app.ui.common.money
import com.ideastockexchange.app.ui.common.score
import com.ideastockexchange.app.ui.common.shares
import com.ideastockexchange.app.ui.theme.ConRed
import com.ideastockexchange.app.ui.theme.ProGreen

/** Asks for an amount, then hands the stake to the site's stake form, where it is filed under the player's
 *  GitHub login. Nothing is recorded on the phone. */
@Composable
fun StakeDialog(
    statement: String,
    side: Market.Side,
    truth: Double,
    cash: Double,
    onDismiss: () -> Unit,
    onConfirm: (amount: String) -> Unit,
) {
    var amountText by remember { mutableStateOf("100") }
    val amount = amountText.toDoubleOrNull() ?: 0.0
    val price = Market.price(truth, side)
    val tint = if (side == Market.Side.FOR) ProGreen else ConRed
    val ok = amount >= Market.MIN_STAKE && amount <= cash

    AlertDialog(
        onDismissRequest = onDismiss,
        title = { Text(if (side == Market.Side.FOR) "Invest for: underrated" else "Invest against: overrated") },
        text = {
            Column(verticalArrangement = Arrangement.spacedBy(10.dp)) {
                Text(statement, style = MaterialTheme.typography.bodyMedium, fontWeight = FontWeight.SemiBold)
                Text(
                    if (side == Market.Side.FOR) "You think the argument for this will grow stronger and its truth score will rise."
                    else "You think the argument against this will grow stronger and its truth score will fall.",
                    style = MaterialTheme.typography.bodySmall,
                    color = MaterialTheme.colorScheme.secondary,
                )
                Row(horizontalArrangement = Arrangement.spacedBy(12.dp)) {
                    Stat("Price of a share", score(price), Modifier.weight(1f), tint)
                    Stat("Cash", money(cash), Modifier.weight(1f))
                }
                OutlinedTextField(
                    value = amountText,
                    onValueChange = { v -> amountText = v.filter { it.isDigit() || it == '.' }.take(9) },
                    label = { Text("Play dollars") },
                    singleLine = true,
                    keyboardOptions = KeyboardOptions(keyboardType = KeyboardType.Decimal),
                    modifier = Modifier.fillMaxWidth(),
                )
                Text(
                    if (amount > cash) "More than your cash." else "Buys ${shares(amount / price)} shares at today's price.",
                    style = MaterialTheme.typography.labelSmall,
                    color = if (amount > cash) ConRed else MaterialTheme.colorScheme.secondary,
                )
                Text(
                    "Next, GitHub opens the site's stake form with this filled in. Press Submit and the stake is recorded under your GitHub login.",
                    style = MaterialTheme.typography.labelSmall,
                    color = MaterialTheme.colorScheme.secondary,
                )
            }
        },
        confirmButton = {
            TextButton(onClick = { onConfirm(amountText) }, enabled = ok) {
                Text("Continue on GitHub", color = tint, fontWeight = FontWeight.SemiBold)
            }
        },
        dismissButton = { TextButton(onClick = onDismiss) { Text("Cancel") } },
    )
}
