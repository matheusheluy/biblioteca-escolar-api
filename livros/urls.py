from django.urls import path
from rest_framework.routers import DefaultRouter

from .views import (
    AlunoViewSet,
    CategoriaViewSet,
    EmprestimoViewSet,
    LivroViewSet,
    resumo_livros,
)

router = DefaultRouter()
router.register("livros", LivroViewSet, basename="livro")
router.register("categorias", CategoriaViewSet, basename="categoria")
router.register("alunos", AlunoViewSet, basename="aluno")
router.register("emprestimos", EmprestimoViewSet, basename="emprestimo")

# A rota "resumo/" vem antes das rotas do router; caso contrário,
# "resumo" seria interpretado como o <id> de um livro e daria 404.
urlpatterns = [
    path("livros/resumo/", resumo_livros, name="livro-resumo"),
] + router.urls
