package com.ideastockexchange.app

import android.os.Bundle
import androidx.activity.ComponentActivity
import androidx.activity.compose.setContent
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.padding
import androidx.compose.material.icons.Icons
import androidx.compose.material.icons.automirrored.filled.ArrowBack
import androidx.compose.material.icons.automirrored.filled.List
import androidx.compose.material.icons.automirrored.filled.ShowChart
import androidx.compose.material.icons.filled.Leaderboard
import androidx.compose.material.icons.filled.Public
import androidx.compose.material3.ExperimentalMaterial3Api
import androidx.compose.material3.Icon
import androidx.compose.material3.IconButton
import androidx.compose.material3.NavigationBar
import androidx.compose.material3.NavigationBarItem
import androidx.compose.material3.Scaffold
import androidx.compose.material3.Text
import androidx.compose.material3.TopAppBar
import androidx.compose.runtime.Composable
import androidx.compose.runtime.getValue
import androidx.compose.runtime.saveable.rememberSaveable
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.setValue
import androidx.compose.ui.Modifier
import androidx.lifecycle.viewmodel.compose.viewModel
import androidx.navigation.NavHostController
import androidx.navigation.NavType
import androidx.navigation.compose.NavHost
import androidx.navigation.compose.composable
import androidx.navigation.compose.currentBackStackEntryAsState
import androidx.navigation.compose.rememberNavController
import androidx.navigation.navArgument
import com.ideastockexchange.app.ui.detail.PageDetailScreen
import com.ideastockexchange.app.ui.leaderboard.LeaderboardScreen
import com.ideastockexchange.app.ui.list.BeliefsListScreen
import com.ideastockexchange.app.ui.portfolio.MarketViewModel
import com.ideastockexchange.app.ui.portfolio.PortfolioScreen
import com.ideastockexchange.app.ui.theme.IseTheme
import com.ideastockexchange.app.ui.web.WebScreen

class MainActivity : ComponentActivity() {
    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        setContent { IseTheme { RootScaffold() } }
    }
}

private enum class RootTab(val title: String) {
    Browse("Beliefs"),
    Portfolio("Portfolio"),
    Leaderboard("Top 10"),
    Web("Idea Stock Exchange"),
}

private object Routes {
    const val LIST = "list"
    const val PAGE = "page/{id}"
    fun page(id: Int) = "page/$id"
}

@OptIn(ExperimentalMaterial3Api::class)
@Composable
private fun RootScaffold() {
    var tab by rememberSaveable { mutableStateOf(RootTab.Browse) }
    val navController = rememberNavController()
    val market: MarketViewModel = viewModel()
    val openPage: (Int) -> Unit = { id ->
        tab = RootTab.Browse
        navController.navigate(Routes.page(id))
    }

    Scaffold(
        topBar = { AppTopBar(navController, tab) },
        bottomBar = {
            NavigationBar {
                NavigationBarItem(
                    selected = tab == RootTab.Browse,
                    onClick = {
                        if (tab == RootTab.Browse) navController.popBackStack(Routes.LIST, inclusive = false)
                        tab = RootTab.Browse
                    },
                    icon = { Icon(Icons.AutoMirrored.Filled.List, contentDescription = null) },
                    label = { Text("Browse") },
                )
                NavigationBarItem(
                    selected = tab == RootTab.Portfolio,
                    onClick = { tab = RootTab.Portfolio },
                    icon = { Icon(Icons.AutoMirrored.Filled.ShowChart, contentDescription = null) },
                    label = { Text("Portfolio") },
                )
                NavigationBarItem(
                    selected = tab == RootTab.Leaderboard,
                    onClick = { tab = RootTab.Leaderboard },
                    icon = { Icon(Icons.Filled.Leaderboard, contentDescription = null) },
                    label = { Text("Top 10") },
                )
                NavigationBarItem(
                    selected = tab == RootTab.Web,
                    onClick = { tab = RootTab.Web },
                    icon = { Icon(Icons.Filled.Public, contentDescription = null) },
                    label = { Text("Web") },
                )
            }
        }
    ) { padding ->
        val inner = Modifier.fillMaxSize().padding(padding)
        when (tab) {
            RootTab.Browse -> BrowseTab(navController, inner)
            RootTab.Portfolio -> Box(inner) { PortfolioScreen(market, onOpenPage = openPage) }
            RootTab.Leaderboard -> Box(inner) { LeaderboardScreen(market) }
            RootTab.Web -> WebScreen(modifier = inner)
        }
    }
}

@Composable
private fun BrowseTab(navController: NavHostController, modifier: Modifier) {
    NavHost(navController = navController, startDestination = Routes.LIST, modifier = modifier) {
        composable(Routes.LIST) {
            BeliefsListScreen(onPageClick = { navController.navigate(Routes.page(it.id)) })
        }
        composable(Routes.PAGE, arguments = listOf(navArgument("id") { type = NavType.IntType })) { entry ->
            PageDetailScreen(
                pageId = entry.arguments?.getInt("id") ?: 0,
                onRowClick = { navController.navigate(Routes.page(it)) },
            )
        }
    }
}

@OptIn(ExperimentalMaterial3Api::class)
@Composable
private fun AppTopBar(navController: NavHostController, tab: RootTab) {
    val entry by navController.currentBackStackEntryAsState()
    val showBack = tab == RootTab.Browse && entry?.destination?.route == Routes.PAGE

    TopAppBar(
        title = { Text(if (showBack) "Page" else tab.title) },
        navigationIcon = {
            if (showBack) {
                IconButton(onClick = { navController.popBackStack() }) {
                    Icon(Icons.AutoMirrored.Filled.ArrowBack, contentDescription = "Back")
                }
            }
        },
    )
}
