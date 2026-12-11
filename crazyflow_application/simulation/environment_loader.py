# ------------------------------------------------------------------
"""Environment loader for the Crazyflow Simulation Application.

Responsible for initializing and preparing a Crazyflow simulation.
The initial implementation creates one world containing one drone,
using the direct Crazyflow Sim interface.
"""
# ------------------------------------------------------------------
from crazyflow.control import Control
from crazyflow.sim import Sim


class EnvironmentLoader:
    """Initializes Crazyflow simulation instances.

    The initial implementation uses the direct Sim interface rather
    than Gymnasium. It creates one simulation world and one drone.
    """

    def __init__(
        self,
        freq: int = 500,
        device: str = "gpu",
    ) -> None:
        """Configure the simulation.

        Args:
            freq: Simulation frequency in Hz.
            device: Computation device used by Crazyflow.
        """
        self.freq = freq
        self.device = device

    def create_simulation(self) -> Sim:
        """Create and initialize a Crazyflow simulation.

        Returns:
            Sim: Initialized Crazyflow simulation instance.

        Raises:
            RuntimeError: If simulation initialization fails.
        """
        sim = None

        try:
            # Initialize Crazyflow simulation.
            sim = Sim(
                n_worlds=1,
                n_drones=1,
                freq=self.freq,
                control=Control.state,
                device=self.device,
            )

            # Reset simulation to its initial state.
            sim.reset()

            return sim

        except Exception as error:

            # Clean up if initialization failed after Sim creation.
            if sim is not None:
                try:
                    sim.close()
                except Exception:
                    pass

            raise RuntimeError(
                f"Failed to initialize Crazyflow simulation: {error}"
            ) from error
