# Diagrama ER e Dicionário de Entidades — Biblioteca Escolar (Grupo 01)

## Diagrama Entidade-Relacionamento (ER)

```mermaid
erDiagram
    CATEGORIA {
        bigint id PK
        varchar nome UK "max 80, unico"
        text descricao "opcional"
        boolean ativa "default true"
        datetime criado_em "auto"
    }

    LIVRO {
        bigint id PK
        bigint categoria_id FK "PROTECT -> Categoria.id"
        varchar titulo "max 200"
        varchar autor "max 150"
        varchar isbn UK "13 digitos, unico"
        int ano_publicacao "maior que 0"
        int quantidade_total "nao negativo"
        int quantidade_disponivel "0..quantidade_total"
        boolean ativo "default true"
        datetime criado_em "auto"
    }

    ALUNO {
        bigint id PK
        varchar nome "max 120"
        varchar matricula UK "max 20, unico"
        varchar email "EmailField"
        varchar turma "max 30"
        boolean ativo "default true"
    }

    EMPRESTIMO {
        bigint id PK
        bigint livro_id FK "PROTECT -> Livro.id"
        bigint aluno_id FK "PROTECT -> Aluno.id"
        date data_emprestimo "auto"
        date data_prevista_devolucao
        date data_devolucao "opcional"
        varchar status "aberto | devolvido | atrasado"
    }

    CATEGORIA ||--o{ LIVRO : "agrupa (livros)"
    LIVRO ||--o{ EMPRESTIMO : "emprestado em (emprestimos)"
    ALUNO ||--o{ EMPRESTIMO : "realiza (emprestimos)"
```

## Tabela das Entidades e Relacionamentos

| Entidade | Campos principais | Chave Única (`unique`) | Relacionamentos (`ForeignKey`) | `on_delete` escolhido | Motivo do `on_delete` |
|---|---|---|---|---|---|
| `Categoria` | `nome`, `descricao`, `ativa`, `criado_em` | `nome` | — (recebe `livros` via `related_name`) | — | — |
| `Livro` | `titulo`, `autor`, `isbn`, `ano_publicacao`, `quantidade_total`, `quantidade_disponivel`, `ativo`, `criado_em` | `isbn` | `categoria` → `Categoria` (`related_name="livros"`) | `models.PROTECT` | Impede apagar uma categoria que ainda possui livros cadastrados no acervo. |
| `Aluno` | `nome`, `matricula`, `email`, `turma`, `ativo` | `matricula` | — (recebe `emprestimos` via `related_name`) | — | — |
| `Emprestimo` | `data_emprestimo`, `data_prevista_devolucao`, `data_devolucao`, `status` | — | `livro` → `Livro` (`related_name="emprestimos"`), `aluno` → `Aluno` (`related_name="emprestimos"`) | `models.PROTECT` | Preserva o histórico de empréstimos: não deixa apagar um livro ou aluno que já tenha empréstimos vinculados. |
