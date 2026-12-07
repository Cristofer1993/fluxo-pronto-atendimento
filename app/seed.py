"""Preparação da base. Nenhuma credencial fixa no repositório."""
import argparse
import getpass
import secrets
from datetime import date
from argon2 import PasswordHasher
from sqlalchemy import select
from app.db import Base, engine, Session, Usuario, Paciente, Etapa, ETAPAS

def init():
    Base.metadata.create_all(engine)
    with Session.begin() as s:
        for i, nome in enumerate(ETAPAS, 1):
            if not s.scalar(select(Etapa).where(Etapa.nome_etapa == nome)):
                s.add(Etapa(nome_etapa=nome, ordem_exibicao=i))

def add_user(login, name, role, password):
    if len(password) < 12 or len(password) > 128:
        raise ValueError("Senha deve ter 12 a 128 caracteres.")
    with Session.begin() as s:
        if s.scalar(select(Usuario).where(Usuario.login == login)):
            raise ValueError("Usuário já existe.")
        s.add(Usuario(nome=name, login=login, perfil=role, senha_hash=PasswordHasher().hash(password)))

def demo():
    init()
    with Session.begin() as s:
        for i in range(1, 6):
            reg = f"PAC{i:06d}"
            if not s.scalar(select(Paciente).where(Paciente.numero_registro == reg)):
                s.add(Paciente(nome=f"Paciente Fictício {i}", numero_registro=reg,
                               data_nascimento=date(1990, 1, i)))
    for role in ("recepcao", "enfermagem", "administracao"):
        login = role + ".teste"
        with Session() as s:
            exists = s.scalar(select(Usuario.id_usuario).where(Usuario.login == login))
        if not exists:
            password = secrets.token_urlsafe(18)
            add_user(login, "Usuário de demonstração", role, password)
            print(f"{login}: {password} (senha gerada localmente; não publique)")
        else:
            print(f"{login}: já cadastrado")

if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("action", choices=["init","demo","user"])
    p.add_argument("--login")
    p.add_argument("--nome")
    p.add_argument("--perfil", choices=["recepcao","enfermagem","administracao"])
    args = p.parse_args()
    if args.action == "init":
        init()
    elif args.action == "demo":
        demo()
    else:
        if not all([args.login,args.nome,args.perfil]):
            p.error("Informe --login, --nome e --perfil")
        init()
        add_user(args.login, args.nome, args.perfil, getpass.getpass("Senha: "))
