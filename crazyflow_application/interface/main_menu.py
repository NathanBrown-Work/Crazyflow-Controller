# ------------------------------------------------------------------
"""Creates Main Menu that Displays Available Simulations."""
# ------------------------------------------------------------------
from PySide6.QtCore import Qt, Signal
from PySide6.QtWidgets import (
    QComboBox,
    QGroupBox,
    QHBoxLayout,
    QLabel,
    QPushButton,
    QSpinBox,
    QVBoxLayout,
    QWidget,
)
from settings.configuration import SimulationConfiguration
from settings.theme import (
    BUTTON_STYLE,
    COMBO_BOX_STYLE,
    FOOTER_STYLE,
    GROUP_BOX_STYLE,
    MAIN_WINDOW_STYLE,
    SUBTITLE_STYLE,
    TITLE_STYLE,
)


class MainMenu(QWidget):
    """Main menu for the Crazyflow Simulation Application.
    
    Provides environment selection and launches the selected
    simulation through a Qt signal.
    """
    # Emitted when the user launches a selected environment.
    launch_requested = Signal(str, object)

    def __init__(self) -> None:
        """Main menu initializer."""
        super().__init__() # Extend Parent Initializer

        self.setWindowTitle("Crazyflow Simulation Launcher")
        self.resize(650, 450)

        self.create_interface()

    def create_interface(self) -> None:
        """Constructs the main menu interface."""
        # Vertical Box Layout for QWidgets
        main_layout = QVBoxLayout()
        main_layout.setSpacing(15)
        main_layout.setContentsMargins(25, 25, 25, 25)

        # Application Title
        title = QLabel("CRAZYFLOW")
        title.setAlignment(Qt.AlignmentFlag.AlignCenter)
        title.setStyleSheet(TITLE_STYLE)

        subtitle = QLabel("DRONE SIMULATION MANAGEMENT")
        subtitle.setAlignment(Qt.AlignmentFlag.AlignCenter)
        subtitle.setStyleSheet(SUBTITLE_STYLE)

        main_layout.addWidget(title)
        main_layout.addWidget(subtitle)

        # --------------------------------------------------------------
        # Environment Selection
        # --------------------------------------------------------------
        environment_group = QGroupBox("Available Environments")
        environment_group.setStyleSheet(GROUP_BOX_STYLE)
        environment_layout = QVBoxLayout()

        self.environment_selector = QComboBox()
        self.environment_selector.setStyleSheet(COMBO_BOX_STYLE)

        self.environments = {
            "Reach Position": "DroneReachPos-v0",
            "Reach Velocity": "DroneReachVel-v0",
            "Landing": "DroneLanding-v0",
            "Figure Eight": "DroneFigureEightTrajectory-v0",
        }

        for name in self.environments:
            self.environment_selector.addItem(name)

        environment_layout.addWidget(
            QLabel("Select a simulation environment:")
        )
        environment_layout.addWidget(self.environment_selector)

        environment_group.setLayout(environment_layout)
        main_layout.addWidget(environment_group)

        # --------------------------------------------------------------
        # Simulation Coniguration
        # --------------------------------------------------------------
        configuration_group = QGroupBox("Simulation Configuration")
        configuration_group.setStyleSheet(GROUP_BOX_STYLE)

        configuration_layout = QVBoxLayout()

        # Number of Worlds
        world_layout = QHBoxLayout()

        world_label = QLabel("Number of Worlds:")
        self.world_selector = QSpinBox()
        self.world_selector.setRange(1,2)
        self.world_selector.setValue(1)

        world_layout.addWidget(world_label)
        world_layout.addWidget(self.world_selector)

        # Number of Drones Per World
        drone_layout = QHBoxLayout()

        drone_label = QLabel("Drones Per World:")
        self.drone_selector = QSpinBox()
        self.drone_selector.setRange(1,2)
        self.drone_selector.setValue(1)

        drone_layout.addWidget(drone_label)
        drone_layout.addWidget(self.drone_selector)

        configuration_layout.addLayout(world_layout)
        configuration_layout.addLayout(drone_layout)

        configuration_group.setLayout(configuration_layout)
        main_layout.addWidget(configuration_group)

        # --------------------------------------------------------------
        # Launch Buttons
        # --------------------------------------------------------------
        self.launch_button = QPushButton("LAUNCH SIMULATION")
        self.launch_button.setMinimumHeight(50)
        self.launch_button.setStyleSheet(BUTTON_STYLE)

        self.launch_button.clicked.connect(self.launch_simulation)

        main_layout.addWidget(self.launch_button)

        # Application Status
        self.status_label = QLabel("Ready to initialize simulation")
        self.status_label.setAlignment(Qt.AlignmentFlag.AlignCenter)

        main_layout.addWidget(self.status_label)

        main_layout.addStretch()

        # Footer
        footer = QLabel("Crazyflow Simulation Application | Prototype")
        footer.setAlignment(Qt.AlignmentFlag.AlignCenter)
        footer.setStyleSheet(FOOTER_STYLE)

        main_layout.addWidget(footer)

        self.setLayout(main_layout)

        self.setStyleSheet(MAIN_WINDOW_STYLE)

    def launch_simulation(self) -> None:
        """Emits the selected Gymnasium environment identifier."""
        selected_name = self.environment_selector.currentText()
        environment_id = self.environments[selected_name]

        # Create simulation configuration from user selections
        config = SimulationConfiguration(
            num_worlds=self.world_selector.value(),
            num_drones=self.drone_selector.value(),
        )

        self.status_label.setText(
            f"Preparing {selected_name}..."
        )

        self.launch_requested.emit(environment_id, config) # Emits environment id through Signal