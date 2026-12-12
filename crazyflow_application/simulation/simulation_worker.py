# ------------------------------------------------------------------
"""Simulation worker for the Crazyflow Simulation Application.

Executes Crazyflow simulation operations in a dedicated worker thread.

Responsible for:
- Simulation initialization
- Desired-state command management
- Simulation updates and rendering
- Position and velocity telemetry
- Reset, pause, resume, and cleanup
"""
# ------------------------------------------------------------------
# ------------------Crazyflow "cmd" Array Context-------------------
"""Crazyflow simulation initializes their command arrays within a 
NumPy array orientation as:

- self.cmd = np.zeros((worlds, drones, command_values), dtype=np.float32)

The three dimensions represent:
- Worlds -> Number of simulation Worlds
- Drones: -> Number of Drones per World
- command_values -> Number of desired-state values per Drone (Always 16)

The first two diemensions allow individual or multiple worlds/drones
to be addressed through array indexing

The third dimension contains 16 values representing the following
desired-state values as float32 format:
- [X, Y, Z, VX, VY, VZ, AX, AY, AZ, QX, QY, QZ, QW, WX, WY, WZ]

- [0:3] =   Desired Cartesian Position
- [3:6] =   Desired Linear Velocity
- [6:9] =   Desired Linear Acceleration
- [9:13] =  Desired Quaternion Orientation
- [13:16] = Desired Angular Velocity

*Note: This is based on the author's current understanding of Crazyflow,
and this format will be used as such. Always confirm convention against
proper Crazyflow documentation.
"""
# ------------------------------------------------------------------

import glfw  # noqa: E402
import numpy as np  # noqa: E402
from PySide6.QtCore import QObject, QTimer, Signal, Slot  # noqa: E402
from scipy.spatial.transform import Rotation as Rot  # noqa: E402
from settings.configuration import SimulationConfiguration  # noqa: E402
from simulation.environment_loader import EnvironmentLoader  # noqa: E402


