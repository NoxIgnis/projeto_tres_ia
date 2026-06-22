# SMA de Estufa Inteligente com Contract-Net (MASPy)

Sistema Multiagente (SMA) autônomo para controle ambiental de uma estufa simulada, implementado com o framework [MASPY](https://github.com/laca-is/MASPY) (paradigma BDI).

## Cenário

Uma estufa com três zonas (`Z1`, `Z2`, `Z3`) monitora temperatura, umidade do ar e umidade do solo. Condições iniciais degradadas disparam tarefas corretivas **sem intervenção humana**:

| Zona | Condição inicial | Tarefa delegada |
|------|------------------|-----------------|
| Z1   | Temperatura alta (35°C) | `cool_zone` |
| Z2   | Solo seco (15%) | `irrigate_zone` |
| Z3   | Temperatura baixa (12°C) | `heat_zone` |

O coordenador detecta anomalias, publica CFP (Call For Proposals) via Contract-Net, recebe propostas dos atuadores, adjudica ao menor custo e o vencedor executa a ação no ambiente.

## Agentes

| Tipo | Papel | Instâncias |
|------|-------|------------|
| `TaskCoordinator` | Initiator do Contract-Net; monitora e adjudica | 1 |
| `ClimateActuator` | Participant; resfriar/aquecer | 2 |
| `IrrigationActuator` | Participant; irrigar | 2 |

## Protocolo Contract-Net

1. **CFP** — Coordinator envia `Goal("cfp", ...)` em broadcast no canal `Greenhouse`
2. **Propose / Refuse** — Participants avaliam capacidade e enviam `Goal("submit_proposal", ...)` ou `Belief("refuse_cfp", ...)`
3. **Award / Reject** — Coordinator seleciona menor custo, envia `Belief("award_contract", ...)` ao vencedor e `Belief("reject_proposal", ...)` aos demais
4. **Execute** — Vencedor executa ação no `Greenhouse` e informa `Belief("task_completed", ...)`
5. **Repetir** — Próxima tarefa até esgotar a fila; encerramento autônomo via `Belief("system_shutdown")`

## Requisitos

- Python 3.12+
- maspy-ml >= 0.6.4

## Instalação e execução

```bash
pip install -r requirements.txt
python -m greenhouse.main
```

## Estrutura do projeto

```
greenhouse/
├── main.py              # Bootstrap do sistema
├── environment.py       # Ambiente Greenhouse (percepts e ações)
└── agents/
    ├── coordinator.py   # TaskCoordinator (Initiator)
    ├── climate.py       # ClimateActuator (Participant)
    └── irrigation.py    # IrrigationActuator (Participant)
```

## Exemplo de saída

```
Agent:Coord> Escaneando zonas da estufa...
Agent:Coord> CFP broadcast: task_id=1, zona=Z1, tipo=cool_zone
Agent:Climate_1> Proposta para CFP 1: cool_zone em Z1, custo=12, eta=5min
Agent:Climate_2> Proposta para CFP 1: cool_zone em Z1, custo=16, eta=5min
Agent:Coord> Adjudicacao: tarefa 1 -> Climate_1 (menor custo=12, ...)
Environment:Estufa> Climate_1 resfriou Z1: 35C -> 25C
...
Agent:Coord> Todas as tarefas concluidas. Encerrando sistema.
```

## Critérios atendidos

- 3 tipos de agentes (Coordinator, Climate, Irrigation)
- 2+ instâncias por tipo de participant executando simultaneamente
- Troca de mensagens via canal `Greenhouse` (tell / achieve / broadcast)
- Negociação Contract-Net completa e autônoma
- Cenário distinto dos exemplos oficiais do MASPy (estacionamento, tráfego, etc.)

## Referências

- [MASPY GitHub](https://github.com/laca-is/MASPY)
- Smith, R.G. (1980). The Contract Net Protocol
- Documentação local em `docs/` (artigos WESAAC sobre MASPY)
