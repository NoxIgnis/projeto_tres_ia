from maspy import *

from greenhouse.environment import ZONE_PENALTY

CLIMATE_CAPABILITIES = ("cool_zone", "heat_zone")
CHANNEL = "Greenhouse"
COORDINATOR = "Coord"


class ClimateActuator(Agent):
    def __init__(self, agent_name: str = "Climate", energy_budget: int = 50, base_cost: int = 10):
        super().__init__(agent_name, show_exec=False, show_cycle=False)
        self.energy_budget = energy_budget
        self.base_cost = base_cost
        self.capabilities = CLIMATE_CAPABILITIES
        self.last_cost = 0

    def _compute_cost(self, zone: str, task_type: str) -> int:
        penalty = ZONE_PENALTY.get(zone, 5)
        modifier = 1 if task_type == "cool_zone" else 2
        return self.base_cost + penalty * modifier

    @pl(gain, Goal("cfp", (Any, Any, Any)))
    def evaluate_cfp(self, src, cfp_data):
        task_id, zone, task_type = cfp_data
        if task_type not in self.capabilities:
            self.print(f"Recusando CFP {task_id}: {task_type} fora das capacidades")
            self.send(COORDINATOR, tell, Belief("refuse_cfp", task_id), CHANNEL)
            return

        cost = self._compute_cost(zone, task_type)
        if cost > self.energy_budget:
            self.print(f"Recusando CFP {task_id}: custo {cost} > orcamento {self.energy_budget}")
            self.send(COORDINATOR, tell, Belief("refuse_cfp", task_id), CHANNEL)
            return

        eta = 5
        self.last_cost = cost
        self.print(f"Proposta para CFP {task_id}: {task_type} em {zone}, custo={cost}, eta={eta}min")
        self.send(COORDINATOR, achieve, Goal("submit_proposal", (task_id, cost, eta)), CHANNEL)

    @pl(gain, Belief("award_contract", (Any, Any, Any)))
    def execute_contract(self, src, contract_data):
        task_id, zone, task_type = contract_data
        self.print(f"Contrato {task_id} adjudicado: executando {task_type} em {zone}")
        if task_type == "cool_zone":
            self.cool_zone(zone)
        elif task_type == "heat_zone":
            self.heat_zone(zone)
        self.energy_budget -= self.last_cost
        self.send(COORDINATOR, tell, Belief("task_completed", task_id), CHANNEL)

    @pl(gain, Belief("reject_proposal", Any))
    def proposal_rejected(self, src, task_id):
        self.print(f"Proposta recusada para tarefa {task_id} por {src}")

    @pl(gain, Belief("system_shutdown"))
    def shutdown(self, src):
        self.print("Encerrando operacao")
        self.stop_cycle()

    def on_idle(self):
        if self.idle_counter >= 800:
            self.stop_cycle()
