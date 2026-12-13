# biblioteca-escolar-api

API REST em Django REST Framework para gestão do acervo de uma biblioteca escolar.

**Tema:** Biblioteca Escolar · **Grupo:** 01

## Integrantes do Grupo
- MATHEUS HELUY CARNEIRO SEREJO DE CARVALHO
- PEDRO ARTUR OLIVEIRA COSTA
- RAFAEL ABREU PEREIRA
- CRISTIAN ALEX ALENCAR MORAIS
- NYCOLY KAROLAYNY ROSA SANTIAGO

## Problema

A biblioteca de uma escola controla o acervo em planilhas e não sabe, de forma confiável, quantos exemplares de cada livro estão disponíveis. Esta API centraliza o cadastro dos livros, controla a quantidade total e disponível de exemplares e registra empréstimos, impedindo que um livro sem exemplares disponíveis seja emprestado.

## Como instalar e rodar

Pré-requisito: Python 3.

```bash
git clone <url-do-repositorio>
cd biblioteca-escolar-api

python -m venv venv
# Windows
venv\Scripts\activate
# Linux / macOS
source venv/bin/activate

pip install -r requirements.txt

# Cria o .env a partir do modelo
# Windows
copy .env.example .env
# Linux / macOS
cp .env.example .env

# Gera uma SECRET_KEY e cola no .env (veja abaixo)
python -c "from django.core.management.utils import get_random_secret_key; print(get_random_secret_key())"

python manage.py migrate
python manage.py createsuperuser   # para acessar o /admin/
python manage.py runserver
```

### Variáveis de ambiente (`.env`)

A `SECRET_KEY` do Django não fica no código: o `config/settings.py` lê a variável `DJANGO_SECRET_KEY` do arquivo `.env`, carregado pelo `python-dotenv`. O `.env` **não vai para o git** (está no `.gitignore`), então cada pessoa cria o seu a partir do `.env.example`.

Depois de copiar o modelo, cole a chave gerada pelo comando acima no `.env`, sem aspas:

```
DJANGO_SECRET_KEY=cole-aqui-a-chave-gerada
```

Se o `.env` não existir, o projeto não sobe e mostra `KeyError: 'DJANGO_SECRET_KEY'`. Se a variável existir mas estiver vazia, o Django também acusa erro: a `SECRET_KEY` não pode ser vazia.

> No Windows, crie e edite o `.env` pelo editor (ou com `copy`, como acima). Evite `echo ... > .env` no PowerShell: ele grava o arquivo em UTF-16 e o `python-dotenv` não consegue lê-lo.

A API fica em `http://127.0.0.1:8000/api/` e o admin em `http://127.0.0.1:8000/admin/`.

Para rodar os testes automatizados:

```bash
python manage.py test
```

## Endpoints

| Verbo | Rota | Descrição | Status de sucesso |
|---|---|---|---|
| GET | `/api/livros/` | Lista os livros (paginado, 10 por página) | 200 |
| POST | `/api/livros/` | Cria um livro | 201 |
| GET | `/api/livros/<id>/` | Detalha um livro | 200 |
| PUT | `/api/livros/<id>/` | Substitui todos os dados de um livro | 200 |
| PATCH | `/api/livros/<id>/` | Altera parte dos dados de um livro | 200 |
| DELETE | `/api/livros/<id>/` | Remove um livro | 204 |
| POST | `/api/livros/<id>/emprestar/` | Empresta um exemplar (ação extra) | 200 |
| GET | `/api/livros/resumo/` | Resumo do acervo (rota auxiliar) | 200 |

### Filtros na listagem

| Parâmetro | Exemplo | Efeito |
|---|---|---|
| `autor` | `/api/livros/?autor=machado` | Livros cujo autor contém o texto (sem diferenciar maiúsculas) |
| `disponivel` | `/api/livros/?disponivel=true` | `true`: com exemplares disponíveis; `false`: sem exemplares |
| `search` | `/api/livros/?search=assis` | Busca o texto no título ou no autor, ou o ISBN completo (13 dígitos, comparação exata) |
| `ordering` | `/api/livros/?ordering=-ano_publicacao` | Ordena por `titulo`, `autor`, `ano_publicacao`, `quantidade_disponivel` ou `criado_em`; o `-` inverte a ordem |
| `page` | `/api/livros/?page=2` | Página da listagem |

Os parâmetros podem ser combinados, por exemplo `/api/livros/?disponivel=true&search=machado&ordering=-ano_publicacao`.

### Dois estilos de view

- **`ModelViewSet` + `DefaultRouter`** (`LivroViewSet`): gera as rotas do CRUD completo e a ação `emprestar`.
- **`@api_view`** (`resumo_livros`): a rota auxiliar `/api/livros/resumo/`, escrita como função. Ela é registrada **antes** das rotas do router, porque senão `resumo` seria interpretado como o `<id>` de um livro.

### Regra de negócio: empréstimo

`POST /api/livros/<id>/emprestar/` diminui em 1 a `quantidade_disponivel`. Se o livro não tiver exemplares disponíveis, a API devolve **409 Conflict** e não altera nada.

### Validações

- `isbn` precisa ter exatamente 13 dígitos numéricos.
- `ano_publicacao` precisa ser maior que zero.
- `quantidade_disponivel` não pode ser maior que `quantidade_total`.
- As quantidades não podem ser negativas.

