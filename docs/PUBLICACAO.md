# Publicar no seu GitHub

1. Extraia o ZIP e abra a pasta fluxo-pronto-atendimento.
2. No GitHub, crie um repositório novo, sugerido: fluxo-pronto-atendimento. Marque Public. Não inicialize com README se usar Git pela linha de comando.
3. Pelo navegador, escolha Add file → Upload files. Envie os arquivos e as pastas extraídos, e não o ZIP. Confirme que README.md, app/, tests/, docs/ e requirements.txt aparecem no repositório. Inclua também .gitignore e .github/ se possível.
4. Clique em Commit changes. Confira o README na página do repositório.
5. Copie a URL pública da página e cole no campo da faculdade. Formato: https://github.com/SEU-USUARIO/fluxo-pronto-atendimento (exemplo, substitua pelo seu usuário).

Alternativa pelo Git, dentro da pasta extraída (substitua SEU-USUARIO):

```sh
git init
git add .
git commit -m "Versão inicial do MVP acadêmico"
git branch -M main
git remote add origin https://github.com/SEU-USUARIO/fluxo-pronto-atendimento.git
git push -u origin main
```

O repositório deve existir previamente e estar vazio se seguir esses comandos. Autentique-se pelo método oficial do GitHub; nunca adicione credenciais aos arquivos ou ao histórico Git. Verifique a visibilidade pública e abra o link em uma janela anônima antes de enviar. Não publique dados reais de saúde, credenciais, bancos ou logs.
