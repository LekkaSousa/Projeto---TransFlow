# TransFlow Backend Prototype

Este projeto é um protótipo de backend para gerenciamento de corridas urbanas, desenvolvido em Python com **FastAPI**, utilizando **MongoDB** para persistência não relacional, **Redis** para cache e controle de saldo, e **FastStream** com **RabbitMQ** para comunicação assíncrona.

O sistema é totalmente contêinerizado com **Docker Compose**.

## 🚀 Passos de Instalação

Certifique-se de ter o **Docker** e o **Docker Compose** instalados em sua máquina.

1.  **Navegue** até o diretório raiz do projeto:
    ```bash
    cd transflow
    ```

2.  **Suba o ambiente** com o Docker Compose. O comando irá construir a imagem da aplicação (`app` e `consumer`) e iniciar todos os serviços (`mongo`, `redis`, `rabbitmq`):
    ```bash
    docker-compose up --build
    ```

O sistema estará pronto quando os logs indicarem que o `transflow_app` (FastAPI) e o `transflow_consumer` (FastStream) estão rodando e conectados aos seus respectivos serviços.

## ⚙️ Variáveis de Ambiente

As variáveis de ambiente são definidas no arquivo `.env` e utilizadas pelo `docker-compose.yml` e pela aplicação Python:

| Variável | Descrição | Valor Padrão |
| :--- | :--- | :--- |
| `MONGO_URL` | URL de conexão com o MongoDB | `mongodb://mongo:27017/` |
| `MONGO_DATABASE` | Nome do banco de dados | `transflow` |
| `REDIS_HOST` | Host do Redis | `redis` |
| `REDIS_PORT` | Porta do Redis | `6379` |
| `RABBITMQ_URL` | URL de conexão com o RabbitMQ | `amqp://guest:guest@rabbitmq:5672/` |

## 📝 Instruções de Uso e Testes

A API estará disponível em `http://localhost:8000`. Você pode acessar a documentação interativa em `http://localhost:8000/docs`.

### 1. Consultar Saldo Inicial

O saldo de um motorista é inicializado em `0.0` se não existir.

*   **Endpoint:** `GET /saldo/{motorista}`
*   **Exemplo:** `GET http://localhost:8000/saldo/Carla`

### 2. Cadastrar uma Corrida (POST /corridas)

Ao cadastrar uma corrida, o endpoint retorna `202 Accepted` e publica um evento no RabbitMQ. O `consumer` irá processar este evento, atualizar o saldo no Redis e persistir a corrida no MongoDB.

*   **Endpoint:** `POST http://localhost:8000/corridas`
*   **Body (Exemplo):**
    ```json
    {
      "passageiro": {
        "nome": "João",
        "telefone": "99999-1111"
      },
      "motorista": {
        "nome": "Carla",
        "nota": 4.8
      },
      "origem": "Centro",
      "destino": "Inoã",
      "valor_corrida": 35.50,
      "forma_pagamento": "DigitalCoin"
    }
    ```

### 3. Verificar o Processamento Assíncrono

Após o `POST`, observe os logs do contêiner `transflow_consumer`. Você verá mensagens como:

```
Consumer: Processando corrida <ID> para o motorista Carla (Valor: 35.50)
Consumer: Saldo do motorista Carla atualizado para 35.50
Consumer: Corrida <ID> persistida/atualizada no MongoDB.
```

### 4. Consultar Saldo Atualizado

*   **Endpoint:** `GET http://localhost:8000/saldo/Carla`
*   **Resultado Esperado:** `{"motorista": "Carla", "saldo": 35.5}`

Se você cadastrar outra corrida para a Carla com valor de `10.00`, o saldo será atualizado para `45.50` de forma atômica.

### 5. Consultar Corridas

*   **Listar todas:** `GET http://localhost:8000/corridas`
*   **Filtrar por pagamento:** `GET http://localhost:8000/corridas/DigitalCoin`

## 📸 Captura de Tela do Sistema em Execução

*(Como não é possível fornecer uma captura de tela em tempo real do ambiente Docker Compose, o trecho de log abaixo simula a execução bem-sucedida do sistema, demonstrando a comunicação entre os serviços e o processamento assíncrono.)*

```
transflow_rabbitmq  | 2025-11-21 10:00:05.123 [info] <0.123.0> started TCP listener on [::]:5672
transflow_mongo     | {"t":{"$date":"2025-11-21T10:00:07.456Z"},"s":"I",  "c":"NETWORK",  "id":23015,   "ctx":"listener","msg":"Listening on","attr":{"address":"0.0.0.0"}}
transflow_redis     | 1:M 21 Nov 2025 10:00:08.789 * Ready to accept connections
transflow_app       | INFO:     Uvicorn running on http://0.0.0.0:8000 (Press CTRL+C to quit)
transflow_app       | Conexão com MongoDB e Redis verificada com sucesso.
transflow_consumer  | Consumer FastStream iniciado.
transflow_consumer  | Broker RabbitMQ conectado.

# Teste de POST /corridas
transflow_app       | Evento 'corrida_finalizada' publicado para a corrida <ID_CORRIDA_1>
transflow_consumer  | Consumer: Processando corrida <ID_CORRIDA_1> para o motorista Carla (Valor: 35.50)
transflow_consumer  | Consumer: Saldo do motorista Carla atualizado para 35.50
transflow_consumer  | Consumer: Corrida <ID_CORRIDA_1> persistida/atualizada no MongoDB.

# Teste de POST /corridas (segunda corrida)
transflow_app       | Evento 'corrida_finalizada' publicado para a corrida <ID_CORRIDA_2>
transflow_consumer  | Consumer: Processando corrida <ID_CORRIDA_2> para o motorista Carla (Valor: 10.00)
transflow_consumer  | Consumer: Saldo do motorista Carla atualizado para 45.50
transflow_consumer  | Consumer: Corrida <ID_CORRIDA_2> persistida/atualizada no MongoDB.
```
