from django.db import transaction
from django.db.models import Count, F, Sum
from django.http import Http404
from django.utils import timezone
from rest_framework import filters, serializers, status, viewsets
from rest_framework.decorators import action, api_view
from rest_framework.exceptions import NotFound, ValidationError
from rest_framework.response import Response

from .models import Aluno, Categoria, Emprestimo, Livro
from .serializers import (
    AlunoSerializer,
    CategoriaSerializer,
    EmprestimoSerializer,
    LivroSerializer,
)


def ler_booleano(params, nome):
    """Lê ?nome=true/false/1/0. Devolve None quando o parâmetro não foi enviado."""
    valor = params.get(nome)
    if valor is None:
        return None
    valor = valor.lower()
    if valor in ("true", "1"):
        return True
    if valor in ("false", "0"):
        return False
    raise ValidationError({nome: "Use true ou false."})


def ler_id(params, nome):
    """Lê um id de relacionamento (?categoria=1). Texto vira 400, e não 500."""
    valor = params.get(nome)
    if valor is None:
        return None
    if not valor.isdigit():
        raise ValidationError({nome: f"O filtro {nome} deve ser um id numérico."})
    return int(valor)


class MensagemNaoEncontradoMixin:
    """Troca a mensagem padrão do 404 por uma em português, por entidade."""

    mensagem_404 = "Registro não encontrado."

    def get_object(self):
        try:
            return super().get_object()
        except Http404:
            raise NotFound(self.mensagem_404)


class CategoriaViewSet(MensagemNaoEncontradoMixin, viewsets.ModelViewSet):
    serializer_class = CategoriaSerializer
    mensagem_404 = "Categoria não encontrada."
    filter_backends = [filters.SearchFilter, filters.OrderingFilter]
    search_fields = ["nome", "descricao"]
    ordering_fields = ["nome", "criado_em"]
    ordering = ["nome"]

    def get_queryset(self):
        queryset = Categoria.objects.all()
        ativa = ler_booleano(self.request.query_params, "ativa")
        if ativa is not None:
            queryset = queryset.filter(ativa=ativa)
        return queryset


class AlunoViewSet(MensagemNaoEncontradoMixin, viewsets.ModelViewSet):
    serializer_class = AlunoSerializer
    mensagem_404 = "Aluno não encontrado."
    filter_backends = [filters.SearchFilter, filters.OrderingFilter]
    search_fields = ["nome", "=matricula", "email"]
    ordering_fields = ["nome", "matricula", "turma"]
    ordering = ["nome"]

    def get_queryset(self):
        queryset = Aluno.objects.all()
        params = self.request.query_params

        turma = params.get("turma")
        if turma:
            queryset = queryset.filter(turma__iexact=turma)

        ativo = ler_booleano(params, "ativo")
        if ativo is not None:
            queryset = queryset.filter(ativo=ativo)

        return queryset


class LivroViewSet(MensagemNaoEncontradoMixin, viewsets.ModelViewSet):
    serializer_class = LivroSerializer
    mensagem_404 = "Livro não encontrado."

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
        # select_related traz a categoria no mesmo SELECT (JOIN), em vez de
        # uma consulta extra por livro para montar o "categoria_nome".
        queryset = Livro.objects.select_related("categoria").order_by("titulo")
        if self.action != "list":
            return queryset
        params = self.request.query_params

        # Filtro pelo relacionamento: GET /api/livros/?categoria=1
        categoria = ler_id(params, "categoria")
        if categoria is not None:
            queryset = queryset.filter(categoria_id=categoria)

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
            else:
                raise ValidationError({"disponivel": "Use true ou false."})

        return queryset

    # serializer_class vazio: a ação não recebe dados, então a página do DRF
    # mostra apenas o botão POST, sem o formulário de campos do livro.
    @action(detail=True, methods=["post"], serializer_class=serializers.Serializer)
    def emprestar(self, request, pk=None):
        livro = self.get_object()

        if not livro.ativo:
            return Response(
                {"detail": "Este livro está inativo e não pode ser emprestado."},
                status=status.HTTP_409_CONFLICT,
            )

        # Decrementa direto no banco e só se ainda houver exemplar,
        # evitando que dois empréstimos simultâneos deixem o valor negativo.
        atualizados = Livro.objects.filter(
            pk=livro.pk, ativo=True, quantidade_disponivel__gt=0
        ).update(quantidade_disponivel=F("quantidade_disponivel") - 1)

        if not atualizados:
            return Response(
                {"detail": "Não há exemplares disponíveis para empréstimo."},
                status=status.HTTP_409_CONFLICT,
            )

        livro.refresh_from_db()
        serializer = LivroSerializer(livro, context=self.get_serializer_context())
        return Response(serializer.data)