class SimulationWorker(QObject):
    """Executes and maintains a Crazyflow simulation.

    This object is intended to be moved into a dedicated QThread
    by SimulationManager.
    """

    # Signals
    target_state_updated = Signal(float, float, float, float)
    telemetry_updated = Signal(object, object)
    status_changed = Signal(str)
    error_occurred = Signal(str)
    finished = Signal()

    # Initialization
    def __init__(
            self,
            config: SimulationConfiguration | None = None,
        ) -> None:
        """Initialize the worker's internal state."""
        super().__init__()

        self.config = config or SimulationConfiguration()
        self.selected_world = 0
        self.selected_drone = 0

        self.environment_loader = None
        self.sim = None
        self.cmd = None
        self.viewer_window = None

        self.frame = 0
        self.running = False

        # Desired state defaults.
        self.x = 0.0
        self.y = 0.0
        self.z = 0.5
        self.yaw = 0.0

        self.timer = None
        self.viewer_monitor_timer = None

        self.finished_emitted = False

    # Simulation Initialization
    @Slot()
    def initialize(self) -> None:
        """Initialize Crazyflow and begin periodic simulation updates.

        This method must execute inside the worker thread.
        """
        if self.sim is not None or self.finished_emitted:
            return

        try:
            self.status_changed.emit("Initializing simulation...")

            self.environment_loader = EnvironmentLoader(config=self.config)

            # Create and reset the Crazyflow simulation.
            self.sim = self.environment_loader.create_simulation()

            # Initialize the desired-state command array.
            self.cmd = np.zeros(
                (
                    self.config.num_worlds, 
                    self.config.num_drones, 
                    16,
                ), 
                dtype=np.float32,
            )

            # Initialize the drone's orientation to an identity quaternion.
            self.cmd[..., 9:13] = Rot.from_euler("z", 0).as_quat()

            # Give every drone the default desired altitude.
            self.cmd[..., 2] = 0.5

            self.frame = 0

            # Create the timer inside the worker thread.
            self.timer = QTimer(self)
            self.timer.timeout.connect(self.update_simulation)
            self.timer.start(10) # 100 Hz update interval

            # Create a separate timer to monitor the GLFW viewer (Sim Window)
            # This timer remains active even when the simulation is paused
            self.viewer_monitor_timer = QTimer(self)
            self.viewer_monitor_timer.timeout.connect(self.check_viewer_status)
            self.viewer_monitor_timer.start(100) # 10 Hz monitoring interval

            self.running = True

            self.status_changed.emit("Simulation running.")

        except Exception as error:
            self.handle_error(
                f"Failed to initialize simulation: {error}"
            )

    # --------------------------------------------------------------
    # Simulation Updates/Variable Manipulation - Direct 
    # --------------------------------------------------------------
    @Slot(int, int)
    def select_target(self, world_id: int, drone_id: int) -> None:
        """Select the world and drone receiving desired-state commands.
        
        Args:
            world_id: Index of the selected simulation world
            drone_id: Index of the selected drone within that world
        """
        if self.cmd is None:
            return

        # Validate the requested selection
        if not (0 <= world_id < self.config.num_worlds):
            self.error_occurred.emit(
                f"Invalid world selection: {world_id}"
            )
            return

        if not (0 <= drone_id < self.config.num_drones):
            self.error_occurred.emit(
                f"Invalid drone selection: {drone_id}"
            )
            return

        self.selected_world = world_id
        self.selected_drone = drone_id

        # Restore the selected drone's previously stored desired state.
        command = self.cmd[world_id, drone_id]

        self.x = float(command[0])
        self.y = float(command[1])
        self.z = float(command[2])
        self.yaw = float(
            Rot.from_quat(command[9:13]).as_euler(
                "xyz",
                degrees=True,
            )[2]
        )

        self.target_state_updated.emit(
            self.x,
            self.y,
            self.z,
            self.yaw,
        )

        self.status_changed.emit(
            f"Selected World {world_id + 1}, Drone {drone_id + 1}."
        )

    @Slot(float, float, float, float)
    def set_desired_state(
        self,
        x: float,
        y: float,
        z: float,
        yaw: float,
    ) -> None:
        """Update the desired drone position and orientation.

        Args:
            x: Desired X position in meters.
            y: Desired Y position in meters.
            z: Desired altitude in meters.
            yaw: Desired yaw angle in degrees.
        """
        if self.sim is None:
            return

        self.x = x
        self.y = y
        self.z = z
        self.yaw = yaw

    def update_cmd_array(self) -> None:
        """Write the latest desired state into the command array."""
        if self.cmd is None:
            return

        # Convert yaw from degrees to radians
        yaw_radians = np.deg2rad(self.yaw)

        # Retrieve the selected drone's command
        command = self.cmd[
            self.selected_world,
            self.selected_drone,
        ]

        # Clear only this drone's command
        command.fill(0)

        # Set the desired Cartesian position
        command[0:3] = [self.x, self.y, self.z]

        # Set the desired quaternion orientation
        command[9:13] = Rot.from_euler("z", yaw_radians).as_quat()

    @Slot()
    def update_simulation(self) -> None:
        """Apply the desired state and advance the simulation."""
        if self.sim is None or self.cmd is None:
            return

        if not self.running:
            return

        if self.viewer_window is not None:
            if glfw.window_should_close(self.viewer_window):
                self.shutdown()
                return

        try:
            # Update the command array with the latest desired state.
            self.update_cmd_array()

            # Send the desired-state command to Crazyflow.
            self.sim.state_control(self.cmd)

            # Advance the simulation by the required number of steps.
            self.sim.step(
                self.sim.freq // self.sim.control_freq
            )

            # Update the renderer every two frames.
            self.frame += 1

            if self.frame % 2 == 0:
                self.sim.render(world=self.selected_world)

                if self.viewer_window is None:
                    self.viewer_window = self.sim.viewer.viewer.window

            # Retrieve the drone's actual position and velocity.
            position = np.asarray(
                self.sim.data.states.pos[
                    self.selected_world,
                    self.selected_drone,
                ]
            ).copy()

            velocity = np.asarray(
                self.sim.data.states.vel[
                    self.selected_world,
                    self.selected_drone,
                ]
            ).copy()

            # Send telemetry to the manager/dashboard.
            self.telemetry_updated.emit(position, velocity)

        except Exception as error:
            self.handle_error(
                f"Simulation update failed: {error}"
            )

    @Slot()
    def check_viewer_status(self) -> None:
        """Monitor the GLFW viewer (Sim Window) independently of simulation updates."""
        if self.sim is None or self.viewer_window is None:
            return

        if self.finished_emitted:
            return

        try:
            # While paused, sim.render() is no longer called.
            # Therefore, GLFW events must be processed separately
            if not self.running:
                glfw.poll_events()


            # Detect whether the user requested to close the viewer.
            if glfw.window_should_close(self.viewer_window):
                self.shutdown()

        except Exception as error:
            self.handle_error(
                f"Viewer monitoring failed: {error}"
            )

    # --------------------------------------------------------------
    # Simulation Lifecycle
    # --------------------------------------------------------------
    @Slot()
    def reset(self) -> None:
        """Reset the simulation to its initial state."""
        if self.sim is None:
            return

        try:
            # Reset the Crazyflow simulation
            self.sim.reset()

            # Reset every drone's desired-state command
            self.cmd.fill(0)

            # Restore the default desired altitude for every drone
            self.cmd[..., 2] = 0.5

            # Restore the identity quaternion for every drone
            self.cmd[..., 9:13] = Rot.from_euler("z", 0).as_quat()

            # Reset the worker's desired-state variables
            self.x = 0.0
            self.y = 0.0
            self.z = 0.5
            self.yaw = 0.0

            self.frame = 0

            self.status_changed.emit("Simulation reset.")

        except Exception as error:
            self.handle_error(
                f"Simulation reset failed: {error}"
            )

    @Slot()
    def pause(self) -> None:
        """Pause periodic simulation updates."""
        if self.timer is not None and self.running:
            self.timer.stop()
            self.running = False

            self.status_changed.emit("Simulation paused.")

    @Slot()
    def resume(self) -> None:
        """Resume periodic simulation updates."""
        if self.sim is None or self.timer is None:
            return

        if not self.running:
            self.running = True
            self.timer.start(10)

            self.status_changed.emit("Simulation running.")

    @Slot()
    def shutdown(self) -> None:
        """Stop updates and release simulation resources."""
        if self.finished_emitted:
            return

        self.running = False

        self.cleanup_resources()

        self.status_changed.emit("Simulation stopped.")

        self.emit_finished()

    
    def cleanup_resources(self) -> None:
        """Stop the timer and release Crazyflow resources."""
        self.running = False
        # Stop and release the timer.
        if self.timer is not None:
            try:
                self.timer.stop()

            except Exception as error:
                self.error_occurred.emit(
                    f"Timer cleanup failed: {error}"
                )

            finally:
                self.timer = None

        if self.viewer_monitor_timer is not None:
            try:
                self.viewer_monitor_timer.stop()
            except Exception as error:
                self.error_occurred.emit(
                    f"Viewer monitor cleanup failed: {error}"
                )
            finally:
                self.viewer_monitor_timer = None

        # Attempt to close the Crazyflow simulation independently.
        if self.sim is not None:
            try:
                self.sim.close()

            except Exception as error:
                self.error_occurred.emit(
                    f"Simulation cleanup failed: {error}"
                )

            finally:
                self.sim = None

        # Clear remaining references regardless of cleanup outcome.
        self.viewer_window = None
        self.cmd = None
        self.environment_loader = None

    # --------------------------------------------------------------
    # Error Handling
    # --------------------------------------------------------------
    def handle_error(self, message: str) -> None:
        """Stop the simulation after an execution error."""
        if self.finished_emitted:
            return

        self.running = False

        self.cleanup_resources()

        self.status_changed.emit(
            "Simulation stopped due to an error."
        )

        # Emit the error last so it remains visible in the dashboard.
        self.error_occurred.emit(message)

        self.emit_finished()

    # --------------------------------------------------------------
    # Finished
    # --------------------------------------------------------------
    def emit_finished(self) -> None:
        """Emit the finished signal only once."""
        if not self.finished_emitted:
            self.finished_emitted = True
            self.finished.emit()