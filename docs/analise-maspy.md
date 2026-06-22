# Análise do Framework MASPy — Uso no SMA de Estufa Inteligente

**Projeto:** Sistema Multiagente (SMA) autônomo com Contract-Net  
**Framework:** [MASPy](https://github.com/laca-is/MASPY) (`maspy-ml >= 0.6.4`)  
**Versão observada do pacote:** 2026.05.13  
**Data do relatório:** Junho de 2026

---

## 1. Introdução

### 1.1 O que é MASPy

MASPy (*Multi-Agent System Programming in Python*) é um framework open source para construir **Sistemas Multiagente (SMA)** em Python. Ele implementa o paradigma **BDI** (*Belief-Desire-Intention* — Crença-Desejo-Intenção), no qual cada agente mantém crenças sobre o mundo, possui objetivos (desejos) e seleciona planos para transformá-los em intenções executáveis.

O pacote é distribuído no PyPI como **`maspy-ml`**, mas todo o código de aplicação importa de forma unificada:

```python
from maspy import *
```

Isso expõe, entre outros: `Admin`, `Agent`, `Environment`, `Channel`, `Belief`, `Goal`, `Percept`, decorador `@pl`, speech acts (`tell`, `achieve`, `broadcast`) e utilitário `Any` para pattern matching em planos.

### 1.2 Escopo deste relatório

Este documento é **centrado no framework MASPy**. Ele responde a três perguntas:

1. **O que é MASPy e como funciona internamente?**
2. **Quais primitivas do framework este repositório utiliza?**
3. **Como o ciclo BDI se manifesta na execução real do sistema?**

Para detalhes de domínio (regras da estufa, fórmulas de custo, walkthrough linha a linha do código), consulte:

- [`docs/analise-codigo-estufa.md`](analise-codigo-estufa.md) — análise técnica do código
- [`docs/relatorio-implementacao.md`](relatorio-implementacao.md) — relatório de implementação e entrega
- [`README.md`](../README.md) — visão geral e instruções de execução

### 1.3 O que este projeto usa (e o que não usa)

| Recurso MASPy | Utilizado neste projeto? |
|---------------|--------------------------|
| Paradigma BDI (`Agent`, `@pl`, Goals, Beliefs) | Sim |
| Ambiente simulado (`Environment`, `Percept`) | Sim |
| Comunicação assíncrona (`Channel`, speech acts) | Sim |
| Orquestração (`Admin`, threads, logging) | Sim |
| Módulo de Machine Learning (`maspy.learning`) | Não |
| Protocolos de consulta (`askOne`, `askAll`, `askHow`) | Não |
| Modelagem formal com `@action` / dataclass `Action` | Não |

O projeto aplica MASPy como **motor BDI + barramento de mensagens + ambiente compartilhado**, implementando por cima o protocolo **Contract-Net** (Smith, 1980) usando Goals e Beliefs como payloads de mensagem.

---

## 2. Arquitetura geral do MASPy

### 2.1 Visão dos componentes

MASPy organiza um SMA em cinco pilares interconectados:

| Componente | Papel no framework | Papel neste projeto |
|------------|-------------------|---------------------|
| `Admin` | Singleton que configura logging, registra agentes, conecta recursos e dispara `start_system()` | Bootstrap em [`greenhouse/main.py`](../greenhouse/main.py) |
| `Environment` | Estado compartilhado representado por `Percept`; métodos alteram percepts e notificam agentes | Classe `Greenhouse` — três zonas Z1, Z2, Z3 |
| `Channel` | Barramento de mensagens assíncronas entre agentes; suporta speech acts inspirados em FIPA | `Channel("Greenhouse")` — negociação Contract-Net |
| `Agent` | Ciclo BDI contínuo: percepção, eventos, seleção de planos, execução, idle | 1 coordenador + 4 atuadores |
| `Belief` / `Goal` | Representação tipada de informação (crença) e intenção (objetivo) | Conteúdo de todas as mensagens do protocolo |

### 2.2 Fluxo de execução (visão global)

```
Admin.start_system()
    │
    ├─► Thread por Agent (Coord_1, Climate_1, Climate_2, Irrigation_1, Irrigation_2)
    │       │
    │       └─► Loop de ciclos BDI:
    │               1. Revisão de percepts do Environment conectado
    │               2. Leitura da caixa de correio (Channel)
    │               3. Geração de eventos (gain / lose / success)
    │               4. Seleção de planos @pl aplicáveis
    │               5. Execução de intenções (corpo do plano)
    │               6. on_idle() se nenhum plano ativo
    │
    └─► Admin.running_agents() == False → stop_system() → fim
```

Cada agente executa **concorrentemente** em sua própria thread. A sincronização entre agentes ocorre exclusivamente via **mensagens no Channel** e via **mutações compartilhadas no Environment** (percepts).

### 2.3 Singleton e registro automático

Dois padrões importantes do MASPy aparecem logo na inicialização:

**Admin como singleton** — `Admin()` sempre retorna a mesma instância (`AdminMeta`). Por isso o código pode chamar `Admin(file_log=True)` no início e `Admin().connect_to(...)` / `Admin().start_system()` depois, referindo-se ao mesmo administrador.

**Registro automático de agentes** — ao instanciar `Agent(...)`, o construtor chama `Admin().add_agents(self)`. O agente é registrado globalmente antes mesmo de ser conectado a ambientes ou canais.

**Channel como multiton** — cada nome de canal é uma instância única. `Channel("Greenhouse")` sempre retorna o mesmo objeto.

### 2.4 Nomenclatura de agentes

Quando múltiplas instâncias compartilham o mesmo `agent_name` base, o MASPy atribui sufixos numéricos:

| Classe | `agent_name` passado | Nome efetivo em runtime |
|--------|---------------------|-------------------------|
| `TaskCoordinator` | `"Coord"` | `Coord_1` |
| `ClimateActuator` | `"Climate"` | `Climate_1`, `Climate_2` |
| `IrrigationActuator` | `"Irrigation"` | `Irrigation_1`, `Irrigation_2` |

Mensagens endereçadas a `"Coord"` ou constante `COORDINATOR = "Coord"` são roteadas para `Coord_1` pelo Channel.

---

## 3. Paradigma BDI no MASPy

### 3.1 Os três elementos BDI

| Elemento BDI | Representação MASPy | Exemplos neste projeto |
|--------------|--------------------|-----------------------|
| **Beliefs** (crenças) | `Belief(nome, valores)` + percepts do ambiente | `Belief("award_contract", (id, zone, type))`, `Percept("zone_status", (...))` |
| **Desires/Goals** (objetivos) | `Goal(nome, valores)` | `Goal("scan_zones")`, `Goal("cfp", (1, "Z1", "cool_zone"))` |
| **Plans** (planos) | Métodos decorados com `@pl(gain, Goal/Belief)` | `scan_zones()`, `evaluate_cfp()`, `execute_contract()` |

A distinção prática adotada neste projeto:

- **Goals** representam pedidos de ação — CFPs e propostas usam `achieve` com Goals.
- **Beliefs** representam fatos comunicados — adjudicação, recusa, conclusão e shutdown usam `tell` com Beliefs.

### 3.2 Eventos e ciclo de revisão

O MASPy traduz mudanças no estado mental do agente em **eventos** (`Event`):

| Evento | Significado | Quando ocorre |
|--------|-------------|---------------|
| `gain` | Agente ganhou um Goal ou Belief | Mensagem recebida, `self.add(Goal(...))`, percept novo do ambiente |
| `lose` | Agente perdeu um Goal ou Belief | Goal cumprido ou removido |
| `success` | Plano concluiu com sucesso | Após execução bem-sucedida de um plano para um Goal |
| `failure` | Plano falhou | Retorno de erro do corpo do plano |

A cada ciclo, o agente executa **revisão** (`_revision`): compara percepts atuais com crenças anteriores e processa mensagens da caixa de correio. Novos Goals/Beliefs geram eventos `gain`, que disparam a busca por planos aplicáveis.

### 3.3 Planos e o decorador `@pl`

Planos são métodos de classe registrados automaticamente pelo decorador `@pl`:

```python
@pl(gain, Goal("scan_zones"))
def scan_zones(self, src):
    ...
```

Internamente, no `__set_name__` do decorador, o MASPy:

1. Cria um `Event(gain, Goal("scan_zones"))` como gatilho (*trigger*).
2. Empacota o método em um objeto `Plan`.
3. Adiciona o plano à lista `Agent._plans`.

Quando um evento `gain` corresponde ao trigger, o MASPy cria uma **intenção** (`Intention`) e executa o corpo do plano via `_run_plan`.

### 3.4 Assinatura dos handlers de plano

O MASPy invoca planos com a seguinte assinatura (implementação em `agent.py`, método `_run_plan`):

```python
result = intention.plan.body(self, intention.event.data.source, *intention.args)
```

Ou seja, todo handler recebe:

| Parâmetro | Conteúdo |
|-----------|----------|
| `self` | A instância do agente |
| `src` | Origem do evento (ex.: `"Coord_1"`, `"self"`) |
| `*args` | Valores do Goal/Belief empacotados em tupla |

**Padrão correto** para Goals com múltiplos valores:

```python
@pl(gain, Goal("cfp", (Any, Any, Any)))
def evaluate_cfp(self, src, cfp_data):
    task_id, zone, task_type = cfp_data
    ...
```

**Padrão incorreto** (causava `TypeError` em execuções anteriores, visível em `logs/main_8.log.jsonl`):

```python
def evaluate_cfp(self, src, task_id, zone, task_type):  # ERRADO
```

O MASPy passa os três valores como **uma única tupla** em `cfp_data`, não como argumentos separados.

### 3.5 Intenções e fila de execução

Cada agente mantém:

- **`intentions`** — fila de intenções pendentes
- **`running_intentions`** — intenções em execução no ciclo atual
- **`max_intentions`** — limite de intenções simultâneas (padrão: 5)

Nos logs JSONL, a execução aparece como:

```
Executing Intention : gain:Goal cfp((1, 'Z1', 'cool_zone'))[Coord_1] -> evaluate_cfp()
```

Após conclusão bem-sucedida de um Goal, o framework emite `success` e remove o Goal:

```
gain:Goal cfp((1, 'Z1', 'cool_zone'))[Coord_1] cleared
```

### 3.6 Inicialização de objetivos

O coordenador inicia o sistema adicionando um Goal no construtor:

```python
self.add(Goal("scan_zones"))
```

Isso garante que, assim que `Admin().start_system()` dispara os ciclos BDI, o coordenador **ganha** o Goal `scan_zones` e executa o plano homônimo — ponto de partida autônomo do SMA.

### 3.7 Hook `on_idle()`

Quando nenhum plano está ativo, o MASPy chama `on_idle()` a cada ciclo, incrementando `idle_counter`. Este projeto usa esse hook para:

- **Coordenador:** timeout de adjudicação após 150 ciclos idle (`EVALUATION_IDLE_THRESHOLD`).
- **Coordenador:** parada definitiva 300 ciclos após `all_done`.
- **Atuadores:** parada de segurança após 800 ciclos idle.

---

## 4. Comunicação entre agentes

### 4.1 Channel como barramento

O `Channel` é o mecanismo de comunicação assíncrona. Agentes conectados ao mesmo canal trocam mensagens sem acoplamento direto.

Fluxo de uma mensagem:

```
Agente remetente: self.send(destino, act, conteudo, canal)
    │
    ▼
Channel._send() → roteia para destino(s)
    │
    ▼
Agente destinatário: mensagem salva em saved_msgs
    │
    ▼
Próximo ciclo BDI: _mail() → add(Goal/Belief) → evento gain → plano
```

### 4.2 Speech acts (atos de fala)

MASPy implementa atos de fala inspirados no padrão FIPA-ACL:

| Speech act | Semântica | Uso neste projeto |
|------------|-----------|-----------------|
| `achieve` | Solicitar cumprimento de um Goal | CFP broadcast, envio de proposta |
| `tell` | Informar uma Belief | Adjudicação, recusa, conclusão, shutdown |
| `broadcast` | Destino especial — envia a todos no canal | CFP e encerramento do sistema |
| `untell` | Retirar uma Belief | Não utilizado |
| `unachieve` | Cancelar um Goal | Não utilizado |
| `askOne` / `askAll` | Consultas | Não utilizado |
| `tellHow` / `askHow` | Compartilhar/consultar planos | Não utilizado |

### 4.3 API de envio

```python
self.send(destino, act, conteudo, nome_canal)
```

Exemplos reais do coordenador:

```python
# CFP para todos os participants
self.send(broadcast, achieve, Goal("cfp", (task_id, zone, task_type)), CHANNEL)

# Adjudicação ao vencedor
self.send(winner_agent, tell, Belief("award_contract", (task_id, zone, task_type)), CHANNEL)

# Encerramento global
self.send(broadcast, tell, Belief("system_shutdown"), CHANNEL)
```

Exemplo dos atuadores:

```python
# Proposta ao coordenador
self.send(COORDINATOR, achieve, Goal("submit_proposal", (task_id, cost, eta)), CHANNEL)

# Recusa de CFP
self.send(COORDINATOR, tell, Belief("refuse_cfp", task_id), CHANNEL)

# Tarefa concluída
self.send(COORDINATOR, tell, Belief("task_completed", task_id), CHANNEL)
```

### 4.4 Configurações de correio

| Parâmetro `Agent.__init__` | Valor no projeto | Efeito |
|----------------------------|------------------|--------|
| `read_all_mail=True` | Coordenador | Processa todas as mensagens acumuladas por ciclo |
| `read_all_mail=False` (padrão) | Atuadores | Processa mensagens normalmente |
| `instant_mail=False` (padrão) | Todos | Mensagens são enfileiradas para o próximo ciclo |

### 4.5 Tabela completa de mensagens Contract-Net

| Fase | Remetente | Destino | Act | Conteúdo MASPy | Plano handler |
|------|-----------|---------|-----|----------------|---------------|
| CFP | Coord | broadcast | achieve | `Goal("cfp", (id, zone, type))` | `evaluate_cfp` |
| Proposta | Participant | Coord | achieve | `Goal("submit_proposal", (id, cost, eta))` | `receive_proposal` |
| Recusa | Participant | Coord | tell | `Belief("refuse_cfp", id)` | `receive_refuse` |
| Adjudicação | Coord | vencedor | tell | `Belief("award_contract", (id, zone, type))` | `execute_contract` |
| Rejeição | Coord | perdedores | tell | `Belief("reject_proposal", id)` | `proposal_rejected` |
| Conclusão | Participant | Coord | tell | `Belief("task_completed", id)` | `handle_task_completed` |
| Shutdown | Coord | broadcast | tell | `Belief("system_shutdown")` | `shutdown` |

Canal em todas as mensagens: `"Greenhouse"`.

---

## 5. Ambiente simulado (`Environment`)

### 5.1 Percepts como estado compartilhado

No MASPy, o estado do mundo é representado por objetos `Percept`:

```python
Percept(nome, valores, grupo, adds_event)
```

Neste projeto, cada zona da estufa é um percept:

```python
Percept("zone_status", (zone_id, temp, humidity, soil), self.my_name, False)
```

O quarto argumento (`False`) indica que a criação inicial **não** gera evento `gain` nos agentes — evita disparos indesejados antes do sistema estar pronto.

### 5.2 Primitivas do Environment utilizadas

| Primitiva MASPy | Uso em `Greenhouse` | Propósito |
|-----------------|---------------------|-----------|
| `self.create(Percept(...))` | `__init__` | Registrar estado inicial das 3 zonas |
| `self.get(Percept(...))` | `_get_zone_percept()` | Consultar leituras de uma zona |
| `self.change(percept, values=...)` | `cool_zone`, `heat_zone`, `irrigate_zone` | Atualizar temperatura ou umidade do solo |
| `Any` (wildcard) | `get(Percept("zone_status", (zone, Any, Any, Any)))` | Buscar percept ignorando demais campos |

Quando `self.change()` altera um percept, o MASPy notifica agentes conectados na próxima revisão de crenças. Isso mantém todos os agentes sincronizados com o estado real do ambiente.

### 5.3 Agentes executando ações no ambiente

Agentes conectados ao `Greenhouse` via `Admin().connect_to(agent, [env, channel])` podem invocar métodos do ambiente **como se fossem seus próprios métodos**:

```python
# Em ClimateActuator.execute_contract:
self.cool_zone(zone)    # delegado ao Environment Greenhouse

# Em IrrigationActuator.execute_contract:
self.irrigate_zone(zone)  # idem
```

Essa delegação é provida pela conexão Agent↔Environment do MASPy — o agente não mantém cópia local das leituras; consulta e modifica o ambiente compartilhado diretamente.

O coordenador usa `self.get_anomalies()`, que internamente percorre percepts e aplica regras de negócio definidas na subclasse `Greenhouse`.

### 5.4 Fonte de verdade

O princípio arquitetural do MASPy para ambientes se mantém neste projeto:

- **Environment = fonte de verdade** sobre o estado físico.
- Agentes **não replicam** leituras de sensores em variáveis locais.
- Toda decisão de anomalia e toda execução de ação passam pelo `Greenhouse`.

---

## 6. Bootstrap e ciclo de vida (`Admin`)

### 6.1 Sequência de inicialização

O ponto de entrada [`greenhouse/main.py`](../greenhouse/main.py) monta o SMA em cinco passos:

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

| Passo | Chamada MASPy | Efeito |
|-------|---------------|--------|
| 1 | `Admin(file_log=True)` | Ativa logging JSONL em `logs/main_N.log.jsonl` |
| 2 | `Greenhouse("Estufa")` | Cria ambiente e popula percepts iniciais |
| 3 | `Channel("Greenhouse")` | Cria canal de comunicação nomeado |
| 4 | Instanciação dos agentes | Registro automático no Admin; Goal inicial no coordenador |
| 5 | `Admin().connect_to(...)` | Liga cada agente ao ambiente e ao canal |
| 6 | `Admin().start_system()` | Inicia threads; bloqueia até encerramento |

### 6.2 Comportamento do Admin em runtime

**Threads** — cada agente roda em thread própria. O Admin monitora `running_agents()` em loop com intervalo `cycle_speed`.

**Logging** — com `file_log=True`, cada execução gera arquivo numerado (`main_1.log.jsonl`, `main_2.log.jsonl`, ...). Logs incluem: ciclos BDI, intenções, mensagens, percepts e erros de plano.

**Print assíncrono** — saída colorida no console via fila (`print_queue`) processada por thread dedicada.

**Encerramento** — quando todos os agentes chamam `stop_cycle()` (via plano `shutdown` ou timeout idle), `running_agents()` retorna `False`, o Admin chama `stop_system()` e o programa termina.

### 6.3 Parâmetros de verbosidade dos agentes

Todos os agentes deste projeto usam:

```python
super().__init__(agent_name, show_exec=False, show_cycle=False)
```

Isso suprime detalhes de ciclo no console. O rastreamento completo fica nos logs JSONL, onde campos como `cycle`, `aplc_plans`, `running_intentions` e `saved_msgs` permitem reconstruir o fluxo BDI passo a passo.

### 6.4 Encerramento autônomo

O encerramento segue a cadeia BDI:

1. Coordenador esgota fila de tarefas → `_shutdown_system()`.
2. Broadcast `Belief("system_shutdown")` no canal `"Greenhouse"`.
3. Cada atuador ganha a Belief → executa plano `shutdown` → `self.stop_cycle()`.
4. Coordenador detecta `all_done` + idle >= 300 → `self.stop_cycle()`.
5. Admin detecta zero agentes rodando → `stop_system()`.

---

## 7. Mapeamento completo: primitivas MASPy → código do projeto

### 7.1 Inventário de imports MASPy

Todos os arquivos Python do projeto começam com `from maspy import *`. Símbolos efetivamente utilizados:

| Símbolo MASPy | Arquivos que usam |
|---------------|-------------------|
| `Admin` | `main.py` |
| `Agent` | `coordinator.py`, `climate.py`, `irrigation.py` |
| `Environment` | `environment.py` |
| `Channel` | `main.py` (+ constante `CHANNEL` nos agentes) |
| `Percept` | `environment.py` |
| `Belief` | todos os agentes |
| `Goal` | todos os agentes |
| `Any` | `environment.py`, todos os agentes (matching em planos) |
| `@pl`, `gain` | todos os agentes |
| `broadcast`, `tell`, `achieve` | todos os agentes |
| `add` (via `self.add`) | `coordinator.py` |
| `stop_cycle` (via `self.stop_cycle`) | todos os agentes |

### 7.2 Por arquivo

#### `greenhouse/main.py`

| Primitiva | Uso |
|-----------|-----|
| `Admin(file_log=True)` | Configura logging |
| `Greenhouse(...)` | Instancia Environment customizado |
| `Channel("Greenhouse")` | Instancia canal nomeado |
| `Admin().connect_to(agent, [env, channel])` | Conecta agentes a recursos |
| `Admin().start_system()` | Dispara execução bloqueante |

#### `greenhouse/environment.py`

| Primitiva | Uso |
|-----------|-----|
| `class Greenhouse(Environment)` | Subclasse do ambiente |
| `Percept(...)` | Representar leituras por zona |
| `self.create(...)` | Inicializar percepts |
| `self.get(Percept(..., Any, ...))` | Consultar zona por ID |
| `self.change(percept, values=...)` | Mutar temperatura/solo |
| `self.print(...)` | Log formatado do ambiente |

#### `greenhouse/agents/coordinator.py`

| Primitiva | Uso |
|-----------|-----|
| `class TaskCoordinator(Agent)` | Agente initiator do Contract-Net |
| `self.add(Goal("scan_zones"))` | Goal inicial |
| `@pl(gain, Goal("scan_zones"))` | Plano de varredura |
| `@pl(gain, Goal("submit_proposal", (Any, Any, Any)))` | Receber propostas |
| `@pl(gain, Belief("refuse_cfp", Any))` | Registrar recusas |
| `@pl(gain, Belief("task_completed", Any))` | Avançar fila |
| `self.send(broadcast, achieve, ...)` | Publicar CFP |
| `self.send(agent, tell, ...)` | Adjudicar/rejeitar |
| `self.get_anomalies()` | Consulta ao Environment |
| `on_idle()` | Timeout de adjudicação |
| `stop_cycle()` | Encerramento |

**Goals definidos:** `scan_zones`, `cfp`, `submit_proposal`

**Beliefs definidas:** `refuse_cfp`, `award_contract`, `reject_proposal`, `task_completed`, `system_shutdown`

#### `greenhouse/agents/climate.py`

| Primitiva | Uso |
|-----------|-----|
| `@pl(gain, Goal("cfp", (Any, Any, Any)))` | Avaliar CFP |
| `@pl(gain, Belief("award_contract", (Any, Any, Any)))` | Executar contrato |
| `@pl(gain, Belief("reject_proposal", Any))` | Notificar rejeição |
| `@pl(gain, Belief("system_shutdown"))` | Encerrar agente |
| `self.cool_zone(zone)` / `self.heat_zone(zone)` | Ações no Environment |
| `self.send(COORDINATOR, achieve/tell, ...)` | Comunicação |

#### `greenhouse/agents/irrigation.py`

Mesma estrutura do `ClimateActuator`, com:

- Capabilities: apenas `irrigate_zone`
- Ação de ambiente: `self.irrigate_zone(zone)`
- Orçamento: `water_reserve` em vez de `energy_budget`

### 7.3 Resumo de planos BDI por agente

| Agente | Plano | Trigger MASPy |
|--------|-------|---------------|
| TaskCoordinator | `scan_zones` | `gain Goal("scan_zones")` |
| TaskCoordinator | `receive_proposal` | `gain Goal("submit_proposal", (...))` |
| TaskCoordinator | `receive_refuse` | `gain Belief("refuse_cfp", ...)` |
| TaskCoordinator | `handle_task_completed` | `gain Belief("task_completed", ...)` |
| ClimateActuator | `evaluate_cfp` | `gain Goal("cfp", (...))` |
| ClimateActuator | `execute_contract` | `gain Belief("award_contract", (...))` |
| ClimateActuator | `proposal_rejected` | `gain Belief("reject_proposal", ...)` |
| ClimateActuator | `shutdown` | `gain Belief("system_shutdown")` |
| IrrigationActuator | (mesmos 4 planos) | (mesmos triggers) |

Total: **13 planos** registrados via `@pl` em 5 instâncias de agente.

---

## 8. Execução observada (evidência nos logs)

A análise abaixo baseia-se em [`logs/main_11.log.jsonl`](../logs/main_11.log.jsonl), execução bem-sucedida sem erros de plano.

### 8.1 Fase de bootstrap (system_time ~0.000–0.090s)

1. `Admin` inicia logging: `"Starting MASPY Logging - 2026.05.13"`.
2. `Environment:Estufa` cria três percepts `zone_status` (Z1=35°C, Z2=solo 15%, Z3=12°C).
3. `Channel:Greenhouse` é criado; canal `default` também (automático).
4. Cinco agentes conectados sequencialmente ao ambiente e ao canal.
5. Coord ganha `Goal("scan_zones")[self]` — evento registrado como `Adding Info`.

### 8.2 Varredura e primeira CFP (~0.096–0.660s)

1. **Ciclo 1 do Coord:** executa intenção `scan_zones()`.
2. Chama `get_anomalies()` → detecta 3 tarefas: `cool_zone`, `irrigate_zone`, `heat_zone`.
3. Emite CFP broadcast: `achieve Goal("cfp", (1, "Z1", "cool_zone"))`.
4. Channel entrega mensagem a Climate_1, Climate_2, Irrigation_1, Irrigation_2.
5. Goal `scan_zones` cleared com evento `success`.

### 8.3 Negociação da tarefa 1 — Z1 / cool_zone (~0.666–0.900s)

| Agente | Ação MASPy observada |
|--------|---------------------|
| Climate_1 | Executa `evaluate_cfp` → `achieve Goal("submit_proposal", (1, 12, 5))` |
| Climate_2 | Executa `evaluate_cfp` → `achieve Goal("submit_proposal", (1, 16, 5))` |
| Irrigation_1/2 | Executam `evaluate_cfp` → `tell Belief("refuse_cfp", 1)` |
| Coord | Recebe 2 propostas → adjudica Climate_1 (menor custo) |
| Coord | `tell Belief("award_contract", (1, "Z1", "cool_zone"))` → Climate_1 |
| Coord | `tell Belief("reject_proposal", 1)` → Climate_2 |
| Climate_1 | Executa `execute_contract` → `cool_zone("Z1")` → percept alterado: 35°C → 25°C |
| Climate_1 | `tell Belief("task_completed", 1)` → Coord |

### 8.4 Tarefas 2 e 3 — mesmo padrão BDI

**Tarefa 2 (Z2 / irrigate_zone):** Irrigation_1 vence com custo 13; Climate agents recusam por capability.

**Tarefa 3 (Z3 / heat_zone):** Climate_1 vence com custo 16; aquece 12°C → 22°C.

### 8.5 Encerramento (~2.035s)

1. Coord: fila vazia → `_shutdown_system()`.
2. Broadcast `tell Belief("system_shutdown")`.
3. Todos os agentes executam plano `shutdown` → `stop_cycle()`.
4. Admin: `"Ending MASPY Program"` → `"MASPY Program Ended"`.

### 8.6 Métricas da execução

| Métrica | Valor |
|---------|-------|
| Tempo simulado total | ~2,0 segundos |
| Agentes ativos | 5 |
| Negociações Contract-Net | 3 |
| Linhas de log | ~400 |
| Erros de plano | 0 |

### 8.7 Correção histórica relevante

Em execuções anteriores (`logs/main_8.log.jsonl`), o plano `evaluate_cfp` falhava com:

```
TypeError: evaluate_cfp() missing 2 required positional arguments: 'zone' and 'task_type'
```

Causa: assinatura incompatível com a forma como o MASPy passa argumentos (`*intention.args` como tupla única). A versão atual do código usa `cfp_data` desempacotado corretamente, conforme descrito na seção 3.4.

---

## 9. O que o MASPy oferece mas este projeto não utiliza

Para evitar confusão ao explorar a documentação oficial ou o código-fonte do framework:

| Recurso MASPy | Descrição | Por que não aparece aqui |
|---------------|-----------|--------------------------|
| `maspy.learning` | Modelagem de ambiente e ML | Projeto usa regras determinísticas, não aprendizado |
| `askOne`, `askAll`, `askOneReply`, `askAllReply` | Protocolos de consulta | Negociação usa apenas tell/achieve |
| `tellHow`, `askHow`, `untellHow` | Compartilhamento de planos | Planos são estáticos, definidos em código |
| `@action`, dataclass `Action` | Modelagem formal de ações | Ações são métodos Python simples no Environment |
| `@atomic` | Planos atômicos (sem interrupção) | Não necessário para o fluxo sequencial adotado |
| `instant_mail=True` | Processar mensagem imediatamente | Mensagens processadas por ciclo |
| `Admin(recording=True)` | Gravação/replay de execução | Apenas `file_log=True` é usado |
| `focus`, `ignore` | Controle de atenção a Goals | Goals gerenciados implicitamente pelos planos |
| Matching de contexto complexo em `@pl` | Condições extras no trigger | Todos os planos usam contexto vazio (`None`) |
| `EnvModel` | Modelo aprendido do ambiente | Ambiente totalmente especificado |

O pacote `maspy-ml` inclui capacidades de machine learning no namespace `maspy.learning`, mas **este projeto utiliza apenas o núcleo BDI** do framework.

---

## 10. Comparação com exemplos oficiais do MASPy

O repositório [laca-is/MASPY](https://github.com/laca-is/MASPY) traz exemplos clássicos de SMA em BDI:

| Exemplo típico MASPy | Domínio | Mecanismo de coordenação |
|---------------------|---------|--------------------------|
| Estacionamento | Alocação de vagas | Planos reativos a percepts |
| Tráfego | Semáforos e veículos | Comunicação entre agentes |
| **Este projeto** | Estufa inteligente | **Contract-Net sobre Goals/Beliefs** |

Semelhanças com os exemplos oficiais:

- Mesma estrutura: `Admin` + `Environment` + `Agent` + `@pl`.
- Mesmo ciclo BDI de percepção → evento → plano → ação.
- Mesmo mecanismo de logging e conexão via `connect_to`.

Diferenças distintivas deste projeto:

- **Protocolo de negociação explícito** (Contract-Net) implementado como convenção sobre speech acts, não como primitiva nativa do MASPy.
- **Múltiplas instâncias** do mesmo tipo de agente competindo por contratos.
- **Encerramento autônomo** coordenado via Belief broadcast.
- **Cenário de domínio original** (agricultura/control ambiental), distinto dos demos de estacionamento e tráfego.

O MASPy fornece o **substrato BDI e comunicacional**; o Contract-Net é **lógica de aplicação** construída sobre Goals e Beliefs.

---

## 11. Referências e leitura complementar

### 11.1 Framework MASPy

- [MASPY — GitHub](https://github.com/laca-is/MASPY) — repositório oficial, exemplos e documentação
- Pacote PyPI: `maspy-ml` (requerido em [`requirements.txt`](../requirements.txt))

### 11.2 Protocolo implementado

- Smith, R.G. (1980). *The Contract Net Protocol: High-Level Communication and Control in a Distributed Problem Solver.* — base teórica da negociação implementada pelo coordenador.

### 11.3 Paradigma BDI

- Rao, A.S.; Georgeff, M.P. (1995). *BDI Agents: From Theory to Practice.* — fundamentação do ciclo Belief-Desire-Intention que o MASPy implementa.

### 11.4 Documentação interna do projeto

| Documento | Conteúdo |
|-----------|----------|
| [`README.md`](../README.md) | Visão geral, instalação, critérios atendidos |
| [`docs/analise-codigo-estufa.md`](analise-codigo-estufa.md) | Walkthrough completo do código, fase por fase |
| [`docs/relatorio-implementacao.md`](relatorio-implementacao.md) | Relatório de entrega, arquitetura e resultados |
| [`logs/main_*.log.jsonl`](../logs/) | Evidência de execução do ciclo BDI |

### 11.5 Como reproduzir e inspecionar o MASPy em ação

```bash
pip install -r requirements.txt
python -m greenhouse.main
```

Após execução, abra o log mais recente em `logs/main_N.log.jsonl` e busque por:

- `"Executing Intention"` — planos BDI sendo executados
- `"broadcasting achieve"` — CFPs enviados
- `"Changing Percept"` — mutações no ambiente
- `"cleared"` — Goals cumpridos com sucesso

---

## Apêndice A — Glossário MASPy

| Termo | Significado |
|-------|-------------|
| **Admin** | Singleton orquestrador do sistema multiagente |
| **Agent** | Entidade BDI autônoma com planos e ciclo de execução |
| **Belief** | Crença — informação que o agente passa a acreditar |
| **Goal** | Objetivo — intenção a ser alcançada |
| **Plan** | Regra reativa `@pl` que associa evento a ação |
| **Intention** | Instância de execução de um plano para um evento |
| **Percept** | Unidade de estado observável do Environment |
| **Channel** | Canal de comunicação assíncrona entre agentes |
| **Speech act** | Tipo de performativa de comunicação (tell, achieve, ...) |
| **gain / lose / success** | Tipos de evento BDI |
| **Any** | Wildcard para matching parcial em triggers de planos |
| **stop_cycle()** | Sinaliza encerramento do ciclo BDI do agente |
| **on_idle()** | Hook chamado quando agente não tem planos ativos |

## Apêndice B — Checklist: "Estou usando MASPy corretamente?"

| Prática | Este projeto |
|---------|--------------|
| Importar via `from maspy import *` | Sim |
| Estender `Agent` para cada tipo de agente | Sim |
| Estender `Environment` para o mundo simulado | Sim |
| Registrar planos com `@pl(gain, ...)` | Sim |
| Usar `self.send()` para comunicação | Sim |
| Conectar agentes via `Admin().connect_to()` | Sim |
| Handlers recebem `(self, src, dados)` — não args separados para tuplas | Sim (após correção) |
| Goals para pedidos, Beliefs para fatos | Sim |
| Encerrar com `stop_cycle()` | Sim |

---

*Relatório gerado para o repositório projeto_tres_ia — SMA de Estufa Inteligente com Contract-Net.*
