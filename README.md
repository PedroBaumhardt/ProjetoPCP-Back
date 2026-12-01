# PCP-Back

API REST assíncrona para **Planejamento e Controle de Produção (PCP)**: cadastro e consulta de recursos, materiais, produtos, estruturas e estoque; pedidos de venda; e o ciclo completo de ordens de produção — sequenciamento em fila, reserva e consumo de estoque por lote, e recálculo automático de datas.

Construída em **FastAPI** sobre **SQLAlchemy async** e **PostgreSQL**, com autenticação **JWT** e importação de dados via arquivos JSON.

---

## Stack

| Camada        | Tecnologia                                   |
|---------------|----------------------------------------------|
| Runtime       | Python ≥ 3.14                                |
| Web           | FastAPI + Uvicorn                            |
| Banco         | PostgreSQL 15 (async via `asyncpg`)          |
| ORM           | SQLAlchemy 2.x (`[asyncio]`)                 |
| Migrations    | Alembic                                      |
| Auth          | JWT (`pyjwt`) + hashing bcrypt (`pwdlib`)    |
| Gerência deps | [uv](https://docs.astral.sh/uv/)             |

---

## Arquitetura

O fluxo de uma requisição é estrito e unidirecional:

```
Router → Controller → Service → Repository → Model
                └── domínio ──┘
```

- **Toda** a lógica de negócio vive no **Service**. Controllers apenas traduzem o schema de entrada em chamadas ao Service; rotas apenas mapeiam HTTP e capturam exceções.
- Controllers **não** conhecem Models — recebem/retornam dados primitivos e schemas.
- `BaseService[T]` e `BaseRepository[T]` oferecem CRUD genérico; services e repositories concretos estendem conforme a necessidade.
- Sessão async injetada por requisição (`SessionDep`); o commit/rollback é controlado na borda (rota/service), não no repository.

```
app/
├── cmd/api/              # entrypoint FastAPI + lifespan
├── core/
│   ├── config/           # Settings (env), engine/session async
│   ├── controller/       # BaseController + controllers de domínio
│   ├── http/
│   │   ├── Router.py     # registro central das rotas
│   │   ├── dependencies.py
│   │   ├── middleware/   # JWTMiddleware
│   │   └── routes/       # um arquivo por recurso
│   ├── model/            # SQLAlchemy models (BaseModel + 11 entidades)
│   ├── repository/       # acesso a dados
│   ├── schema/           # Pydantic: entrada da API e layout dos JSON de import
│   ├── service/          # regras de negócio
│   └── views/            # envelope padrão de resposta
└── util/token/           # porta + adapter de JWT
```

---

## Subindo o projeto

### Docker (recomendado)

Requer apenas Docker instalado. Sobe o banco, a API e o frontend juntos:

```bash
# Clone o frontend dentro do repositório do backend
git clone https://github.com/PedroBaumhardt/ProjetoPCP-Front.git frontend

# Inicia tudo
docker compose up -d --build
```

| Serviço  | Endereço              |
| -------- | --------------------- |
| Frontend | http://localhost:5173 |
| API      | http://localhost:8000 |
| Banco    | localhost:5432        |

Outros comandos:

```bash
docker compose logs -f api         # acompanha logs da API
docker compose logs -f frontend    # acompanha logs do frontend
docker compose down                # para (banco mantido)
docker compose down -v             # para e apaga o banco
```

### Local (sem Docker)

#### 1. Dependências

```bash
uv sync
```

#### 2. Variáveis de ambiente

```bash
cp .env.example .env
```

```dotenv
DATABASE_USER=postgres
DATABASE_PASSWORD=postgres
DATABASE_HOST=localhost
DATABASE_PORT=5432
DATABASE_NAME=pcp_db
JWT_SECRET=local_secret_key_for_dev_only
SQLALCHEMY_DEBUG=True
```

> Troque `JWT_SECRET` em qualquer ambiente que não seja local.

#### 3. Banco de dados

```bash
docker compose -f dev/docker-compose.yml up -d
```

#### 4. Migrations

```bash
uv run alembic upgrade head
```

#### 5. API

```bash
uv run uvicorn app.cmd.api.entrypoint:app --reload
```

- Docs interativas em `http://localhost:8000/docs`.
- Postman Collection pronta para importação em `FastAPI_PCP.postman_collection.json`.

Para o frontend, siga as instruções em [frontend/README.md](frontend/README.md).

---

## Autenticação

Todas as rotas exigem `Authorization: Bearer <token>`, **exceto** `/auth/login` e `/auth/signin`.

1. `POST /auth/signin` — cadastro. Senha: mínimo 8 caracteres (máx. 72 bytes), com maiúscula, minúscula, número e caractere especial.
2. `POST /auth/login` — retorna o token.
3. Envie o token em todas as demais chamadas.

```json
{ "email": "user@example.com", "password": "Senha!123" }
```

Sem token (ou token inválido/expirado) a resposta é `401`.

---

## Formato de resposta

Toda resposta segue o mesmo envelope:

```json
{
  "data": { "...": "..." },
  "info": { "message": "Operação realizada", "type": 1 },
  "error": false
}
```

- `type`: `1` = sucesso, `3` = erro.
- Listagens (`/all`) retornam o payload em formato tabular (`TableView`).
- **Erros de layout/validação** (Pydantic) → `422`, com a lista de erros em `errors`.
- **Erros de domínio** (código inexistente, duplicado, regra violada) → `400`.
- **Falha de autenticação** → `401`.

---

## Endpoints

### Importação — `POST /import/<arquivo>`
Upload de JSON (raiz = array de objetos). Retorna `{ "imported": <n> }`. Importe **nesta ordem**, respeitando as dependências:

| Ordem | Endpoint                      | Cria / depende de                                  |
|-------|-------------------------------|----------------------------------------------------|
| 1     | `/import/recursos`            | Recursos                                           |
| 2     | `/import/materiais`           | Materiais                                          |
| 3     | `/import/produtos`            | Produto + Roteiro + Passos (depende de recursos)   |
| 4     | `/import/estrutura-produtos`  | Estrutura + Componentes (depende de produtos+materiais) |
| 5     | `/import/estoque`             | Estoque (depende de materiais)                     |
| 6     | `/import/pedidos`             | Pedido; Cliente buscado/criado pelo nome (depende de produtos ativos) |
| 7     | `/import/ordens-producao`     | Ordem de produção (depende de produtos; pedido opcional) |

Exemplos de dados prontos em [`seeds/`](seeds/).

### Consultas

| Recurso            | Endpoints                                                              |
|--------------------|-----------------------------------------------------------------------|
| Recursos           | `GET /resource/all`, `GET /resource/{id}`                             |
| Materiais          | `GET /material/all`, `GET /material/{id}`, `GET /material/{id}/stock` |
| Produtos           | `GET /product/all`, `GET /product/{id}`                              |
| Estruturas         | `GET /product-structure/all`, `GET /product-structure/{id}`          |

### Estoque
- `PUT /material/{id}/stock/add/{amount}` — entrada de estoque do material.

### Pedidos (`/order`)
- `GET /order/all`, `GET /order/{id}`
- `POST /order/` — cria pedido (e a ordem de produção associada)
- `PUT /order/{id}/priority`

### Ordens de produção (`/production-order`)
- `GET /production-order/all`, `GET /production-order/{id}`
- `POST /production-order/` — cria ordem
- `PUT /production-order/{id}/priority`
- `PUT /production-order/{id}/sequence-number` — reposiciona na fila
- `PUT /production-order/{id}/start` — libera → em produção (**reserva** o estoque)
- `PUT /production-order/{id}/produce` — produz um lote
- `PUT /production-order/{id}/cancel` — cancela

---

## Domínio: ciclo da ordem de produção

A ordem percorre os estados `liberada → em_producao → concluida` (ou `cancelada`).

- **Fila de programação** (`sequencia_programacao`): ordens na fila têm posição `≥ 0` e única; `-1` marca ordem fora da fila (concluída/cancelada). Entrar, sair ou reposicionar na fila **recalcula as datas** de início/fim de todas as ordens afetadas em cascata — cada ordem começa quando a anterior termina, a partir do tempo de produção do roteiro.

- **`start`** reserva no estoque `qtd_por_unidade × quantidade_planejada` de cada material da estrutura do produto.

- **`produce`** consome da reserva e produz **um lote** (`lote_minimo` do produto) por chamada. O último lote é parcial — nunca produz nem consome além do que falta para a quantidade planejada —, garantindo que o total consumido feche exatamente com o que foi reservado no `start`. Ao atingir a quantidade planejada, a ordem é concluída automaticamente (marca `data_conclusao`).

- **Criação** exige `quantidade_planejada ≥ lote_minimo` do produto.

- **Prioridade**: vocabulário único em toda a API — `baixa`, `normal`, `alta` (índices `0`, `1`, `2` na entrada numérica).

---

## Migrations

```bash
uv run alembic revision --autogenerate -m "descricao"   # gerar
uv run alembic upgrade head                             # aplicar
uv run alembic downgrade -1                             # reverter uma
```

O `alembic/env.py` lê a URL do banco direto de `Settings` (`.env`) e usa o metadata de `BaseModel`, então basta ter os models importados em `app/core/model`.

---

## Convenções de código

- Identificadores em **inglês**; exceção: campos que espelham o layout JSON ou colunas do banco mantêm o nome original (`descricao`, `codigo`, `quantidade_planejada`).
- Comentários com `# --`. Sem comentário de cabeçalho no topo dos arquivos — começa direto nos imports.
- Models herdam de `BaseModel` (`id` UUID, `created_at`, `updated_at`).
