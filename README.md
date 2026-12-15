# biblioteca-escolar-api

API REST em Django REST Framework para gestão do acervo de uma biblioteca escolar, com banco **MySQL 8.0 rodando em Docker**.

**Tema:** Biblioteca Escolar · **Grupo:** 01

## Integrantes do Grupo
- MATHEUS HELUY CARNEIRO SEREJO DE CARVALHO
- PEDRO ARTUR OLIVEIRA COSTA
- RAFAEL ABREU PEREIRA
- CRISTIAN ALEX ALENCAR MORAIS
- NYCOLY KAROLAYNY ROSA SANTIAGO

## Problema

A biblioteca de uma escola controla o acervo em planilhas e não sabe, de forma confiável, quantos exemplares de cada livro estão disponíveis. Esta API centraliza o cadastro dos livros, controla a quantidade total e disponível de exemplares e registra empréstimos, impedindo que um livro sem exemplares disponíveis seja emprestado.

**Entrega 2:** a biblioteca passa a saber **quem** pegou cada livro (`Aluno` e `Emprestimo`) e organiza o acervo por **categoria** (`Categoria`). O SQLite foi trocado por MySQL 8.0 em Docker.

## Como rodar do zero

Pré-requisitos: **Git**, **Python 3.10+** e **Docker** (Docker Desktop no Windows/macOS). Não é preciso instalar o MySQL na máquina: ele roda no container.

### 1. Clonar o repositório

```bash
git clone https://github.com/matheusheluy/biblioteca-escolar-api.git
cd biblioteca-escolar-api
```

### 2. Criar o `.env` a partir do modelo

```bash
# Windows
copy .env.example .env
# Linux / macOS
cp .env.example .env
```

Abra o `.env` e:

1. Troque `troque_esta_senha_root` e `troque_esta_senha` por senhas suas. A senha de `MYSQL_PASSWORD` e a de `DB_PASSWORD` precisam ser **iguais** (é o mesmo usuário).
2. Gere a `DJANGO_SECRET_KEY` e cole no `.env`, sem aspas (este comando só precisa do Python, pode rodar depois do passo 4 se preferir):

```bash
python -c "import secrets; print(secrets.token_urlsafe(50))"
```

> Se já existir um MySQL instalado na sua máquina usando a porta 3306, troque `MYSQL_PORT` **e** `DB_PORT` para `3307` no `.env`.
>
> No Windows, edite o `.env` pelo editor. Evite `echo ... > .env` no PowerShell: ele grava o arquivo em UTF-16 e o `python-dotenv` não consegue lê-lo.

### 3. Subir o MySQL no Docker

```bash
docker compose up -d
docker compose ps        # aguarde o STATUS ficar "(healthy)"
```

### 4. Criar o ambiente virtual e instalar as dependências

```bash
python -m venv venv
# Windows
venv\Scripts\activate
# Linux / macOS
source venv/bin/activate

pip install -r requirements.txt
```

> No Linux, o `mysqlclient` precisa de pacotes do sistema antes do `pip install` (Debian/Ubuntu: `sudo apt install python3-dev default-libmysqlclient-dev build-essential pkg-config`). No Windows e no macOS com Python oficial, o pip baixa o pacote pronto.

### 5. Migrar, criar o superusuário e rodar

```bash
python manage.py migrate
python manage.py createsuperuser      # usuário para o /admin/
python manage.py loaddata dados_exemplo   # opcional: categorias, livros e alunos de exemplo
python manage.py runserver
```

A API fica em `http://127.0.0.1:8000/api/` e o admin em `http://127.0.0.1:8000/admin/`.

### Testes automatizados

```bash
python manage.py test
```

Os testes rodam no próprio MySQL do Docker, em um banco separado (`test_biblioteca_db`) que o Django cria e apaga sozinho.

## Docker e configuração do MySQL

