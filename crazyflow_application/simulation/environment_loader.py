# ------------------------------------------------------------------
"""Environment loader for the Crazyflow Simulation Application.

Responsible for initializing and preparing a Crazyflow simulation.
The initial implementation creates one world containing one drone,
using the direct Crazyflow Sim interface.
"""
# ------------------------------------------------------------------
from settings.configuration import SimulationConfiguration

from crazyflow.control import Control
from crazyflow.sim import Sim


class EnvironmentLoader:
    """Initializes Crazyflow simulation instances.

    The initial implementation uses the direct Sim interface rather
    than Gymnasium. It creates one simulation world and one drone.
    """

    def __init__(
        self,
        config: SimulationConfiguration | None = None,
    ) -> None:
        """Configure the simulation.

        Args:
            config: Settings used to initialize the simulation;
                    Defaults to the standard configuration
        """
        self.config = config or SimulationConfiguration()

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
                n_worlds = self.config.num_worlds,
                n_drones = self.config.num_drones,
                freq = self.config.freq,
                control = Control.state,
                device = self.config.device,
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
