import os
import tempfile
from pathlib import Path
import unittest

_TMP=tempfile.TemporaryDirectory()
os.environ["MVP_DATABASE_URL"]="sqlite:///"+str(Path(_TMP.name)/"teste.sqlite3")
from fastapi.testclient import TestClient
from sqlalchemy import select
from app.seed import init, add_user
from app.db import Session, Usuario, Movimentacao, Atendimento, RISCOS, ETAPAS, engine
from app import server

class MVPTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        init()
        for role in ("recepcao","enfermagem","administracao"):
            add_user(role,"Usuário fictício",role,"teste-academico-123")
        cls.api=TestClient(server.app)

    def setUp(self):
        server.sessions.clear(); server.attempts.clear()

    def login(self,role):
        r=self.api.post("/login",json={"login":role,"senha":"teste-academico-123"})
        self.assertEqual(r.status_code,200,r.text)
        return {"Authorization":"Bearer "+r.json()["token"]}

    def make_patient(self,reg,h):
        r=self.api.post("/pacientes",headers=h,json={"nome":"Paciente Fictício","data_nascimento":"1990-01-01","numero_registro":reg})
        self.assertEqual(r.status_code,201,r.text)
    def register(self,reg,h):
        self.make_patient(reg,h)
        r=self.api.post("/atendimentos",headers=h,json={"numero_registro":reg})
        self.assertEqual(r.status_code,201,r.text)
        return r.json()["id"]

    def test_01_autenticacao_e_hash(self):
        self.assertEqual(self.api.get("/atendimentos").status_code,401)
        self.assertEqual(self.api.post("/login",json={"login":"recepcao","senha":"errada"}).status_code,401)
        with Session() as s:
            u=s.scalar(select(Usuario).where(Usuario.login=="recepcao"))
            self.assertTrue(u.senha_hash.startswith("$argon2id$"))
            self.assertNotIn("teste-academico-123",u.senha_hash)
        h=self.login("recepcao")
        self.assertEqual(self.api.get("/atendimentos",headers=h).status_code,200)
        self.api.post("/logout",headers=h)
        self.assertEqual(self.api.get("/atendimentos",headers=h).status_code,401)

    def test_02_fluxo_integrado(self):
        h=self.login("recepcao"); aid=self.register("PAC-FLUXO",h)
        duplicate=self.api.post("/atendimentos",headers=h,json={"numero_registro":"PAC-FLUXO"})
        self.assertEqual(duplicate.status_code,409)
        self.assertEqual(self.api.patch(f"/atendimentos/{aid}/risco",headers=h,json={"classificacao":RISCOS[2]}).status_code,403)
        e=self.login("enfermagem")
        r=self.api.patch(f"/atendimentos/{aid}/etapa",headers=e,json={"etapa":ETAPAS[1]})
        self.assertEqual(r.status_code,422)
        r=self.api.patch(f"/atendimentos/{aid}/risco",headers=e,json={"classificacao":RISCOS[2]})
        self.assertEqual(r.status_code,200); self.assertEqual(r.json()["classificacao"],RISCOS[2])
        for stage in ETAPAS[1:]:
            r=self.api.patch(f"/atendimentos/{aid}/etapa",headers=e,json={"etapa":stage})
            self.assertEqual(r.status_code,200,r.text)
        admin=self.login("administracao")
        self.assertNotIn(aid,[i["id"] for i in self.api.get("/atendimentos",headers=admin).json()])
        with Session() as s:
            a=s.get(Atendimento,aid)
            self.assertEqual(a.status,"finalizado")
            self.assertIsNotNone(a.data_hora_inicio_consulta)
            self.assertIsNotNone(a.data_hora_saida)
            history=s.scalars(select(Movimentacao).where(Movimentacao.id_atendimento==aid)).all()
            self.assertEqual(len(history),5)
            self.assertIn("Classificação",history[1].observacao)

    def test_03_entradas_seguras(self):
        h=self.login("recepcao")
        for data in [
          {"nome":"<script>alert(1)</script>","numero_registro":"PAC-X","data_nascimento":"1990-01-01"},
          {"nome":"Teste","numero_registro":"x' OR '1'='1","data_nascimento":"1990-01-01"},
          {"nome":"","numero_registro":"PAC-Y","data_nascimento":"1990-01-01"},
          {"nome":"Teste","numero_registro":"PAC-Z","data_nascimento":"2999-01-01"}]:
            self.assertEqual(self.api.post("/pacientes",headers=h,json=data).status_code,422)
        self.assertEqual(self.api.post("/atendimentos",headers=h,json={"numero_registro":"INEXISTENTE"}).status_code,404)
        r=self.api.get("/atendimentos?limite=9999",headers=h)
        self.assertEqual(r.status_code,422)

    def test_04_bloqueio_tentativas(self):
        for _ in range(5):
            self.assertEqual(self.api.post("/login",json={"login":"recepcao","senha":"incorreta"}).status_code,401)
        self.assertEqual(self.api.post("/login",json={"login":"recepcao","senha":"teste-academico-123"}).status_code,429)

    def test_05_expiracao(self):
        h=self.login("recepcao")
        k=server.key(h["Authorization"][7:]); uid,last,created=server.sessions[k]
        server.sessions[k]=(uid,last-server.IDLE-1,created)
        self.assertEqual(self.api.get("/atendimentos",headers=h).status_code,401)

    def test_06_perfis(self):
        h=self.login("administracao")
        self.assertEqual(self.api.get("/atendimentos",headers=h).status_code,200)
        self.assertEqual(self.api.post("/atendimentos",headers=h,json={"numero_registro":"PAC-FLUXO"}).status_code,403)
        self.assertEqual(self.api.patch("/atendimentos/1/etapa",headers=h,json={"etapa":ETAPAS[1]}).status_code,403)

    @classmethod
    def tearDownClass(cls):
        engine.dispose()

if __name__=="__main__":
    unittest.main()
