# ------------------------------------------------------------------
"""Main entry point for the Crazyflow Simulation Application.

Responsible for:
- Configuring runtime environment variables
- Creating and managing the QApplication
- Displaying the main menu
- Creating the simulation manager and dashboard
- Coordinating the transition from the main menu to the dashboard
"""
# ------------------------------------------------------------------
import os

# ------------------------------------------------------------------
# Enables SciPy's Python Array API Support.
# This environment variable MUST be set before importing SciPy.
os.environ["SCIPY_ARRAY_API"] = "1"
# ------------------------------------------------------------------
# Prevents JAX from reserving large GPU memory allocations upfront.
os.environ["XLA_PYTHON_CLIENT_PREALLOCATE"] = "false"
# ------------------------------------------------------------------
# Application Imports
# These imports occur after the runtime environment variables are set.
import sys

from interface.dashboard import Dashboard
from interface.main_menu import MainMenu
from PySide6.QtWidgets import QApplication
from settings.configuration import SimulationConfiguration
from simulation.simulation_manager import SimulationManager


class CrazyflowApplication:
    """Initializes and manages the Crazyflow application."""

    def __init__(self) -> None:
        """Initialize the Qt application and main interface."""
        # Qt Application
        self.app = QApplication(sys.argv)

        # Qt's default behavior is to quit when the last visible
        # application window is closed. The dashboard's closeEvent
        # prevents this until simulation shutdown is complete.

        # Application Windows
        self.main_menu = MainMenu()

        self.dashboard = None

        # Simulation Management
        self.simulation_manager = None

        # Connect Main Menu Signals
        self.main_menu.launch_requested.connect(
            self.launch_simulation
        )

    # Simulation Startup
    def launch_simulation(
            self, 
            environment_id: str,
            config: SimulationConfiguration,
        ) -> None:
        """Create the simulation manager and display the dashboard.

        Args:
            environment_id: Selected environment identifier.
            config: Configuration for the simulation worlds and drones.
        """
        # Prevent multiple simulation sessions from being launched
        # through repeated launch requests.
        if self.simulation_manager is not None:
            return

        print(f"Selected environment: {environment_id}")

        # Create Simulation Manager
        self.simulation_manager = SimulationManager(config=config)

        # ----------------------------------------------------------
        # Create Dashboard
        # ----------------------------------------------------------
        # The dashboard receives the manager and establishes its
        # signal connections before the worker thread is started.
        self.dashboard = Dashboard(
            self.simulation_manager
        )

        # ----------------------------------------------------------
        # Transition Between Windows
        # ----------------------------------------------------------
        # Show the dashboard before hiding the main menu so that
        # the application always has a visible window.
        self.dashboard.show()
        self.main_menu.hide()

        # ----------------------------------------------------------
        # Start Simulation
        # ----------------------------------------------------------
        # The manager creates the worker and its dedicated QThread.
        # Simulation initialization then occurs in the worker thread.
        self.simulation_manager.start_simulation()

        # NOTE:
        # environment_id is currently only reported above.
        # The initial Crazyflow prototype uses a hardcoded simulation
        # configuration rather than loading Gymnasium environments.

    # Application Execution
    def run(self) -> int:
        """Display the main menu and start the Qt event loop."""
        self.main_menu.show()

        return self.app.exec()


# ------------------------------------------------------------------
# Application Entry Point
# ------------------------------------------------------------------
if __name__ == "__main__":
    application = CrazyflowApplication()
    sys.exit(application.run())
