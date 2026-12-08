# Roteiro de Apresentação — Sistema de Reservas com Observabilidade

Este roteiro guia a gravação do vídeo de demonstração acadêmica.
Execute cada teste na sequência indicada. Todos os containers devem estar em execução.

## Pré-requisitos

```bash
# Iniciar o ambiente (executar uma única vez antes da gravação)
docker compose up -d --build

# Verificar que todos os containers estão UP
docker compose ps

# Aguardar ~30 segundos para que o Django termine as migrações
docker compose logs -f web
# Aguardar a mensagem: "Iniciando Gunicorn..."
```

**Endereços:**
| Serviço       | URL                         |
|---------------|---------------------------  |
| Aplicação     | http://localhost:8000       |
| Prometheus    | http://localhost:9090       |
| Grafana       | http://localhost:3000       |
| Métricas      | http://localhost:8000/metrics |
| Health Check  | http://localhost:8000/health/ |

**Credenciais do Grafana:** usuário `admin`, senha `admin123`

---

## Teste 1 — Funcionamento do Sistema

**Objetivo:** demonstrar cadastro de recurso, criação de reserva e persistência.

1. Abrir http://localhost:8000
2. Clicar em **Recursos** → **+ Novo Recurso**
3. Preencher:
   - Nome: `Sala de Reuniões 01`
   - Tipo: `Sala`
   - Descrição: `Sala principal do bloco A`
   - Marcar como ativo
   - Clicar **Cadastrar Recurso**
4. Clicar em **+ Nova Reserva**
5. Preencher:
   - Recurso: `Sala de Reuniões 01`
   - Responsável: `João Silva`
   - Data: (data futura)
   - Horário Inicial: `14:00`
   - Horário Final: `15:00`
   - Clicar **Criar Reserva**
6. Mostrar a reserva na listagem em **Reservas**
7. Demonstrar persistência no PostgreSQL:

```bash
docker compose exec db psql -U reservas_user -d reservas_db -c \
  "SELECT id, responsible_name, reservation_date, start_time, end_time, status FROM reservas_reservation ORDER BY id DESC LIMIT 5;"
```

---

## Teste 2 — Métrica de Negócio

**Objetivo:** mostrar o incremento da métrica `reservas_criadas_total`.

1. Abrir http://localhost:8000/metrics em nova aba
2. Localizar a linha: `reservas_criadas_total`
3. Anotar o valor atual (ex.: `1.0`)
4. Criar uma nova reserva (ver Teste 1, passo 4–5)
5. Recarregar http://localhost:8000/metrics
6. Mostrar que `reservas_criadas_total` aumentou em 1

Verificação alternativa no Prometheus:
1. Abrir http://localhost:9090
2. Consultar: `reservas_criadas_total`
3. Clicar **Execute** e verificar o valor

---

## Teste 3 — Conflito de Reserva

**Objetivo:** mostrar validação de conflito e incremento de `reservas_conflitantes_total`.

1. Certificar que existe uma reserva para `Sala de Reuniões 01` às `14:00–15:00` (do Teste 1)
2. Abrir http://localhost:8000/metrics — anotar `reservas_conflitantes_total`
3. Tentar criar uma segunda reserva:
   - Mesmo recurso: `Sala de Reuniões 01`
   - Mesma data
   - Horário: `14:30–15:30` (conflito!)
4. Mostrar a mensagem de erro: *"Já existe uma reserva ativa para este recurso neste horário"*
5. Recarregar `/metrics` — mostrar que `reservas_conflitantes_total` aumentou

---

## Teste 4 — Logs

**Objetivo:** verificar que os eventos ficam registrados nos logs do container.

```bash
# Em terminal separado, iniciar streaming de logs
docker compose logs -f web
```

1. Criar uma reserva → observar linha `INFO ... Reserva criada: id=...`
2. Cancelar uma reserva → observar linha `INFO ... Reserva cancelada: id=...`
3. Tentar criar reserva conflitante → observar `WARNING ... Tentativa de reserva conflitante`
4. Mostrar data, hora, nível e mensagem em cada linha

---

## Teste 5 — Cenário de Erro

