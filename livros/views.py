from django.db.models import F
from rest_framework import serializers, status, viewsets
from rest_framework.decorators import action
from rest_framework.response import Response

from .models import Livro
from .serializers import LivroSerializer


class LivroViewSet(viewsets.ModelViewSet):
    serializer_class = LivroSerializer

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