Todas essas regras também estão no model, então valem igualmente no admin (`/admin/`).

### Erros

| Status | Quando acontece | Exemplo |
|---|---|---|
| 400 Bad Request | Dados inválidos (falha nas validações do serializer) | `POST /api/livros/` com `"isbn": "123"` |
| 404 Not Found | Id inexistente | `GET /api/livros/999/` |
| 405 Method Not Allowed | Verbo não aceito pela rota | `DELETE /api/livros/`, `POST /api/livros/resumo/`, `GET /api/livros/1/emprestar/` |
| 409 Conflict | Empréstimo de livro sem exemplares disponíveis | `POST /api/livros/1/emprestar/` com `quantidade_disponivel = 0` |

## Exemplos de requisição e resposta

### GET `/api/livros/`: listar

Resposta `200 OK`:

```json
{
    "count": 1,
    "next": null,
    "previous": null,
    "results": [
        {
            "id": 1,
            "titulo": "O Cortiço",
            "autor": "Aluísio Azevedo",
            "isbn": "9788508045678",
            "ano_publicacao": 1890,
            "quantidade_total": 3,
            "quantidade_disponivel": 3,
            "criado_em": "2026-12-02T10:00:00-03:00"
        }
    ]
}
```

### POST `/api/livros/`: criar

Requisição:

```json
{
    "titulo": "O Cortiço",
    "autor": "Aluísio Azevedo",
    "isbn": "9788508045678",
    "ano_publicacao": 1890,
    "quantidade_total": 3,
    "quantidade_disponivel": 3
}
```

Resposta `201 Created`:

```json
{
    "id": 1,
    "titulo": "O Cortiço",
    "autor": "Aluísio Azevedo",
    "isbn": "9788508045678",
    "ano_publicacao": 1890,
    "quantidade_total": 3,
    "quantidade_disponivel": 3,
    "criado_em": "2026-12-02T10:00:00-03:00"
}
```

Resposta `400 Bad Request` (ISBN inválido):

```json
{
    "isbn": ["O ISBN deve conter exatamente 13 dígitos numéricos."]
}
```

### GET `/api/livros/1/`: detalhar

Resposta `200 OK`:

```json
{
    "id": 1,
    "titulo": "O Cortiço",
    "autor": "Aluísio Azevedo",
    "isbn": "9788508045678",
    "ano_publicacao": 1890,
    "quantidade_total": 3,
    "quantidade_disponivel": 3,
    "criado_em": "2026-12-02T10:00:00-03:00"
}
```

Resposta `404 Not Found` (`GET /api/livros/999/`):

```json
{
    "detail": "Livro não encontrado."
}
```

### PUT `/api/livros/1/`: substituir

O PUT exige **todos** os campos editáveis.

Requisição:

```json
{
    "titulo": "O Cortiço (Edição Especial)",
    "autor": "Aluísio Azevedo",
    "isbn": "9788508045678",
    "ano_publicacao": 1890,
    "quantidade_total": 4,
    "quantidade_disponivel": 3
}
```

Resposta `200 OK`:

```json
{
    "id": 1,
    "titulo": "O Cortiço (Edição Especial)",
    "autor": "Aluísio Azevedo",
    "isbn": "9788508045678",
    "ano_publicacao": 1890,
    "quantidade_total": 4,
    "quantidade_disponivel": 3,
    "criado_em": "2026-12-02T10:00:00-03:00"
}
```

### PATCH `/api/livros/1/`: alterar parcialmente

O PATCH aceita **só** os campos que vão mudar; os outros continuam como estão.

Requisição:

```json
{
    "quantidade_total": 5
}
```

Resposta `200 OK`:

```json
{
    "id": 1,
    "titulo": "O Cortiço (Edição Especial)",
    "autor": "Aluísio Azevedo",
    "isbn": "9788508045678",
    "ano_publicacao": 1890,
    "quantidade_total": 5,
    "quantidade_disponivel": 3,
    "criado_em": "2026-12-02T10:00:00-03:00"
}
```

### DELETE `/api/livros/1/`: remover

Resposta `204 No Content` (sem corpo).

### POST `/api/livros/1/emprestar/`: ação extra

Resposta `200 OK`: o livro com `quantidade_disponivel` diminuída em 1.

Resposta `409 Conflict` (sem exemplares disponíveis):

```json
{
    "detail": "Não há exemplares disponíveis para empréstimo."
}
```

### GET `/api/livros/resumo/`: rota auxiliar

Resposta `200 OK`:

```json
{
    "total_titulos": 2,
    "total_exemplares": 7,
    "exemplares_disponiveis": 5,
    "exemplares_emprestados": 2
}
```

Resposta `405 Method Not Allowed` (`POST /api/livros/resumo/`):

```json
{
    "detail": "Método \"POST\" não é permitido."
}
```

## Coleção de testes

A coleção do Postman está em [`collections.json`](collections.json), com as pastas **CRUD**, **Filtros e Ações** e **Tratamento de Erros** (400, 404, 405 e 409). Para usar, importe o arquivo no Postman (ou no Insomnia / Thunder Client). A variável `base_url` já vem configurada como `http://127.0.0.1:8000`.
