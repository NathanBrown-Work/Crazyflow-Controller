import os

from matplotlib.backend_bases import CloseEvent
#-------------------------------------------------------------------------
# Enables SciPy's Python Array API Support
# Note from Crazyflow Documentation:
# - Environment Variable MUST be set before importing SciPy, as
# - once SciPy has been imported, setting the variable afterward won't
# - enable functionality
os.environ["SCIPY_ARRAY_API"] = "1"
#-------------------------------------------------------------------------
# Informs JAX to not reserve large GPU memory allocation upfront as a
# precaution to running this program alongside other GPU intensive
# applications
os.environ["XLA_PYTHON_CLIENT_PREALLOCATE"] = "false"
#-------------------------------------------------------------------------
# PySide6 is the official Python binding for Qt 6, used to develop
# this control panel's interactive GUI elements
from PySide6.QtWidgets import (
    QApplication,  
    QDoubleSpinBox,  
    QFormLayout,  
    QGroupBox,  
    QHBoxLayout,  
    QLabel,  
    QPushButton,  
    QVBoxLayout,  
    QWidget,
)
from PySide6.QtCore import QTimer
from PySide6.QtGui import QCloseEvent
#-------------------------------------------------------------------------
import sys  # Enables interaction with Python interpreter and runtime
import numpy as np  # Enables use of NumPy arrays
from scipy.spatial.transform import Rotation as Rot # Enables representing calculations
                                                    # in 3D space
