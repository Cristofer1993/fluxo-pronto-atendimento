# Implantação e segurança — ambiente de testes

## Configuração

| Variável | Uso | Valor padrão |
|---|---|---|
| MVP_DATABASE_URL | Somente servidor e inicialização | sqlite:///demo.sqlite3 |
| MVP_API_URL | Somente cliente | http://127.0.0.1:8000 |
| MVP_MEDIR | Cliente: imprime duração aproximada de carregamento | desativado |

Nunca coloque segredos em código, comandos versionados ou arquivos enviados ao GitHub. Use variáveis de ambiente fornecidas por um mecanismo protegido, por exemplo, pelo administrador do servidor. O .gitignore exclui bancos locais, arquivos .env, logs e chaves.

## PostgreSQL

1. Instalar PostgreSQL em servidor de testes. Criar banco exclusivo e conta de inicialização; executar `app.seed init` com a URL correta.
2. Provisionar perfis com `python -m app.seed user --login usuario.teste --nome "Usuário fictício" --perfil recepcao` (senha solicitada de forma interativa). Ou usar `app.seed demo` SOMENTE em base fictícia.
3. Preparar uma conta de runtime de privilégio mínimo: SELECT nas entidades necessárias; INSERT em paciente, atendimento e histórico; UPDATE em atendimento e senha_hash do usuário; uso das sequências. Não conceder DELETE, DDL, UPDATE de histórico ou superusuário. Ajustar grants e separar migração conforme o ambiente. As funções de preparação não devem ser executadas com a conta de runtime.
4. Restringir a porta do banco ao servidor de aplicação, usar TLS com validação de certificado em conexões remotas e firewall. Configurar e testar backup/restauração.
5. Manter o serviço como processo único. Para uso em rede, configurar um proxy reverso HTTPS com certificado confiável e restringir o serviço HTTP interno ao loopback. Não publicar a API na internet. A interface recusa HTTP fora de loopback. O código não provisiona certificados ou infraestrutura.
6. Antes de qualquer uso além da demonstração, revisar configuração, dependências, controles de acesso, logs e limites de sessão. Validar o protocolo do hospital, autorização, privacidade e procedimentos de contingência.

## Verificação de portabilidade

Em uma instalação limpa do Windows, executar os comandos do README e registrar sistema, versão do Python, versões das dependências, hardware e rede. Para reproduzir versões exatas da instalação testada, arquivar a saída de `python -m pip freeze` junto à evidência, sem incluir caminhos privados. Testar a versão empacotada em outra máquina, sem Python instalado. Ainda não foi executado neste ambiente Linux.

## Performance

Ative `MVP_MEDIR=1` no cliente para registrar duração aproximada em segundos do pedido de lista até preenchimento e repaint do painel. Para validar RNF03, instrumentar ainda a primeira pintura completa (ou medir por gravação de tela); verificar o método em ambiente Windows. Usar a base fictícia de 1.000 atendimentos/100 ativos; executar uma rodada de aquecimento e cinco atualizações em cada rede, consolidando pela mediana. Meta <= 3 s. Registrar as condições (2 núcleos, 4 GB RAM; rede local e simulação 4G 5/1 Mbps, 100 ms) separadamente. Acesso remoto via VPN/rede de teste segura, sem exposição do banco. Se necessário, revisar índices, paginação, consultas, renderização e dependências.

Para reproduzir o volume de dados em uma base de teste local nova, execute `python -m app.benchmark_seed benchmark.sqlite3`. Configure `MVP_DATABASE_URL=sqlite:///benchmark.sqlite3` no servidor e use as credenciais geradas localmente. A base sintética tem 1.000 atendimentos/100 ativos. Para verificar o cenário PostgreSQL, reproduza a mesma distribuição de registros em uma base de testes PostgreSQL independente. Nunca execute carga sintética em uma base real. O modo SQLite só permite verificação local preliminar.
