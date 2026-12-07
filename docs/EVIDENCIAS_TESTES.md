# Verificação técnica inicial

Execução em 07/12/2026, Linux, Python 3.12, com dados fictícios e SQLite temporário.

- **Testes automatizados:** 6 aprovados. Cobertura: login e hash, acesso sem autenticação, logout, bloqueio de tentativas, expiração, permissões, validação, cadastro, duplicidade, classificação, etapas e histórico. Dois avisos de depreciação de bibliotecas de teste, sem falhas.
- **Interface Qt:** criação das três telas e integração simulada através de FastAPI TestClient. Verificados login, registro, confirmação, retorno, seleção de paciente, classificação, mudança de etapa e logout. Capturas reais dos widgets disponíveis nesta pasta.
- **Base de volume:** geração verificada de 1.000 atendimentos, exatamente 100 ativos.
- **Pendente:** integração com servidor PostgreSQL real; instalação e empacotamento Windows; TLS real, auditoria completa de dependências e configuração de segurança; teste de carregamento em hardware e rede previstos; acessibilidade com tecnologia assistiva e escala de 150%; validação presencial com representante externo. Não houve teste com dados reais nem homologação hospitalar.

Versões diretas registradas em versions-tested.txt. Este documento não substitui a avaliação acadêmica com o representante externo.
