import os
from faststream.rabbit import RabbitBroker
from faststream.exceptions import AckMessage
from .models.corrida_model import Corrida

RABBITMQ_URL = os.getenv("RABBITMQ_URL", "amqp://guest:guest@rabbitmq:5672/")
broker = RabbitBroker(RABBITMQ_URL)

async def publish_corrida_finalizada_event(corrida: Corrida):
   
    try:
        await broker.publish(
            corrida.model_dump(),
            queue="corrida_finalizada",
            exchange="transflow_exchange",
        )
        print(f"Evento 'corrida_finalizada' publicado para a corrida {corrida.id_corrida}")
    except Exception as e:
        print(f"Erro ao publicar evento: {e}")
        raise AckMessage()

@broker.on_startup
async def broker_startup():
    print("Broker RabbitMQ conectado.")

@broker.on_shutdown
async def broker_shutdown():
    print("Broker RabbitMQ desconectado.")