**Objetivo:** demonstrar erro proposital, log e métrica `application_errors_total`.

1. Abrir http://localhost:8000/metrics — anotar `application_errors_total`
2. Abrir http://localhost:8000/demo/error/ em nova aba
3. Mostrar resposta HTTP 500
4. Verificar log do container:

```bash
docker compose logs web | grep "demo/error"
```

5. Recarregar `/metrics` — mostrar incremento em `application_errors_total`
6. Abrir Grafana (http://localhost:3000) → Dashboard → painel **Erros da Aplicação** — mostrar variação

---

## Teste 6 — Latência

**Objetivo:** demonstrar rota lenta e impacto nas métricas de duração.

1. Abrir Grafana → Dashboard → painel **Tempo de Resposta HTTP**
2. Em nova aba, acessar http://localhost:8000/demo/slow/
3. Observar que a resposta demora ~3 segundos
4. Voltar ao Grafana — mostrar pico no percentil 95 do tempo de resposta
5. Verificar no Prometheus:

```
histogram_quantile(0.95, rate(http_request_duration_seconds_bucket{job="django"}[5m]))
```

---

## Teste 7 — Infraestrutura

**Objetivo:** mostrar métricas do Node Exporter no Grafana.

1. Abrir Grafana → Dashboard
2. Mostrar **Painel 7 — Utilização de CPU**
3. Mostrar **Painel 8 — Utilização de Memória**
4. Mostrar **Painel 9 — Utilização de Disco**
5. Mostrar **Painel 10 — Disponibilidade do Node Exporter** (valor: DISPONÍVEL)

Verificação no Prometheus:

```bash
# CPU
100 - (avg by (instance) (rate(node_cpu_seconds_total{mode="idle", job="node-exporter"}[5m])) * 100)

# Memória usada (%)
(1 - (node_memory_MemAvailable_bytes / node_memory_MemTotal_bytes)) * 100

# Disco (%)
(1 - (node_filesystem_avail_bytes{mountpoint="/"} / node_filesystem_size_bytes{mountpoint="/"})) * 100
```

---

## Teste 8 — Alerta

**Objetivo:** demonstrar alerta `ApplicationDown` disparado no Prometheus.

**Para disparar o alerta:**

```bash
# Parar o container da aplicação
docker compose stop web

# Aguardar 30-60 segundos (duração configurada: 30s)
# Verificar o alerta no Prometheus
```

1. Abrir http://localhost:9090/alerts
2. Mostrar alerta **ApplicationDown** em estado `FIRING`
3. Reiniciar o serviço:

```bash
docker compose start web
```

4. Aguardar ~1 minuto e mostrar que o alerta voltou a `OK`

**Alerta de Latência (alternativo):**

```bash
# Acessar /demo/slow/ várias vezes em sequência para elevar o p95
for i in 1 2 3 4 5; do curl http://localhost:8000/demo/slow/ & done
wait

# Verificar no Prometheus:
# histogram_quantile(0.95, rate(http_request_duration_seconds_bucket{job="django"}[5m]))
```

---

## Comandos Úteis para a Apresentação

```bash
# Ver todos os containers
docker compose ps

# Logs em tempo real
docker compose logs -f web

# Logs do Prometheus
docker compose logs -f prometheus

# Parar o ambiente
docker compose down

# Parar e remover volumes (apaga dados)
docker compose down -v

# Reiniciar apenas a aplicação
docker compose restart web

# Verificar targets no Prometheus
# Acesse: http://localhost:9090/targets
```

---

## Checklist Antes de Gravar

- [ ] `docker compose ps` mostra todos os containers como `Up (healthy)` ou `Up`
- [ ] http://localhost:8000 carrega normalmente
- [ ] http://localhost:8000/health/ retorna `{"status": "ok"}`
- [ ] http://localhost:8000/metrics retorna métricas no formato Prometheus
- [ ] http://localhost:9090/targets mostra todos os 3 targets como `UP`
- [ ] http://localhost:3000 — Grafana abre com o dashboard carregado
- [ ] Pelo menos 1 recurso cadastrado
- [ ] Pelo menos 1 reserva criada
