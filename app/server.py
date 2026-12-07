"""Serviço local: validação e autorização obrigatórias fora do cliente Desktop."""
import hashlib
import secrets
import time
from datetime import date
from threading import Lock
from fastapi import FastAPI, Depends, HTTPException, Header, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from pydantic import BaseModel, Field, field_validator
from argon2 import PasswordHasher
from argon2.exceptions import VerificationError
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError, SQLAlchemyError
from app.db import (Session, Usuario, Paciente, Atendimento, Etapa, Movimentacao,
                    ETAPAS, RISCOS, utcnow)

app = FastAPI(title="Fluxo PA — MVP acadêmico", docs_url=None, redoc_url=None, openapi_url=None)
hasher = PasswordHasher()
DUMMY = hasher.hash(secrets.token_urlsafe(32))
sessions = {}
attempts = {}
guard = Lock()
IDLE = 900
ABSOLUTE = 8 * 3600
LOCKOUT = 900

def fail(code, message):
    raise HTTPException(code, message)

@app.exception_handler(RequestValidationError)
async def invalid(_, __):
    return JSONResponse(status_code=422, content={"detail": "Verifique os campos obrigatórios e os formatos informados."})

@app.exception_handler(SQLAlchemyError)
async def db_error(_, __):
    return JSONResponse(status_code=503, content={"detail":"Banco indisponível. Tente novamente."})

def key(token):
    return hashlib.sha256(token.encode()).hexdigest()

def valid_text(value):
    value = value.strip()
    if not value or any(c in value for c in "<>") or any(ord(c)<32 for c in value):
        raise ValueError("Texto inválido.")
    return value

class Login(BaseModel):
    login: str = Field(min_length=1,max_length=50)
    senha: str = Field(min_length=1,max_length=128)

class NewPatient(BaseModel):
    nome: str = Field(min_length=1,max_length=150)
    numero_registro: str = Field(min_length=1,max_length=30, pattern=r"^[A-Za-z0-9_-]+$")
    data_nascimento: date
    _name = field_validator("nome")(valid_text)

class Register(BaseModel):
    numero_registro: str = Field(min_length=1,max_length=30, pattern=r"^[A-Za-z0-9_-]+$")

class Risk(BaseModel):
    classificacao: str = Field(min_length=1,max_length=30)

class Stage(BaseModel):
    etapa: str = Field(min_length=1,max_length=100)

def db():
    with Session() as s:
        yield s

def auth(authorization: str = Header(default=""), s=Depends(db)):
    if not authorization.startswith("Bearer "):
        fail(401, "Autenticação necessária.")
    token = key(authorization[7:])
    now = time.monotonic()
    with guard:
        rec = sessions.get(token)
        if not rec or now-rec[1] >= IDLE or now-rec[2] >= ABSOLUTE:
            sessions.pop(token, None)
            fail(401, "Sessão encerrada. Entre novamente.")
        uid, _, created = rec
        sessions[token] = (uid, now, created)
    u = s.get(Usuario, uid)
    if not u or not u.ativo:
        with guard:
            sessions.pop(token, None)
        fail(401, "Sessão encerrada.")
    return u

def require(u, *roles):
    if u.perfil not in roles:
        fail(403, "Seu perfil não permite esta operação.")

@app.post("/login")
def login(body: Login, request: Request, s=Depends(db)):
    username = body.login.strip()
    now = time.monotonic()
    ip = request.client.host if request.client else "local"
    keys = ("login:"+username.casefold(), "ip:"+ip)
    with guard:
        for k in list(attempts):
            if now-attempts[k][1]>=LOCKOUT:
                attempts.pop(k)
        for k in keys:
            count, _ = attempts.get(k,(0,now))
            if count>=5:
                fail(429,"Acesso temporariamente bloqueado. Tente em 15 minutos.")
        for k in keys:
            count, _ = attempts.get(k,(0,now))
            attempts[k]=(count+1,now)
    u = s.scalar(select(Usuario).where(Usuario.login==username))
    try:
        ok = hasher.verify(u.senha_hash if u else DUMMY, body.senha)
    except VerificationError:
        ok = False
    if not u or not u.ativo or not ok:
        fail(401,"Usuário ou senha inválidos.")
    if hasher.check_needs_rehash(u.senha_hash):
        u.senha_hash=hasher.hash(body.senha)
        s.commit()
    raw = secrets.token_urlsafe(32)
    with guard:
        for k in keys:
            attempts.pop(k,None)
        for k, (_, last, created) in list(sessions.items()):
            if now-last>=IDLE or now-created>=ABSOLUTE:
                sessions.pop(k)
        sessions[key(raw)] = (u.id_usuario,now,now)
    return {"token":raw,"nome":u.nome,"perfil":u.perfil}

@app.post("/logout")
def logout(authorization: str=Header(default="")):
    if authorization.startswith("Bearer "):
        with guard:
            sessions.pop(key(authorization[7:]),None)
    return {"ok":True}