- **`docker-compose.yml`**: serviço `db` com a imagem `mysql:8.0`, volume nomeado `mysql_data` (os dados sobrevivem a `docker compose down`), `healthcheck` com `mysqladmin ping` e servidor em `utf8mb4` / `utf8mb4_unicode_ci` (aceita acentos e emojis).
- **`.env`**: um único arquivo alimenta o Docker Compose (`MYSQL_*`) e o Django (`DB_*`). Ele está no `.gitignore`; no repositório só vai o `.env.example`, sem senhas reais.
- **`config/settings.py`**: `DATABASES` usa `django.db.backends.mysql`, lê nome, usuário, senha, host e porta do `.env` e define `charset: utf8mb4`. Nenhuma senha fica no código.
- **Usuário da aplicação**: o Django conecta com `MYSQL_USER` (`biblioteca_user`), e **não** com `root`. Esse usuário só tem acesso ao banco da aplicação; se a senha dele vazar, o estrago fica limitado a esse banco. O `root` fica só para administração.
- **`docker/init/01-permissoes-teste.sh`**: roda apenas na primeira subida do container e dá ao `biblioteca_user` permissão no banco `test_biblioteca_db`, usado pelo `python manage.py test`.
- **Versão do Django**: o projeto usa o **Django 5.2 LTS**. O Django 6.x exige MySQL 8.4 ou mais novo, e o enunciado pede MySQL 8.0.

Comandos úteis:

```bash
docker compose ps          # status do container (healthy)
docker compose logs db     # logs do MySQL
docker compose down        # para o container (os dados ficam no volume)
docker compose down -v     # para e APAGA o volume (banco zerado)
```

### Backup e restauração com `mysqldump`

Os comandos usam as variáveis `MYSQL_USER`, `MYSQL_PASSWORD` e `MYSQL_DATABASE` que já existem **dentro** do container, então a senha não aparece no terminal nem no histórico.

```bash
# Backup: gera backup.sql na pasta atual
docker exec mysql-biblioteca sh -c 'exec mysqldump -u"$MYSQL_USER" -p"$MYSQL_PASSWORD" --no-tablespaces "$MYSQL_DATABASE"' > backup.sql

# Restauração: recria as tabelas e os dados a partir do backup.sql
docker exec -i mysql-biblioteca sh -c 'exec mysql -u"$MYSQL_USER" -p"$MYSQL_PASSWORD" "$MYSQL_DATABASE"' < backup.sql
```

No Windows, rode os comandos acima no **Git Bash**, ou use esta versão no **Prompt de Comando (`cmd`)**. Evite o PowerShell 5: o `>` dele grava o arquivo em UTF-16 e o `<` não existe.

```bat
docker exec mysql-biblioteca sh -c "exec mysqldump -u$MYSQL_USER -p$MYSQL_PASSWORD --no-tablespaces $MYSQL_DATABASE" > backup.sql
docker exec -i mysql-biblioteca sh -c "exec mysql -u$MYSQL_USER -p$MYSQL_PASSWORD $MYSQL_DATABASE" < backup.sql
```

Não versione o `backup.sql`.

## Modelagem do banco

### Diagrama ER

```mermaid
erDiagram
    CATEGORIA ||--o{ LIVRO : "livros"
    LIVRO ||--o{ EMPRESTIMO : "emprestimos"
    ALUNO ||--o{ EMPRESTIMO : "emprestimos"

    CATEGORIA {
        bigint id PK
        varchar nome UK "max 80"
        text descricao "opcional"
        boolean ativa
        datetime criado_em "auto"
    }

    LIVRO {
        bigint id PK
        bigint categoria_id FK "PROTECT"
        varchar titulo "max 200"
        varchar autor "max 150"
        varchar isbn UK "13 digitos"
        int ano_publicacao "maior que 0"
        int quantidade_total "maior ou igual a 0"
        int quantidade_disponivel "0 ate quantidade_total"
        boolean ativo
        datetime criado_em "auto"
    }

    ALUNO {
        bigint id PK
        varchar nome "max 120"
        varchar matricula UK "max 20"
        varchar email
        varchar turma "max 30"
        boolean ativo
    }

    EMPRESTIMO {
        bigint id PK
        bigint livro_id FK "PROTECT"
        bigint aluno_id FK "PROTECT"
        date data_emprestimo "auto"
        date data_prevista_devolucao
        date data_devolucao "opcional"
        varchar status "aberto, devolvido, atrasado"
    }
```

