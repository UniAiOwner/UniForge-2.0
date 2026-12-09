"""L05: Adaptive Form Factors & Insets Compiler (`WS-10`)."""

from __future__ import annotations

from typing import List


class AdaptiveLayoutCompiler:
    """Emits centralized WindowSizeClass-inspired adaptive layout and inset helpers."""

    def emit_adaptive_kotlin(
        self,
        *,
        package_name: str,
        form_factors: List[str],
        ime_padding_required: bool = True,
    ) -> str:
        """Emit `AdaptiveLayoutScaffold.kt` with centralized breakpoints and insets."""
        ime_mod = ".imePadding()" if ime_padding_required else ""
        ff_literals = ", ".join(f'"{ff}"' for ff in form_factors)
        return "\n".join(
            [
                f"package {package_name}.adaptive",
                "",
                "import androidx.compose.foundation.layout.Arrangement",
                "import androidx.compose.foundation.layout.Box",
                "import androidx.compose.foundation.layout.BoxWithConstraints",
                "import androidx.compose.foundation.layout.Column",
                "import androidx.compose.foundation.layout.Row",
                "import androidx.compose.foundation.layout.fillMaxSize",
                "import androidx.compose.foundation.layout.imePadding",
                "import androidx.compose.foundation.layout.navigationBarsPadding",
                "import androidx.compose.foundation.layout.padding",
                "import androidx.compose.foundation.layout.statusBarsPadding",
                "import androidx.compose.runtime.Composable",
                "import androidx.compose.ui.Modifier",
                "import androidx.compose.ui.unit.dp",
                "",
                "enum class WindowWidthBand { COMPACT, MEDIUM, EXPANDED }",
                "",
                "object AdaptiveBreakpoints {",
                "    val MEDIUM_MIN_DP = 600.dp",
                "    val EXPANDED_MIN_DP = 840.dp",
                f"    val SUPPORTED_FORM_FACTORS = listOf({ff_literals})",
                "}",
                "",
                "@Composable",
                "fun AdaptiveLayoutScaffold(",
                "    modifier: Modifier = Modifier,",
                "    navigationRail: @Composable () -> Unit = {},",
                "    supportingPane: @Composable () -> Unit = {},",
                "    content: @Composable (WindowWidthBand) -> Unit,",
                ") {",
                "    BoxWithConstraints(",
                "        modifier = modifier",
                "            .fillMaxSize()",
                "            .statusBarsPadding()",
                f"            .navigationBarsPadding(){ime_mod}",
                "    ) {",
                "        val band = when {",
                "            maxWidth >= AdaptiveBreakpoints.EXPANDED_MIN_DP -> WindowWidthBand.EXPANDED",
                "            maxWidth >= AdaptiveBreakpoints.MEDIUM_MIN_DP -> WindowWidthBand.MEDIUM",
                "            else -> WindowWidthBand.COMPACT",
                "        }",
                "        when (band) {",
                "            WindowWidthBand.COMPACT -> Column(",
                "                modifier = Modifier.fillMaxSize().padding(horizontal = 16.dp),",
                "                verticalArrangement = Arrangement.spacedBy(12.dp),",
                "            ) { content(band) }",
                "            WindowWidthBand.MEDIUM -> Row(",
                "                modifier = Modifier.fillMaxSize().padding(horizontal = 20.dp),",
                "                horizontalArrangement = Arrangement.spacedBy(16.dp),",
                "            ) {",
                "                navigationRail()",
                "                Box(modifier = Modifier.weight(1f)) { content(band) }",
                "            }",
                "            WindowWidthBand.EXPANDED -> Row(",
                "                modifier = Modifier.fillMaxSize().padding(horizontal = 24.dp),",
                "                horizontalArrangement = Arrangement.spacedBy(20.dp),",
                "            ) {",
                "                navigationRail()",
                "                Box(modifier = Modifier.weight(1f)) { content(band) }",
                "                Box(modifier = Modifier.weight(1f)) { supportingPane() }",
                "            }",
                "        }",
                "    }",
                "}",
                "",
            ]
        )
