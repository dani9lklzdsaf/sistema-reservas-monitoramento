# Sistema de Reservas com Monitoramento e Observabilidade

Sistema web para gerenciamento de reservas de salas, laboratórios e equipamentos, com infraestrutura completa de monitoramento utilizando Prometheus e Grafana.

---

## Descrição

Permite cadastrar recursos disponíveis (salas, laboratórios, equipamentos) e realizar reservas com validação de conflitos de horário. O projeto demonstra, na prática, conceitos de observabilidade: métricas de negócio, métricas técnicas, logs estruturados, alertas e dashboard de monitoramento.

## Objetivo Acadêmico

Demonstrar a aplicação de técnicas de monitoramento e observabilidade em uma aplicação web real, com:

- Métricas de negócio (reservas criadas, canceladas, conflitantes, concluídas)
- Métricas técnicas (requisições HTTP, latência, erros)
- Logs estruturados com níveis INFO/WARNING/ERROR
- Dashboard Grafana com 10 painéis conectados a métricas reais
- Alertas Prometheus para disponibilidade e latência
- Monitoramento da infraestrutura via Node Exporter

---

## Tecnologias Utilizadas

| Tecnologia        | Versão   | Função                              |
|-------------------|----------|-------------------------------------|
| Python            | 3.11     | Linguagem principal                 |
| Django            | 4.2.16   | Framework web                       |
| PostgreSQL        | 15       | Banco de dados                      |
| Gunicorn          | 22.0.0   | Servidor WSGI                       |
| prometheus-client | 0.20.0   | Exposição de métricas               |
| Docker            | 24+      | Containerização                     |
| Docker Compose    | v2       | Orquestração dos serviços           |
| Prometheus        | 2.52.0   | Coleta e armazenamento de métricas  |
| Grafana           | 10.4.3   | Visualização e dashboard            |
| Node Exporter     | 1.8.1    | Métricas de infraestrutura Linux    |

---

## Arquitetura Geral

```
Navegador
    │
    ▼
[Django/Gunicorn :8000]
    │                │
    ▼                ▼
[PostgreSQL]    [/metrics endpoint]
                     │
                     ▼
              [Prometheus :9090] ◄── [Node Exporter :9100]
                     │
                     ▼
              [Grafana :3000]
```

---

## Estrutura das Pastas

```
sistema-reservas-observabilidade/
│
├── config/                   # Configurações do Django
│   ├── settings.py           # Contém OBSERVABILITY_REFERENCE
│   ├── urls.py
│   ├── wsgi.py
│   └── asgi.py
│
├── reservas/                 # Aplicação principal
│   ├── migrations/
│   ├── templates/reservas/   # Templates HTML
│   ├── models.py             # Resource, Reservation, ReservationHistory
│   ├── views.py              # Todas as views
│   ├── forms.py              # Formulários
│   ├── urls.py               # Rotas
│   ├── metrics.py            # Contadores Prometheus
│   ├── middleware.py         # Instrumentação HTTP automática
│   ├── admin.py
│   └── tests.py              # Testes automatizados
│
├── templates/                # Template base
│   └── base.html
│
├── prometheus/
│   ├── prometheus.yml        # Contém # observability-check-orion-7429
│   └── alerts.yml            # Regras de alerta
│
├── grafana/
│   └── provisioning/
│       ├── datasources/      # Configura Prometheus como fonte
│       └── dashboards/       # Dashboard JSON provisionado automaticamente
│
├── scripts/
│   └── entrypoint.sh         # Aguarda DB, migra, inicia Gunicorn
│
├── docs/
│   └── roteiro_apresentacao.md
│
├── Dockerfile                # Contém # reserva-nexus-5813
├── compose.yml
├── requirements.txt
├── .env.example
├── .env                      # NÃO versionar
├── .dockerignore
├── .gitignore
└── README.md
```

---

## Pré-requisitos

