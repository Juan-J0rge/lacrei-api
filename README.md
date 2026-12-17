# API de Gerenciamento de Consultas Médicas

API REST para cadastrar pessoas profissionais da saúde e suas consultas, feita para o desafio
técnico de Back-end da Lacrei Saúde, que trabalha pelo acesso à saúde inclusiva para a
comunidade LGBTQIAPN+.

## Tecnologias

Python 3.13 · Django 5.2 · Django REST Framework · PostgreSQL · Poetry · Docker ·
GitHub Actions · Ruff · coverage · drf-spectacular (Swagger)

## Executar com Docker (recomendado)

```bash
cp .env.example .env          # no Windows (PowerShell): copy .env.example .env
# edite o .env: troque DJANGO_SECRET_KEY e POSTGRES_PASSWORD
docker compose up -d --build
docker compose exec web python manage.py createsuperuser
```

Acesse a documentação interativa em http://localhost:8000/api/docs/.

## Executar localmente (sem Docker para a aplicação)

Requisitos: Python 3.13, Poetry 2 e PostgreSQL.

```sql
-- no psql, como administrador (CREATEDB é necessário para rodar os testes)
CREATE ROLE lacrei LOGIN CREATEDB PASSWORD 'sua-senha';
CREATE DATABASE lacrei OWNER lacrei;
```

```bash
cp .env.example .env          # use a mesma senha em POSTGRES_PASSWORD
poetry install --no-root
poetry run python manage.py migrate
poetry run python manage.py createsuperuser
poetry run python manage.py runserver
```

Também é possível usar só o banco do Docker: `docker compose up -d db`.

## Autenticação

```bash
curl -X POST http://localhost:8000/api/auth/token/ \
  -H "Content-Type: application/json" -d '{"username":"USUARIO","password":"SENHA"}'

curl http://localhost:8000/api/profissionais/ -H "Authorization: Token SEU_TOKEN"
```

No Swagger, clique em **Authorize** e informe `Token SEU_TOKEN`.

## Endpoints

| Método | Rota | Descrição |
|---|---|---|
| POST | `/api/auth/token/` | Obtém o token |
| GET, POST | `/api/profissionais/` | Lista (paginada) e cadastra |
| GET, PUT, PATCH, DELETE | `/api/profissionais/{id}/` | Detalha, atualiza e exclui |
| GET | `/api/profissionais/{id}/consultas/` | Consultas de um profissional |
| GET, POST | `/api/consultas/` | Lista (paginada) e cadastra |
| GET, PUT, PATCH, DELETE | `/api/consultas/{id}/` | Detalha, atualiza e exclui |
| GET | `/health/` | Saúde da aplicação e do banco |
| GET | `/api/docs/` e `/api/schema/` | Swagger e OpenAPI (públicos) |

Exemplos de corpo:

```json
{"nome_social": "Alex Souza", "profissao": "Psicologia",
 "endereco": "Rua das Flores, 100 - Maceió/AL", "contato": "alex@example.com"}
```

```json
{"data": "2027-01-10T14:00:00-03:00", "profissional": 1}
```

As respostas da API são em JSON (a única exceção é a página HTML do Swagger).

## Testes e cobertura

```bash
poetry run python manage.py test            # testes (APITestCase)
poetry run coverage run manage.py test
poetry run coverage report                  # falha abaixo de 70%
poetry run ruff check . && poetry run ruff format --check .
```

Os testes precisam do PostgreSQL ativo. Resultado na entrega: 36 testes, 98% de cobertura.

## Segurança

| Requisito | Como foi atendido |
|---|---|
| Validação e sanitização | Serializers; remoção de HTML e caracteres de controle; campos desconhecidos recusados; limite de 64 KB por requisição |
| SQL Injection | Acesso ao banco via ORM, com consultas parametrizadas; a única SQL literal é o `SELECT 1` fixo do health check; rotas aceitam só IDs numéricos |
| CORS | Somente as origens de `CORS_ALLOWED_ORIGINS`; por padrão, nenhuma |
| Autenticação | Token do DRF; 401 sem token; 403 para exclusão por quem não é da equipe |
| Força bruta | Limite de tentativas no login |
| Logs | Método, rota, status, ID do usuário e duração; erros com traceback. Sem corpo, token ou query string (LGPD) |
| Credenciais | Variáveis de ambiente; `.env` fora do Git e da imagem |
| HTTPS | `SECURE_HTTPS=true` ativa redirecionamento e HSTS |

## Decisões técnicas

- **Token do DRF em vez de JWT:** atende ao requisito com menos peças e permite revogar o acesso
  apagando o token. Em contrapartida, o token não expira sozinho.
