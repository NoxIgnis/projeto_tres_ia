# Guia de Slides — SMA de Estufa Inteligente com Contract-Net

Documento de apoio para montar a apresentação manualmente (PowerPoint, Google Slides, Beamer, etc.).

**Fontes principais:**

- [`docs/relatorio-implementacao.md`](relatorio-implementacao.md) — implementação e resultados
- [`docs/analise-maspy.md`](analise-maspy.md) — framework MASPy e primitivas utilizadas

**Total de slides:** 12  
**Tempo sugerido:** 12–15 minutos (~1 min por slide)

---

## Como usar este guia

1. Leia cada seção `Slide N` na ordem.
2. Copie o **Texto** e as **Tabelas** diretamente para o slide.
3. Capture os **Prints sugeridos** antes de montar (veja o Apêndice no final).
4. Use os **Trechos de código** como screenshot ou snippet formatado no slide.
5. Consulte as **Notas do apresentador** para o que falar em voz alta.

**Dicas gerais de captura:**

- Terminal: use fonte monoespaçada, tema escuro, largura suficiente para não quebrar linhas.
- Código: abra o arquivo no IDE com numeração de linhas visível; recorte só o trecho indicado.
- Log JSONL: filtre com `grep` ou abra no editor e destaque linhas INFO relevantes.
- Mantenha consistência visual: mesma fonte e paleta em todos os slides.

---

## Slide 1 — Capa e resumo executivo

### Objetivo

Apresentar o projeto, destacar o **MASPy** como framework de implementação e resumir o resultado alcançado.

### Texto (copiar para o slide)

**Título principal:**

> SMA de Estufa Inteligente com Contract-Net

**Subtítulo:**

> Sistema Multiagente autônomo para controle ambiental de estufa simulada  
> Implementado com **MASPy** (paradigma BDI) · Python 3.12+ · Junho 2026

**Stack MASPy:**

