# ------------------------------------------------------------------
"""Dashboard for the Crazyflow Simulation Application.

Provides the user interface for controlling and monitoring
the Crazyflow simulation.

Responsible for:
- Desired-state input controls
- Takeoff and landing actions
- Simulation pause, resume, and reset controls
- Position and velocity telemetry
- Simulation status display
- Communication with SimulationManager
"""
# ------------------------------------------------------------------

import numpy as np
from PySide6.QtCore import Qt, QTimer, Slot
from PySide6.QtGui import QCloseEvent
from PySide6.QtWidgets import (
    QComboBox,
    QDoubleSpinBox,
    QFormLayout,
    QGroupBox,
    QHBoxLayout,
    QLabel,
    QPushButton,
    QVBoxLayout,
    QWidget,
)
from settings.theme import (
    BUTTON_STYLE,
    COMBO_BOX_STYLE,
    FOOTER_STYLE,
    GROUP_BOX_STYLE,
    MAIN_WINDOW_STYLE,
    SUBTITLE_STYLE,
    TITLE_STYLE,
)
from simulation.simulation_manager import SimulationManager


class Dashboard(QWidget):
    """User interface for controlling and monitoring Crazyflow."""
    def __init__(
        self,
        simulation_manager: SimulationManager,
    ) -> None:
        """Initialize the dashboard.

        Args:
            simulation_manager: Manager coordinating the simulation.
        """
        super().__init__()

        self.simulation_manager = simulation_manager

        # Track the shutdown lifecycle.
        self.shutdown_started = False
        self.shutdown_complete = False

        self.setWindowTitle("Crazyflow Control Panel")
        self.resize(850, 600)

        self.setStyleSheet(MAIN_WINDOW_STYLE)

        self.create_interface()
        self.connect_manager()

    # --------------------------------------------------------------
    # Interface Creation
    # --------------------------------------------------------------
    def create_interface(self) -> None:
        """Create and organize the dashboard interface."""
        main_layout = QVBoxLayout(self)


        # Header
        title = QLabel("Crazyflow Control Panel")
        title.setStyleSheet(TITLE_STYLE)
        title.setAlignment(Qt.AlignmentFlag.AlignCenter)

        subtitle = QLabel(
            "Simulation Controls and Telemetry"
        )
        subtitle.setStyleSheet(SUBTITLE_STYLE)
        subtitle.setAlignment(Qt.AlignmentFlag.AlignCenter)

        main_layout.addWidget(title)
        main_layout.addWidget(subtitle)


        # Main Dashboard Layout
        content_layout = QHBoxLayout()

        content_layout.addWidget(self.create_control_panel(), 1)
        content_layout.addWidget(self.create_telemetry_panel(), 1)

        main_layout.addLayout(content_layout)


        # Simulation Status
        self.status_label = QLabel("Waiting for simulation...")
        self.status_label.setStyleSheet(FOOTER_STYLE)
        self.status_label.setAlignment(Qt.AlignmentFlag.AlignCenter)

        main_layout.addWidget(self.status_label)

    # --------------------------------------------------------------
    # Control Panel
    # --------------------------------------------------------------
    def create_control_panel(self) -> QGroupBox:
        """Create the desired-state and simulation control panel."""
        control_group = QGroupBox("Flight Controls")
        control_group.setStyleSheet(GROUP_BOX_STYLE)

        layout = QVBoxLayout(control_group)

        # ----------------------------------------------------------
        # World and Drone Selection
        # ----------------------------------------------------------
        target_layout = QFormLayout()

        self.world_selector = QComboBox()
        self.drone_selector = QComboBox()

        # Populate selectors using the simulation configuration
        for world_id in range(self.simulation_manager.config.num_worlds):
            self.world_selector.addItem(f"World {world_id + 1}")

        for drone_id in range(self.simulation_manager.config.num_drones):
            self.drone_selector.addItem(f"Drone {drone_id + 1}")

        self.world_selector.setStyleSheet(COMBO_BOX_STYLE)
        self.drone_selector.setStyleSheet(COMBO_BOX_STYLE)

        target_layout.addRow("Selected World:", self.world_selector)
        target_layout.addRow("Selected Drone:", self.drone_selector)

        layout.addLayout(target_layout)

        # ----------------------------------------------------------
        # Desired-State Inputs
        # ----------------------------------------------------------
        position_layout = QFormLayout()

        self.x_input = self.create_spin_box(-2.0, 2.0, 0.0)
        self.y_input = self.create_spin_box(-2.0, 2.0, 0.0)
        self.z_input = self.create_spin_box(0.0, 2.0, 0.5)
        self.yaw_input = self.create_spin_box(-180.0, 180.0, 0.0)

        position_layout.addRow("X Position (m):", self.x_input)
        position_layout.addRow("Y Position (m):", self.y_input)
        position_layout.addRow("Altitude (m):", self.z_input)
        position_layout.addRow("Yaw (degrees):", self.yaw_input)

        layout.addLayout(position_layout)

        # ----------------------------------------------------------
        # Flight Actions
        # ----------------------------------------------------------
        flight_button_layout = QHBoxLayout()

        self.takeoff_button = QPushButton("Takeoff")
        self.land_button = QPushButton("Land")

        self.takeoff_button.setStyleSheet(BUTTON_STYLE)
        self.land_button.setStyleSheet(BUTTON_STYLE)

        flight_button_layout.addWidget(self.takeoff_button)
        flight_button_layout.addWidget(self.land_button)

        layout.addLayout(flight_button_layout)

        # ----------------------------------------------------------
        # Simulation Actions
        # ----------------------------------------------------------
        self.pause_button = QPushButton("Pause")
        self.resume_button = QPushButton("Resume")
        self.reset_button = QPushButton("Reset")

        self.pause_button.setStyleSheet(BUTTON_STYLE)
        self.resume_button.setStyleSheet(BUTTON_STYLE)
        self.reset_button.setStyleSheet(BUTTON_STYLE)

        layout.addWidget(self.pause_button)
        layout.addWidget(self.resume_button)
        layout.addWidget(self.reset_button)

        # ----------------------------------------------------------
        # Connect Input Controls
        # ----------------------------------------------------------
        self.world_selector.currentIndexChanged.connect(
            self.on_target_changed
        )

        self.drone_selector.currentIndexChanged.connect(
            self.on_target_changed
        )

        self.x_input.valueChanged.connect(self.send_desired_state)
        self.y_input.valueChanged.connect(self.send_desired_state)
        self.z_input.valueChanged.connect(self.send_desired_state)
        self.yaw_input.valueChanged.connect(self.send_desired_state)

        self.takeoff_button.clicked.connect(self.takeoff)
        self.land_button.clicked.connect(self.land)

        self.pause_button.clicked.connect(
            self.simulation_manager.pause_simulation
        )

        self.resume_button.clicked.connect(
            self.simulation_manager.resume_simulation
        )

        self.reset_button.clicked.connect(
            self.reset_simulation
        )

        return control_group

    # --------------------------------------------------------------
    # Telemetry Panel
    # --------------------------------------------------------------
    def create_telemetry_panel(self) -> QGroupBox:
        """Create the position and velocity telemetry display."""
        telemetry_group = QGroupBox("Simulation Telemetry")
        telemetry_group.setStyleSheet(GROUP_BOX_STYLE)

        layout = QVBoxLayout(telemetry_group)


        # Position Telemetry
        position_title = QLabel("Position")
        position_title.setStyleSheet(SUBTITLE_STYLE)

        self.position_label = QLabel(
            "X: 0.00 m\n"
            "Y: 0.00 m\n"
            "Z: 0.00 m"
        )

        layout.addWidget(position_title)
        layout.addWidget(self.position_label)


        # Velocity Telemetry
        velocity_title = QLabel("Velocity")
        velocity_title.setStyleSheet(SUBTITLE_STYLE)

        self.velocity_label = QLabel(
            "X: 0.00 m/s\n"
            "Y: 0.00 m/s\n"
            "Z: 0.00 m/s"
        )

        layout.addWidget(velocity_title)
        layout.addWidget(self.velocity_label)

        layout.addStretch()

        return telemetry_group

    # --------------------------------------------------------------
    # Input Helpers
    # --------------------------------------------------------------
    @staticmethod
    def create_spin_box(
        minimum: float,
        maximum: float,
        initial_value: float,
    ) -> QDoubleSpinBox:
        """Create a consistently configured numerical input."""
        spin_box = QDoubleSpinBox()

        spin_box.setRange(minimum, maximum)
        spin_box.setDecimals(2)
        spin_box.setSingleStep(0.05)
        spin_box.setValue(initial_value)

        return spin_box

    # --------------------------------------------------------------
    # Simulation Commands
    # --------------------------------------------------------------
    def on_target_changed(self, index: int) -> None:
        """Forward the selected world and drone to the simulation manager."""
        world_id = self.world_selector.currentIndex()
        drone_id = self.drone_selector.currentIndex()

        self.simulation_manager.select_target(
            world_id,
            drone_id,
        )

    def send_desired_state(self) -> None:
        """Send the current desired state to the simulation manager."""
        self.simulation_manager.set_desired_state(
            self.x_input.value(),
            self.y_input.value(),
            self.z_input.value(),
            self.yaw_input.value(),
        )

    def takeoff(self) -> None:
        """Set the desired altitude to the takeoff height."""
        self.z_input.setValue(0.5)

    def land(self) -> None:
        """Set the desired altitude to the landing height."""
        self.z_input.setValue(0.05)

    def reset_simulation(self) -> None:
        """Reset the dashboard controls and simulation."""
        # Temporarily prevent intermediate desired-state commands.
        self.x_input.blockSignals(True)
        self.y_input.blockSignals(True)
        self.z_input.blockSignals(True)
        self.yaw_input.blockSignals(True)

        # Restore the desired-state inputs to their defaults.
        self.x_input.setValue(0.0)
        self.y_input.setValue(0.0)
        self.z_input.setValue(0.5)
        self.yaw_input.setValue(0.0)

        # Re-enable input signals.
        self.x_input.blockSignals(False)
        self.y_input.blockSignals(False)
        self.z_input.blockSignals(False)
        self.yaw_input.blockSignals(False)

        # Request the simulation reset through the manager.
        self.simulation_manager.reset_simulation()

    # --------------------------------------------------------------
    # Manager Communication
    # --------------------------------------------------------------
    def connect_manager(self) -> None:
        """Connect manager signals to dashboard update methods."""
        self.simulation_manager.target_state_updated.connect(
            self.update_target_state
        )

        self.simulation_manager.telemetry_updated.connect(
            self.update_telemetry
        )

        self.simulation_manager.status_changed.connect(
            self.update_status
        )

        self.simulation_manager.error_occurred.connect(
            self.display_error
        )

        self.simulation_manager.thread_finished.connect(
            self.on_thread_finished,
            Qt.ConnectionType.QueuedConnection
        )

    # --------------------------------------------------------------
    # Telemetry Updates
    # --------------------------------------------------------------
    @Slot(float, float, float, float)
    def update_target_state(
        self,
        x: float,
        y: float,
        z: float,
        yaw: float,
    ) -> None:
        """Update dashboard inputs to reflect the selected drone."""
        # Prevent these updates from sending new commands
        self.x_input.blockSignals(True)
        self.y_input.blockSignals(True)
        self.z_input.blockSignals(True)
        self.yaw_input.blockSignals(True)

        self.x_input.setValue(x)
        self.y_input.setValue(y)
        self.z_input.setValue(z)
        self.yaw_input.setValue(yaw)

        # Restore input signals
        self.x_input.blockSignals(False)
        self.y_input.blockSignals(False)
        self.z_input.blockSignals(False)
        self.yaw_input.blockSignals(False)

    def update_telemetry(
        self,
        position: np.ndarray,
        velocity: np.ndarray,
    ) -> None:
        """Update the displayed position and velocity."""
        self.position_label.setText(
            f"X: {position[0]:.2f} m\n"
            f"Y: {position[1]:.2f} m\n"
            f"Z: {position[2]:.2f} m"
        )

        self.velocity_label.setText(
            f"X: {velocity[0]:.2f} m/s\n"
            f"Y: {velocity[1]:.2f} m/s\n"
            f"Z: {velocity[2]:.2f} m/s"
        )

    # --------------------------------------------------------------
    # Status Updates
    # --------------------------------------------------------------
    def update_status(self, status: str) -> None:
        """Update the simulation status display."""
        self.status_label.setText(status)

    def display_error(self, message: str) -> None:
        """Display a simulation error."""
        self.status_label.setText(f"Error: {message}")

    @Slot()
    def on_thread_finished(self) -> None:
        """Close the dashboard after confirmed simulation thread termination."""
        if self.shutdown_complete:
            return

        self.shutdown_complete = True
        self.close()

    def closeEvent(self, event: QCloseEvent) -> None:
        """Prevent dashboard closure until simulation shutdown completes."""
        # Accept closure only after the manager confirms thread termination.
        if self.shutdown_complete:
            event.accept()
            return

        # Keep the dashboard open while shutdown is in progress.
        event.ignore()

        # Do not request shutdown more than once.
        if self.shutdown_started:
            return

        self.shutdown_started = True

        self.status_label.setText(
            "Shutting down simulation..."
        )

        self.simulation_manager.stop_simulation()

        # The worker may have already finished because of an error.
        # In that case, stop_simulation() will not emit another signal.
        if self.simulation_manager.thread_finished_emitted:
            QTimer.singleShot(0, self.on_thread_finished)