Conexões: `Livro.categoria_id → Categoria.id` (N:1) · `Emprestimo.livro_id → Livro.id` (N:1) · `Emprestimo.aluno_id → Aluno.id` (N:1). Na prática, `Aluno` e `Livro` ficam ligados **N:N** por meio de `Emprestimo`, que guarda os dados da relação (datas e status).

### Tabela das entidades

| Entidade | Campos | Único | Relacionamentos | `on_delete` | Motivo |
|---|---|---|---|---|---|
| `Categoria` (nova) | `nome` Char(80), `descricao` Text opcional, `ativa` Bool, `criado_em` DateTime (auto) | `nome` | É apontada por `Livro.categoria` (`related_name="livros"`) | — | — |
| `Livro` (recurso principal) | `titulo`, `autor`, `isbn`, `ano_publicacao`, `quantidade_total`, `quantidade_disponivel`, `ativo`, `criado_em` | `isbn` | `categoria` → `Categoria` (`related_name="livros"`) | `PROTECT` | Uma categoria com livros não pode sumir: os livros ficariam sem categoria (ou seriam apagados junto, no caso do `CASCADE`). Para apagar, primeiro mova ou apague os livros. |
| `Aluno` (nova) | `nome` Char(120), `matricula` Char(20), `email` Email, `turma` Char(30), `ativo` Bool | `matricula` | É apontado por `Emprestimo.aluno` (`related_name="emprestimos"`) | — | — |
| `Emprestimo` (nova) | `data_emprestimo` Date (auto), `data_prevista_devolucao` Date, `data_devolucao` Date opcional, `status` choices(aberto, devolvido, atrasado) | — (o mesmo livro pode ser emprestado várias vezes ao mesmo aluno) | `livro` → `Livro` e `aluno` → `Aluno` (ambos com `related_name="emprestimos"`) | `PROTECT` nas duas | O empréstimo é o **histórico** da biblioteca. Com `CASCADE`, apagar um aluno apagaria todos os empréstimos dele. Para tirar um aluno do sistema, marque `ativo = false`. |

O que o `ForeignKey` cria no MySQL: uma coluna `<campo>_id` (por exemplo `livro_id`), um índice nela e uma restrição `FOREIGN KEY ... REFERENCES` que só aceita ids que existem na tabela apontada.

Além dos `unique`, o `Livro` tem `CheckConstraint` no banco (ano maior que zero, quantidades não negativas e disponível menor ou igual ao total), para que a regra valha mesmo fora da API.

### Prints do DBeaver

Conexão no DBeaver: **Nova conexão → MySQL**, host `127.0.0.1`, porta `3306` (ou a do `MYSQL_PORT`), banco `biblioteca_db`, usuário `biblioteca_user` e a senha do `.env`. Se aparecer *Public Key Retrieval is not allowed*, em **Driver properties** mude `allowPublicKeyRetrieval` para `true`.

Tabelas criadas pelas migrations:

![Tabelas no DBeaver](docs/prints/dbeaver-tabelas.png)

Diagrama gerado pelo DBeaver (*View Diagram*), com as chaves estrangeiras:

![Diagrama no DBeaver](docs/prints/dbeaver-diagrama.png)

## Endpoints

Todas as rotas ficam sob `/api/`. As listagens são paginadas (10 por página, `?page=2`).

