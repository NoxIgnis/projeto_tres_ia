# Relatório de Implementação — SMA de Estufa Inteligente com Contract-Net

**Projeto:** Sistema Multiagente (SMA) autônomo para controle ambiental de estufa simulada  
**Framework:** [MASPy](https://github.com/laca-is/MASPY) (paradigma BDI)  
**Linguagem:** Python 3.12+  
**Data do relatório:** Junho de 2026

---

## 1. Resumo executivo

Este projeto implementa um **Sistema Multiagente (SMA)** que monitora e corrige automaticamente condições ambientais degradadas em uma estufa simulada com três zonas (`Z1`, `Z2`, `Z3`). O sistema opera **sem intervenção humana**: detecta anomalias, delega tarefas corretivas via **protocolo Contract-Net** (Smith, 1980), adjudica contratos ao agente de menor custo e encerra-se quando todas as correções são concluídas.

**Stack tecnológica:** Python 3.12+, biblioteca `maspy-ml` (>= 0.6.4).

**Resultado observado em execução:** três anomalias detectadas, três negociações Contract-Net realizadas, três ações executadas no ambiente e encerramento autônomo do sistema em aproximadamente 1,9 segundo de tempo simulado.

**Escopo do código:** ~350 linhas de Python distribuídas em 5 arquivos, 5 agentes ativos, 1 ambiente e 1 canal de comunicação.

---

## 2. Contexto e motivação

### 2.1 Problema

Estufas agrícolas exigem monitoramento contínuo de variáveis ambientais — temperatura, umidade do ar e umidade do solo — para garantir condições ideais de cultivo. Em cenários reais, múltiplos atuadores (sistemas de climatização, irrigação) podem executar ações corretivas, mas a decisão de *quem* executa *qual* tarefa envolve restrições de capacidade, custo e disponibilidade de recursos.

### 2.2 Abordagem adotada

Em vez de um controlador centralizado rígido, o projeto modela a estufa como um **ecossistema de agentes autônomos** que negociam tarefas via **Contract-Net**: o coordenador publica chamadas de proposta (CFP), os atuadores competem com base em custo e capacidade, e o vencedor executa a ação no ambiente compartilhado.

### 2.3 Cenário inicial

A estufa inicia com condições degradadas em todas as três zonas, definidas em `INITIAL_ZONES` no arquivo `greenhouse/environment.py`:

| Zona | Temperatura | Umidade do ar | Umidade do solo | Anomalia detectada | Tarefa delegada |
|------|-------------|---------------|-----------------|--------------------|-----------------|
| Z1   | 35°C        | 60%           | 50%             | Temperatura acima do limite (28°C) | `cool_zone` |
| Z2   | 24°C        | 55%           | 15%             | Solo abaixo do mínimo (40%) | `irrigate_zone` |
| Z3   | 12°C        | 50%           | 45%             | Temperatura abaixo do limite (18°C) | `heat_zone` |

**Limites de referência configurados:**

- `TEMP_MIN = 18°C` — temperatura mínima aceitável
- `TEMP_MAX = 28°C` — temperatura máxima aceitável
- `SOIL_MOISTURE_MIN = 40%` — umidade mínima do solo

A função `needed_task(temp, soil)` determina qual tarefa é necessária com base nesses limites, priorizando temperatura sobre solo.

---

## 3. Arquitetura do sistema

### 3.1 Visão geral dos componentes

O sistema é composto por três camadas interconectadas:

```
[TaskCoordinator] <-- tell / achieve / broadcast --> [Channel: Greenhouse]
        |                                                      |
        v                                                      v
[Greenhouse Environment]          [Climate_1, Climate_2, Irrigation_1, Irrigation_2]
```

- **Ambiente (`Greenhouse`):** mantém o estado físico da estufa via percepts `zone_status` e expõe ações (`cool_zone`, `heat_zone`, `irrigate_zone`).
- **Canal (`Greenhouse`):** meio de comunicação assíncrona entre todos os agentes.
- **Coordenador (`TaskCoordinator`):** initiator do Contract-Net; monitora anomalias, publica CFPs e adjudica contratos.
- **Atuadores (`ClimateActuator`, `IrrigationActuator`):** participants que avaliam CFPs, enviam propostas e executam contratos adjudicados.

### 3.2 Agentes e instâncias

| Tipo de agente | Papel | Instâncias | Parâmetros distintos |
|----------------|-------|------------|----------------------|
| `TaskCoordinator` | Initiator; monitora e adjudica | 1 (`Coord`) | — |
| `ClimateActuator` | Participant; resfriar/aquecer | 2 (`Climate_1`, `Climate_2`) | `energy_budget`: 50 / 80; `base_cost`: 10 / 14 |
| `IrrigationActuator` | Participant; irrigar | 2 (`Irrigation_1`, `Irrigation_2`) | `water_reserve`: 100 / 60; `base_cost`: 8 / 12 |

Perfis distintos entre instâncias do mesmo tipo permitem **competição real** na negociação: agentes com menor `base_cost` tendem a propor custos menores e vencer adjudicações.

### 3.3 Bootstrap do sistema

O arquivo `greenhouse/main.py` inicializa o SMA:

1. Ativa logging via `Admin(file_log=True)` (gera arquivos em `logs/`).
2. Cria o ambiente `Greenhouse("Estufa")` e o canal `Channel("Greenhouse")`.
3. Instancia o coordenador e os quatro atuadores com perfis diferenciados.
4. Conecta todos os agentes ao ambiente e ao canal via `Admin().connect_to(...)`.
5. Inicia o ciclo de execução com `Admin().start_system()`.

---

## 4. Paradigma BDI e framework MASPy

### 4.1 BDI (Belief-Desire-Intention)

Cada agente segue o ciclo BDI implementado pelo MASPy:

| Elemento | Representação no projeto | Exemplos |
|----------|--------------------------|----------|
| **Beliefs** (crenças) | Percepts do ambiente e mensagens recebidas | `zone_status`, `refuse_cfp`, `award_contract`, `reject_proposal`, `task_completed`, `system_shutdown` |
| **Desires/Goals** (objetivos) | Metas a alcançar | `scan_zones`, `cfp`, `submit_proposal` |
| **Plans** (planos) | Regras `@pl(gain, ...)` que reagem a eventos | `scan_zones()`, `evaluate_cfp()`, `execute_contract()`, etc. |

### 4.2 Comunicação entre agentes

A comunicação segue atos de fala inspirados no padrão FIPA, mediados pelo canal `Greenhouse`:

| Ato | Uso no projeto |
|-----|----------------|
| `broadcast` + `achieve` | Coordenador publica CFP para todos os participants |
| `achieve` | Participants enviam propostas ao coordenador |
| `tell` | Coordenador envia adjudicação, rejeição ou encerramento; participants reportam conclusão ou recusa |

### 4.3 Ciclo de vida do agente

Cada agente executa ciclos BDI contínuos: percebe o ambiente, processa mensagens na caixa de correio, seleciona intenções e executa planos. O encerramento ocorre via `stop_cycle()` quando o agente recebe `Belief("system_shutdown")` ou atinge limite de idle.

---

## 5. Protocolo Contract-Net — fluxo completo

O protocolo Contract-Net (Smith, 1980) coordena a delegação de tarefas entre um **initiator** (coordenador) e **participants** (atuadores). A implementação cobre as cinco fases do protocolo:

### Fase 1 — CFP (Call For Proposals)

O coordenador detecta anomalias via `get_anomalies()`, enfileira as tarefas e publica a primeira CFP em broadcast:

```python
self.send(broadcast, achieve, Goal("cfp", (task_id, zone, task_type)), CHANNEL)
```

Cada CFP contém: identificador da tarefa, zona afetada e tipo de ação necessária.

### Fase 2 — Propose / Refuse

Cada participant avalia o CFP no plano `evaluate_cfp`:

- **Recusa** (`Belief("refuse_cfp", task_id)`) se a tarefa está fora de suas capacidades ou se o custo calculado excede o orçamento (`energy_budget` ou `water_reserve`).
- **Proposta** (`Goal("submit_proposal", (task_id, cost, eta))`) se capaz e dentro do orçamento.

### Fase 3 — Award / Reject

O coordenador coleta propostas e adjudica ao agente de **menor custo**:

```python
winner_agent, cost, eta = min(proposals, key=lambda item: item[1])
```

Envia `Belief("award_contract", (task_id, zone, task_type))` ao vencedor e `Belief("reject_proposal", task_id)` aos demais proponentes.

**Critérios de adjudicação:**

- Disparo imediato ao receber **2 ou mais propostas** válidas.
- Disparo por timeout após **150 ciclos idle** (`EVALUATION_IDLE_THRESHOLD`) caso propostas cheguem lentamente.
- Se nenhuma proposta válida for recebida, a tarefa é descartada e o coordenador avança para a próxima CFP.

### Fase 4 — Execute

O vencedor executa a ação correspondente no ambiente (`cool_zone`, `heat_zone` ou `irrigate_zone`), deduz o custo do orçamento e informa o coordenador:

```python
self.send(COORDINATOR, tell, Belief("task_completed", task_id), CHANNEL)
```

### Fase 5 — Repetir / Shutdown

Ao receber `task_completed`, o coordenador emite a próxima CFP da fila. Quando a fila esgota, publica `Belief("system_shutdown")` em broadcast e todos os agentes encerram.

**Observação:** as tarefas são processadas **sequencialmente** — apenas uma CFP ativa por vez.

---

## 6. Modelo de custo e competição

A negociação baseia-se em um modelo de custo determinístico que varia por agente, zona e tipo de tarefa.

### 6.1 Fórmulas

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

**Penalidades por zona** (`ZONE_PENALTY`):

| Zona | Penalidade |
|------|------------|
| Z1   | 2          |
| Z2   | 5          |
| Z3   | 3          |

### 6.2 Exemplo numérico — Tarefa 1 (Z1, cool_zone)

| Agente | Cálculo | Custo | Resultado |
|--------|---------|-------|-----------|
| Climate_1 | 10 + 2×1 | 12 | **Vencedor** |
| Climate_2 | 14 + 2×1 | 16 | Proposta rejeitada |
| Irrigation_1 | — | — | Recusa (fora de capacidade) |
| Irrigation_2 | — | — | Recusa (fora de capacidade) |

### 6.3 Exemplo numérico — Tarefa 2 (Z2, irrigate_zone)

| Agente | Cálculo | Custo | Resultado |
|--------|---------|-------|-----------|
| Irrigation_1 | 8 + 5 | 13 | **Vencedor** |
| Irrigation_2 | 12 + 5 | 17 | Proposta rejeitada |
| Climate_1 / Climate_2 | — | — | Recusa (fora de capacidade) |

### 6.4 Exemplo numérico — Tarefa 3 (Z3, heat_zone)

| Agente | Cálculo | Custo | Resultado |
|--------|---------|-------|-----------|
| Climate_1 | 10 + 3×2 | 16 | **Vencedor** |
| Climate_2 | 14 + 3×2 | 20 | Proposta rejeitada |
| Irrigation_1 / Irrigation_2 | — | — | Recusa (fora de capacidade) |

O ETA (tempo estimado) é informado nas propostas (5 min para clima, 8 min para irrigação), mas **não é utilizado na adjudicação** — apenas o custo determina o vencedor.

---

## 7. Ambiente simulado

A classe `Greenhouse` estende `Environment` do MASPy e modela o estado físico da estufa.

### 7.1 Percepts

Cada zona possui um percept `zone_status` com a tupla `(zone_id, temperatura, umidade_ar, umidade_solo)`. Os agentes conectados ao ambiente recebem esses percepts automaticamente no ciclo de revisão de crenças.

### 7.2 Detecção de anomalias

O método `get_anomalies(agt)` itera sobre todas as zonas, consulta os percepts atuais e aplica `needed_task(temp, soil)` para identificar tarefas pendentes. Retorna uma lista de tuplas `(zona, tipo_tarefa)`.

### 7.3 Ações e efeitos

| Ação | Efeito | Limites |
|------|--------|---------|
| `cool_zone(agt, zone)` | Reduz temperatura em 10°C | Mínimo: 18°C |
| `heat_zone(agt, zone)` | Aumenta temperatura em 10°C | Máximo: 28°C |
| `irrigate_zone(agt, zone)` | Aumenta umidade do solo em 35% | Máximo: 100% |

As ações atualizam o percept correspondente via `self.change(percept, values=...)` e registram o efeito no log do ambiente.

---

## 8. Execução observada — evidências

A execução documentada abaixo corresponde ao log `logs/main_11.log.jsonl`, representativo das 11 execuções registradas no projeto.

### 8.1 Sequência de eventos

1. **Inicialização:** estufa criada com percepts degradados em Z1, Z2 e Z3.
2. **Scan:** coordenador detecta três tarefas: `[('Z1', 'cool_zone'), ('Z2', 'irrigate_zone'), ('Z3', 'heat_zone')]`.
3. **Negociação e execução** das três tarefas em sequência.
4. **Encerramento:** coordenador emite `system_shutdown`; todos os 5 agentes param.

### 8.2 Resultados por tarefa

| Tarefa | Zona | Tipo | Vencedor | Custo | ETA | Efeito no ambiente |
|--------|------|------|----------|-------|-----|-------------------|
| 1 | Z1 | `cool_zone` | Climate_1 | 12 | 5 min | 35°C → 25°C |
| 2 | Z2 | `irrigate_zone` | Irrigation_1 | 13 | 8 min | solo 15% → 50% |
| 3 | Z3 | `heat_zone` | Climate_1 | 16 | 5 min | 12°C → 22°C |

### 8.3 Estado final das zonas

| Zona | Temperatura final | Umidade do solo final | Dentro dos limites? |
|------|-------------------|-----------------------|---------------------|
| Z1   | 25°C              | 50%                   | Sim (temp ≤ 28°C) |
| Z2   | 24°C              | 50%                   | Sim (solo ≥ 40%) |
| Z3   | 22°C              | 45%                   | Sim (temp ≥ 18°C) |

### 8.4 Trecho representativo do log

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

Tempo total simulado: aproximadamente **1,9 segundo**.

---

## 9. Critérios de requisito atendidos

| Critério | Status | Evidência |
|----------|--------|-----------|
| 3 tipos de agentes distintos | Atendido | `TaskCoordinator`, `ClimateActuator`, `IrrigationActuator` |
| 2+ instâncias por tipo participant | Atendido | 2 Climate + 2 Irrigation executando simultaneamente |
| Troca de mensagens via canal dedicado | Atendido | Canal `Greenhouse` com `tell`, `achieve`, `broadcast` |
| Negociação Contract-Net completa | Atendido | CFP → Propose/Refuse → Award/Reject → Execute → Shutdown |
| Operação autônoma sem input humano | Atendido | Detecção, negociação, execução e encerramento automáticos |
| Cenário original (distinto dos exemplos MASPy) | Atendido | Estufa inteligente vs. estacionamento, tráfego, etc. |
| Logging de execução | Atendido | 11 execuções registradas em `logs/main_*.log.jsonl` |

---

## 10. Estrutura do projeto e execução

### 10.1 Árvore de arquivos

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
│   └── relatorio-implementacao.md
├── logs/                    # Logs JSONL de execuções
├── requirements.txt
└── README.md
```

### 10.2 Requisitos

- Python 3.12 ou superior
- `maspy-ml >= 0.6.4`

### 10.3 Como executar

```bash
pip install -r requirements.txt
python -m greenhouse.main
```

A execução gera saída no console e, com `Admin(file_log=True)`, um arquivo de log em `logs/`.

---

## 11. Limitações e extensões futuras

### 11.1 Limitações atuais

- **Processamento sequencial:** apenas uma CFP ativa por vez; tarefas independentes (ex.: Z1 e Z2) não são negociadas em paralelo.
- **Adjudicação simplificada:** apenas o custo determina o vencedor; o ETA informado nas propostas não influencia a decisão.
- **Simulação estática:** não há re-scan periódico do ambiente após cada ação; o coordenador confia na fila inicial de anomalias.
- **Modelo físico simplificado:** ações têm efeito fixo (+/-10°C, +35% solo) sem modelagem de inércia térmica ou evaporação.
- **Sem persistência:** estado da estufa e orçamentos dos agentes existem apenas em memória durante a execução.

### 11.2 Possíveis extensões

- CFPs paralelos para tarefas em zonas distintas.
- Reavaliação periódica do ambiente com novo `scan_zones` após cada execução.
- Critério de adjudicação multi-atributo (custo + ETA + histórico de falhas).
- Integração com sensores IoT reais via API.
- Interface gráfica para visualização do estado da estufa e das negociações.

---

## 12. Referências

- LACÁ, R. et al. [MASPY GitHub](https://github.com/laca-is/MASPY) — framework BDI para sistemas multiagente em Python.
- SMITH, R. G. (1980). *The Contract Net Protocol: High-Level Communication and Control in a Distributed Problem Solver.* IEEE Transactions on Computers, C-29(12), 1104–1113.
- README do projeto: [`README.md`](../README.md).

---

## Apêndice A — Mapeamento relatório → slides sugeridos

Este apêndice indica como cada seção do relatório pode ser convertida em slides para apresentação. O relatório **não inclui slides** — serve apenas como base de conteúdo.

| Seção do relatório | Slide sugerido | Conteúdo principal |
|--------------------|----------------|-------------------|
| 1. Resumo executivo | Título + objetivo | Nome do projeto, stack, resultado em uma frase |
| 2. Contexto e motivação | Problema e cenário | Tabela de condições iniciais degradadas |
| 3. Arquitetura | Componentes e agentes | Diagrama textual, tabela de agentes e instâncias |
| 4. BDI e MASPy | Fundamentação teórica | Tabela Beliefs/Goals/Plans, atos de comunicação |
| 5. Contract-Net | Fluxo do protocolo | 5 fases numeradas com mensagens trocadas |
| 6. Modelo de custo | Negociação e competição | Fórmulas + exemplo numérico da tarefa 1 |
| 7. Ambiente simulado | Percepts e ações | Tabela de ações e efeitos |
| 8. Execução observada | Demo / resultados | Tabela de resultados + trecho de log |
| 9. Critérios atendidos | Checklist de entrega | Tabela critério × status |
| 10. Estrutura e execução | Repositório | Árvore de arquivos + comando de execução |
| 11. Limitações | Conclusões e próximos passos | Lista de limitações e extensões |
| 12. Referências | Referências | Links e citação Smith (1980) |

**Total sugerido:** 10 a 12 slides, dependendo da agregação de seções.

---

## Apêndice B — Inventário de mensagens do protocolo

| Mensagem | Tipo | Remetente | Destinatário | Momento |
|----------|------|-----------|--------------|---------|
| `Goal("cfp", (id, zone, type))` | achieve (broadcast) | Coordenador | Todos | Publicação de CFP |
| `Goal("submit_proposal", (id, cost, eta))` | achieve | Participant | Coordenador | Proposta enviada |
| `Belief("refuse_cfp", id)` | tell | Participant | Coordenador | Recusa de CFP |
| `Belief("award_contract", (id, zone, type))` | tell | Coordenador | Vencedor | Adjudicação |
| `Belief("reject_proposal", id)` | tell | Coordenador | Perdedores | Rejeição |
| `Belief("task_completed", id)` | tell | Vencedor | Coordenador | Tarefa concluída |
| `Belief("system_shutdown")` | tell (broadcast) | Coordenador | Todos | Encerramento |
