"""Camada de persistência. SQLite apenas para demonstração local."""
import os
from datetime import date, datetime, timezone
from sqlalchemy import (create_engine, String, Integer, Boolean, Date, DateTime,
                        ForeignKey, CheckConstraint, Index, event, text)
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, sessionmaker

def utcnow():
    return datetime.now(timezone.utc)

URL = os.environ.get("MVP_DATABASE_URL", "sqlite:///demo.sqlite3")
engine = create_engine(URL, pool_pre_ping=True, hide_parameters=True,
                       connect_args={"check_same_thread": False} if URL.startswith("sqlite") else {})
if URL.startswith("sqlite"):
    @event.listens_for(engine, "connect")
    def foreign_keys(connection, _):
        connection.execute("PRAGMA foreign_keys=ON")
Session = sessionmaker(engine, expire_on_commit=False)

class Base(DeclarativeBase):
    pass

class Paciente(Base):
    __tablename__ = "paciente"
    id_paciente: Mapped[int] = mapped_column(primary_key=True)
    nome: Mapped[str] = mapped_column(String(150))
    data_nascimento: Mapped[date] = mapped_column(Date)
    numero_registro: Mapped[str] = mapped_column(String(30), unique=True)
    data_cadastro: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)

class Usuario(Base):
    __tablename__ = "usuario"
    id_usuario: Mapped[int] = mapped_column(primary_key=True)
    nome: Mapped[str] = mapped_column(String(150))
    login: Mapped[str] = mapped_column(String(50), unique=True)
    senha_hash: Mapped[str] = mapped_column(String(255))
    perfil: Mapped[str] = mapped_column(String(30))
    ativo: Mapped[bool] = mapped_column(Boolean, default=True)
    data_cadastro: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)
    __table_args__ = (CheckConstraint("perfil IN ('recepcao','enfermagem','administracao')"),)

class Etapa(Base):
    __tablename__ = "etapa_atendimento"
    id_etapa: Mapped[int] = mapped_column(primary_key=True)
    nome_etapa: Mapped[str] = mapped_column(String(100), unique=True)
    descricao: Mapped[str | None] = mapped_column(String(255), nullable=True)
    ordem_exibicao: Mapped[int] = mapped_column(Integer)
    ativo: Mapped[bool] = mapped_column(Boolean, default=True)

class Atendimento(Base):
    __tablename__ = "atendimento"
    id_atendimento: Mapped[int] = mapped_column(primary_key=True)
    id_paciente: Mapped[int] = mapped_column(ForeignKey("paciente.id_paciente"))
    id_etapa: Mapped[int] = mapped_column(ForeignKey("etapa_atendimento.id_etapa"))
    data_hora_entrada: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)
    data_hora_inicio_consulta: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    data_hora_saida: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    classificacao_risco: Mapped[str | None] = mapped_column(String(30))
    status: Mapped[str] = mapped_column(String(20), default="ativo")
    __table_args__ = (
        CheckConstraint("status IN ('ativo','finalizado')"),
        Index("uq_atendimento_ativo", "id_paciente", unique=True,
              postgresql_where=text("status = 'ativo'"), sqlite_where=text("status = 'ativo'")),
        Index("ix_atendimento_status_entrada", "status", "data_hora_entrada"),
    )

class Movimentacao(Base):
    __tablename__ = "historico_movimentacao"
    id_movimentacao: Mapped[int] = mapped_column(primary_key=True)
    id_atendimento: Mapped[int] = mapped_column(ForeignKey("atendimento.id_atendimento"), index=True)
    id_usuario: Mapped[int] = mapped_column(ForeignKey("usuario.id_usuario"))
    id_etapa_anterior: Mapped[int | None] = mapped_column(ForeignKey("etapa_atendimento.id_etapa"))
    id_etapa_nova: Mapped[int] = mapped_column(ForeignKey("etapa_atendimento.id_etapa"))
    data_hora_movimentacao: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)
    observacao: Mapped[str | None] = mapped_column(String(255))

ETAPAS = ["Aguardando classificação de risco", "Aguardando consulta", "Em consulta", "Finalizado"]
RISCOS = ["Vermelho — Emergência", "Laranja — Muito urgente", "Amarelo — Urgente",
          "Verde — Pouco urgente", "Azul — Não urgente"]
