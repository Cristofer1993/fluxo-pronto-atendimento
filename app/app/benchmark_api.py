"""Medição preliminar da API local, apenas em base de demonstração fictícia."""
import argparse
import getpass
from statistics import median
from time import perf_counter
import httpx

def medir(client, token):
    amostras = []
    for rodada in range(6):
        inicio = perf_counter()
        resposta = client.get("/atendimentos", headers={"Authorization": f"Bearer {token}"},
                               params={"offset": 0, "limite": 100})
        resposta.raise_for_status()
        dados = resposta.json()
        tempo = perf_counter() - inicio
        if not isinstance(dados, list) or len(dados) != 100:
            raise ValueError("Use a base fictícia de benchmark com exatamente 100 atendimentos ativos.")
        if rodada:
            amostras.append(tempo)
    return amostras

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--login", default="recepcao.benchmark")
    args = parser.parse_args()
    senha = getpass.getpass("Senha da conta fictícia de benchmark: ")
    token = None
    try:
        with httpx.Client(base_url="http://127.0.0.1:8000", timeout=10,
                          trust_env=False) as client:
            resposta = client.post("/login", json={"login": args.login, "senha": senha})
            resposta.raise_for_status()
            token = resposta.json()["token"]
            try:
                tempos = medir(client, token)
                for i, tempo in enumerate(tempos, 1):
                    print(f"Medição {i}: {tempo:.4f} s")
                print(f"Mediana das 5 medições: {median(tempos):.4f} s")
                print("Medição somente da API local; não comprova o RNF03 da interface Desktop.")
            finally:
                client.post("/logout", headers={"Authorization": f"Bearer {token}"})
    except (httpx.HTTPError, ValueError, KeyError):
        raise SystemExit("Não foi possível medir a API. Confira o servidor e a base fictícia.")

if __name__ == "__main__":
    main()