def stage_id(s,name):
    obj=s.scalar(select(Etapa).where(Etapa.nome_etapa==name,Etapa.ativo.is_(True)))
    if not obj:
        fail(409,"Etapa não configurada.")
    return obj.id_etapa

def move(s,a,u,previous,note=None):
    s.add(Movimentacao(id_atendimento=a.id_atendimento,id_usuario=u.id_usuario,
                        id_etapa_anterior=previous,id_etapa_nova=a.id_etapa,observacao=note))

def result(s,a):
    p=s.get(Paciente,a.id_paciente)
    e=s.get(Etapa,a.id_etapa)
    return {"id":a.id_atendimento,"paciente":p.nome,"registro":p.numero_registro,
            "entrada":a.data_hora_entrada.isoformat(),"classificacao":a.classificacao_risco,
            "etapa":e.nome_etapa,"status":a.status}

@app.post("/pacientes",status_code=201)
def patient(body: NewPatient, u=Depends(auth), s=Depends(db)):
    require(u,"recepcao")
    if body.data_nascimento > date.today():
        fail(422,"A data de nascimento não pode ser futura.")
    p=Paciente(**body.model_dump())
    s.add(p)
    try:
        s.commit()
    except IntegrityError:
        s.rollback()
        fail(409,"Número de registro já cadastrado.")
    return {"id":p.id_paciente}

@app.get("/atendimentos")
def list_active(u=Depends(auth), s=Depends(db), offset: int=0, limite: int=100):
    if not 0<=offset<=1000000 or not 1<=limite<=100:
        fail(422,"Paginação inválida.")
    rows=s.execute(select(Atendimento,Paciente,Etapa)
        .join(Paciente,Paciente.id_paciente==Atendimento.id_paciente)
        .join(Etapa,Etapa.id_etapa==Atendimento.id_etapa)
        .where(Atendimento.status=="ativo")
        .order_by(Atendimento.data_hora_entrada,Atendimento.id_atendimento)
        .offset(offset).limit(limite)).all()
    return [{"id":a.id_atendimento,"paciente":p.nome,"registro":p.numero_registro,
             "entrada":a.data_hora_entrada.isoformat(),"classificacao":a.classificacao_risco,
             "etapa":e.nome_etapa,"status":a.status} for a,p,e in rows]

@app.post("/atendimentos",status_code=201)
def register(body:Register,u=Depends(auth),s=Depends(db)):
    require(u,"recepcao")
    p=s.scalar(select(Paciente).where(Paciente.numero_registro==body.numero_registro))
    if not p:
        fail(404,"Paciente não cadastrado. Confira o registro.")
    a=Atendimento(id_paciente=p.id_paciente,id_etapa=stage_id(s,ETAPAS[0]),status="ativo")
    s.add(a)
    try:
        s.flush()
        move(s,a,u,None)
        s.commit()
    except IntegrityError:
        s.rollback()
        fail(409,"Paciente já possui atendimento ativo.")
    return result(s,a)

def active(s, aid):
    a=s.scalar(select(Atendimento).where(Atendimento.id_atendimento==aid).with_for_update())
    if not a or a.status!="ativo":
        fail(404,"Atendimento ativo não encontrado.")
    return a

@app.patch("/atendimentos/{aid}/risco")
def risk(aid:int,body:Risk,u=Depends(auth),s=Depends(db)):
    require(u,"enfermagem")
    if body.classificacao not in RISCOS:
        fail(422,"Selecione uma classificação válida.")
    a=active(s,aid)
    before=a.classificacao_risco or "Pendente"
    a.classificacao_risco=body.classificacao
    move(s,a,u,a.id_etapa,f"Classificação: {before} → {body.classificacao}")
    s.commit()
    return result(s,a)

@app.patch("/atendimentos/{aid}/etapa")
def update(aid:int,body:Stage,u=Depends(auth),s=Depends(db)):
    require(u,"enfermagem")
    a=active(s,aid)
    old=s.get(Etapa,a.id_etapa).nome_etapa
    # Sequência apenas para demonstração; protocolo real deve ser validado pelo hospital.
    if old not in ETAPAS[:-1] or body.etapa != ETAPAS[ETAPAS.index(old)+1]:
        fail(422,"Selecione a próxima etapa do fluxo demonstrativo.")
    if old==ETAPAS[0] and not a.classificacao_risco:
        fail(422,"Registre a classificação de risco antes de avançar.")
    previous=a.id_etapa
    a.id_etapa=stage_id(s,body.etapa)
    if body.etapa==ETAPAS[2]:
        a.data_hora_inicio_consulta=utcnow()
    if body.etapa==ETAPAS[3]:
        a.data_hora_saida=utcnow()
        a.status="finalizado"
    move(s,a,u,previous)
    s.commit()
    return result(s,a)
