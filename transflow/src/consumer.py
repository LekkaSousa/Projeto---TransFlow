import os
import json
from faststream.rabbit import RabbitBroker
from faststream.rabbit.annotations import RabbitMessage
from faststream.exceptions import AckMessage
from redis import Redis
from pymongo.collection import Collection
from pymongo.errors import ConnectionError as MongoConnectionError
from redis.exceptions import ConnectionError as RedisConnectionError

from .models.corrida_model import Corrida
from .database.mongo_client import get_database
from .database.redis_client import get_redis_client

RABBITMQ_URL = os.getenv("RABBITMQ_URL", "amqp://guest:guest@rabbitmq:5672/")
broker = RabbitBroker(RABBITMQ_URL)

@broker.subscriber("corrida_finalizada", exchange="transflow_exchange")
async def handle_corrida_finalizada(msg: Corrida):
    motorista_nome = msg.motorista.nome
    valor_corrida = msg.valor_corrida
    
    print(f"Consumer: Processando corrida {msg.id_corrida} para o motorista {motorista_nome} (Valor: {valor_corrida:.2f})")

    try:
        redis_conn: Redis = get_redis_client()
        redis_key = f"saldo:{motorista_nome.lower()}"

        novo_saldo = redis_conn.incrbyfloat(redis_key, valor_corrida)
        
        print(f"Consumer: Saldo do motorista {motorista_nome} atualizado para {novo_saldo:.2f}")

    except RedisConnectionError as e:
        print(f"Consumer: Erro de conexão com Redis: {e}. Rejeitando mensagem para re-entrega.")
        raise AckMessage(requeue=True)

    except Exception as e:
        print(f"Consumer: Erro ao atualizar saldo no Redis: {e}. Rejeitando mensagem para re-entrega.")
        raise AckMessage(requeue=True)

    try:
        mongo_collection: Collection = get_database()
        
        corrida_dict = msg.model_dump(by_alias=True)
        corrida_dict["_id"] = msg.id_corrida 
        mongo_collection.update_one(
            {"_id": msg.id_corrida},
            {"$set": corrida_dict},
            upsert=True
        )
        
        print(f"Consumer: Corrida {msg.id_corrida} persistida/atualizada no MongoDB.")

    except MongoConnectionError as e:
        print(f"Consumer: Erro de conexão com MongoDB: {e}. Rejeitando mensagem para re-entrega.")
        raise AckMessage(requeue=True)
        
    except Exception as e:
        print(f"Consumer: Erro ao persistir no MongoDB: {e}. Rejeitando mensagem para re-entrega.")
        raise AckMessage(requeue=True)

@broker.on_startup
async def broker_startup():
    print("Consumer FastStream iniciado.")

@broker.on_shutdown
async def broker_shutdown():
    print("Consumer FastStream desligado.")
