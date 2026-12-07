# Sistema de Gerenciamento do Fluxo de Pacientes no Pronto Atendimento

MVP acadêmico de Análise e Desenvolvimento de Sistemas, inspirado na necessidade de organizar o fluxo de pacientes no Hospital de Caridade São Francisco, em Restinga Sêca/RS.

**Projeto demonstrativo, não oficial. Utilize exclusivamente dados fictícios. Não foi homologado para uso assistencial, nem substitui protocolos clínicos ou prontuários.**

## Objetivo

Apoiar recepção, enfermagem e administração no acompanhamento das etapas de pronto atendimento. A contribuição esperada é local: organização dos registros e comunicação entre equipes, vinculadas ao ODS 3 — Saúde e Bem-Estar, meta 3.8.

## Funcionalidades da primeira versão

| Identificador | Funcionalidade | Estado no código |
|---|---|---|
| RF001 | Registrar chegada de paciente cadastrado e impedir duplicidade ativa | Implementado |
| RF002 | Consultar atendimentos ativos com paginação | Implementado |
| RF003 | Registrar classificação informada pela enfermagem autorizada | Implementado |
| RF004 | Atualizar etapa e preservar histórico | Implementado |
| RF005 | Indicadores administrativos (tempo médio, demanda) | Desejável, não implementado |

Também há cadastro auxiliar de pacientes, login, perfis, logout, alertas e registro automático de horários. A classificação de risco é informada por um profissional; **não é calculada pelo sistema**. O fluxo sequencial é apenas uma hipótese de demonstração, não uma regra de assistência.

## Tecnologias e arquitetura

Python 3.12, PySide6 6.8, FastAPI, SQLAlchemy 2.0, PostgreSQL via psycopg, Argon2id (argon2-cffi), httpx e PyInstaller (opcional para empacotamento Windows).

A interface Desktop permanece para Windows. A camada de regras de negócio foi centralizada em um pequeno serviço Python monolítico, evitando credenciais do banco no computador cliente e permitindo validação/autorização no servidor. A persistência utiliza ORM e um banco central. Para experimentar sem instalar PostgreSQL, existe uma modalidade local com SQLite.

```mermaid
flowchart TD
    D[Aplicação Desktop PySide6] -->|HTTP local ou HTTPS| A[Serviço Python: autenticação e regras de negócio]
    A --> B[SQLAlchemy: acesso a dados]
    B --> P[(PostgreSQL centralizado)]
    B -. Demonstração local .-> S[(SQLite)]
```

## Como executar uma demonstração no Windows

Requisitos: Python 3.12 de 64 bits, Windows 10/11 (preferir versões com suporte), 4 GB de RAM como perfil mínimo planejado; espaço disponível para as dependências. Abra o PowerShell dentro da pasta do projeto.

**Terminal 1 — Instalar, preparar e iniciar o servidor**

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m app.seed demo
.\.venv\Scripts\python.exe -m uvicorn app.server:app --host 127.0.0.1 --port 8000
```

O comando `app.seed demo` cria cinco pacientes fictícios e três perfis de teste. As senhas são geradas aleatoriamente e aparecem somente no terminal na primeira criação. Anote-as para a demonstração e não publique a saída. Usuários: `recepcao.teste`, `enfermagem.teste` e `administracao.teste`. Se os usuários já existirem, as senhas não serão recriadas; para outro teste limpo, use uma nova base SQLite configurando `MVP_DATABASE_URL` para um arquivo diferente.

**Terminal 2 — Abrir a interface Desktop**

```powershell
.\.venv\Scripts\python.exe desktop.py
```

### Roteiro de demonstração

1. Entre como recepção. No painel, informe `PAC000001` em Registro do paciente e clique em **Novo Atendimento**.
2. Confira a confirmação e clique em **Voltar ao Painel**. Uma segunda tentativa de registrar o mesmo paciente ativo será rejeitada.
3. Saia e entre como enfermagem. Selecione o atendimento na tabela. Escolha uma classificação de exemplo e clique em **Salvar Classificação**.
4. Volte ao painel, selecione o atendimento e avance as etapas com **Salvar Alteração**. O atendimento finalizado sai da lista principal.
5. Entre como administração para consultar os atendimentos ativos. O perfil não pode executar alterações.

## Banco centralizado PostgreSQL (ambiente de teste)

Crie previamente um banco vazio e uma conta dedicada no PostgreSQL. O comando de inicialização requer permissões de criação de tabelas; em um ambiente efetivo, separe conta de migração da conta de execução, limite os privilégios e configure backup, firewall e TLS. Não exponha o PostgreSQL à internet.

No terminal do servidor, configure a variável de ambiente `MVP_DATABASE_URL` com uma URL SQLAlchemy no formato `postgresql+psycopg://USUARIO:SENHA@HOST:5432/BANCO`, usando suas próprias credenciais, não as inclua no repositório. Se houver comunicação em rede, configure `sslmode=verify-full` e a CA confiável do servidor PostgreSQL. Consulte [docs/IMPLANTACAO.md](docs/IMPLANTACAO.md).

Execute `python -m app.seed demo` (dados de exemplo) e inicie o serviço. Para o cliente em outro computador, configure `MVP_API_URL` para o endereço HTTPS do serviço. No modo de rede, o serviço deverá operar atrás de TLS validado; a demonstração sem TLS é restrita à máquina local.

## Testes

```powershell
.\.venv\Scripts\python.exe -m pip install -r requirements-dev.txt
.\.venv\Scripts\python.exe -m pytest -q
```

Os testes automatizados usam banco SQLite temporário: verificam autenticação, hash, logout, expiração, bloqueio de tentativas, autorização, tratamento de entradas, duplicidade e fluxo de atendimento/histórico. Não representam homologação clínica ou teste de integração real com PostgreSQL.

O plano de validação, requisitos, evidências, limitações e modelo de dados estão em [docs/PROJETO.md](docs/PROJETO.md). A meta de carregamento de três segundos e a avaliação externa de usabilidade são metas a verificar, não resultados alcançados.

## Empacotamento opcional da interface Windows

Em uma máquina Windows, instale as dependências de desenvolvimento e execute:

```powershell
.\.venv\Scripts\python.exe -m PyInstaller --noconfirm --windowed --onedir --name FluxoPA desktop.py
```

O executável será gerado em `dist/FluxoPA/`. O serviço e o banco deverão estar disponíveis separadamente. Empacotamento e instalação Windows ainda precisam ser validados.

## Limitações

- Não integra com sistemas hospitalares existentes, não inclui prontuário, diagnóstico, prescrição, faturamento ou aplicativo móvel.
- Não realiza decisões clínicas. As transições são ilustrativas e devem ser validadas pela organização antes de qualquer adaptação real.
- Dados de demonstração apenas. Não publicar bancos, credenciais, certificados, dados de pacientes, registros reais ou arquivos de logs.
- O controle de sessão e de tentativas utiliza memória de um único processo; reiniciar o servidor encerra sessões e zera os bloqueios. Não usar múltiplos workers para este MVP.
- Acessibilidade (leitores de tela, ampliação e contraste), desempenho em hardware/rede previstos, segurança de implantação e validação externa ainda exigem testes específicos.

## Capturas da aplicação

Imagens produzidas a partir dos componentes reais da interface em uma execução de teste com dados fictícios (Linux, renderização Qt offscreen). Não são evidência de validação externa nem instalação no Windows.

| Entrada | Painel | Resultado |
|---|---|---|
| [Tela 1](docs/tela-1-demo.png) | [Tela 2](docs/tela-2-demo.png) | [Tela 3](docs/tela-3-demo.png) |
