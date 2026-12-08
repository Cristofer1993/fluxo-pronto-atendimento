"""Gera exclusivamente uma base SQLite NOVA para teste do RNF03."""
import os
import sys
from pathlib import Path
from datetime import date, timedelta

def main():
       if path.suffix != ".sqlite3":
        raise SystemExit("Escolha um arquivo com extensão .sqlite3.")
    try:
        # Reserva o arquivo exclusivamente, evitando sobrescrita concorrente.
        path.touch(exist_ok=False)
    except FileExistsError:
        raise SystemExit("O arquivo já existe. Escolha um banco SQLite novo.")
    except OSError:
        raise SystemExit("Não foi possível criar o arquivo SQLite.")
    path=Path(sys.argv[1]).resolve()
    if path.exists() or path.suffix!=".sqlite3":
        raise SystemExit("Escolha um arquivo SQLite novo, com extensão .sqlite3.")
    os.environ["MVP_DATABASE_URL"]="sqlite:///"+path.as_posix()
    from app.seed import init, add_user
    from app.db import Session, Paciente, Atendimento, Usuario, Etapa, Movimentacao, ETAPAS, utcnow
    from sqlalchemy import select
    import secrets
    init()
    pwd=secrets.token_urlsafe(18)
    add_user("recepcao.benchmark","Usuário fictício","recepcao",pwd)
    with Session.begin() as s:
        user=s.scalar(select(Usuario).where(Usuario.login=="recepcao.benchmark"))
        stages={x.nome_etapa:x.id_etapa for x in s.scalars(select(Etapa))}
        for i in range(1000):
            p=Paciente(nome=f"Paciente fictício {i+1:04d}",numero_registro=f"BENCH{i+1:04d}",data_nascimento=date(1990,1,1))
            s.add(p); s.flush()
            closed=i<900
            entry=utcnow()-timedelta(minutes=1200-i)
            et=stages[ETAPAS[3 if closed else 0]]
            a=Atendimento(id_paciente=p.id_paciente,id_etapa=et,status="finalizado" if closed else "ativo",
                          data_hora_entrada=entry,
                          data_hora_inicio_consulta=entry+timedelta(minutes=10) if closed else None,
                          data_hora_saida=entry+timedelta(minutes=20) if closed else None,
                          classificacao_risco="Verde — Pouco urgente" if closed else None)
            s.add(a); s.flush()
            s.add(Movimentacao(id_atendimento=a.id_atendimento,id_usuario=user.id_usuario,id_etapa_nova=et,
                               observacao="Registro sintético para teste de volume"))
    print("Base fictícia:",path)
    print("1000 atendimentos, 100 ativos. Login recepcao.benchmark")
    print("Senha gerada localmente:",pwd)

if __name__=="__main__":
    main()
