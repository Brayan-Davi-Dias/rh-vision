# RH Vision — Sistema de RH (projeto fictício)

Sistema web em Flask para uma empresa fictícia: cadastro de funcionários, departamentos e cargos, controle de ponto e férias, folha de pagamento simples, vagas e candidatos, e painel com métricas. Projeto de estudo / portfólio de Brayan Davi, estudante de ADS (Anhanguera).

> **Projeto demonstrativo.** O RH Vision não é uma empresa real. Funcionários, salários, vagas e candidatos são fictícios.

## O que o sistema faz

- **Login com 3 níveis:** funcionário, gerente e admin (RH)
- **Bloqueio após 5 tentativas** de login por 15 minutos (por IP)
- **Sessões de 8 horas**, com cookies HttpOnly
- **Painel** com funcionários ativos, departamentos, vagas abertas, candidatos, ponto do dia, férias pendentes e folha
- **CRUD** de funcionários, departamentos, cargos e vagas (API + telas)
- **Controle de ponto:** entrada, saída/retorno do almoço e saída, com validação de ordem
- **Férias:** solicitação com cálculo de dias e aprovação por gerente/RH
- **Folha simples:** bruto, desconto fictício de 11% (INSS) e líquido, mais custo total estimado (+28% de encargos)
- **Vagas e candidatos:** abertura/fechamento de vaga e acompanhamento do candidato (em análise, entrevista, aprovado, reprovado)
- **Logs** de acesso

## Tecnologias

Python 3.12, Flask 3.1, SQLite, HTML/CSS/JavaScript (sem framework de front).

## Estrutura

```text
app/                  # app Flask (o sistema real)
  app.py              # Flask: config, serviços, rotas e APIs
  requirements.txt    # dependências com versão fixa
  Procfile            # comando do Render/gunicorn
  .env.example        # variáveis de ambiente (copie para .env)
  templates/          # login, dashboard, funcionarios, departamentos, vagas, ponto, ferias, folha, 403/404/500
  static/css/         # style.css, dashboard.css
  static/js/          # script.js (login), dashboard.js, forms.js e os formulários de cada tela
demo/                 # demo estática para GitHub Pages (só visual, sem backend)
  index.html  style.css  app.js
COMO_PUBLICAR.md      # passo a passo para subir no GitHub e ligar o Pages
```

O banco `database.db` é criado sozinho na primeira execução (`init_db()` roda na importação do app e no `__main__`). Ele não vai para o GitHub (está no `.gitignore`).

## Como rodar localmente

```bash
cd app
python -m venv .venv
source .venv/bin/activate        # no Windows: .venv\Scripts\activate
pip install -r requirements.txt

cp .env.example .env             # opcional — preencha SECRET_KEY e PASSWORD_SALT
python app.py                    # abre em http://127.0.0.1:5000
```

Em produção (Render), configure `SECRET_KEY` e `PASSWORD_SALT` no painel e use `gunicorn app:app`. A rota `GET /health` responde `{"status": "ok"}` para o health check.

## Contas de demonstração

Senhas públicas e fictícias, só para testar localmente. Troque com as variáveis `RH_SENHA_<USUARIO>` (ex.: `RH_SENHA_ADMIN`).

| Usuário | Senha | Nível | Nome |
|---|---|---|---|
| admin | admin123 | admin (RH) | Patrícia Almeida |
| gerente | gerente123 | gerente | Ricardo Souza |
| funcionario | func123 | funcionário | Camila Ferreira |

## Segurança — leia antes de expor

Este é um projeto de estudo, não um sistema de produção:

- As senhas são guardadas com **SHA-256 + salt**. Em produção o correto é **bcrypt ou argon2** com salt aleatório por senha.
- As contas de demonstração têm senhas públicas. Troque todas antes de expor o app (variáveis `RH_SENHA_*`).
- A `SECRET_KEY` vem de variável de ambiente; sem ela, o Flask gera uma aleatória a cada reinício (as sessões não sobrevivem ao restart).
- O bloqueio de login é guardado em memória — com vários workers do gunicorn, cada um tem o seu próprio contador. Em produção, use Redis ou o banco para isso.
- Os valores da folha (desconto de 11% e encargos de 28%) são simplificados e fictícios. Um sistema real de folha precisa seguir a CLT e as tabelas oficiais do INSS/FGTS.
- Funcionários, CPFs, salários e candidatos são fictícios. Um sistema real de RH precisa seguir a LGPD.
