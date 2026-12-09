"""WS-07: Multi-Screen Jetpack Compose Screen Generator."""

from __future__ import annotations

from typing import List, Tuple

from uniforge.ui_designer.android.ir import AndroidScreenIR
from uniforge.ui_designer.android.validation import escape_xml_text


class ScreenGenerator:
    """Generates structured, MVI-connected Compose screens from AndroidScreenIR."""

    def emit_screen_file(self, package_name: str, screen: AndroidScreenIR) -> Tuple[str, str]:
        """Emit `screens/<KotlinName>Screen.kt` with exhaustive state rendering."""
        fn_name = f"{screen.kotlin_name}Screen"
        state_cls = f"{screen.kotlin_name}UiState"
        event_cls = f"{screen.kotlin_name}UiEvent"
        holder_cls = f"{screen.kotlin_name}StateHolder"
        offline_branch = (
            f"                is {state_cls}.Offline -> SummaryCard(\n"
            '                    title = "Offline Mode",\n'
            '                    valueText = "${state.pendingCount} pending",\n'
            '                    subtitle = "Changes are queued locally.",\n'
            "                )\n"
            if screen.state_ir.offline_enabled or "offline" in screen.state_ir.states
            else ""
        )
        safe_title = escape_xml_text(screen.title).replace('"', '\\"')
        safe_purpose = escape_xml_text(screen.purpose).replace('"', '\\"')
        confirm_ui = (
            "        if (showConfirmDialog) {\n"
            "            AlertDialog(\n"
            "                onDismissRequest = { showConfirmDialog = false },\n"
            '                title = { Text("Confirm Action") },\n'
            '                text = { Text("Please confirm this sensitive operation.") },\n'
            "                confirmButton = {\n"
            '                    PrimaryButton(label = "Confirm", onClick = { showConfirmDialog = false; stateHolder.onEvent(event) })\n'
            "                },\n"
            "                dismissButton = {\n"
            '                    PrimaryButton(label = "Cancel", onClick = { showConfirmDialog = false })\n'
            "                },\n"
            "            )\n"
            "        }\n"
            if screen.state_ir.requires_confirm_dialog
            else ""
        )
        confirm_state_decl = (
            "    var showConfirmDialog by remember { mutableStateOf(false) }\n"
            f"    val event = {event_cls}.PrimaryAction(query)\n"
            if screen.state_ir.requires_confirm_dialog
            else ""
        )
        confirm_import = "import androidx.compose.material3.AlertDialog\n" if screen.state_ir.requires_confirm_dialog else ""

        src = "\n".join(
            [
                f"package {package_name}.screens",
                "",
                "import androidx.compose.foundation.layout.Arrangement",
                "import androidx.compose.foundation.layout.Column",
                "import androidx.compose.foundation.layout.fillMaxWidth",
                "import androidx.compose.foundation.layout.imePadding",
                "import androidx.compose.material3.CircularProgressIndicator",
                "import androidx.compose.material3.MaterialTheme",
                "import androidx.compose.material3.Text",
                confirm_import.rstrip("\n"),
                "import androidx.compose.runtime.Composable",
                "import androidx.compose.runtime.collectAsState",
                "import androidx.compose.runtime.getValue",
                "import androidx.compose.runtime.mutableStateOf",
                "import androidx.compose.runtime.remember",
                "import androidx.compose.runtime.setValue",
                "import androidx.compose.ui.Modifier",
                f"import {package_name}.adaptive.AdaptiveLayoutScaffold",
                f"import {package_name}.components.PrimaryButton",
                f"import {package_name}.components.SummaryCard",
                f"import {package_name}.components.TextInput",
                f"import {package_name}.design.DesignSpacing",
                f"import {package_name}.state.{event_cls}",
                f"import {package_name}.state.{holder_cls}",
                f"import {package_name}.state.{state_cls}",
                "",
                "@Composable",
                f"fun {fn_name}(",
                "    modifier: Modifier = Modifier,",
                f"    stateHolder: {holder_cls} = remember {{ {holder_cls}() }},",
                "    onNavigate: (String) -> Unit = {},",
                ") {",
                "    val uiState by stateHolder.uiState.collectAsState()",
                f"    {fn_name}Content(",
                "        uiState = uiState,",
                "        onEvent = stateHolder::onEvent,",
                "        modifier = modifier,",
                "    )",
                "}",
                "",
                "@Composable",
                f"fun {fn_name}Content(",
                f"    uiState: {state_cls},",
                f"    onEvent: ({event_cls}) -> Unit,",
                "    modifier: Modifier = Modifier,",
                ") {",
                "    var query by remember { mutableStateOf(\"\") }",
                confirm_state_decl.rstrip("\n"),
                "    AdaptiveLayoutScaffold(modifier = modifier.imePadding()) { _ ->",
                "        Column(",
                "            modifier = Modifier.fillMaxWidth(),",
                "            verticalArrangement = Arrangement.spacedBy(DesignSpacing.md),",
                "        ) {",
                f'            Text(text = "{safe_title}", style = MaterialTheme.typography.headlineMedium)',
                f'            Text(text = "{safe_purpose}", style = MaterialTheme.typography.bodyMedium)',
                "            when (val state = uiState) {",
                f"                is {state_cls}.Loading -> CircularProgressIndicator()",
                f"                is {state_cls}.Content -> {{",
                '                    SummaryCard(title = "Status", valueText = state.summary)',
                '                    TextInput(value = query, onValueChange = { query = it }, label = "Input")',
                "                    PrimaryButton(",
                '                        label = "Continue",',
                f"                        onClick = {{ {'showConfirmDialog = true' if screen.state_ir.requires_confirm_dialog else f'onEvent({event_cls}.PrimaryAction(query))'} }},",
                "                    )",
                "                }",
                f"                is {state_cls}.Empty -> {{",
                '                    SummaryCard(title = "Empty", valueText = state.message)',
                f'                    PrimaryButton(label = "Refresh", onClick = {{ onEvent({event_cls}.Refresh) }})',
                "                }",
                f"                is {state_cls}.Error -> {{",
                '                    SummaryCard(title = "Error", valueText = state.message)',
                f'                    PrimaryButton(label = "Retry", onClick = {{ onEvent({event_cls}.Retry) }})',
                "                }",
                offline_branch.rstrip("\n"),
                "            }",
                confirm_ui.rstrip("\n"),
                "        }",
                "    }",
                "}",
                "",
            ]
        )
        # Clean accidental blank lines from optional blocks
        cleaned_lines: List[str] = [line for line in src.splitlines() if line is not None]
        return (f"screens/{fn_name}.kt", "\n".join(cleaned_lines) + "\n")