- Docker Engine 24+ instalado
- Docker Compose Plugin v2 (`docker compose` sem hífen)
- Portas livres: 8000, 3000, 9090, 9100

---

## Configuração do Ambiente

### 1. Clonar ou copiar o projeto

```bash
git clone <repositorio> sistema-reservas-observabilidade
cd sistema-reservas-observabilidade
```

### 2. Configurar o arquivo `.env`

```bash
cp .env.example .env
# Editar .env conforme necessário
```

### Variáveis do `.env`

| Variável                   | Descrição                        | Padrão                         |
|----------------------------|----------------------------------|--------------------------------|
| `SECRET_KEY`               | Chave secreta do Django          | (definir em produção)          |
| `DEBUG`                    | Modo debug                       | `True` (dev) / `False` (prod)  |
| `ALLOWED_HOSTS`            | Hosts permitidos                 | `localhost,127.0.0.1`          |
| `POSTGRES_DB`              | Nome do banco de dados           | `reservas_db`                  |
| `POSTGRES_USER`            | Usuário do PostgreSQL            | `reservas_user`                |
| `POSTGRES_PASSWORD`        | Senha do PostgreSQL              | `reservas_password`            |
| `POSTGRES_HOST`            | Host do banco (nome do serviço)  | `db`                           |
| `POSTGRES_PORT`            | Porta do PostgreSQL              | `5432`                         |
| `GF_SECURITY_ADMIN_USER`   | Usuário admin do Grafana         | `admin`                        |
| `GF_SECURITY_ADMIN_PASSWORD` | Senha admin do Grafana         | `admin123`                     |

---

## Como Iniciar o Projeto

```bash
docker compose up -d --build
```

Aguardar ~30–60 segundos para que todos os serviços inicializem.

### Verificar os Containers

```bash
docker compose ps
```

Todos os serviços devem aparecer como `Up` ou `Up (healthy)`.

### Verificar logs da aplicação

```bash
docker compose logs -f web
# Aguardar: "Iniciando Gunicorn..."
```

---

## Endereços de Acesso

| Serviço          | URL                           | Credenciais          |
|------------------|-------------------------------|----------------------|
| Aplicação        | http://localhost:8000         | —                    |
| Métricas         | http://localhost:8000/metrics | —                    |
| Health Check     | http://localhost:8000/health/ | —                    |
| Prometheus       | http://localhost:9090         | —                    |
| Grafana          | http://localhost:3000         | admin / admin123     |
| Node Exporter    | http://localhost:9100/metrics | —                    |

---

## Como Cadastrar Recursos

1. Acesse http://localhost:8000/recursos/novo/
2. Preencha nome, tipo, descrição
3. Clique em **Cadastrar Recurso**

Tipos disponíveis: Sala, Laboratório, Equipamento, Outro.

Para desativar um recurso que tem histórico de reservas, use o botão **Desativar** na listagem. Recursos com histórico não são excluídos, apenas desativados.

---

## Como Criar Reservas

1. Acesse http://localhost:8000/reservas/nova/
2. Selecione o recurso (apenas ativos aparecem)
3. Preencha responsável, data, horário inicial e final
4. Clique em **Criar Reserva**

**Validações aplicadas:**
- Horário final deve ser posterior ao inicial
- Recurso deve estar ativo
- Não pode haver sobreposição de horário com outra reserva ativa no mesmo recurso

---

## Como Provocar Conflitos

1. Crie uma reserva para um recurso em determinado horário
2. Tente criar outra reserva para o mesmo recurso, mesma data, com horário sobreposto
3. O sistema exibirá a mensagem de conflito
4. A métrica `reservas_conflitantes_total` será incrementada

---

## Como Visualizar Logs

```bash
# Logs em tempo real da aplicação
docker compose logs -f web

# Logs de todos os serviços
docker compose logs -f

# Últimas 100 linhas
docker compose logs --tail=100 web
```

