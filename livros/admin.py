from django.contrib import admin
from django.forms import fields

# Register your models here.

from .models import Livro


@admin.register(Livro)
class LivroAdmin(admin.ModelAdmin):
    list_display = (
        "titulo",
        "autor",
        "isbn",
        "ano_publicacao",
        "quantidade_total",
        "quantidade_disponivel",
        "ativo",
        "criado_em",
    )

    list_filter = ("ativo", "ano_publicacao")
    search_fields = ("titulo", "autor", "isbn")
    
    ordering = ("titulo",)

    list_per_page = 20
    
    readonly_fields = ("criado_em",)
    
    fieldsets = (
        (
            "Dados da Obra",
            {
                "fields" : ("titulo", "autor", "isbn", "ano_publicacao"),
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
