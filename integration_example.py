"""Integration example for new features."""

from PySide6.QtWidgets import QComboBox, QCheckBox, QTabWidget
from engine import BurstGrouper, ScoringConfig
from core.config_manager import ConfigManager
from core.plugin_loader import PluginLoader
from ui.metadata_panel import MetadataPanel


class EnhancedLeftPanel:
    """Enhanced left panel with preset selector."""

    def __init__(self):
        self.config_manager = ConfigManager()
        self.preset_combo = QComboBox()
        self.ai_checkbox = QCheckBox("启用AI增强")
        self._load_presets()

    def _load_presets(self):
        """Load available presets into combo box."""
        self.preset_combo.addItem("默认配置", "default")
        presets = self.config_manager.list_presets()
        for preset in presets:
            self.preset_combo.addItem(preset["name"], preset["key"])

    def get_current_config(self) -> ScoringConfig:
        """Get config from selected preset."""
        preset_key = self.preset_combo.currentData()
        if preset_key == "default":
            return self.config_manager.load_default()
        return self.config_manager.load_preset(preset_key)

    def is_ai_enabled(self) -> bool:
        """Check if AI enhancement is enabled."""
        return self.ai_checkbox.isChecked()


class EnhancedMainWindow:
    """Main window with integrated new features."""

    def __init__(self):
        self.config_manager = ConfigManager()
        self.metadata_panel = MetadataPanel()
        self.ai_enabled = False

    def setup_right_panel_tabs(self, right_panel_widget):
        """Add metadata panel as a tab."""
        tab_widget = QTabWidget()
        tab_widget.addTab(right_panel_widget, "详情")
        tab_widget.addTab(self.metadata_panel, "元数据")
        return tab_widget

    def start_analysis_with_features(self, folder: str, config: ScoringConfig):
        """Start analysis with new features enabled."""
        from core.feature_extractor import FeatureExtractor

        extractor = FeatureExtractor()

        # Load AI plugins if enabled
        if self.ai_enabled:
            PluginLoader.load_all_plugins()

        # Create grouper with strategy system
        grouper = BurstGrouper(
            config,
            extractor,
            use_strategy_system=self.ai_enabled
        )

        # Continue with analysis...
        return grouper

    def on_selection_changed(self, selected_paths: list):
        """Update metadata panel when selection changes."""
        self.metadata_panel.set_selected_paths(selected_paths)