from crazyflow.sim import Sim   # Enables Crazyflow's Simulation Environment
from crazyflow.control import Control  # Enables Crazyflow's Control Configuration
#-------------------------------------------------------------------------
class DroneDashboard(QWidget):  
    """DroneDashboard.

    Creates and manages the graphical control panel for the
    Crazyflow drone simulation.

    Provides interactive flight controls, simulation updates,
    and live telemetry displaying the drone's position and velocity.
    """
    def __init__(self) -> None:
        """Initializes the DroneDashboard instance.

        Sets up the Qt window, initializes the Crazyflow simulation
        and drone, creates the desired-state command array, builds
        the graphical interface, and starts the simulation timer.
        """
        super().__init__()

        self.setWindowTitle("Crazyflow Control Panel")
        self.resize(650, 500)

        # Initialize Crayflow
        self.sim = Sim(
            n_worlds = 1,
            n_drones = 1,
            freq = 500,
            control = Control.state,
            device = "gpu",
        )

        self.sim.reset()

        self.cmd = np.zeros((1, 1, 16), dtype = np.float32)
        self.cmd[..., 9:13] = Rot.from_euler("z", 0).as_quat()

        self.frame = 0

        self.create_interface()

        # Simulation update timer
        self.timer = QTimer(self)
        self.timer.timeout.connect(self.update_simulation)
        self.timer.start(10)    #100 Hz

    def create_interface(self) -> None:
        """Constructs the graphical user interface for the drone dashboard.

        Creates and organizes flight controls, command buttons,
        telemetry displays, and applies the dashboard's visual styling.
        """
        main_layout = QVBoxLayout()

        title = QLabel("CRAZYFLOW DRONE CONTROL")
        title.setStyleSheet(
            "font-size: 22px; font-weight: bold; padding: 10px;"
        )

        main_layout.addWidget(title)

        # Flight Controls
        control_group = QGroupBox("Flight Controls")
        control_layout = QFormLayout()

        self.x_input = self.create_spinbox(-2, 2, 0)
        self.y_input = self.create_spinbox(-2, 2, 0)
        self.z_input = self.create_spinbox(0, 2, 0.5)
        self.yaw_input = self.create_spinbox(-180, 180, 0)

        control_layout.addRow("X Position (m): ", self.x_input)
        control_layout.addRow("Y Position (m): ", self.y_input)
        control_layout.addRow("Altitude (m): ",   self.z_input)
        control_layout.addRow("Yaw (degrees): ",  self.yaw_input)

        control_group.setLayout(control_layout)
        main_layout.addWidget(control_group)

        # Flight Buttons
        button_layout = QHBoxLayout()

        takeoff_button = QPushButton("TAKEOFF")
        land_button = QPushButton("LAND")

        takeoff_button.clicked.connect(
            lambda: self.z_input.setValue(0.5)
        )
        land_button.clicked.connect(
            lambda: self.z_input.setValue(0.05)
        )

        button_layout.addWidget(takeoff_button)
        button_layout.addWidget(land_button)

        main_layout.addLayout(button_layout)

        # Telemetry
        telemetry_group = QGroupBox("Live Telemetry")
        telemetry_layout = QVBoxLayout()

        self.position_label = QLabel("Position: 0, 0, 0")
        self.velocity_label = QLabel("Velocity: 0, 0, 0")
        self.status_label = QLabel("Simulation: Running")

        telemetry_layout.addWidget(self.position_label)
        telemetry_layout.addWidget(self.velocity_label)
        telemetry_layout.addWidget(self.status_label)

        telemetry_group.setLayout(telemetry_layout)
        main_layout.addWidget(telemetry_group)

        self.setLayout(main_layout)
        self.setStyleSheet("""
            QWidget{
                background-color: #20242c;
                color: white;
                font-size: 14px;
                }

            QGroupBox{
                border: 1px solid #505866;
                border-radius: 8px;
                margin-top: 12px;
                padding: 12px;
                font-weight: bold;
                }

            QPushButton{
                background-color: #2878d0;
                padding: 12px;
                border-radius: 5px;
                }

            QPushButton:hover{
                background-color: #4095ed;
                }

            QDoubleSpinBox{
                background-color: #343b46
                padding: 5px;
                }
            """)

    def create_spinbox(self, min:float, max:float, value:float) -> QDoubleSpinBox:
        """Creates and configures a numerical input widget.

        Args:
            min (float): Minimum permitted value.
            max (float): Maximum permitted value.
            value (float): Initial value displayed in the widget.

        Returns:
            QDoubleSpinBox: Configured numerical input widget.
        """
        box = QDoubleSpinBox()
        box.setRange(min, max)
        box.setSingleStep(0.05)
        box.setDecimals(2)
        box.setValue(value)
        return box

    def update_simulation(self) -> None:
        """Updates the Crazyflow simulation using the desired drone state.

        Reads the user's position and yaw inputs, sends the desired
        state to Crazyflow, advances the simulation, and updates
        the live telemetry displays.
        """
        # Read desired position
        x = self.x_input.value()
        y = self.y_input.value()
        z = self.z_input.value()
        yaw = np.deg2rad(self.yaw_input.value())

        # Construct desired state
        self.cmd.fill(0)
        self.cmd[0, 0, 0] = x
        self.cmd[0, 0, 1] = y
        self.cmd[0, 0, 2] = z
        self.cmd[..., 9:13] = Rot.from_euler("z", yaw).as_quat()

        # Send command and advance simulation
        self.sim.state_control(self.cmd)
        self.sim.step(
            self.sim.freq // self.sim.control_freq
        )

        # Update Crazyflow renderer
        self.frame += 1
        if self.frame % 2 == 0:
            self.sim.render()

        # Read actual drone state
        position = np.asarray(
            self.sim.data.states.pos[0,0]
        )

        velocity = np.asarray(
            self.sim.data.states.vel[0,0]
        )

        # Update telemetry
        self.position_label.setText(
            "Position: X {:.2f} | Y {:.2f} | Z {:.2f} m".format(
                *position
            )
        )

        self.velocity_label.setText(
            "Velocity: X {:.2f} | Y{:.2f} | Z {:.2f} m/s".format(
                *velocity
            )
        )

    def closeEvent(self, event:QCloseEvent) -> None:
        """Handles the dashboard window closing event.

        Stops the simulation update timer, closes the Crazyflow
        simulation, and accepts the window closing event.
        """
        self.timer.stop()
        self.sim.close()
        event.accept()

if __name__ == "__main__":
    app = QApplication(sys.argv)
    dashboard = DroneDashboard()
    dashboard.show()

    sys.exit(app.exec())
