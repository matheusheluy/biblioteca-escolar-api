from django.urls import path
from rest_framework.routers import DefaultRouter

from .views import LivroViewSet, resumo_livros

router = DefaultRouter()
router.register("livros", LivroViewSet, basename="livro")

# A rota "resumo/" vem antes das rotas do router; caso contrário,
# "resumo" seria interpretado como o <id> de um livro e daria 404.
urlpatterns = [
    path("livros/resumo/", resumo_livros, name="livro-resumo"),
] + router.urls
