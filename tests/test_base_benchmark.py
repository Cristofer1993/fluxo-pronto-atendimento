"""Valida a base sintética do RNF03, sem acessar o banco real do hospital."""
from pathlib import Path
from contextlib import closing
import sqlite3
import subprocess
import sys
import tempfile
import unittest

class BenchmarkSeedTest(unittest.TestCase):
    def test_medicao_descarta_aquecimento(self):
        from app.benchmark_api import medir
        import httpx
        chamadas = []
        def responder(request):
            self.assertEqual(request.url.path, "/atendimentos")
            self.assertEqual(request.url.params["limite"], "100")
            chamadas.append(request)
            return httpx.Response(200, json=[{}] * 100)
        with httpx.Client(base_url="http://127.0.0.1:8000", transport=httpx.MockTransport(responder)) as client:
            amostras = medir(client, "token-ficticio")
        self.assertEqual(len(chamadas), 6)
        self.assertEqual(len(amostras), 5)
        self.assertTrue(all(tempo >= 0 for tempo in amostras))

    def test_volume_e_protecao_contra_sobrescrita(self):
        with tempfile.TemporaryDirectory() as pasta:
            arquivo = Path(pasta) / "benchmark.sqlite3"
            comando = [sys.executable, "-m", "app.benchmark_seed", str(arquivo)]
            execucao = subprocess.run(comando, capture_output=True, text=True, timeout=60)
            self.assertEqual(execucao.returncode, 0, execucao.stderr)
            with closing(sqlite3.connect(arquivo)) as conexao:
                total, ativos = conexao.execute(
                    "SELECT COUNT(*), SUM(CASE WHEN status='ativo' THEN 1 ELSE 0 END) "
                    "FROM atendimento"
                ).fetchone()
                self.assertEqual((total, ativos), (1000, 100))
            # O gerador deve se recusar a sobrescrever um banco existente.
            repeticao = subprocess.run(comando, capture_output=True, text=True, timeout=60)
            self.assertNotEqual(repeticao.returncode, 0)
            with closing(sqlite3.connect(arquivo)) as conexao:
                self.assertEqual(conexao.execute("SELECT COUNT(*) FROM atendimento").fetchone()[0], 1000)

if __name__ == "__main__":
    unittest.main()
