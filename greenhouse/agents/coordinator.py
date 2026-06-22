from maspy import *

CHANNEL = "Greenhouse"
EVALUATION_IDLE_THRESHOLD = 150


class TaskCoordinator(Agent):
    def __init__(self, agent_name: str = "Coord"):
        super().__init__(agent_name, show_exec=False, show_cycle=False, read_all_mail=True)
        self.task_counter = 0
        self.active_cfp: tuple[int, str, str] | None = None
        self.proposals: dict[int, list[tuple[str, int, int]]] = {}
        self.tasks_queue: list[tuple[str, str]] = []
        self.awaiting_evaluation = False
        self.evaluation_idle = 0
        self.all_done = False
        self.add(Goal("scan_zones"))

    @pl(gain, Goal("scan_zones"))
    def scan_zones(self, src):
        self.print("Escaneando zonas da estufa...")
        self.tasks_queue = self.get_anomalies()
        if self.tasks_queue:
            self.print(f"Tarefas detectadas: {self.tasks_queue}")
            self._issue_cfp()
        else:
            self.print("Nenhuma anomalia detectada")
            self._shutdown_system()

    def _issue_cfp(self):
        if not self.tasks_queue:
            self._shutdown_system()
            return

        zone, task_type = self.tasks_queue.pop(0)
        self.task_counter += 1
        task_id = self.task_counter
        self.active_cfp = (task_id, zone, task_type)
        self.proposals[task_id] = []
        self.awaiting_evaluation = True
        self.evaluation_idle = 0
        self.print(f"CFP broadcast: task_id={task_id}, zona={zone}, tipo={task_type}")
        self.send(broadcast, achieve, Goal("cfp", (task_id, zone, task_type)), CHANNEL)

    def _shutdown_system(self):
        if self.all_done:
            return
        self.print("Todas as tarefas concluidas. Encerrando sistema.")
        self.send(broadcast, tell, Belief("system_shutdown"), CHANNEL)
        self.all_done = True

    def _evaluate_proposals(self, task_id: int):
        if not self.awaiting_evaluation:
            return

        proposals = self.proposals.get(task_id, [])
        if not proposals:
            self.print(f"Nenhuma proposta valida para tarefa {task_id}")
            self.awaiting_evaluation = False
            self.active_cfp = None
            self._issue_cfp()
            return

        winner_agent, cost, eta = min(proposals, key=lambda item: item[1])
        _, zone, task_type = self.active_cfp
        self.print(
            f"Adjudicacao: tarefa {task_id} -> {winner_agent} "
            f"(menor custo={cost}, eta={eta}min, tipo={task_type}, zona={zone})"
        )
        self.send(
            winner_agent,
            tell,
            Belief("award_contract", (task_id, zone, task_type)),
            CHANNEL,
        )
        for agent_name, proposal_cost, _ in proposals:
            if agent_name != winner_agent:
                self.send(agent_name, tell, Belief("reject_proposal", task_id), CHANNEL)
                self.print(f"Rejeicao enviada a {agent_name} (custo={proposal_cost})")

        self.awaiting_evaluation = False
        self.active_cfp = None

    @pl(gain, Goal("submit_proposal", (Any, Any, Any)))
    def receive_proposal(self, src, proposal_data):
        task_id, cost, eta = proposal_data
        if not self.active_cfp or self.active_cfp[0] != task_id:
            return
        self.proposals[task_id].append((src, cost, eta))
        self.print(f"Proposta recebida de {src}: task={task_id}, custo={cost}, eta={eta}")
        if len(self.proposals[task_id]) >= 2:
            self._evaluate_proposals(task_id)

    @pl(gain, Belief("refuse_cfp", Any))
    def receive_refuse(self, src, task_id):
        self.print(f"Recusa de {src} para tarefa {task_id}")

    @pl(gain, Belief("task_completed", Any))
    def handle_task_completed(self, src, task_id):
        self.print(f"Tarefa {task_id} concluida por {src}")
        self._issue_cfp()

    def on_idle(self):
        if self.awaiting_evaluation and self.active_cfp:
            self.evaluation_idle += 1
            if self.evaluation_idle >= EVALUATION_IDLE_THRESHOLD:
                self._evaluate_proposals(self.active_cfp[0])

        if self.all_done and self.idle_counter >= 300:
            self.stop_cycle()
