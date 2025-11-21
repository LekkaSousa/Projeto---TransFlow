from pydantic import BaseModel, Field
from typing import Optional
import uuid

class Passageiro(BaseModel):
    nome: str
    telefone: str

class Motorista(BaseModel):
    nome: str
    nota: float

class CorridaBase(BaseModel):
    passageiro: Passageiro
    motorista: Motorista
    origem: str
    destino: str
    valor_corrida: float = Field(..., gt=0, description="O valor da corrida deve ser positivo.")
    forma_pagamento: str

class CorridaCreate(CorridaBase):
    pass

class Corrida(CorridaBase):
    id_corrida: str = Field(default_factory=lambda: str(uuid.uuid4()))

    class Config:
        populate_by_name = True

class CorridaDB(Corrida):
    id: Optional[str] = Field(alias="_id")

class SaldoMotorista(BaseModel):
    motorista: str
    saldo: float
