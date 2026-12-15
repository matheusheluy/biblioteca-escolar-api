from django.contrib import admin

from .models import Aluno, Categoria, Emprestimo, Livro


@admin.register(Livro)
class LivroAdmin(admin.ModelAdmin):
    list_display = (
        "titulo",
        "autor",
        "categoria",
        "isbn",
        "ano_publicacao",
        "quantidade_total",
        "quantidade_disponivel",
        "ativo",
        "criado_em",
    )

    list_filter = ("ativo", "categoria", "ano_publicacao")
    search_fields = ("titulo", "autor", "isbn", "categoria__nome")
    
    ordering = ("titulo",)

    list_per_page = 20
    
    readonly_fields = ("criado_em",)
    
    fieldsets = (
        (
            "Dados da Obra",
            {
                "fields" : ("titulo", "autor", "categoria","isbn", "ano_publicacao"),
            }
        ),
        (
            "Estoque e Disponibilidade",
            {
                "fields": ("quantidade_total", "quantidade_disponivel", "ativo"),
            }
        ),
        (
            "Registro do Sistema",
            {
                "fields": ("criado_em",),
            }
        ),

    )

class LivroInline(admin.TabularInline):
    """Livros da categoria, exibidos dentro da página da categoria."""

    model = Livro
    fields = ("titulo", "autor", "isbn", "quantidade_disponivel", "ativo")
    readonly_fields = fields
    extra = 0
    can_delete = False
    show_change_link = True

    def has_add_permission(self, request, obj=None):
        return False


class EmprestimoInline(admin.TabularInline):
    """Histórico de empréstimos do aluno. Só leitura: o empréstimo é feito
    pela API, que também atualiza o estoque do livro."""

    model = Emprestimo
    fields = ("livro", "status", "data_emprestimo", "data_prevista_devolucao", "data_devolucao")
    readonly_fields = fields
    extra = 0
    can_delete = False
    show_change_link = True

    def has_add_permission(self, request, obj=None):
        return False


@admin.register(Categoria)
class CategoriaAdmin(admin.ModelAdmin):
    list_display = ("nome", "ativa", "criado_em")
    list_filter = ("ativa",)
    search_fields = ("nome", "descricao")
    ordering = ("nome",)
    list_per_page = 20
    readonly_fields = ("criado_em",)
    inlines = [LivroInline]

@admin.register(Aluno)
class AlunoAdmin(admin.ModelAdmin):
    list_display = ("nome", "matricula", "email", "turma", "ativo")
    list_filter = ("ativo", "turma")
    search_fields = ("nome", "matricula", "email")
    ordering = ("nome",)
    list_per_page = 20
    inlines = [EmprestimoInline]

@admin.register(Emprestimo)
class EmprestimoAdmin(admin.ModelAdmin):
    list_display = (
        "livro",
        "aluno",
        "status",
        "data_emprestimo",
        "data_prevista_devolucao",
        "data_devolucao",
    )
    list_filter = ("status", "data_emprestimo", "data_prevista_devolucao")
    search_fields = ("livro__titulo", "aluno__nome", "aluno__matricula")
    ordering = ("-data_emprestimo", "-id")
    list_per_page = 20
    readonly_fields = ("data_emprestimo",)