Eventos registrados:
- `INFO` — criação, cancelamento, finalização de reservas
- `WARNING` — tentativas de reserva conflitante
- `ERROR` — falhas e erros da aplicação

---

## Como Executar a Rota de Erro

```bash
curl http://localhost:8000/demo/error/
# ou abrir no navegador
```

- Retorna HTTP 500
- Incrementa `application_errors_total`
- Registra no log: `ERROR ... Erro de demonstração disparado`
- Visível no painel **Erros da Aplicação** do Grafana

> **Atenção:** esta rota é exclusiva para demonstração. Remova ou proteja-a em produção.

---

## Como Executar a Rota de Lentidão

```bash
curl http://localhost:8000/demo/slow/
# ou abrir no navegador (aguardar ~3 segundos)
```

- Aguarda 3 segundos antes de responder
- Registra a duração em `http_request_duration_seconds`
- Visível no painel **Tempo de Resposta HTTP** do Grafana

---

## Como Visualizar Métricas

Acesse http://localhost:8000/metrics para ver todas as métricas no formato Prometheus.

Métricas de negócio:

| Métrica                       | Descrição                              |
|-------------------------------|----------------------------------------|
| `reservas_criadas_total`      | Total de reservas criadas              |
| `reservas_canceladas_total`   | Total de reservas canceladas           |
| `reservas_conflitantes_total` | Total de conflitos rejeitados          |
| `reservas_concluidas_total`   | Total de reservas finalizadas          |
| `application_errors_total`    | Total de erros HTTP 5xx                |

Métricas técnicas:

| Métrica                            | Descrição                           |
|------------------------------------|-------------------------------------|
| `http_requests_total`              | Requisições por método/endpoint/status |
| `http_request_duration_seconds`    | Histograma de duração das requisições |

---

## Como Verificar Alertas

1. Acesse http://localhost:9090/alerts
2. Os alertas configurados são:
   - **ApplicationDown** — dispara se Django ficar indisponível por 30s
   - **HighApplicationLatency** — dispara se p95 > 2s por 1 minuto
   - **HighErrorRate** — dispara se taxa de erros > 5/min por 1 minuto
   - **NodeExporterDown** — dispara se Node Exporter ficar indisponível por 30s

**Para disparar o alerta ApplicationDown:**

```bash
docker compose stop web
# Aguardar 30-60 segundos
# Verificar em http://localhost:9090/alerts
docker compose start web
```

---

## Como Executar os Testes

Os testes utilizam SQLite em memória (não requerem PostgreSQL).

**Localmente (com Python instalado):**

```bash
pip install -r requirements.txt
python manage.py test reservas --verbosity=2
```

**Dentro do container:**

```bash
docker compose exec web python manage.py test reservas --verbosity=2
```

---

## Como Parar os Containers

```bash
# Para os containers (mantém volumes e dados)
docker compose down

# Para os containers e remove volumes (apaga todos os dados)
docker compose down -v
```

---

## Como Reiniciar o Ambiente

```bash
docker compose restart

# Ou reconstruir as imagens
docker compose down
docker compose up -d --build
```

---

## Como Manter os Dados Persistentes

Os dados são armazenados em volumes Docker nomeados:

| Volume            | Conteúdo                        |
|-------------------|---------------------------------|
| `postgres_data`   | Banco de dados PostgreSQL       |
| `prometheus_data` | Dados históricos do Prometheus  |
| `grafana_data`    | Configurações e dados do Grafana|
| `static_files`    | Arquivos estáticos do Django    |

Os dados permanecem após `docker compose down`. Apenas `docker compose down -v` os remove.

---

## Como Implantar na VM Linux do Azure

### 1. Criar a VM Linux no Azure

- Recomendado: Ubuntu 22.04 LTS, mínimo 2 vCPUs, 4 GB RAM
- Abrir as seguintes portas nas regras de entrada (NSG):
  - `8000` — aplicação Django
  - `3000` — Grafana
  - `9090` — Prometheus (**restringir ao IP do administrador**)
  - `9100` — Node Exporter (**restringir à rede interna ou não expor**)

