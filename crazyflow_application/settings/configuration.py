# ------------------------------------------------------------------
"""Simulation configuration for the Crazyflow Simulation Application.

Stores and validates the settings used to initialize a simulation.
"""
# ------------------------------------------------------------------

from dataclasses import dataclass


@dataclass
class SimulationConfiguration:
    """Stores the settings required to initialize a Crazyflow simulation.
    
    Attributes:
        freq: Simulation frequency in Hz
        device: Computation device used by Crazyflow
        num_worlds: Number of simulation worlds
        num_drones: Number of drones per world
    """

    freq: int = 500
    device: str = "gpu"
    num_worlds: int = 1
    num_drones: int = 1

    def __post_init__(self) -> None:
        """Validate the simulation configuration."""
        if type(self.num_worlds) is not int or self.num_worlds not in (1,2):
            raise ValueError(
                "Number of worlds must be either 1 or 2"
            )
        if type(self.num_drones) is not int or self.num_drones not in (1,2):
            raise ValueError(
                "Number of drones per world must be either 1 or 2"
            )
        if type(self.freq) is not int or self.freq <= 0:
            raise ValueError(
                "Simulation frequency must be a positive integer"
            )
        if not isinstance(self.device, str) or not self.device.strip():
            raise ValueError(
                "Simulation device must be a non-empty string"
            )