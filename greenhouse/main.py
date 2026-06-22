from maspy import *

from greenhouse.environment import Greenhouse
from greenhouse.agents.coordinator import TaskCoordinator
from greenhouse.agents.climate import ClimateActuator
from greenhouse.agents.irrigation import IrrigationActuator


def main():
    Admin(file_log=True)

    env = Greenhouse("Estufa")
    channel = Channel("Greenhouse")

    coordinator = TaskCoordinator("Coord")
    climate_agents = [
        ClimateActuator("Climate", energy_budget=50, base_cost=10),
        ClimateActuator("Climate", energy_budget=80, base_cost=14),
    ]
    irrigation_agents = [
        IrrigationActuator("Irrigation", water_reserve=100, base_cost=8),
        IrrigationActuator("Irrigation", water_reserve=60, base_cost=12),
    ]

    Admin().connect_to(coordinator, [env, channel])
    Admin().connect_to(climate_agents + irrigation_agents, [env, channel])
    Admin().start_system()


if __name__ == "__main__":
    main()