| Verbo | Rota | Descrição | Sucesso |
|---|---|---|---|
| GET | `/api/livros/` | Lista os livros (aceita filtros, veja abaixo) | 200 |
| POST | `/api/livros/` | Cria um livro (exige `categoria`) | 201 |
| GET | `/api/livros/<id>/` | Detalha um livro | 200 |
| PUT | `/api/livros/<id>/` | Substitui todos os dados de um livro | 200 |
| PATCH | `/api/livros/<id>/` | Altera parte dos dados de um livro | 200 |
| DELETE | `/api/livros/<id>/` | Remove um livro (409 se tiver empréstimos) | 204 |
| POST | `/api/livros/<id>/emprestar/` | Baixa 1 exemplar do estoque (ação extra da Entrega 1) | 200 |
| GET | `/api/livros/resumo/` | Resumo do acervo, com total por categoria (rota auxiliar) | 200 |
| GET, POST | `/api/categorias/` | Lista / cria categorias | 200 / 201 |
| GET, PUT, PATCH, DELETE | `/api/categorias/<id>/` | Detalha / altera / remove (409 se tiver livros) | 200 / 204 |
| GET, POST | `/api/alunos/` | Lista / cria alunos | 200 / 201 |
| GET, PUT, PATCH, DELETE | `/api/alunos/<id>/` | Detalha / altera / remove (409 se tiver empréstimos) | 200 / 204 |
| GET, POST | `/api/emprestimos/` | Lista / registra um empréstimo (baixa 1 exemplar) | 200 / 201 |
| GET, PUT, PATCH, DELETE | `/api/emprestimos/<id>/` | Detalha / altera prazo ou status / remove | 200 / 204 |
| POST | `/api/emprestimos/<id>/devolver/` | Devolve o livro: status `devolvido`, data de hoje e +1 no estoque | 200 |

### Filtros

| Rota | Parâmetro | Exemplo | Efeito |
|---|---|---|---|
| livros | `categoria` | `/api/livros/?categoria=1` | Livros da categoria (filtro pelo relacionamento) |
| livros | `autor` | `/api/livros/?autor=machado` | Autor contém o texto (sem diferenciar maiúsculas) |
| livros | `disponivel` | `/api/livros/?disponivel=true` | `true`: com exemplares; `false`: sem exemplares |
| livros | `search` | `/api/livros/?search=assis` | Texto no título ou autor, ou o ISBN completo |
| livros | `ordering` | `/api/livros/?ordering=-ano_publicacao` | Ordena por `titulo`, `autor`, `ano_publicacao`, `quantidade_disponivel` ou `criado_em` |
| categorias | `ativa`, `search` | `/api/categorias/?ativa=true` | Só ativas / busca no nome e na descrição |
| alunos | `turma`, `ativo`, `search` | `/api/alunos/?turma=9A` | Por turma / só ativos / busca em nome, e-mail ou matrícula exata |
| emprestimos | `status`, `aluno`, `livro` | `/api/emprestimos/?aluno=1&status=aberto` | Empréstimos de um aluno, de um livro ou por status |

Os parâmetros podem ser combinados, por exemplo `/api/livros/?categoria=1&disponivel=true&ordering=-ano_publicacao`.

### Regras de negócio

- **Empréstimo** (`POST /api/emprestimos/`): o aluno e o livro precisam estar ativos e a data prevista não pode estar no passado. A API tira 1 exemplar do estoque e grava o empréstimo na mesma transação; sem exemplar disponível, devolve **409** e não grava nada.
- **Devolução** (`POST /api/emprestimos/<id>/devolver/`): marca `devolvido`, preenche `data_devolucao` e devolve o exemplar ao estoque. Devolver de novo dá **409**. O status `devolvido` não pode ser enviado por PUT/PATCH (só pela ação), para o estoque não ficar errado; `aberto` e `atrasado` podem.
- O livro e o aluno de um empréstimo não podem ser trocados depois de criado: devolva e abra outro.
- Apagar um empréstimo ainda não devolvido devolve o exemplar ao estoque.
- `POST /api/livros/<id>/emprestar/` (Entrega 1) continua funcionando: baixa 1 exemplar sem registrar aluno.
- Livro: `isbn` com 13 dígitos, `ano_publicacao` maior que zero, quantidades não negativas e `quantidade_disponivel` menor ou igual a `quantidade_total`.

### Erros

