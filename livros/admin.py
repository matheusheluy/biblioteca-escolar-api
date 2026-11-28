from django.contrib import admin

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