- **Exclusão restrita à equipe (`is_staff`):** operação destrutiva pede um nível a mais.
- **`PROTECT` na chave estrangeira:** excluir um profissional com consultas retorna 409, para
  não perder histórico.
- **Um horário por profissional:** restrição de unicidade no banco evita agendamento duplo
  no mesmo instante.
- **Data futura:** exigida ao criar ou ao mudar a data; consultas antigas continuam editáveis.
- **`contato` como texto único:** o enunciado pede um campo; aceita e-mail ou telefone com DDD.
- **Um único app (`api`):** o domínio tem duas entidades; separar mais agora só adicionaria arquivos.
- **Container:** build em dois estágios, usuário sem privilégios e health check.

## CI/CD

Em todo pull request e push na `main` ([ci.yml](.github/workflows/ci.yml)):

1. **Lint:** `ruff check` e `ruff format --check`.
2. **Testes:** com PostgreSQL, checagem de migrações pendentes e cobertura mínima.
3. **Build:** sobe o `docker compose` e chama `/health/`.
4. **Publicação** (só na `main`): envia a imagem ao GitHub Container Registry com as tags
   `<sha-do-commit>` e `producao`.

## Estratégia de deploy

O deploy em servidor não foi realizado (item opcional). O pipeline já entrega o artefato.
A proposta para quando houver infraestrutura, por exemplo AWS ECS com RDS:

- **Staging:** recebe automaticamente a imagem `<sha>` de cada merge na `main`.
- **Produção:** recebe a mesma imagem, sem novo build, após aprovação manual (GitHub Environments).
- Cada ambiente tem banco e segredos próprios (AWS Secrets Manager), com TLS no balanceador.
- O deploy só é considerado concluído se `/health/` responder 200.

## Estratégia de rollback

Cada versão publicada é uma imagem identificada pelo SHA do commit.

1. Em **Actions → Rollback → Run workflow**, informe o SHA da última versão estável
   ([rollback.yml](.github/workflows/rollback.yml)). A tag `producao` volta a apontar para ela.
2. O ambiente precisa baixar a imagem novamente (ex.: `docker pull` e reinício do serviço).
3. Depois, corrija a `main` com `git revert <sha-com-problema>` e abra um pull request.
   Sem isso, o próximo push publica o erro de novo.

**Banco de dados:** voltar a imagem não desfaz migrações. Por isso, mudanças de schema devem ser
compatíveis com a versão anterior (adicionar antes, remover só em uma versão posterior). Se for
preciso reverter uma migração, rode `python manage.py migrate api <numero_anterior>` usando a
imagem **nova**, antes de voltar, e faça backup antes de cada deploy.

## Erros encontrados, limitações e melhorias

- O limite de tentativas de login usa cache em memória, separado por worker do Gunicorn.
  Melhoria: Redis.
- O token não expira. Melhoria: expiração ou JWT com refresh.
- Qualquer usuário autenticado lê e edita todos os registros. Melhoria: perfis e permissão por
  objeto, importante para LGPD em dados de saúde.
- Duas requisições simultâneas no mesmo horário: o banco bloqueia a segunda, mas ela recebe 500.
  Melhoria: tratar o `IntegrityError` e responder 409.
- Não há duração de consulta, então sobreposição parcial de horários não é detectada.
- As migrações rodam na inicialização do container; com várias réplicas, devem virar uma etapa
  separada do deploy.

## Uso de IA e Refatoração

O projeto (código, testes, Docker, workflows e documentação) foi gerado com o **Claude**
(Anthropic), a partir do enunciado do desafio. Nenhuma credencial ou dado pessoal real de
terceiros foi usado como dado de teste; os exemplos são fictícios.

Falhas observadas na geração e correções:

- Um teste gerado esperava 401 na documentação (`/api/schema/`), mas ela é pública por padrão.
  O teste falhou, e foi ajustado para refletir a decisão de manter a documentação pública.
- O limite de login podia ser contornado trocando o cabeçalho `X-Forwarded-For`.
  Foi adicionada a configuração `NUM_PROXIES`, com padrão 0.

- O botão **Execute** do login no Swagger não enviava a requisição, porque o schema exigia o
  campo de resposta `token`. O problema apareceu no teste manual e foi corrigido com
  `COMPONENT_SPLIT_REQUEST`, com um teste para não voltar.

<!-- Acrescente aqui o que VOCÊ revisou, testou ou mudou. -->

## Integração com pagamentos

Proposta em [docs/asaas.md](docs/asaas.md).