| Status | Quando acontece | Exemplo |
|---|---|---|
| 400 Bad Request | Dados inválidos, inclusive chave estrangeira com id inexistente | `POST /api/livros/` com `"categoria": 999` |
| 404 Not Found | Id inexistente na URL | `GET /api/livros/999/` |
| 405 Method Not Allowed | Verbo não aceito pela rota | `DELETE /api/livros/`, `POST /api/livros/resumo/`, `GET /api/livros/1/emprestar/` |
| 409 Conflict | Apagar registro em uso (`PROTECT`), ou emprestar sem estoque | `DELETE /api/categorias/1/` com livros na categoria |

O 409 do `PROTECT` vem de `livros/exceptions.py`: o Django levanta `ProtectedError`, que o DRF não conhece (viraria 500). O handler configurado em `REST_FRAMEWORK["EXCEPTION_HANDLER"]` transforma esse erro em 409 com uma mensagem dizendo o que está vinculado.

## Exemplos de requisição e resposta

### Categoria: `POST /api/categorias/`

Requisição:

```json
{
    "nome": "Poesia",
    "descricao": "Poemas e antologias"
}
```

Resposta `201 Created`:

```json
{
    "id": 4,
    "nome": "Poesia",
    "descricao": "Poemas e antologias",
    "ativa": true,
    "criado_em": "2026-12-14T23:11:27.797365-03:00"
}
```

### Livro com a chave estrangeira: `POST /api/livros/`

O livro envia a categoria pelo **id** (`"categoria": 4`) e a resposta devolve o id e, só para leitura, o nome (`categoria_nome`).

Requisição:

```json
{
    "categoria": 4,
    "titulo": "Sentimento do Mundo",
    "autor": "Carlos Drummond de Andrade",
    "isbn": "9788535911190",
    "ano_publicacao": 1940,
    "quantidade_total": 2,
    "quantidade_disponivel": 2
}
```

Resposta `201 Created`:

```json
{
    "id": 4,
    "categoria": 4,
    "categoria_nome": "Poesia",
    "titulo": "Sentimento do Mundo",
    "autor": "Carlos Drummond de Andrade",
    "isbn": "9788535911190",
    "ano_publicacao": 1940,
    "quantidade_total": 2,
    "quantidade_disponivel": 2,
    "criado_em": "2026-12-14T23:11:27.954780-03:00"
}
```

Resposta `400 Bad Request` (`"categoria": 999`):

```json
{
    "categoria": ["Categoria com id 999 não existe."]
}
```

### Filtro pela categoria: `GET /api/livros/?categoria=2`

Resposta `200 OK`:

```json
{
    "count": 1,
    "next": null,
    "previous": null,
    "results": [
        {
            "id": 3,
            "categoria": 2,
            "categoria_nome": "História",
            "titulo": "Os Sertões",
            "autor": "Euclides da Cunha",
            "isbn": "9788572326972",
            "ano_publicacao": 1902,
            "quantidade_total": 1,
            "quantidade_disponivel": 1,
            "criado_em": "2026-12-01T10:00:00-03:00"
        }
    ]
}
```

### Aluno: `POST /api/alunos/`

Requisição:

```json
{
    "nome": "Carla Dias",
    "matricula": "2026003",
    "email": "carla@escola.com",
    "turma": "8A"
}
```

Resposta `201 Created`:

```json
{
    "id": 3,
    "nome": "Carla Dias",
    "matricula": "2026003",
    "email": "carla@escola.com",
    "turma": "8A",
    "ativo": true
}
```

### Empréstimo: `POST /api/emprestimos/`

Requisição:

```json
{
    "livro": 1,
    "aluno": 1,
    "data_prevista_devolucao": "2026-12-28"
}
```

Resposta `201 Created`:

```json
{
    "id": 1,
    "livro": 1,
    "livro_titulo": "Dom Casmurro",
    "aluno": 1,
    "aluno_nome": "Ana Souza",
    "data_emprestimo": "2026-12-14",
    "data_prevista_devolucao": "2026-12-28",
    "data_devolucao": null,
    "status": "aberto"
}
```

