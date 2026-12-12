# ------------------------------------------------------------------
"""Simulation manager for the Crazyflow Simulation Application.

Coordinates the SimulationWorker and manages its dedicated QThread.

Responsible for:
- Creating and managing the worker thread
- Starting and stopping the simulation
- Forwarding desired-state commands
- Coordinating pause, resume, and reset requests
- Forwarding telemetry, status, and error signals
"""
# ------------------------------------------------------------------

from PySide6.QtCore import QObject, Qt, QThread, Signal, Slot
from settings.configuration import SimulationConfiguration
from simulation.simulation_worker import SimulationWorker


class SimulationManager(QObject):
    """Coordinates the simulation worker and its lifecycle."""

    # --------------------------------------------------------------
    # Signals
    # --------------------------------------------------------------
    # Requests sent to the worker.
    initialize_requested = Signal()
    select_target_requested = Signal(int, int)
    desired_state_requested = Signal(float, float, float, float)
    reset_requested = Signal()
    pause_requested = Signal()
    resume_requested = Signal()
    shutdown_requested_signal = Signal()

    # Information forwarded from the worker.
    target_state_updated = Signal(float, float, float, float)
    telemetry_updated = Signal(object, object)
    status_changed = Signal(str)
    error_occurred = Signal(str)
    simulation_finished = Signal()
    thread_finished = Signal()

    # Initialization
    def __init__(
            self,
            config: SimulationConfiguration | None = None,
        ) -> None:
        """Initialize the simulation manager."""
        super().__init__()

        self.config = config or SimulationConfiguration()

        self.thread = None
        self.worker = None

        # Track the shutdown lifecycle.
        self.shutdown_requested = False
        self.thread_finished_emitted = False

    # Simulation Startup
    
    def start_simulation(self) -> None:
        """Create the worker and start its dedicated thread."""
        if self.thread is not None or self.worker is not None:
            return

        self.shutdown_requested = False
        self.thread_finished_emitted = False

        thread = None
        worker = None

        # Create and configure objects before moving the worker.
        try:
            thread = QThread()
            worker = SimulationWorker(config=self.config)

            # Manager -> worker connections.
            self.initialize_requested.connect(
                worker.initialize,
                Qt.ConnectionType.QueuedConnection,
            )

            self.select_target_requested.connect(
                worker.select_target,
                Qt.ConnectionType.QueuedConnection,
            )

            self.desired_state_requested.connect(
                worker.set_desired_state,
                Qt.ConnectionType.QueuedConnection,
            )

            self.reset_requested.connect(
                worker.reset,
                Qt.ConnectionType.QueuedConnection,
            )

            self.pause_requested.connect(
                worker.pause,
                Qt.ConnectionType.QueuedConnection,
            )

            self.resume_requested.connect(
                worker.resume,
                Qt.ConnectionType.QueuedConnection,
            )

            self.shutdown_requested_signal.connect(
                worker.shutdown,
                Qt.ConnectionType.QueuedConnection,
            )

            # Worker -> manager connections.
            worker.target_state_updated.connect(self.target_state_updated)
            worker.telemetry_updated.connect(self.telemetry_updated)
            worker.status_changed.connect(self.status_changed)
            worker.error_occurred.connect(self.error_occurred)
            worker.finished.connect(self.simulation_finished)

            # Worker lifecycle connections.
            worker.finished.connect(thread.quit)
            worker.finished.connect(worker.deleteLater)

            # Thread lifecycle connections.
            thread.finished.connect(
                self.on_thread_finished,
                Qt.ConnectionType.QueuedConnection,
            )
            thread.finished.connect(thread.deleteLater)

        except Exception as error:
            self.error_occurred.emit(
                f"Failed to prepare simulation thread: {error}"
            )

            if worker is not None:
                worker.deleteLater()

            if thread is not None:
                thread.deleteLater()

            return

        # Retain references before starting the thread.
        self.thread = thread
        self.worker = worker

        # Start the thread before moving the worker into it.
        try:
            thread.start()

        except Exception as error:
            self.error_occurred.emit(
                f"Failed to start simulation thread: {error}"
            )

            worker.deleteLater()
            self.worker = None

            if thread.isRunning():
                self.shutdown_requested = True
                thread.quit()
            else:
                self.thread = None
                thread.deleteLater()

            return

        # Move the worker into the running thread.
        try:
            moved = worker.moveToThread(thread)

        except Exception as error:
            moved = False
            self.error_occurred.emit(
                f"Failed to move simulation worker: {error}"
            )

        if not moved:
            if worker.thread() == thread:
                self.shutdown_requested = True
                self.shutdown_requested_signal.emit()
            else:
                worker.deleteLater()
                self.worker = None

                self.error_occurred.emit(
                    "Simulation worker could not be moved "
                    "into its thread."
                )

                self.shutdown_requested = True
                thread.quit()

            return

        # Queue initialization in the worker thread.
        self.initialize_requested.emit()


    # --------------------------------------------------------------
    # Simulation Updates/Variable Manipulation - Worker Communicate
    # --------------------------------------------------------------
    def select_target(
            self,
            world_id: int,
            drone_id: int,
    ) -> None:
        """Forward the selected world and drone to the worker."""
        if self.worker is None or self.shutdown_requested:
            return

        self.select_target_requested.emit(
            world_id,
            drone_id,
        )

    def set_desired_state(
        self,
        x: float,
        y: float,
        z: float,
        yaw: float,
    ) -> None:
        """Forward desired-state commands to the worker."""
        if self.worker is None or self.shutdown_requested:
            return

        self.desired_state_requested.emit(
            x, y, z, yaw
        )

    # --------------------------------------------------------------
    # Simulation Controls
    # --------------------------------------------------------------
    def reset_simulation(self) -> None:
        """Request a simulation reset."""
        if self.worker is not None and not self.shutdown_requested:
            self.reset_requested.emit()

    def pause_simulation(self) -> None:
        """Request a simulation pause."""
        if self.worker is not None and not self.shutdown_requested:
            self.pause_requested.emit()

    def resume_simulation(self) -> None:
        """Request simulation resumption."""
        if self.worker is not None and not self.shutdown_requested:
            self.resume_requested.emit()

    # --------------------------------------------------------------
    # Simulation Shutdown
    # --------------------------------------------------------------
    
    def stop_simulation(self) -> None:
        """Request worker shutdown and wait for thread termination asynchonrously."""
        if self.thread_finished_emitted:
            return

        # Nothing was created, or everything has already been cleaned up.
        if self.worker is None and self.thread is None:
            self.shutdown_requested = False
            self.thread_finished_emitted = True
            self.thread_finished.emit()
            return

        # A thread may exist without a worker during startup recovery.
        if self.worker is None and self.thread is not None:
            if not self.shutdown_requested:
                self.shutdown_requested = True
                self.thread.quit()
            return

        # A worker without its associated thread is inconsistent.
        if self.worker is not None and self.thread is None:
            self.error_occurred.emit(
                "Inconsistent simulation manager state during shutdown."
            )
            return

        if self.shutdown_requested:
            return

        self.shutdown_requested = True
        self.shutdown_requested_signal.emit()


    # --------------------------------------------------------------
    # Thread Management
    # --------------------------------------------------------------
    @Slot()
    def on_thread_finished(self) -> None:
        """Handle confirmed termination of the worker thread."""
        self.worker = None
        self.thread = None

        self.shutdown_requested = False

        # Notify listeners that the thread has actually terminated.
        if not self.thread_finished_emitted:
            self.thread_finished_emitted = True
            self.thread_finished.emit()