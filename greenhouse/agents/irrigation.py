from maspy import *

from greenhouse.environment import ZONE_PENALTY

IRRIGATION_CAPABILITIES = ("irrigate_zone",)
CHANNEL = "Greenhouse"
COORDINATOR = "Coord"


class IrrigationActuator(Agent):
    def __init__(self, agent_name: str = "Irrigation", water_reserve: int = 100, base_cost: int = 8):
        super().__init__(agent_name, show_exec=False, show_cycle=False)
        self.water_reserve = water_reserve
        self.base_cost = base_cost
        self.capabilities = IRRIGATION_CAPABILITIES
        self.last_cost = 0

    def _compute_cost(self, zone: str) -> int:
        return self.base_cost + ZONE_PENALTY.get(zone, 5)

    @pl(gain, Goal("cfp", (Any, Any, Any)))
    def evaluate_cfp(self, src, cfp_data):
        task_id, zone, task_type = cfp_data
        if task_type not in self.capabilities:
            self.print(f"Recusando CFP {task_id}: {task_type} fora das capacidades")
            self.send(COORDINATOR, tell, Belief("refuse_cfp", task_id), CHANNEL)
            return

        cost = self._compute_cost(zone)
        if cost > self.water_reserve:
            self.print(f"Recusando CFP {task_id}: custo {cost} > reserva {self.water_reserve}")
            self.send(COORDINATOR, tell, Belief("refuse_cfp", task_id), CHANNEL)
            return

        eta = 8
        self.last_cost = cost
        self.print(f"Proposta para CFP {task_id}: irrigacao em {zone}, custo={cost}, eta={eta}min")
        self.send(COORDINATOR, achieve, Goal("submit_proposal", (task_id, cost, eta)), CHANNEL)

    @pl(gain, Belief("award_contract", (Any, Any, Any)))
    def execute_contract(self, src, contract_data):
        task_id, zone, task_type = contract_data
        self.print(f"Contrato {task_id} adjudicado: irrigando {zone}")
        self.irrigate_zone(zone)
        self.water_reserve -= self.last_cost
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
