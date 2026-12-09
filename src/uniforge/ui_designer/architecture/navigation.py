"""L06: Navigation & Information Topology Compiler (`WS-08`)."""

from __future__ import annotations

import re
from typing import Any, Dict, List

from uniforge.ui_designer.core.contracts import UniDesignContract
from uniforge.ui_designer.core.intelligence_models import NavigationTopology

_DEEP_LINK_RE = re.compile(r"^[a-z][a-z0-9+.-]*://[^\s]+$")


class NavigationCompiler:
    """Validates NavigationTopology and emits deterministic Compose NavHost Kotlin code."""

    def compile_spec(
        self,
        topology: NavigationTopology,
        contracts: List[UniDesignContract],
        *,
        form_factors: List[str],
    ) -> Dict[str, Any]:
        """Validate routes, deep links, auth constraints, and select adaptive nav container."""
        routes = list(topology.routes)
        if not routes:
            raise ValueError("NavigationTopology must define at least one route")
        if len(set(routes)) != len(routes):
            raise ValueError("Duplicate route declarations in NavigationTopology")
        if topology.entry_route not in routes:
            raise ValueError(f"Entry route '{topology.entry_route}' is missing from routes")

        contract_routes = {c.navigation.route for c in contracts if c.navigation is not None}
        for r in routes:
            if contract_routes and r not in contract_routes:
                raise ValueError(f"Orphan navigation route '{r}' has no matching screen contract")

        deep_links: List[Dict[str, str]] = []
        for c in contracts:
            if c.navigation is None:
                continue
            for dl in c.navigation.deep_links:
                if not _DEEP_LINK_RE.fullmatch(dl):
                    raise ValueError(f"Invalid deep link URI '{dl}' on route '{c.navigation.route}'")
                deep_links.append({"route": c.navigation.route, "uri": dl})

        if len(routes) == 1:
            container = "single_screen"
        elif "expanded" in form_factors or "medium" in form_factors:
            container = "adaptive_navigation_suite"
        else:
            container = "bottom_bar"

        route_entries = []
        for c in contracts:
            r = c.navigation.route if c.navigation else c.contract_id
            route_entries.append(
                {
                    "screen_id": c.contract_id.split(".")[-2] if "." in c.contract_id else c.contract_id,
                    "route": r,
                    "auth_required": c.security_privacy.sensitive_screen,
                }
            )

        return {
            "entry_route": topology.entry_route,
            "container_type": container,
            "routes": route_entries,
            "edges": [e.model_dump() for e in topology.edges],
            "deep_links": deep_links,
            "predictive_back": topology.predictive_back,
        }

    def emit_kotlin(
        self,
        package_name: str,
        nav_spec: Dict[str, Any],
        screen_symbols: Dict[str, str],
    ) -> str:
        """Emit deterministic `AppNavigation.kt` source."""
        entry = nav_spec["entry_route"]
        routes = nav_spec["routes"]
        predictive_block = (
            "    BackHandler(enabled = canNavigateBack) { onNavigateBack() }\n"
            if nav_spec.get("predictive_back", True)
            else ""
        )
        const_lines = []
        comp_lines = []
        for idx, item in enumerate(routes):
            route = item["route"]
            const_name = f"ROUTE_{idx}_{re.sub(r'[^A-Za-z0-9]+', '_', route).upper().strip('_')}"
            screen_fn = screen_symbols.get(route, f"Screen{idx}Route")
            const_lines.append(f'    const val {const_name} = "{route}"')
            comp_lines.append(f'        composable("{route}") {{ {screen_fn}(onNavigate = onNavigate) }}')

        return "\n".join(
            [
                f"package {package_name}.navigation",
                "",
                "import androidx.activity.compose.BackHandler",
                "import androidx.compose.runtime.Composable",
                "import androidx.compose.ui.Modifier",
                "import androidx.navigation.NavHostController",
                "import androidx.navigation.compose.NavHost",
                "import androidx.navigation.compose.composable",
                "import androidx.navigation.compose.rememberNavController",
                *[f"import {package_name}.screens.{fn}" for fn in sorted(set(screen_symbols.values()))],
                "",
                "object AppRoutes {",
                *const_lines,
                "}",
                "",
                "@Composable",
                "fun AppNavigation(",
                "    modifier: Modifier = Modifier,",
                "    navController: NavHostController = rememberNavController(),",
                "    canNavigateBack: Boolean = false,",
                "    onNavigateBack: () -> Unit = { navController.popBackStack() },",
                "    onNavigate: (String) -> Unit = { route -> navController.navigate(route) },",
                ") {",
                predictive_block.rstrip("\n"),
                "    NavHost(",
                "        navController = navController,",
                f'        startDestination = "{entry}",',
                "        modifier = modifier,",
                "    ) {",
                *comp_lines,
                "    }",
                "}",
                "",
            ]
        )
