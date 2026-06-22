# Análise do Código — SMA de Estufa Inteligente (Contract-Net + MASPy)

Documento técnico para apresentação do sistema multiagente autônomo de controle ambiental de uma estufa simulada. O texto percorre o código passo a passo, do bootstrap até o encerramento autônomo, com trechos comentados e tabelas de referência.

---

## 1. Introdução e visão geral

### 1.1 Propósito

Este projeto implementa um **Sistema Multiagente (SMA)** que monitora três zonas de uma estufa (`Z1`, `Z2`, `Z3`), detecta condições ambientais fora dos limites aceitáveis e corrige essas condições **sem intervenção humana**. A delegação de tarefas segue o protocolo **Contract-Net** (Smith, 1980): um coordenador publica pedidos de proposta (CFP), atuadores competem pelo contrato e o vencedor executa a ação no ambiente.

### 1.2 Stack tecnológica

| Componente | Detalhe |
|------------|---------|
| Linguagem | Python 3.12+ |
| Framework | [MASPy](https://github.com/laca-is/MASPY) (`maspy-ml >= 0.6.4`) |
| Paradigma | BDI (Beliefs, Desires, Intentions) |
| Protocolo | Contract-Net sobre canal de mensagens |

### 1.3 Cenário inicial

A estufa inicia com condições **degradadas** em todas as zonas. A função `needed_task` do ambiente traduz leituras em tipos de tarefa:

| Zona | Temperatura | Umidade solo | Condição violada | Tarefa gerada |
|------|-------------|--------------|------------------|---------------|
| Z1 | 35°C | 50% | temp > 28°C (`TEMP_MAX`) | `cool_zone` |
| Z2 | 24°C | 15% | solo < 40% (`SOIL_MOISTURE_MIN`) | `irrigate_zone` |
| Z3 | 12°C | 45% | temp < 18°C (`TEMP_MIN`) | `heat_zone` |

A umidade do ar é registrada nos percepts, mas **não entra** nas regras de anomalia atuais.

### 1.4 Mapa de arquivos

| Arquivo | Responsabilidade |
|---------|------------------|
| `greenhouse/main.py` | Bootstrap: Admin, ambiente, canal, instanciação e conexão dos agentes |
| `greenhouse/environment.py` | Estado da estufa (percepts), detecção de anomalias e ações físicas |
| `greenhouse/agents/coordinator.py` | Initiator do Contract-Net: escaneia, publica CFP, adjudica, encerra |
| `greenhouse/agents/climate.py` | Participant: resfriar (`cool_zone`) e aquecer (`heat_zone`) |
| `greenhouse/agents/irrigation.py` | Participant: irrigar (`irrigate_zone`) |

### 1.5 Agentes em execução

| Tipo | Papel no Contract-Net | Instâncias |
|------|----------------------|------------|
| `TaskCoordinator` | Initiator | 1 (`Coord_1`) |
| `ClimateActuator` | Participant | 2 (`Climate_1`, `Climate_2`) |
| `IrrigationActuator` | Participant | 2 (`Irrigation_1`, `Irrigation_2`) |

O MASPy atribui sufixos numéricos (`_1`, `_2`) quando o mesmo `agent_name` base é reutilizado na instanciação.

---

## 2. Conceitos MASPy usados no projeto

Antes de entrar no fluxo de execução, estes termos aparecem repetidamente no código:

### 2.1 Admin

Classe singleton do MASPy que orquestra o sistema: ativa logging, conecta agentes ao ambiente e aos canais, e dispara `start_system()`.

```python
Admin(file_log=True)          # grava logs JSONL em logs/
Admin().connect_to(agent, [env, channel])
Admin().start_system()        # inicia ciclos BDI de todos os agentes
```

### 2.2 Environment (`Greenhouse`)

Representa o **estado compartilhado** da estufa. Cada zona é um `Percept` nomeado `zone_status` com tupla `(zone_id, temp, humidity, soil)`. Agentes conectados ao ambiente podem ler percepts e invocar ações (`cool_zone`, `heat_zone`, `irrigate_zone`) que alteram esse estado.

### 2.3 Channel (`Greenhouse`)

Barramento de **comunicação assíncrona** entre agentes. Mensagens usam três speech acts:

| Speech act | Semântica típica | Uso neste projeto |
|------------|------------------|-------------------|
| `tell` | Informar uma crença | Recusa, adjudicação, conclusão, shutdown |
| `achieve` | Solicitar cumprimento de um objetivo | CFP e envio de proposta |
| `broadcast` | Enviar a todos no canal | CFP e shutdown |

### 2.4 Agent e planos `@pl(gain, ...)`

Cada agente estende `Agent` e define **planos** decorados com `@pl(gain, ...)`. Quando o agente **ganha** um `Goal` ou `Belief` compatível com o gatilho do plano, o MASPy cria uma intenção e executa o método correspondente.

Exemplo no coordenador:

```python
@pl(gain, Goal("scan_zones"))
def scan_zones(self, src):
    ...
```

### 2.5 Goal vs Belief

| Tipo | Natureza | Exemplos no projeto |
|------|----------|---------------------|
| **Goal** | Intenção a cumprir | `scan_zones`, `cfp`, `submit_proposal` |
| **Belief** | Informação recebida | `refuse_cfp`, `award_contract`, `task_completed`, `system_shutdown` |

CFPs e propostas são Goals (pedidos de ação). Resultados da negociação e eventos de ciclo de vida são Beliefs (fatos comunicados).

---

## 3. Fase 0 — Bootstrap do sistema (`main.py`)

O ponto de entrada é `python -m greenhouse.main`. O arquivo `main.py` não contém lógica de negociação; apenas **monta** o sistema.

### 3.1 Sequência de inicialização

**Passo 1 — Ativar logging**

```python
Admin(file_log=True)
```

Cria arquivos `logs/main_N.log.jsonl` com eventos detalhados de cada ciclo BDI.

**Passo 2 — Criar ambiente e canal**

```python
env = Greenhouse("Estufa")
channel = Channel("Greenhouse")
```

`Greenhouse.__init__` popula três percepts `zone_status` com os valores de `INITIAL_ZONES`.

**Passo 3 — Instanciar agentes com parâmetros distintos**

```python
coordinator = TaskCoordinator("Coord")
climate_agents = [
    ClimateActuator("Climate", energy_budget=50, base_cost=10),
    ClimateActuator("Climate", energy_budget=80, base_cost=14),
]
irrigation_agents = [
    IrrigationActuator("Irrigation", water_reserve=100, base_cost=8),
    IrrigationActuator("Irrigation", water_reserve=60, base_cost=12),
]
```

Parâmetros diferentes garantem **custos de proposta distintos**, permitindo que a adjudicação escolha um vencedor real.

**Passo 4 — Conectar agentes**

```python
Admin().connect_to(coordinator, [env, channel])
Admin().connect_to(climate_agents + irrigation_agents, [env, channel])
```

Todos os agentes compartilham o **mesmo** ambiente (para ler sensores e executar ações) e o **mesmo** canal (para Contract-Net).

**Passo 5 — Iniciar ciclos BDI**

```python
Admin().start_system()
```

O coordenador já possui `Goal("scan_zones")` adicionado no `__init__`. Esse goal dispara o primeiro plano assim que o sistema entra em execução.

### 3.2 Trecho completo do bootstrap

```9:27:greenhouse/main.py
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
```

---

## 4. Fase 1 — Ambiente simulado (`environment.py`)

O ambiente é a **fonte de verdade** sobre o estado das zonas. Agentes não mantêm cópia local das leituras; consultam percepts via métodos herdados do MASPy (`get_anomalies`, `cool_zone`, etc.).

### 4.1 Constantes e limites

```3:13:greenhouse/environment.py
TEMP_MIN = 18
TEMP_MAX = 28
SOIL_MOISTURE_MIN = 40

INITIAL_ZONES = {
    "Z1": {"temp": 35, "humidity": 60, "soil": 50},
    "Z2": {"temp": 24, "humidity": 55, "soil": 15},
    "Z3": {"temp": 12, "humidity": 50, "soil": 45},
}

ZONE_PENALTY = {"Z1": 2, "Z2": 5, "Z3": 3}
```

| Constante | Valor | Significado |
|-----------|-------|-------------|
| `TEMP_MIN` | 18°C | Abaixo disso → `heat_zone` |
| `TEMP_MAX` | 28°C | Acima disso → `cool_zone` |
| `SOIL_MOISTURE_MIN` | 40% | Abaixo disso → `irrigate_zone` |
| `ZONE_PENALTY` | por zona | Penalidade de custo para atuadores (não afeta detecção) |

### 4.2 Função `needed_task` — prioridade de regras

```16:23:greenhouse/environment.py
def needed_task(temp: float, soil: float) -> str | None:
    if temp > TEMP_MAX:
        return "cool_zone"
    if temp < TEMP_MIN:
        return "heat_zone"
    if soil < SOIL_MOISTURE_MIN:
        return "irrigate_zone"
    return None
```

A ordem dos `if` importa:

1. Temperatura alta tem **prioridade** sobre solo seco.
2. Temperatura baixa tem prioridade sobre solo seco.
3. Só verifica solo se a temperatura estiver na faixa aceitável.

Exemplo: Z1 com temp=35 e solo=50 gera `cool_zone`, nunca `irrigate_zone`.

### 4.3 Criação dos percepts

```26:38:greenhouse/environment.py
class Greenhouse(Environment):
    def __init__(self, env_name: str = "Estufa"):
        super().__init__(env_name)
        for zone_id, readings in INITIAL_ZONES.items():
            self.create(
                Percept(
                    "zone_status",
                    (zone_id, readings["temp"], readings["humidity"], readings["soil"]),
                    self.my_name,
                    False,
                )
            )
        self.print("Estufa inicializada com condicoes degradadas nas zonas Z1, Z2 e Z3")
```

Cada zona vira um percept independente identificado pela tupla completa de valores.

### 4.4 Detecção de anomalias

```43:54:greenhouse/environment.py
    def get_anomalies(self, agt: str) -> list[tuple[str, str]]:
        anomalies = []
        for zone_id in INITIAL_ZONES:
            percept = self._get_zone_percept(zone_id)
            if not percept:
                continue
            zone, temp, _humidity, soil = percept.values
            task_type = needed_task(temp, soil)
            if task_type:
                anomalies.append((zone, task_type))
                self.print(f"Anomalia em {zone}: temp={temp}, solo={soil} -> {task_type}")
        return anomalies
```

Retorna uma lista ordenada por iteração em `INITIAL_ZONES`: `[('Z1', 'cool_zone'), ('Z2', 'irrigate_zone'), ('Z3', 'heat_zone')]`. Essa ordem define a **fila de tarefas** do coordenador.

### 4.5 Ações físicas no ambiente

Cada ação lê o percept da zona, calcula novo valor e chama `self.change`:

| Método | Efeito | Limites |
|--------|--------|---------|
| `cool_zone` | temp − 10°C | mínimo `TEMP_MIN` (18°C) |
| `heat_zone` | temp + 10°C | máximo `TEMP_MAX` (28°C) |
| `irrigate_zone` | solo + 35% | máximo 100% |

Exemplo de resfriamento:

```56:64:greenhouse/environment.py
    def cool_zone(self, agt: str, zone: str) -> bool:
        percept = self._get_zone_percept(zone)
        if not percept:
            return False
        zone_id, temp, humidity, soil = percept.values
        new_temp = max(temp - 10, TEMP_MIN)
        self.change(percept, values=(zone_id, new_temp, humidity, soil))
        self.print(f"{agt} resfriou {zone}: {temp}C -> {new_temp}C")
        return True
```

Com temp inicial 35°C, uma única ação leva a 25°C (dentro da faixa 18–28°C).

---

## 5. Fase 2 — Coordenador (`coordinator.py`)

O `TaskCoordinator` é o **Initiator** do Contract-Net: detecta problemas, publica CFPs, recebe propostas, adjudica ao menor custo e avança a fila até encerrar o sistema.

### 5.1 Estado interno

| Atributo | Tipo | Função |
|----------|------|--------|
| `task_counter` | int | ID incremental de tarefas |
| `active_cfp` | tuple ou None | CFP em aberto `(task_id, zone, task_type)` |
| `proposals` | dict | Propostas por `task_id`: lista de `(agente, custo, eta)` |
| `tasks_queue` | list | Fila de `(zone, task_type)` pendente |
| `awaiting_evaluation` | bool | Aguardando propostas para adjudicar |
| `evaluation_idle` | int | Contador para timeout de adjudicação |
| `all_done` | bool | Evita shutdown duplicado |

No `__init__`, o coordenador registra `Goal("scan_zones")` e usa `read_all_mail=True` para processar todas as mensagens recebidas.

### 5.2 Plano inicial: escaneamento

```19:28:greenhouse/agents/coordinator.py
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
```

Fluxo: consulta ambiente → preenche fila → emite primeiro CFP (ou encerra se não houver anomalias).

### 5.3 Emissão de CFP

```30:43:greenhouse/agents/coordinator.py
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
```

Pontos importantes:

- Processa **uma tarefa por vez** (`pop(0)`).
- CFP vai em **broadcast** no canal `Greenhouse` como `Goal("cfp", ...)`.
- Participantes compatíveis respondem; os demais recusam.

### 5.4 Recepção de propostas

```84:92:greenhouse/agents/coordinator.py
    @pl(gain, Goal("submit_proposal", (Any, Any, Any)))
    def receive_proposal(self, src, proposal_data):
        task_id, cost, eta = proposal_data
        if not self.active_cfp or self.active_cfp[0] != task_id:
            return
        self.proposals[task_id].append((src, cost, eta))
        self.print(f"Proposta recebida de {src}: task={task_id}, custo={cost}, eta={eta}")
        if len(self.proposals[task_id]) >= 2:
            self._evaluate_proposals(task_id)
```

Adjudicação imediata quando há **2 ou mais propostas válidas**. Recusas (`refuse_cfp`) não entram na lista — por isso, para tarefas de clima, contam apenas `Climate_1` e `Climate_2`; irrigadores recusam em silêncio quanto à proposta.

Se só um participante puder propor, a adjudicação depende do **timeout** em `on_idle` (150 ciclos idle).

### 5.5 Adjudicação

```52:82:greenhouse/agents/coordinator.py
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
```

Critério de seleção: **menor custo** (`min` por `item[1]`). Empates resolveriam pelo primeiro da lista (não ocorre no cenário padrão).

### 5.6 Conclusão de tarefa e encerramento

```98:110:greenhouse/agents/coordinator.py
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
```

Quando a fila esgota, `_issue_cfp` chama `_shutdown_system`, que faz broadcast de `Belief("system_shutdown")`. O coordenador para após 300 ciclos idle pós-shutdown.

---

## 6. Fase 3 — Atuadores participantes

### 6.1 ClimateActuator (`climate.py`)

**Capacidades:** `cool_zone`, `heat_zone`

**Cálculo de custo:**

```18:21:greenhouse/agents/climate.py
    def _compute_cost(self, zone: str, task_type: str) -> int:
        penalty = ZONE_PENALTY.get(zone, 5)
        modifier = 1 if task_type == "cool_zone" else 2
        return self.base_cost + penalty * modifier
```

Aquecer (`heat_zone`) custa o dobro da penalidade de zona em relação a resfriar.

**Avaliação do CFP:**

```23:40:greenhouse/agents/climate.py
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
```

**Execução do contrato:**

```42:51:greenhouse/agents/climate.py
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
```

`self.cool_zone(zone)` e `self.heat_zone(zone)` são ações do ambiente invocadas via herança MASPy (agente conectado ao `Greenhouse`).

### 6.2 IrrigationActuator (`irrigation.py`)

**Capacidade:** apenas `irrigate_zone`

**Cálculo de custo:** `base_cost + ZONE_PENALTY[zone]` (sem modificador por tipo).

**ETA:** 8 minutos (clima usa 5 min).

**Execução:** chama `self.irrigate_zone(zone)`, debita `water_reserve` e notifica `task_completed`.

### 6.3 Tabela de instâncias e custos calculados

| Agente | Parâmetros | Fórmula (exemplo) | Custo em Z1 cool | Custo em Z2 irrigate | Custo em Z3 heat |
|--------|------------|-------------------|------------------|----------------------|------------------|
| Climate_1 | budget=50, base=10 | 10 + penalty × mod | 10+2×1 = **12** | recusa | 10+3×2 = **16** |
| Climate_2 | budget=80, base=14 | 14 + penalty × mod | 14+2×1 = **16** | recusa | 14+3×2 = **20** |
| Irrigation_1 | reserve=100, base=8 | 8 + penalty | recusa | 8+5 = **13** | recusa |
| Irrigation_2 | reserve=60, base=12 | 12 + penalty | recusa | 12+5 = **17** | recusa |

Penalidades: Z1=2, Z2=5, Z3=3.

### 6.4 Encerramento dos atuadores

Todos os atuadores possuem plano `@pl(gain, Belief("system_shutdown"))` que chama `stop_cycle()`. Também param após 800 ciclos idle como salvaguarda.

---

## 7. Fase 4 — Trace de execução completa

Sequência observada em `logs/main_11.log.jsonl`, alinhada à lógica do código.

### 7.1 Tarefa 1 — Z1 / `cool_zone`

| Passo | Quem | O que acontece |
|-------|------|----------------|
| 1 | Coord | `scan_zones` → fila `[('Z1','cool_zone'), ('Z2','irrigate_zone'), ('Z3','heat_zone')]` |
| 2 | Coord | CFP broadcast: `task_id=1`, zona=Z1, tipo=cool_zone |
| 3 | Climate_1 | Proposta: custo=12, eta=5min |
| 4 | Climate_2 | Proposta: custo=16, eta=5min |
| 5 | Irrigation_1/2 | Recusam: `cool_zone` fora das capacidades |
| 6 | Coord | Adjudicação: Climate_1 (menor custo=12) |
| 7 | Coord | Rejeição enviada a Climate_2 |
| 8 | Climate_1 | Executa `cool_zone` → ambiente: 35°C → 25°C |
| 9 | Climate_1 | `Belief("task_completed", 1)` → Coord |
| 10 | Coord | Próximo CFP |

### 7.2 Tarefa 2 — Z2 / `irrigate_zone`

| Passo | Quem | O que acontece |
|-------|------|----------------|
| 1 | Coord | CFP broadcast: `task_id=2`, zona=Z2, tipo=irrigate_zone |
| 2 | Irrigation_1 | Proposta: custo=13, eta=8min |
| 3 | Irrigation_2 | Proposta: custo=17, eta=8min |
| 4 | Climate_1/2 | Recusam: irrigação fora das capacidades |
| 5 | Coord | Adjudicação: Irrigation_1 (menor custo=13) |
| 6 | Irrigation_1 | Executa `irrigate_zone` → solo 15% → 50% |
| 7 | Irrigation_1 | `task_completed(2)` |

### 7.3 Tarefa 3 — Z3 / `heat_zone`

| Passo | Quem | O que acontece |
|-------|------|----------------|
| 1 | Coord | CFP broadcast: `task_id=3`, zona=Z3, tipo=heat_zone |
| 2 | Climate_1 | Proposta: custo=16, eta=5min |
| 3 | Climate_2 | Proposta: custo=20, eta=5min |
| 4 | Coord | Adjudicação: Climate_1 (menor custo=16) |
| 5 | Climate_1 | Executa `heat_zone` → 12°C → 22°C (22 > TEMP_MIN=18, zona normalizada) |
| 6 | Climate_1 | `task_completed(3)` |
| 7 | Coord | Fila vazia → `_shutdown_system()` |
| 8 | Coord | Broadcast `Belief("system_shutdown")` |
| 9 | Todos | Atuadores executam plano `shutdown` → `stop_cycle()` |

### 7.4 Estado final das zonas

| Zona | Antes | Depois |
|------|-------|--------|
| Z1 | 35°C, solo 50% | 25°C, solo 50% |
| Z2 | 24°C, solo 15% | 24°C, solo 50% |
| Z3 | 12°C, solo 45% | 22°C, solo 45% |

Todas as anomalias iniciais foram corrigidas com **uma ação por zona**.

---

## 8. Tabela de mensagens Contract-Net

| Fase | Remetente | Destino | Speech act | Conteúdo | Handler (destino) |
|------|-----------|---------|------------|----------|-------------------|
| CFP | Coord | broadcast | achieve | `Goal("cfp", (id, zone, type))` | `evaluate_cfp` (atuadores) |
| Proposta | Participant | Coord | achieve | `Goal("submit_proposal", (id, cost, eta))` | `receive_proposal` |
| Recusa | Participant | Coord | tell | `Belief("refuse_cfp", id)` | `receive_refuse` |
| Adjudicação | Coord | vencedor | tell | `Belief("award_contract", (id, zone, type))` | `execute_contract` |
| Rejeição | Coord | perdedores | tell | `Belief("reject_proposal", id)` | `proposal_rejected` |
| Conclusão | Participant | Coord | tell | `Belief("task_completed", id)` | `handle_task_completed` |
| Shutdown | Coord | broadcast | tell | `Belief("system_shutdown")` | `shutdown` |

Canal utilizado em todas as mensagens: `"Greenhouse"`.

---

## 9. Ciclo BDI — como o código "pensa"

A cada tick do MASPy, cada agente executa internamente:

1. **Percepção** — revisão de percepts do ambiente e mensagens na caixa de entrada.
2. **Deliberação** — eventos `gain` (novos Goals/Beliefs) disparam planos `@pl` aplicáveis.
3. **Execução** — corpo do plano: `send(...)`, chamadas ao ambiente, alteração de estado interno.
4. **Idle** — se nenhum plano está ativo, `on_idle()` roda (timeouts de adjudicação e parada).

Configuração de verbosidade nos agentes:

```python
super().__init__(agent_name, show_exec=False, show_cycle=False)
```

Isso reduz ruído no console; o detalhe completo fica nos logs JSONL (`logs/main_*.log.jsonl`), incluindo intenções, planos aplicáveis e mensagens trocadas.

---

## 10. Pontos de atenção para apresentação

### 10.1 Autonomia total

Após `Admin().start_system()`, nenhuma entrada humana é necessária. Detecção, negociação, execução e encerramento são conduzidos pelos agentes.

### 10.2 Concorrência controlada

Dois participantes do mesmo tipo respondem **simultaneamente** ao CFP, mas o coordenador processa **uma tarefa por vez**. A fila serializa Z1 → Z2 → Z3.

### 10.3 Limiar de duas propostas

A adjudicação imediata exige `len(proposals) >= 2`. No cenário padrão, sempre há dois atuadores do tipo correto. Se apenas um pudesse propor, o coordenador esperaria até `EVALUATION_IDLE_THRESHOLD` (150 ciclos idle).

### 10.4 Prioridade em `needed_task`

Temperatura prevalece sobre umidade do solo. Uma zona quente com solo seco geraria `cool_zone`, não irrigação.

### 10.5 Granularidade das ações

Cada ação altera temperatura em ±10°C ou solo em +35%. Cenários mais extremos poderiam exigir múltiplas rodadas; o demo atual normaliza tudo em uma passagem.

### 10.6 Orçamento pós-execução

`Climate_1` executa duas tarefas (cool em Z1, heat em Z3), debitando 12 + 16 = 28 de `energy_budget` (inicial 50 → restante 22). Isso não impede novas execuções nesta corrida, mas modela consumo de recursos.

---

## 11. Como reproduzir e validar

### 11.1 Instalação e execução

```bash
pip install -r requirements.txt
python -m greenhouse.main
```

### 11.2 Saída esperada no console (trecho)

```
Agent:Coord> Escaneando zonas da estufa...
Agent:Coord> Tarefas detectadas: [('Z1', 'cool_zone'), ('Z2', 'irrigate_zone'), ('Z3', 'heat_zone')]
Agent:Coord> CFP broadcast: task_id=1, zona=Z1, tipo=cool_zone
Agent:Climate_1> Proposta para CFP 1: cool_zone em Z1, custo=12, eta=5min
Agent:Climate_2> Proposta para CFP 1: cool_zone em Z1, custo=16, eta=5min
Agent:Coord> Adjudicacao: tarefa 1 -> Climate_1 (menor custo=12, ...)
Environment:Estufa> Climate_1 resfriou Z1: 35C -> 25C
...
Agent:Coord> Todas as tarefas concluidas. Encerrando sistema.
```

### 11.3 Logs detalhados

Com `Admin(file_log=True)`, cada execução gera um arquivo numerado em `logs/main_N.log.jsonl` com ciclos BDI, mensagens e estado dos percepts — útil para demonstrar o protocolo passo a passo durante a apresentação.

---

## 12. Referências

- [README.md](../README.md) — visão geral e critérios do projeto
- [MASPy — GitHub](https://github.com/laca-is/MASPY) — framework BDI utilizado
- Smith, R.G. (1980). *The Contract Net Protocol: High-Level Communication and Control in a Distributed Problem Solver* — protocolo de negociação implementado pelo coordenador

---

## Apêndice — Fluxo resumido em texto

1. `main()` instancia ambiente, canal e 5 agentes; conecta e inicia.
2. Coord ganha `Goal("scan_zones")` → chama `get_anomalies()` → monta fila.
3. Para cada tarefa na fila: CFP broadcast → propostas → adjudicação → execução no ambiente → `task_completed`.
4. Fila vazia → `system_shutdown` → todos param.

Este ciclo implementa Contract-Net completo sobre arquitetura BDI MASPy, com três tipos de agente, múltiplas instâncias concorrentes e encerramento autônomo.
