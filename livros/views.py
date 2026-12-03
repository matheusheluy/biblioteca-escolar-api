from django.db.models import Count, F, Sum
from django.http import Http404
from rest_framework import filters, serializers, status, viewsets
from rest_framework.decorators import action, api_view
from rest_framework.exceptions import NotFound
from rest_framework.response import Response

from .models import Livro
from .serializers import LivroSerializer


class LivroViewSet(viewsets.ModelViewSet):
    serializer_class = LivroSerializer

    # ?search=  busca o texto em título ou autor, ou o ISBN exato
    #           ("=" faz comparação exata, para "978" não trazer todos os livros).
    # ?ordering= ordena pelo campo (prefixo "-" para ordem decrescente).
    filter_backends = [filters.SearchFilter, filters.OrderingFilter]
    search_fields = ["titulo", "autor", "=isbn"]
    ordering_fields = [
        "titulo",
        "autor",
        "ano_publicacao",
        "quantidade_disponivel",
        "criado_em",
    ]
    ordering = ["titulo"]

    def get_queryset(self):
        queryset = Livro.objects.all().order_by("titulo")
        params = self.request.query_params

        autor = params.get("autor")
        if autor:
            queryset = queryset.filter(autor__icontains=autor)

        disponivel = params.get("disponivel")
        if disponivel is not None:
            valor = disponivel.lower()
            if valor in ("true", "1"):
                queryset = queryset.filter(quantidade_disponivel__gt=0)
            elif valor in ("false", "0"):
                queryset = queryset.filter(quantidade_disponivel=0)

        return queryset

    def get_object(self):
        # Troca a mensagem padrão do Django ("No Livro matches the given query.")
        # por uma em português. Vale para GET, PUT, PATCH, DELETE e emprestar.
        try:
            return super().get_object()
        except Http404:
            raise NotFound("Livro não encontrado.")

    # serializer_class vazio: a ação não recebe dados, então a página do DRF
    # mostra apenas o botão POST, sem o formulário de campos do livro.
    @action(detail=True, methods=["post"], serializer_class=serializers.Serializer)
    def emprestar(self, request, pk=None):
        livro = self.get_object()

        # Decrementa direto no banco e só se ainda houver exemplar,
        # evitando que dois empréstimos simultâneos deixem o valor negativo.
        atualizados = Livro.objects.filter(
            pk=livro.pk, quantidade_disponivel__gt=0
        ).update(quantidade_disponivel=F("quantidade_disponivel") - 1)

        if not atualizados:
            return Response(
                {"detail": "Não há exemplares disponíveis para empréstimo."},
                status=status.HTTP_409_CONFLICT,
            )

        livro.refresh_from_db()
        serializer = LivroSerializer(livro, context=self.get_serializer_context())
        return Response(serializer.data)


@api_view(["GET"])
def resumo_livros(request):
    """Rota auxiliar escrita com @api_view: números gerais do acervo."""
    dados = Livro.objects.aggregate(
        total_titulos=Count("id"),
        total_exemplares=Sum("quantidade_total"),
        exemplares_disponiveis=Sum("quantidade_disponivel"),
    )
    # Sum devolve None quando não há livros cadastrados.
    total = dados["total_exemplares"] or 0
    disponiveis = dados["exemplares_disponiveis"] or 0
    return Response(
        {
            "total_titulos": dados["total_titulos"],
            "total_exemplares": total,
            "exemplares_disponiveis": disponiveis,
            "exemplares_emprestados": total - disponiveis,
        }
    )