- Pacote PyPI: **`maspy-ml >= 0.6.4`**
- Import unificado: `from maspy import *`
- Repositório: [github.com/laca-is/MASPY](https://github.com/laca-is/MASPY)
- MASPy fornece: motor BDI, ambiente simulado, canal de mensagens e orquestração (`Admin`)

**Bullets de resultado:**

- Monitora e corrige automaticamente condições degradadas em 3 zonas (Z1, Z2, Z3)
- Opera **sem intervenção humana**: detecta anomalias, negocia tarefas e encerra sozinho
- Contract-Net implementado **sobre** Goals/Beliefs e speech acts do MASPy
- 3 anomalias → 3 negociações → 3 ações · tempo simulado ~1,9 s
- ~350 linhas de Python · 5 agentes MASPy · 1 `Environment` · 1 `Channel`

### Tabelas

| Primitiva MASPy | Uso neste projeto |
|-----------------|-------------------|
| `Agent` + `@pl` | Coordenador e 4 atuadores |
| `Environment` + `Percept` | Classe `Greenhouse` (3 zonas) |
| `Channel` + speech acts | Negociação Contract-Net |
| `Admin` | Bootstrap, logging, threads |

### Trechos de código

**Arquivo:** `greenhouse/main.py` (linha 1) — ponto de entrada MASPy

```python
from maspy import *
```

### Prints sugeridos

| # | O que capturar | Onde | Obrigatório? |
|---|----------------|------|--------------|
| 1 | Página GitHub do MASPy | https://github.com/laca-is/MASPY | Sim |
| 2 | `from maspy import *` no topo de um agente | `greenhouse/agents/coordinator.py` linha 1 | Sim |
| 3 | Logo ou ícone Python (opcional) | Web ou ícone local | Não |

### Notas do apresentador

> "Este projeto não implementa o SMA do zero — usa o MASPy, um framework open source para sistemas multiagente em Python com paradigma BDI. Sobre essa base, implementamos o protocolo Contract-Net para delegar tarefas entre agentes autônomos."

---

## Slide 2 — Problema e motivação

### Objetivo

Explicar por que um SMA com negociação faz sentido para estufas, em contraste com um controlador central rígido.

### Texto (copiar para o slide)

**Título:** Problema e abordagem

**O problema:**

- Estufas agrícolas exigem monitoramento contínuo de:
  - Temperatura
  - Umidade do ar
  - Umidade do solo
- Múltiplos atuadores podem corrigir anomalias, mas a decisão de **quem executa qual tarefa** depende de capacidade, custo e disponibilidade de recursos.

**A abordagem adotada:**

- Modelar a estufa como um **ecossistema de agentes autônomos**
- Implementar com **MASPy** — framework BDI que fornece agentes, ambiente, canal e orquestração prontos
- Delegar tarefas via **protocolo Contract-Net** (Smith, 1980), mapeado para Goals/Beliefs do MASPy
- Em vez de um controlador centralizado rígido, os atuadores **competem** com propostas de custo

**Frase de contraste (destaque visual):**

> Controlador central → decisão fixa  
> MASPy + Contract-Net → agentes autônomos que negociam por custo e capacidade

### Tabelas

Nenhuma neste slide.

### Trechos de código

Nenhum neste slide.

### Prints sugeridos

Nenhum — slide conceitual com bullets e frase de contraste.

### Notas do apresentador

> "Em uma estufa real, você pode ter vários sistemas de climatização e irrigação. Não basta saber o que precisa ser feito — é preciso decidir qual equipamento faz. Escolhemos o MASPy porque ele já implementa o ciclo BDI e a comunicação entre agentes — nosso trabalho foi modelar o domínio e o Contract-Net em cima dele."

---

## Slide 3 — Cenário inicial degradado

### Objetivo

Mostrar as condições iniciais da estufa, os limites de referência e como cada anomalia gera uma tarefa.

### Texto (copiar para o slide)

**Título:** Cenário inicial — condições degradadas

A estufa inicia com problemas em **todas as três zonas**. O coordenador detecta anomalias comparando leituras com limites configurados.

**Limites de referência:**

- `TEMP_MIN = 18°C` — temperatura mínima aceitável
- `TEMP_MAX = 28°C` — temperatura máxima aceitável
- `SOIL_MOISTURE_MIN = 40%` — umidade mínima do solo

**Regra de prioridade:** a função `needed_task(temp, soil)` verifica temperatura **antes** de solo.

### Tabelas

| Zona | Temperatura | Umidade do ar | Umidade do solo | Anomalia detectada | Tarefa delegada |
|------|-------------|---------------|-----------------|--------------------|-----------------|
| Z1   | 35°C        | 60%           | 50%             | Temp acima do limite (28°C) | `cool_zone` |
| Z2   | 24°C        | 55%           | 15%             | Solo abaixo do mínimo (40%) | `irrigate_zone` |
| Z3   | 12°C        | 50%           | 45%             | Temp abaixo do limite (18°C) | `heat_zone` |

### Trechos de código

**Arquivo:** `greenhouse/environment.py` (linhas 3–23)

```python
TEMP_MIN = 18
TEMP_MAX = 28
SOIL_MOISTURE_MIN = 40

INITIAL_ZONES = {
    "Z1": {"temp": 35, "humidity": 60, "soil": 50},
    "Z2": {"temp": 24, "humidity": 55, "soil": 15},
    "Z3": {"temp": 12, "humidity": 50, "soil": 45},
}

def needed_task(temp: float, soil: float) -> str | None:
    if temp > TEMP_MAX:
        return "cool_zone"
    if temp < TEMP_MIN:
        return "heat_zone"
    if soil < SOIL_MOISTURE_MIN:
        return "irrigate_zone"
    return None
```

### Prints sugeridos

| # | O que capturar | Onde | Obrigatório? |
|---|----------------|------|--------------|
| 1 | Screenshot do código acima com numeração de linhas | `greenhouse/environment.py` | Sim |
| 2 | Saída das 3 linhas de anomalia no terminal | Após `python -m greenhouse.main` | Sim |

**Linhas esperadas no terminal:**

```
Environment:Estufa> Anomalia em Z1: temp=35, solo=50 -> cool_zone
Environment:Estufa> Anomalia em Z2: temp=24, solo=15 -> irrigate_zone
Environment:Estufa> Anomalia em Z3: temp=12, solo=45 -> heat_zone
```

### Notas do apresentador

> "Z1 está quente demais, Z2 tem solo seco, Z3 está fria demais. Note que Z2 tem temperatura OK, mas o solo está em 15% — abaixo do mínimo de 40%. A prioridade de temperatura significa que, se uma zona tivesse os dois problemas, a temperatura seria corrigida primeiro."

---

## Slide 4 — Arquitetura MASPy e domínio da estufa

### Objetivo

Mostrar os **cinco pilares do MASPy** usados no projeto e como o domínio da estufa se encaixa neles.

### Texto (copiar para o slide)

**Título:** Arquitetura — MASPy + estufa inteligente

O MASPy organiza o SMA em **cinco componentes**. Neste projeto, cada um tem um papel concreto:

| Componente MASPy | Papel no framework | Neste projeto |
|------------------|-------------------|---------------|
| **`Admin`** | Singleton: logging, registro, conexões, `start_system()` | Bootstrap em `main.py`; gera logs em `logs/` |
| **`Environment`** | Estado compartilhado via `Percept` | Classe `Greenhouse` — 3 zonas Z1, Z2, Z3 |
| **`Channel`** | Barramento assíncrono (speech acts FIPA) | `Channel("Greenhouse")` — Contract-Net |
| **`Agent`** | Ciclo BDI em thread própria | 1 coordenador + 4 atuadores |
| **`Belief` / `Goal`** | Payload tipado de mensagens | Conteúdo de CFP, propostas, adjudicações |

**Fluxo MASPy ao iniciar:**

```
Admin.start_system()
  → 1 thread por agente (Coord_1, Climate_1, Climate_2, Irrigation_1, Irrigation_2)
  → loop BDI: percepts → mail → eventos gain → planos @pl → on_idle()
  → Admin.running_agents() == False → stop_system()
```

**Diagrama domínio + comunicação (recriar como caixas no slide):**

```
[TaskCoordinator] <-- tell / achieve / broadcast --> [Channel: Greenhouse]
        |                                                      |
        v                                                      v
[Greenhouse extends Environment]    [Climate_1, Climate_2, Irrigation_1, Irrigation_2]
```

### Tabelas

Ver tabela dos cinco pilares MASPy acima.

### Trechos de código

**Arquivo:** `greenhouse/main.py` (linhas 1–27) — bootstrap completo MASPy

```python
from maspy import *

from greenhouse.environment import Greenhouse
# ...

def main():
    Admin(file_log=True)

    env = Greenhouse("Estufa")
    channel = Channel("Greenhouse")

    coordinator = TaskCoordinator("Coord")
    # ... instancia atuadores ...

    Admin().connect_to(coordinator, [env, channel])
    Admin().connect_to(climate_agents + irrigation_agents, [env, channel])
    Admin().start_system()
```

**Arquivo:** `greenhouse/environment.py` (linha 26) — Environment customizado

```python
class Greenhouse(Environment):
```

### Prints sugeridos

| # | O que capturar | Onde | Obrigatório? |
|---|----------------|------|--------------|
| 1 | Diagrama MASPy (5 pilares + domínio) | Recriar no slide a partir das tabelas acima | Sim |
| 2 | Bootstrap com `Admin`, `Environment`, `Channel` | `greenhouse/main.py` linhas 1–27 | Sim |
| 3 | `class Greenhouse(Environment)` | `greenhouse/environment.py` linha 26 | Opcional |

### Notas do apresentador

> "O MASPy não é só a biblioteca de agentes — o Admin orquestra threads, o Environment guarda os sensores, o Channel carrega as mensagens do Contract-Net. Nosso código de domínio estende essas classes, não reinventa o SMA."

---

## Slide 5 — Agentes e instâncias

### Objetivo

Detalhar os tipos de agente, suas instâncias e por que perfis diferentes geram competição real.

### Texto (copiar para o slide)

**Título:** Agentes e instâncias

**Total:** 5 agentes ativos (1 coordenador + 4 atuadores)

**Destaque MASPy — nomenclatura em runtime:**

O MASPy atribui sufixos numéricos quando há múltiplas instâncias com o mesmo `agent_name`:

| Classe | `agent_name` passado | Nome efetivo em runtime |
|--------|---------------------|-------------------------|
| `TaskCoordinator` | `"Coord"` | `Coord_1` |
| `ClimateActuator` | `"Climate"` | `Climate_1`, `Climate_2` |
| `IrrigationActuator` | `"Irrigation"` | `Irrigation_1`, `Irrigation_2` |

Mensagens a `"Coord"` (constante `COORDINATOR`) são roteadas para `Coord_1` pelo `Channel`.

**Destaque domínio:** instâncias do mesmo tipo têm parâmetros distintos → **competição real** na negociação.

**Bootstrap MASPy (5 passos):**

1. `Admin(file_log=True)` — ativa logging JSONL em `logs/`
2. Cria `Greenhouse` (`Environment`) e `Channel("Greenhouse")`
3. Instancia agentes — registro automático via `Agent.__init__` → `Admin().add_agents()`
4. `Admin().connect_to(...)` — liga agentes ao ambiente e ao canal
5. `Admin().start_system()` — dispara uma thread BDI por agente

### Tabelas

| Tipo de agente | Papel | Instâncias | Parâmetros distintos |
|----------------|-------|------------|----------------------|
| `TaskCoordinator` | Initiator; monitora e adjudica | 1 (`Coord`) | — |
| `ClimateActuator` | Participant; resfriar/aquecer | 2 (`Climate_1`, `Climate_2`) | `energy_budget`: 50 / 80; `base_cost`: 10 / 14 |
| `IrrigationActuator` | Participant; irrigar | 2 (`Irrigation_1`, `Irrigation_2`) | `water_reserve`: 100 / 60; `base_cost`: 8 / 12 |

### Trechos de código

**Arquivo:** `greenhouse/main.py` (linhas 16–23) — perfis diferenciados

```python
climate_agents = [
    ClimateActuator("Climate", energy_budget=50, base_cost=10),
    ClimateActuator("Climate", energy_budget=80, base_cost=14),
]
irrigation_agents = [
    IrrigationActuator("Irrigation", water_reserve=100, base_cost=8),
    IrrigationActuator("Irrigation", water_reserve=60, base_cost=12),
]
```

**Arquivo:** `greenhouse/agents/climate.py` (linhas 10–14) — herda `Agent` do MASPy

```python
class ClimateActuator(Agent):
    def __init__(self, agent_name: str = "Climate", energy_budget: int = 50, base_cost: int = 10):
        super().__init__(agent_name, show_exec=False, show_cycle=False)
        self.energy_budget = energy_budget
        self.base_cost = base_cost
```

### Prints sugeridos

| # | O que capturar | Onde | Obrigatório? |
|---|----------------|------|--------------|
| 1 | Perfis dos 4 atuadores | `greenhouse/main.py` linhas 16–23 | Sim |
| 2 | `class ClimateActuator(Agent)` | `greenhouse/agents/climate.py` linhas 10–14 | Sim |
| 3 | Log com nomes `Coord_1`, `Climate_1` | `logs/main_11.log.jsonl` — linhas de conexão | Opcional |

### Notas do apresentador

> "Ao instanciar Agent, o MASPy registra automaticamente no Admin e cria sufixos _1, _2. Por isso vemos Climate_1 e Climate_2 nos logs, embora no código passemos só 'Climate'."

---

## Slide 6 — MASPy: paradigma BDI e primitivas

### Objetivo

Explicar o que é o MASPy, quais recursos o projeto utiliza e como o ciclo BDI se manifesta no código.

### Texto (copiar para o slide)

**Título:** Framework MASPy — BDI em Python

**O que é MASPy:**

- *Multi-Agent System Programming in Python* — framework open source (LACÁ et al.)
- Implementa paradigma **BDI** (*Belief-Desire-Intention*)
- Pacote PyPI: `maspy-ml` · import: `from maspy import *`
- Expõe: `Admin`, `Agent`, `Environment`, `Channel`, `Belief`, `Goal`, `Percept`, `@pl`, `tell`, `achieve`, `broadcast`, `Any`

**Recursos MASPy utilizados vs. não utilizados:**

| Recurso | Utilizado? |
|---------|------------|
| BDI (`Agent`, `@pl`, Goals, Beliefs) | Sim |
| Ambiente (`Environment`, `Percept`) | Sim |
| Comunicação (`Channel`, speech acts) | Sim |
| Orquestração (`Admin`, threads, logging) | Sim |
| Machine Learning (`maspy.learning`) | Não |
| Consultas (`askOne`, `askAll`) | Não |

**Convenção adotada neste projeto:**

- **Goals** + `achieve` → pedidos de ação (CFP, proposta)
- **Beliefs** + `tell` → fatos comunicados (adjudicação, recusa, conclusão, shutdown)

**Ciclo BDI do MASPy (por agente, por thread):**

1. Revisão de percepts do `Environment` conectado
2. Leitura da caixa de correio (`Channel` → evento `gain`)
3. Seleção de planos `@pl` aplicáveis → cria **intenção**
4. Execução do corpo do plano (`_run_plan`)
5. `on_idle()` se nenhum plano ativo (timeout de adjudicação, parada)
6. `stop_cycle()` ao receber `Belief("system_shutdown")`

**Ponto de partida autônomo:** coordenador chama `self.add(Goal("scan_zones"))` no construtor — ao `start_system()`, o plano dispara sozinho.

### Tabelas

**Beliefs / Goals / Plans no projeto:**

| Elemento BDI | Representação MASPy | Exemplos |
|--------------|---------------------|----------|
| **Beliefs** | `Belief(nome, valores)` + percepts | `zone_status`, `award_contract`, `task_completed` |
| **Goals** | `Goal(nome, valores)` | `scan_zones`, `cfp`, `submit_proposal` |
| **Plans** | `@pl(gain, Goal/Belief)` | `scan_zones()`, `evaluate_cfp()`, `execute_contract()` |

**Eventos MASPy:**

| Evento | Quando ocorre |
|--------|---------------|
| `gain` | Novo Goal/Belief (mensagem, percept, `self.add()`) |
| `success` | Plano concluiu com sucesso |
| `lose` | Goal/Belief removido |

**Speech acts FIPA (MASPy):**

| Act | Semântica | Uso no projeto |
|-----|-----------|----------------|
| `achieve` | Solicitar cumprimento de Goal | CFP broadcast, proposta |
| `tell` | Informar Belief | Adjudicação, recusa, conclusão, shutdown |
| `broadcast` | Enviar a todos no canal | CFP e encerramento |

### Trechos de código

**Plano BDI** — `greenhouse/agents/coordinator.py` (linhas 17–28)

```python
self.add(Goal("scan_zones"))

@pl(gain, Goal("scan_zones"))
def scan_zones(self, src):
    self.print("Escaneando zonas da estufa...")
    self.tasks_queue = self.get_anomalies()
    if self.tasks_queue:
        self._issue_cfp()
```

**Handler com tupla (padrão MASPy)** — `greenhouse/agents/climate.py` (linhas 23–25)

```python
@pl(gain, Goal("cfp", (Any, Any, Any)))
def evaluate_cfp(self, src, cfp_data):
    task_id, zone, task_type = cfp_data  # MASPy passa valores como tupla única
```

**Envio de mensagem** — `greenhouse/agents/coordinator.py` (linha 43)

```python
self.send(broadcast, achieve, Goal("cfp", (task_id, zone, task_type)), CHANNEL)
```

### Prints sugeridos

| # | O que capturar | Onde | Obrigatório? |
|---|----------------|------|--------------|
| 1 | `@pl(gain, Goal("scan_zones"))` + `self.add(Goal(...))` | `greenhouse/agents/coordinator.py` linhas 17–28 | Sim |
| 2 | `@pl(gain, Goal("cfp", (Any, Any, Any)))` | `greenhouse/agents/climate.py` linhas 23–25 | Sim |
| 3 | Log: `Executing Intention : gain:Goal scan_zones()` | `logs/main_11.log.jsonl` linha ~26 | Sim |
| 4 | Tabela recursos MASPy usados/não usados | Recriar no slide | Opcional |

### Notas do apresentador

> "O MASPy traduz mensagens em eventos gain que disparam planos. Goals pedem ação — por isso CFPs usam achieve. Beliefs informam fatos — adjudicação usa tell. O detalhe da tupla em cfp_data é importante: o framework passa os valores empacotados, não como argumentos separados."

---

## Slide 7 — Protocolo Contract-Net (5 fases)

### Objetivo

Explicar o fluxo completo do protocolo Contract-Net implementado, fase a fase.

### Texto (copiar para o slide)

**Título:** Contract-Net implementado com MASPy

Referência: Smith, R. G. (1980). *The Contract Net Protocol.*

O protocolo Contract-Net foi **mapeado para primitivas MASPy**: cada fase usa `Goal` ou `Belief` transportados por `achieve`/`tell` no `Channel("Greenhouse")`. Planos `@pl` em cada agente são os handlers de cada fase.

**As 5 fases:**

1. **CFP (Call For Proposals)** — Coordenador detecta anomalias e publica CFP em broadcast
2. **Propose / Refuse** — Participants avaliam capacidade e orçamento; enviam proposta ou recusa
3. **Award / Reject** — Coordenador adjudica ao agente de **menor custo**; rejeita os demais
4. **Execute** — Vencedor executa ação no ambiente e reporta `task_completed`
5. **Repetir / Shutdown** — Próxima CFP da fila; quando esgota, emite `system_shutdown`

**Critérios de adjudicação:**

- Disparo imediato ao receber **2 ou mais propostas** válidas
- Disparo por timeout após **150 ciclos idle** (`EVALUATION_IDLE_THRESHOLD`) se propostas chegarem lentamente
- Se nenhuma proposta válida: tarefa descartada, avança para próxima CFP

**Observação importante:** tarefas processadas **sequencialmente** — apenas 1 CFP ativa por vez.

### Tabelas

**Inventário de mensagens — payload MASPy e plano handler:**

| Fase | Remetente | Act | Conteúdo MASPy | Plano handler |
|------|-----------|-----|----------------|---------------|
| CFP | Coord | achieve (broadcast) | `Goal("cfp", (id, zone, type))` | `evaluate_cfp` |
| Proposta | Participant | achieve | `Goal("submit_proposal", (id, cost, eta))` | `receive_proposal` |
| Recusa | Participant | tell | `Belief("refuse_cfp", id)` | `receive_refuse` |
| Adjudicação | Coord | tell | `Belief("award_contract", (id, zone, type))` | `execute_contract` |
| Rejeição | Coord | tell | `Belief("reject_proposal", id)` | `proposal_rejected` |
| Conclusão | Participant | tell | `Belief("task_completed", id)` | `handle_task_completed` |
| Shutdown | Coord | tell (broadcast) | `Belief("system_shutdown")` | `shutdown` |

Canal em todas as mensagens: `"Greenhouse"`.

### Trechos de código

**Publicação de CFP** — `greenhouse/agents/coordinator.py` (linhas 30–43)

```python
def _issue_cfp(self):
    zone, task_type = self.tasks_queue.pop(0)
    self.task_counter += 1
    task_id = self.task_counter
    self.active_cfp = (task_id, zone, task_type)
    self.proposals[task_id] = []
    self.awaiting_evaluation = True
    self.print(f"CFP broadcast: task_id={task_id}, zona={zone}, tipo={task_type}")
    self.send(broadcast, achieve, Goal("cfp", (task_id, zone, task_type)), CHANNEL)
```

**Adjudicação** — `greenhouse/agents/coordinator.py` (linhas 64–78)

```python
winner_agent, cost, eta = min(proposals, key=lambda item: item[1])
self.send(winner_agent, tell, Belief("award_contract", (task_id, zone, task_type)), CHANNEL)
for agent_name, proposal_cost, _ in proposals:
    if agent_name != winner_agent:
        self.send(agent_name, tell, Belief("reject_proposal", task_id), CHANNEL)
```

### Prints sugeridos

| # | O que capturar | Onde | Obrigatório? |
|---|----------------|------|--------------|
| 1 | Método `_issue_cfp` | `greenhouse/agents/coordinator.py` linhas 30–43 | Sim |
| 2 | Adjudicação com `min(proposals, ...)` | `greenhouse/agents/coordinator.py` linhas 64–78 | Sim |
| 3 | Sequência CFP → propostas → adjudicação (tarefa 1) | Terminal ou log | Sim |

**Sequência esperada no terminal (tarefa 1):**

```
Agent:Coord> CFP broadcast: task_id=1, zona=Z1, tipo=cool_zone
Agent:Climate_1> Proposta para CFP 1: cool_zone em Z1, custo=12, eta=5min
Agent:Climate_2> Proposta para CFP 1: cool_zone em Z1, custo=16, eta=5min
Agent:Irrigation_1> Recusando CFP 1: cool_zone fora das capacidades
Agent:Coord> Adjudicacao: tarefa 1 -> Climate_1 (menor custo=12, eta=5min, tipo=cool_zone, zona=Z1)
```

### Notas do apresentador

> "O Contract-Net não é uma API do MASPy — nós o implementamos usando Goals e Beliefs como payloads. Cada mensagem dispara um plano @pl no agente destinatário. O fluxo send → Channel → saved_msgs → gain → plano é o pipeline de comunicação do framework."

---

## Slide 8 — Modelo de custo e competição

### Objetivo

Mostrar como o custo é calculado e por que diferentes agentes competem com valores distintos.

### Texto (copiar para o slide)

**Título:** Modelo de custo e competição

A negociação baseia-se em um modelo de custo **determinístico** que varia por agente, zona e tipo de tarefa.

**Fórmulas:**

**ClimateActuator:**

```
custo = base_cost + ZONE_PENALTY[zone] × modifier
```

- `modifier = 1` para `cool_zone`
- `modifier = 2` para `heat_zone` (aquecimento consome mais energia)

**IrrigationActuator:**

```
custo = base_cost + ZONE_PENALTY[zone]
```

**Nota:** ETA (5 min clima, 8 min irrigação) é informado nas propostas, mas **não é utilizado na adjudicação** — apenas o custo determina o vencedor.

### Tabelas

**Penalidades por zona (`ZONE_PENALTY`):**

| Zona | Penalidade |
|------|------------|
| Z1   | 2          |
| Z2   | 5          |
| Z3   | 3          |

**Tarefa 1 — Z1, cool_zone:**

| Agente | Cálculo | Custo | Resultado |
|--------|---------|-------|-----------|
| Climate_1 | 10 + 2×1 | 12 | **Vencedor** |
| Climate_2 | 14 + 2×1 | 16 | Proposta rejeitada |
| Irrigation_1 / Irrigation_2 | — | — | Recusa (fora de capacidade) |

**Tarefa 2 — Z2, irrigate_zone:**

| Agente | Cálculo | Custo | Resultado |
|--------|---------|-------|-----------|
| Irrigation_1 | 8 + 5 | 13 | **Vencedor** |
| Irrigation_2 | 12 + 5 | 17 | Proposta rejeitada |
| Climate_1 / Climate_2 | — | — | Recusa (fora de capacidade) |

**Tarefa 3 — Z3, heat_zone:**

| Agente | Cálculo | Custo | Resultado |
|--------|---------|-------|-----------|
| Climate_1 | 10 + 3×2 | 16 | **Vencedor** |
| Climate_2 | 14 + 3×2 | 20 | Proposta rejeitada |
| Irrigation_1 / Irrigation_2 | — | — | Recusa (fora de capacidade) |

### Trechos de código

**Arquivo:** `greenhouse/environment.py` (linha 13)

```python
ZONE_PENALTY = {"Z1": 2, "Z2": 5, "Z3": 3}
```

**Arquivo:** `greenhouse/agents/climate.py` (linhas 18–21)

```python
def _compute_cost(self, zone: str, task_type: str) -> int:
    penalty = ZONE_PENALTY.get(zone, 5)
    modifier = 1 if task_type == "cool_zone" else 2
    return self.base_cost + penalty * modifier
```

**Arquivo:** `greenhouse/agents/irrigation.py` (linhas 18–19)

```python
def _compute_cost(self, zone: str) -> int:
    return self.base_cost + ZONE_PENALTY.get(zone, 5)
```

### Prints sugeridos

| # | O que capturar | Onde | Obrigatório? |
|---|----------------|------|--------------|
| 1 | `ZONE_PENALTY` | `greenhouse/environment.py` linha 13 | Sim |
| 2 | `_compute_cost` do ClimateActuator | `greenhouse/agents/climate.py` linhas 18–21 | Sim |
| 3 | Linhas de proposta e adjudicação das 3 tarefas | Terminal ou log | Sim |

### Notas do apresentador

> "Z2 tem a maior penalidade — custo 5 a mais — porque está mais distante ou é mais difícil de alcançar. Aquecer consome o dobro porque o modifier é 2. Climate_1 vence duas das três tarefas por ser mais barato."

---

## Slide 9 — Ambiente MASPy (`Environment` e `Percept`)

### Objetivo

Descrever como o ambiente modela sensores (percepts) e atuadores (ações com efeitos).

### Texto (copiar para o slide)

**Título:** Ambiente MASPy — `Environment` e `Percept`

A classe `Greenhouse` **estende `Environment`** do MASPy. O estado da estufa é representado por objetos `Percept` — primitiva central do framework para estado compartilhado.

**Percepts MASPy:**

- Cada zona: `Percept("zone_status", (zone_id, temp, humidity, soil), grupo, adds_event)`
- Quarto argumento `False` na criação inicial → **não gera evento `gain`** antes do sistema estar pronto
- Agentes conectados recebem percepts na **revisão de crenças** (`_revision`) a cada ciclo BDI

**Primitivas `Environment` utilizadas:**

| Primitiva MASPy | Uso em `Greenhouse` |
|-----------------|---------------------|
| `self.create(Percept(...))` | Registrar estado inicial das 3 zonas |
| `self.get(Percept(..., (zone, Any, Any, Any)))` | Consultar leitura de uma zona |
| `self.change(percept, values=...)` | Atualizar temp ou umidade após ação |
| `Any` (wildcard) | Pattern matching em busca de percept |

**Detecção de anomalias:** `get_anomalies()` itera zonas, consulta percepts e aplica `needed_task()`.

### Tabelas

**Ações e efeitos no ambiente:**

| Ação | Efeito | Limites |
|------|--------|---------|
| `cool_zone(agt, zone)` | Reduz temperatura em 10°C | Mínimo: 18°C |
| `heat_zone(agt, zone)` | Aumenta temperatura em 10°C | Máximo: 28°C |
| `irrigate_zone(agt, zone)` | Aumenta umidade do solo em 35% | Máximo: 100% |

### Trechos de código

**Criação de Percept** — `greenhouse/environment.py` (linhas 29–37)

```python
for zone_id, readings in INITIAL_ZONES.items():
    self.create(
        Percept(
            "zone_status",
            (zone_id, readings["temp"], readings["humidity"], readings["soil"]),
            self.my_name,
            False,
        )
    )
```

**Ações que mutam percepts** — `greenhouse/environment.py` (linhas 56–84)

```python
def cool_zone(self, agt: str, zone: str) -> bool:
    zone_id, temp, humidity, soil = percept.values
    new_temp = max(temp - 10, TEMP_MIN)
    self.change(percept, values=(zone_id, new_temp, humidity, soil))
    self.print(f"{agt} resfriou {zone}: {temp}C -> {new_temp}C")

def heat_zone(self, agt: str, zone: str) -> bool:
    new_temp = min(temp + 10, TEMP_MAX)
    self.print(f"{agt} aqueceu {zone}: {temp}C -> {new_temp}C")

def irrigate_zone(self, agt: str, zone: str) -> bool:
    new_soil = min(soil + 35, 100)
    self.print(f"{agt} irrigou {zone}: solo {soil}% -> {new_soil}%")
```

### Prints sugeridos

| # | O que capturar | Onde | Obrigatório? |
|---|----------------|------|--------------|
| 1 | `self.create(Percept(...))` | `greenhouse/environment.py` linhas 29–37 | Sim |
| 2 | Métodos `cool_zone`, `heat_zone`, `irrigate_zone` com `self.change` | `greenhouse/environment.py` linhas 56–84 | Sim |
| 3 | Efeitos no ambiente após execução | Terminal | Sim |

**Linhas esperadas no terminal:**

```
Environment:Estufa> Climate_1 resfriou Z1: 35C -> 25C
Environment:Estufa> Irrigation_1 irrigou Z2: solo 15% -> 50%
Environment:Estufa> Climate_1 aqueceu Z3: 12C -> 22C
```

### Notas do apresentador

> "Quando um atuador chama cool_zone, o MASPy atualiza o Percept via self.change e notifica os agentes conectados na próxima revisão. O ambiente é a fonte única de verdade sobre o estado da estufa."

---

## Slide 10 — Execução observada e resultados

### Objetivo

Demonstrar que o sistema funciona de ponta a ponta, com evidências concretas de execução.

### Texto (copiar para o slide)

**Título:** Execução observada — evidências

**Fonte do log:** `logs/main_11.log.jsonl` — gerado por `Admin(file_log=True)` do MASPy (11 execuções registradas)

**Logging MASPy:** cada linha JSONL registra ciclo BDI, intenções, percepts, mensagens e timestamps simulados (`system_time`).

**Sequência de eventos:**

1. **Inicialização:** estufa criada com percepts degradados em Z1, Z2 e Z3
2. **Scan:** coordenador detecta três tarefas: `[('Z1', 'cool_zone'), ('Z2', 'irrigate_zone'), ('Z3', 'heat_zone')]`
3. **Negociação e execução** das três tarefas em sequência
4. **Encerramento:** coordenador emite `system_shutdown`; todos os 5 agentes param

**Tempo total simulado:** ~1,9 segundo

### Tabelas

**Resultados por tarefa:**

| Tarefa | Zona | Tipo | Vencedor | Custo | ETA | Efeito no ambiente |
|--------|------|------|----------|-------|-----|-------------------|
| 1 | Z1 | `cool_zone` | Climate_1 | 12 | 5 min | 35°C → 25°C |
| 2 | Z2 | `irrigate_zone` | Irrigation_1 | 13 | 8 min | solo 15% → 50% |
| 3 | Z3 | `heat_zone` | Climate_1 | 16 | 5 min | 12°C → 22°C |

**Estado final das zonas:**

| Zona | Temperatura final | Umidade do solo final | Dentro dos limites? |
|------|-------------------|-----------------------|---------------------|
| Z1   | 25°C              | 50%                   | Sim (temp ≤ 28°C) |
| Z2   | 24°C              | 50%                   | Sim (solo ≥ 40%) |
| Z3   | 22°C              | 45%                   | Sim (temp ≥ 18°C) |

### Trechos de código / log

**Trecho representativo do log (formatar como bloco de texto no slide):**

```
Agent:Coord> Escaneando zonas da estufa...
Agent:Coord> Tarefas detectadas: [('Z1', 'cool_zone'), ('Z2', 'irrigate_zone'), ('Z3', 'heat_zone')]
Agent:Coord> CFP broadcast: task_id=1, zona=Z1, tipo=cool_zone
Agent:Climate_1> Proposta para CFP 1: cool_zone em Z1, custo=12, eta=5min
Agent:Climate_2> Proposta para CFP 1: cool_zone em Z1, custo=16, eta=5min
Agent:Coord> Adjudicacao: tarefa 1 -> Climate_1 (menor custo=12, eta=5min, tipo=cool_zone, zona=Z1)
Environment:Estufa> Climate_1 resfriou Z1: 35C -> 25C
...
Agent:Coord> Todas as tarefas concluidas. Encerrando sistema.
```

### Prints sugeridos

| # | O que capturar | Onde | Obrigatório? |
|---|----------------|------|--------------|
| 1 | Execução completa no terminal | `python -m greenhouse.main` (início ao "Encerrando sistema") | Sim |
| 2 | Log JSONL MASPy filtrado | `logs/main_11.log.jsonl` — linhas INFO + `Executing Intention` | Sim |
| 3 | Gravação de tela curta (~2 s) | Execução do sistema | Opcional |

**Comando para filtrar log legível:**

```bash
grep -E "Agent:|Environment:Estufa" logs/main_11.log.jsonl | grep '"level": "INFO"' | head -40
```

### Notas do apresentador

> "Esta é a prova de que o sistema funciona autonomamente. Em menos de 2 segundos, três anomalias foram detectadas, três negociações realizadas, três ações executadas, e o sistema encerrou sozinho com todas as zonas dentro dos limites."

---

## Slide 11 — Critérios atendidos e estrutura do projeto

### Objetivo

Demonstrar conformidade com requisitos acadêmicos e mostrar como reproduzir o projeto.

### Texto (copiar para o slide)

**Título:** Critérios atendidos, MASPy e estrutura do projeto

**Stack:**

- Python 3.12+
- **`maspy-ml >= 0.6.4`** (framework BDI MASPy)

**Como executar:**

```bash
pip install -r requirements.txt
python -m greenhouse.main
```

A execução gera saída no console e, com `Admin(file_log=True)`, um arquivo de log em `logs/`.

### Tabelas

**Checklist de requisitos:**

| Critério | Status | Evidência |
|----------|--------|-----------|
| Implementação com framework MASPy (BDI) | Atendido | `from maspy import *`; `Agent`, `Environment`, `Channel`, `@pl` |
| 3 tipos de agentes distintos | Atendido | `TaskCoordinator`, `ClimateActuator`, `IrrigationActuator` |
| 2+ instâncias por tipo participant | Atendido | 2 Climate + 2 Irrigation em threads MASPy |
| Troca de mensagens via canal dedicado | Atendido | `Channel("Greenhouse")` com `tell`, `achieve`, `broadcast` |
| Negociação Contract-Net completa | Atendido | CFP → Propose/Refuse → Award/Reject → Execute → Shutdown |
| Operação autônoma sem input humano | Atendido | `self.add(Goal("scan_zones"))` dispara ciclo ao `start_system()` |
| Cenário original (distinto dos exemplos MASPy) | Atendido | Estufa inteligente vs. estacionamento, tráfego, etc. |
| Logging MASPy de execução | Atendido | `Admin(file_log=True)` → 11 logs em `logs/main_*.log.jsonl` |

**Árvore de arquivos:**

```
projeto_tres_ia/
├── greenhouse/
│   ├── main.py              # Bootstrap do sistema
│   ├── environment.py       # Ambiente Greenhouse (percepts e ações)
│   └── agents/
│       ├── coordinator.py   # TaskCoordinator (Initiator)
│       ├── climate.py       # ClimateActuator (Participant)
│       └── irrigation.py    # IrrigationActuator (Participant)
├── docs/
│   ├── relatorio-implementacao.md
│   ├── analise-maspy.md         # Análise do framework MASPy
│   └── guia-slides-apresentacao.md
├── logs/                    # Logs JSONL de execuções
├── requirements.txt
└── README.md
```

### Trechos de código

**Arquivo:** `requirements.txt`

```
maspy-ml>=0.6.4
```

### Prints sugeridos

| # | O que capturar | Onde | Obrigatório? |
|---|----------------|------|--------------|
| 1 | Árvore de arquivos do projeto | Explorer/IDE em `projeto_tres_ia/` | Sim |
| 2 | Comando de execução + log gerado | Terminal: `python -m greenhouse.main` + `ls logs/` | Sim |
| 3 | Conteúdo de `requirements.txt` | Arquivo na raiz | Opcional |

### Notas do apresentador

> "Todos os critérios foram atendidos usando MASPy como motor — não reimplementamos BDI nem messaging. O cenário de estufa é original em relação aos exemplos do framework. Para reproduzir: pip install maspy-ml e python -m greenhouse.main."

---

## Slide 12 — Limitações, conclusões e referências

### Objetivo

Fechar a apresentação com honestidade sobre limitações, visão de futuro e referências bibliográficas.

### Texto (copiar para o slide)

**Título:** Limitações, conclusões e referências

**Limitações atuais:**

- **Processamento sequencial:** apenas 1 CFP ativa por vez; tarefas independentes não são negociadas em paralelo
- **Adjudicação simplificada:** apenas custo determina vencedor; ETA não influencia a decisão
- **Simulação estática:** sem re-scan periódico após cada ação; coordenador confia na fila inicial
- **Modelo físico simplificado:** efeitos fixos (+/-10°C, +35% solo) sem inércia térmica ou evaporação
- **Sem persistência:** estado e orçamentos existem apenas em memória durante execução

**Possíveis extensões:**

- CFPs paralelos para tarefas em zonas distintas
- Reavaliação periódica com novo `scan_zones` após cada execução
- Critério multi-atributo (custo + ETA + histórico de falhas)
- Integração com sensores IoT reais via API
- Interface gráfica para visualização do estado e negociações

**Conclusão:**

> O SMA autônomo atende os requisitos acadêmicos com um cenário original (estufa inteligente), demonstrando detecção de anomalias, negociação Contract-Net completa e encerramento autônomo em execução real.

**Referências:**

- LACÁ, R. et al. [**MASPy**](https://github.com/laca-is/MASPY) — *Multi-Agent System Programming in Python*; framework BDI open source
- SMITH, R. G. (1980). *The Contract Net Protocol: High-Level Communication and Control in a Distributed Problem Solver.* IEEE Transactions on Computers, C-29(12), 1104–1113.
- [`docs/analise-maspy.md`](analise-maspy.md) — análise detalhada do uso do MASPy neste projeto
- [`README.md`](../README.md) — visão geral e instruções de execução

### Tabelas

Nenhuma neste slide.

### Trechos de código

Nenhum neste slide.

### Prints sugeridos

| # | O que capturar | Onde | Obrigatório? |
|---|----------------|------|--------------|
| 1 | QR code ou link do repositório | GitHub (se disponível) | Opcional |

### Notas do apresentador

> "Reconhecemos as simplificações — especialmente o processamento sequencial e a física estática. Mas o objetivo acadêmico foi cumprido: um SMA funcional com negociação real entre agentes heterogêneos. Obrigado — perguntas?"

---

## Apêndice — Checklist de materiais a capturar

Use esta lista **antes** de montar os slides. Marque cada item conforme capturar.

### Preparação do ambiente

```bash
cd /caminho/para/projeto_tres_ia
pip install -r requirements.txt
python -m greenhouse.main
```

### Screenshots de código (IDE)

| # | Arquivo | Linhas | Slide |
|---|---------|--------|-------|
| 1 | `greenhouse/agents/coordinator.py` | 1 | 1 |
| 2 | `greenhouse/environment.py` | 3–23 | 3 |
| 3 | `greenhouse/main.py` | 1–27 | 4 |
| 4 | `greenhouse/environment.py` | 26 | 4 (opcional) |
| 5 | `greenhouse/main.py` | 16–23 | 5 |
| 6 | `greenhouse/agents/climate.py` | 10–14 | 5 |
| 7 | `greenhouse/agents/coordinator.py` | 17–28 | 6 |
| 8 | `greenhouse/agents/climate.py` | 23–25 | 6 |
| 9 | `greenhouse/agents/coordinator.py` | 30–43 | 7 |
| 10 | `greenhouse/agents/coordinator.py` | 64–78 | 7 |
| 11 | `greenhouse/environment.py` | 13 | 8 |
| 12 | `greenhouse/agents/climate.py` | 18–21 | 8 |
| 13 | `greenhouse/environment.py` | 29–37 | 9 |
| 14 | `greenhouse/environment.py` | 56–84 | 9 |

### Screenshots MASPy / web

| # | Conteúdo | Slide |
|---|----------|-------|
| 1 | Página GitHub MASPy | 1 |
| 2 | Log `Executing Intention : gain:Goal scan_zones()` | 6 |
| 3 | Log nomes `Coord_1`, `Climate_1` na conexão | 5 |

### Screenshots de terminal

| # | Conteúdo | Slide |
|---|----------|-------|
| 1 | 3 linhas de anomalia (Z1, Z2, Z3) | 3 |
| 2 | Sequência CFP → propostas → adjudicação (tarefa 1) | 7 |
| 3 | Propostas e adjudicações das 3 tarefas | 8 |
| 4 | Efeitos no ambiente (resfriou, irrigou, aqueceu) | 9 |
| 5 | Execução completa (início ao "Encerrando sistema") | 10 |
| 6 | Comando `python -m greenhouse.main` + `ls logs/` | 11 |

### Screenshots de estrutura

| # | Conteúdo | Slide |
|---|----------|-------|
| 1 | Árvore de arquivos no explorer/IDE | 11 |
| 2 | Log JSONL filtrado (`grep` ou editor) | 10 |

### Diagramas a recriar manualmente

| # | Conteúdo | Slide |
|---|----------|-------|
| 1 | Diagrama 5 pilares MASPy + domínio estufa | 4 |

### Comandos úteis para gerar evidências

**Executar e capturar terminal:**

```bash
python -m greenhouse.main 2>&1 | tee execucao.txt
```

**Filtrar log legível:**

```bash
grep -E "Agent:|Environment:Estufa" logs/main_11.log.jsonl \
  | grep '"level": "INFO"' \
  | sed 's/.*"desc": "//;s/\\u001b\[[0-9;]*m//g;s/\\u001b\[0m.*//' \
  | head -50
```

**Listar logs gerados:**

```bash
ls -la logs/main_*.log.jsonl
```

### Resumo por slide

| Slide | Prints obrigatórios | Prints opcionais |
|-------|---------------------|------------------|
| 1 | GitHub MASPy, `from maspy import *` | Logo Python |
| 2 | — | — |
| 3 | Código environment.py, terminal anomalias | — |
| 4 | Diagrama MASPy 5 pilares, main.py bootstrap | `class Greenhouse(Environment)` |
| 5 | main.py perfis, `class ClimateActuator(Agent)` | Log Coord_1/Climate_1 |
| 6 | plano @pl scan_zones, evaluate_cfp tupla, log Intention | Tabela recursos MASPy |
| 7 | _issue_cfp, adjudicação, terminal tarefa 1 | — |
| 8 | ZONE_PENALTY, _compute_cost, terminal 3 tarefas | irrigation.py _compute_cost |
| 9 | Percept create, ações self.change, terminal efeitos | — |
| 10 | Terminal completo, log JSONL MASPy | Vídeo gravação |
| 11 | Árvore arquivos, terminal execução | requirements.txt |
| 12 | — | QR repositório |

**Total estimado:** 12–14 screenshots de código + 3 MASPy/web + 6 capturas de terminal + 1 diagrama + 1 árvore de arquivos
