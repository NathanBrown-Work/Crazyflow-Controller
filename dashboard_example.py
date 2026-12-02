import os

os.environ["SCIPY_ARRAY_API"] = "1"
os.environ["XLA_PYTHON_CLIENT_PREALLOCATE"] = "false"

import sys 
import numpy as np  
from scipy.spatial.transform import Rotation as Rot  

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

from crazyflow.sim import Sim  
from crazyflow.control import Control  

class DroneDashboard(QWidget):  
    def __init__(self):  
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

    def create_interface(self):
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

    def create_spinbox(self, min, max, value):
        box = QDoubleSpinBox()
        box.setRange(min, max)
        box.setSingleStep(0.05)
        box.setDecimals(2)
        box.setValue(value)
        return box

    def update_simulation(self):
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

    def closeEvent(self, event):
        self.timer.stop()
        self.sim.close()
        event.accept()

if __name__ == "__main__":
    app = QApplication(sys.argv)
    dashboard = DroneDashboard()
    dashboard.show()

    sys.exit(app.exec())
