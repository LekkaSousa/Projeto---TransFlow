
from fastapi import FastAPI, HTTPException, Depends, status
from typing import List
from pymongo.collection import Collection
from redis import Redis
from redis.exceptions import ConnectionError as RedisConnectionError
from pymongo.errors import ConnectionError as MongoConnectionError

from .models.corrida_model import CorridaCreate, Corrida, SaldoMotorista
from .database.mongo_client import get_database
from .database.redis_client import get_redis_client
from .producer import publish_corrida_finalizada_event

app = FastAPI(title="TransFlow Backend Prototype")

def get_mongo_collection() -> Collection:
    try:
        return get_database()
    except Exception:
        return get_database()

def get_redis_conn() -> Redis:
    try:
        return get_redis_client()
    except Exception:
        return get_redis_client()

@app.get("/", tags=["Status"])
async def root():
    return {"message": "TransFlow Backend está online!"}

@app.post("/corridas", response_model=Corrida, status_code=status.HTTP_202_ACCEPTED, tags=["Corridas"])
async def cadastrar_corrida(
    corrida_data: CorridaCreate,
    mongo_collection: Collection = Depends(get_mongo_collection)
):
    
    corrida = Corrida(**corrida_data.model_dump())
    
    await publish_corrida_finalizada_event(corrida)

    corrida_dict = corrida.model_dump(by_alias=True)
    corrida_dict["_id"] = corrida.id_corrida
    
    try:
        mongo_collection.insert_one(corrida_dict)
    except Exception as e:
        print(f"Aviso: Falha na inserção inicial no MongoDB: {e}")

    return corrida

@app.get("/corridas", response_model=List[Corrida], tags=["Corridas"])
async def listar_corridas(mongo_collection: Collection = Depends(get_mongo_collection)):
    try:
        corridas_cursor = mongo_collection.find({})
        corridas = []
        for c in corridas_cursor:
            c['id_corrida'] = c.pop('_id', c.get('id_corrida'))
            corridas.append(Corrida(**c))
        return corridas
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Erro ao buscar corridas: {e}")

@app.get("/corridas/{forma_pagamento}", response_model=List[Corrida], tags=["Corridas"])
async def filtrar_corridas_por_pagamento(
    forma_pagamento: str,
    mongo_collection: Collection = Depends(get_mongo_collection)
):
    try:
        corridas_cursor = mongo_collection.find({"forma_pagamento": forma_pagamento})
        corridas = []
        for c in corridas_cursor:
            c['id_corrida'] = c.pop('_id', c.get('id_corrida'))
            corridas.append(Corrida(**c))
        return corridas
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Erro ao filtrar corridas: {e}")

@app.get("/saldo/{motorista}", response_model=SaldoMotorista, tags=["Saldo"])
async def consultar_saldo(motorista: str, redis_conn: Redis = Depends(get_redis_conn)):
    motorista_lower = motorista.lower()
    key = f"saldo:{motorista_lower}"
    
    try:
        saldo_str = redis_conn.get(key)
    except RedisConnectionError:
        raise HTTPException(status_code=503, detail="Serviço Redis indisponível")

    if saldo_str is None:
        initial_saldo = 0.0
        
        saldo = initial_saldo
    else:
        try:
            saldo = float(saldo_str)
        except ValueError:
            raise HTTPException(status_code=500, detail="Erro ao converter saldo do Redis")

    return SaldoMotorista(motorista=motorista, saldo=saldo)

@app.on_event("startup")
async def startup_event():
    print("Iniciando verificação de serviços...")
    try:
        get_database().find_one({})
        print("Conexão com MongoDB OK.")
    except Exception as e:
        print(f"Aviso: Falha na conexão inicial com MongoDB: {e}")
        
    try:
        get_redis_conn().ping()
        print("Conexão com Redis OK.")
    except Exception as e:
        print(f"Aviso: Falha na conexão inicial com Redis: {e}")