class EmprestimoViewSet(MensagemNaoEncontradoMixin, viewsets.ModelViewSet):
    serializer_class = EmprestimoSerializer
    mensagem_404 = "Empréstimo não encontrado."
    filter_backends = [filters.OrderingFilter]
    ordering_fields = ["data_emprestimo", "data_prevista_devolucao", "status"]
    ordering = ["-data_emprestimo", "-id"]

    def get_queryset(self):
        queryset = Emprestimo.objects.select_related("livro", "aluno")
        params = self.request.query_params

        status_param = params.get("status")
        if status_param:
            queryset = queryset.filter(status=status_param)

        aluno = ler_id(params, "aluno")
        if aluno is not None:
            queryset = queryset.filter(aluno_id=aluno)

        livro = ler_id(params, "livro")
        if livro is not None:
            queryset = queryset.filter(livro_id=livro)

        return queryset

    def create(self, request, *args, **kwargs):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        livro = serializer.validated_data["livro"]

        # transaction.atomic: tirar o exemplar do estoque e gravar o empréstimo
        # acontecem juntos. Se um falhar, nenhum dos dois fica salvo.
        with transaction.atomic():
            atualizados = Livro.objects.filter(
                pk=livro.pk, quantidade_disponivel__gt=0
            ).update(quantidade_disponivel=F("quantidade_disponivel") - 1)
            if not atualizados:
                return Response(
                    {"detail": "Não há exemplares disponíveis para empréstimo."},
                    status=status.HTTP_409_CONFLICT,
                )
            serializer.save(status=Emprestimo.STATUS_ABERTO)

        return Response(serializer.data, status=status.HTTP_201_CREATED)

    def perform_destroy(self, instance):
        # Apagar um empréstimo ainda não devolvido devolve o exemplar ao estoque.
        with transaction.atomic():
            if instance.status != Emprestimo.STATUS_DEVOLVIDO:
                Livro.objects.filter(pk=instance.livro_id).update(
                    quantidade_disponivel=F("quantidade_disponivel") + 1
                )
            instance.delete()

    @action(detail=True, methods=["post"], serializer_class=serializers.Serializer)
    def devolver(self, request, pk=None):
        emprestimo = self.get_object()
        if emprestimo.status == Emprestimo.STATUS_DEVOLVIDO:
            return Response(
                {"detail": "Este empréstimo já foi devolvido."},
                status=status.HTTP_409_CONFLICT,
            )

        with transaction.atomic():
            emprestimo.status = Emprestimo.STATUS_DEVOLVIDO
            emprestimo.data_devolucao = timezone.localdate()
            emprestimo.save(update_fields=["status", "data_devolucao"])
            Livro.objects.filter(pk=emprestimo.livro_id).update(
                quantidade_disponivel=F("quantidade_disponivel") + 1
            )

        serializer = EmprestimoSerializer(
            emprestimo, context=self.get_serializer_context()
        )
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

    # annotate + Count/Sum: um GROUP BY por categoria, feito pelo banco.
    por_categoria = (
        Categoria.objects.annotate(
            total_titulos=Count("livros"),
            total_exemplares=Sum("livros__quantidade_total"),
        )
        .order_by("nome")
        .values("id", "nome", "total_titulos", "total_exemplares")
    )

    return Response(
        {
            "total_titulos": dados["total_titulos"],
            "total_exemplares": total,
            "exemplares_disponiveis": disponiveis,
            "exemplares_emprestados": total - disponiveis,
            "emprestimos_abertos": Emprestimo.objects.exclude(
                status=Emprestimo.STATUS_DEVOLVIDO
            ).count(),
            "por_categoria": [
                {**item, "total_exemplares": item["total_exemplares"] or 0}
                for item in por_categoria
            ],
        }
    )
