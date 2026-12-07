# Especificação resumida e rastreabilidade

Parceiro: Hospital de Caridade São Francisco — Restinga Sêca/RS. Problema: organização do fluxo no pronto atendimento. Público: recepção, enfermagem, administração; beneficiários indiretos: pacientes e acompanhantes.

## Entidades

```mermaid
erDiagram
    PACIENTE ||--o{ ATENDIMENTO : possui
    ETAPA_ATENDIMENTO ||--o{ ATENDIMENTO : etapa_atual
    ATENDIMENTO ||--o{ HISTORICO_MOVIMENTACAO : registra
    USUARIO ||--o{ HISTORICO_MOVIMENTACAO : realiza
    ETAPA_ATENDIMENTO ||--o{ HISTORICO_MOVIMENTACAO : etapa_nova
    ETAPA_ATENDIMENTO o|--o{ HISTORICO_MOVIMENTACAO : etapa_anterior
```

A definição executável das tabelas, chaves e índices está em app/db.py. A operação de classificação registra a alteração no histórico; a etapa anterior e a nova podem coincidir nesse tipo de evento. A organização das etapas é demonstrativa. Os horários são gerados pela camada de negócio; o identificador ativo é único por paciente.

## Requisitos

- RF001 obrigatório: recepção registra chegada e cria atendimento inicial, sem duplicar atendimento ativo.
- RF002 obrigatório: perfis autorizados consultam os atendimentos ativos, com identificação, entrada, classificação e etapa.
- RF003 obrigatório: enfermagem registra a classificação definida por profissional. O sistema não classifica automaticamente.
- RF004 obrigatório: enfermagem registra a próxima etapa prevista no fluxo de demonstração, atualizando horários e histórico.
- RF005 desejável: indicadores administrativos em evolução posterior.
- RNF01: hash Argon2id com salt, sessão com token aleatório em memória, timeout de inatividade de 15 min, limite de cinco tentativas e logout.
- RNF02: validação de entrada no servidor, ORM, resposta de erro sanitizada, autorização por operação, texto simples na interface e credenciais fora do código.
- RNF03: Windows Desktop, implantação reproduzível, Python 3.12, banco PostgreSQL central. Meta de carregamento do painel em até 3 s (mediana de cinco após aquecimento); teste ainda pendente.
- RNF04: controles principais de pelo menos 44 px, rótulos persistentes, foco visível, navegação por teclado e status por texto/símbolo. Contraste 4,5:1 para texto, 3:1 para elementos, ampliação 150% e tecnologia assistiva são critérios planejados que precisam de verificação.

## Três telas

1. Login: RNF01, RNF02, RNF04. Usuário e senha, botão Entrar, mensagem genérica. Após entrar, vai ao painel.
2. Painel: RF001–RF004, RNF01–RNF04. Tabela, seleção, registro, classificação, etapa, atualização e cancelamento; ações limitadas por perfil.
3. Resultado: RF001, RF003, RF004, RNF02 e RNF04. Texto de sucesso ou alerta, símbolo e resumo; retornar ao painel ou sair.

## Testes e evidências

Os testes automatizados de integração em tests/test_mvp.py verificam a API sobre SQLite temporário, não PostgreSQL. Os ataques de teste são entradas fictícias e não são direcionados a instalações reais. A validação de UX deverá ocorrer com consentimento do representante externo, em computador Windows, sem dados pessoais reais.

| Tarefa | Resultado observável |
|---|---|
| T1 – Entrar e localizar função | identifica/login e encontra novo atendimento |
| T2 – Registrar entrada | informa registro fictício e chega à confirmação |
| T3 – Interpretar resultado | reconhece confirmação por texto/símbolo e retorna ao painel |

Metas: 3/3 tarefas corretas sem ajuda direta, T2 em até 120 segundos (cronômetro após leitura, sem pausas por esclarecimento), nota >=4/5 na escala muito difícil–muito fácil. Fluxo central incorreto, alerta inacessível ou risco de operação indevida exige revisão antes de implementação validada. Se problemas forem pontuais, adotar aceitação com ajustes e reteste; se todos os limites forem atingidos sem falhas críticas, aceitar. Preservar datas, versão, ambiente, tempos, ajuda, erros, nota, comentários e decisões. Resultados ainda não coletados; um representante não permite generalização estatística.

## Limites de segurança

Referências conceituais: [OWASP Top 10:2021](https://owasp.org/Top10/2021/) e [OWASP Password Storage Cheat Sheet](https://cheatsheetseries.owasp.org/cheatsheets/Password_Storage_Cheat_Sheet.html). Dependências deverão passar por revisão periódica (`python -m pip_audit`) e testes após atualizações. O protótipo não utiliza componentes HTML ativos; textos da GUI são exibidos como texto simples. CSP se aplicaria apenas em uma futura interface web. A proteção de transporte, backup, hardening do PostgreSQL, retenção e logs protegidos dependem de configuração externa e revisão. O código não certifica conformidade legal nem segurança absoluta.