> **Segurança:** não disponibilize as portas 9090 e 9100 publicamente. Configure regras de firewall para permitir acesso apenas de IPs específicos, ou utilize túnel SSH.

### 2. Instalar Docker

```bash
# Atualizar pacotes
sudo apt-get update && sudo apt-get upgrade -y

# Instalar Docker
curl -fsSL https://get.docker.com | sudo sh

# Adicionar usuário ao grupo docker
sudo usermod -aG docker $USER

# Recarregar a sessão
newgrp docker

# Verificar
docker --version
docker compose version
```

### 3. Enviar ou clonar o repositório

```bash
# Se tiver Git configurado
git clone <url-do-repositorio> sistema-reservas-observabilidade
cd sistema-reservas-observabilidade

# Ou enviar via SCP do Windows
# scp -r .\sistema-reservas-observabilidade usuario@ip-da-vm:~/
```

### 4. Configurar o arquivo `.env`

```bash
cp .env.example .env
nano .env
# Alterar SECRET_KEY, DEBUG=False, ALLOWED_HOSTS=ip-publico-da-vm
```

### 5. Iniciar o ambiente

```bash
docker compose up -d --build
```

### 6. Verificar os containers

```bash
docker compose ps
docker compose logs -f web
```

### 7. Verificar o Node Exporter na VM Linux

No Linux, o Node Exporter acessa os recursos reais do host via `/proc`, `/sys` e `/`.

```bash
# Verificar métricas de CPU reais da VM
curl http://localhost:9100/metrics | grep node_cpu_seconds_total

# Verificar no Prometheus
# http://ip-da-vm:9090/graph
# Consulta: 100 - (avg(rate(node_cpu_seconds_total{mode="idle"}[5m])) * 100)
```

> **Nota sobre Docker Desktop no Windows:** quando o projeto é executado no Docker Desktop (Windows), o Node Exporter coleta métricas do ambiente Linux interno do Docker (VM leve), não do hardware físico do Windows. Os valores de CPU e memória representam esse ambiente virtualizado. Na VM Linux do Azure, as métricas são dos recursos reais da máquina.

### 8. Configurar ALLOWED_HOSTS para o IP da VM

```bash
# No .env da VM
ALLOWED_HOSTS=localhost,127.0.0.1,IP_PUBLICO_DA_VM,NOME_DNS_DA_VM
```

### 9. Acessar os serviços na VM

| Serviço    | URL                             |
|------------|---------------------------------|
| Aplicação  | http://IP_DA_VM:8000            |
| Grafana    | http://IP_DA_VM:3000            |
| Prometheus | http://IP_DA_VM:9090 (restrito) |

---

## Identificadores Obrigatórios da Atividade

Presentes nos seguintes arquivos:

| Identificador                         | Arquivo                       |
|---------------------------------------|-------------------------------|
| `OBSERVABILITY_REFERENCE = "sentinela_orion_7429"` | `config/settings.py` |
| `# observability-check-orion-7429`    | `prometheus/prometheus.yml`   |
| `# reserva-nexus-5813`                | `Dockerfile`                  |

---

## Limitações Conhecidas

**Workers únicos do Gunicorn:** o Gunicorn está configurado com `--workers 1` para garantir consistência das métricas em memória do `prometheus_client`. Com múltiplos workers, cada processo manteria contadores independentes, o que causaria inconsistência nos valores expostos em `/metrics`. Para produção com múltiplos workers, considere uma solução com armazenamento de métricas externo (ex.: Pushgateway).

**Rotas de demonstração:** `/demo/error/` e `/demo/slow/` existem exclusivamente para fins acadêmicos. Remova-as ou proteja-as com autenticação antes de qualquer uso em produção.