Resposta `400 Bad Request` (`"livro": 999, "aluno": 888`):

```json
{
    "livro": ["Livro com id 999 não existe."],
    "aluno": ["Aluno com id 888 não existe."]
}
```

### Devolução: `POST /api/emprestimos/1/devolver/`

Resposta `200 OK`:

```json
{
    "id": 1,
    "livro": 1,
    "livro_titulo": "Dom Casmurro",
    "aluno": 1,
    "aluno_nome": "Ana Souza",
    "data_emprestimo": "2026-12-14",
    "data_prevista_devolucao": "2026-12-28",
    "data_devolucao": "2026-12-14",
    "status": "devolvido"
}
```

### Apagar registro em uso: `409 Conflict`

`DELETE /api/categorias/1/` (categoria com livros):

```json
{
    "detail": "Não é possível apagar este registro porque ele está em uso. Registros vinculados: 2 livros."
}
```

`DELETE /api/livros/1/` (livro com empréstimo):

```json
{
    "detail": "Não é possível apagar este registro porque ele está em uso. Registros vinculados: 1 empréstimo."
}
```

### Resumo: `GET /api/livros/resumo/`

O total por categoria é calculado no banco com `annotate` + `Count`/`Sum` (um `GROUP BY`).

Resposta `200 OK`:

```json
{
    "total_titulos": 4,
    "total_exemplares": 8,
    "exemplares_disponiveis": 8,
    "exemplares_emprestados": 0,
    "emprestimos_abertos": 0,
    "por_categoria": [
        {"id": 3, "nome": "Ciências", "total_titulos": 0, "total_exemplares": 0},
        {"id": 1, "nome": "Ficção", "total_titulos": 2, "total_exemplares": 5},
        {"id": 2, "nome": "História", "total_titulos": 1, "total_exemplares": 1},
        {"id": 4, "nome": "Poesia", "total_titulos": 1, "total_exemplares": 2}
    ]
}
```

### Livro: PUT, PATCH, DELETE e ação `emprestar`

- `PUT /api/livros/1/` exige **todos** os campos editáveis, inclusive `categoria`.
- `PATCH /api/livros/1/` aceita só o que muda, por exemplo `{"categoria": 2}` ou `{"quantidade_total": 5}`.
- `DELETE /api/livros/1/` devolve `204 No Content`, ou `409` se o livro tiver empréstimos.
- `POST /api/livros/1/emprestar/` devolve `200 OK` com o livro e `quantidade_disponivel` menos 1, ou `409` sem estoque:

```json
{
    "detail": "Não há exemplares disponíveis para empréstimo."
}
```

Erros da Entrega 1, que continuam iguais:

```json
// GET /api/livros/999/  → 404
{"detail": "Livro não encontrado."}

// DELETE /api/livros/  → 405
{"detail": "Método \"DELETE\" não é permitido."}

// POST /api/livros/ com "isbn": "123"  → 400
{"isbn": ["O ISBN deve conter exatamente 13 dígitos numéricos."]}
```

## Admin

Em `/admin/` (entre com o superusuário criado no passo 5) estão `Categoria`, `Livro`, `Aluno` e `Empréstimo`, cada um com `list_display`, `list_filter` e `search_fields`. A página da categoria mostra os livros dela e a do aluno mostra o histórico de empréstimos (inlines, só leitura: empréstimos e devoluções são feitos pela API, que cuida do estoque).

## Coleção de testes

A coleção do Postman está em [`collections.json`](collections.json), com as pastas **CRUD**, **Filtros e Ações**, **Tratamento de Erros** e, na Entrega 2, **Entrega 2 - Novas Entidades** e **Entrega 2 - Erros** (400 de chave inexistente e 409 ao apagar registro em uso). Importe no Postman (ou Insomnia / Thunder Client); a variável `base_url` já vem como `http://127.0.0.1:8000`. Rode `python manage.py loaddata dados_exemplo` antes para os ids usados nas requisições existirem.
