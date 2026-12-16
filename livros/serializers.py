import re

from django.utils import timezone
from rest_framework import serializers

from .models import Aluno, Categoria, Emprestimo, Livro


def mensagens_fk(entidade):
    """Mensagens claras (400) quando a chave estrangeira enviada é inválida."""
    return {
        "does_not_exist": f"{entidade} com id {{pk_value}} não existe.",
        "incorrect_type": f"O id de {entidade.lower()} deve ser um número inteiro.",
        "required": f"Informe o id de {entidade.lower()}.",
        "null": f"Informe o id de {entidade.lower()}.",
    }


class CategoriaSerializer(serializers.ModelSerializer):
    class Meta:
        model = Categoria
        fields = ["id", "nome", "descricao", "ativa", "criado_em"]
        read_only_fields = ["id", "criado_em"]
        extra_kwargs = {
            "nome": {
                "error_messages": {"unique": "Já existe uma categoria com este nome."}
            }
        }


class AlunoSerializer(serializers.ModelSerializer):
    class Meta:
        model = Aluno
        fields = ["id", "nome", "matricula", "email", "turma", "ativo"]
        read_only_fields = ["id"]
        extra_kwargs = {
            "matricula": {
                "error_messages": {"unique": "Já existe um aluno com esta matrícula."}
            }
        }


class LivroSerializer(serializers.ModelSerializer):
    # A FK é enviada e devolvida como o id da categoria ("categoria": 1).
    # categoria_nome é só leitura, para facilitar a leitura da resposta.
    categoria = serializers.PrimaryKeyRelatedField(
        queryset=Categoria.objects.all(),
        error_messages=mensagens_fk("Categoria"),
    )
    categoria_nome = serializers.CharField(source="categoria.nome", read_only=True)

    class Meta:
        model = Livro
        fields = [
            "id",
            "categoria",
            "categoria_nome",
            "titulo",
            "autor",
            "isbn",
            "ano_publicacao",
            "quantidade_total",
            "quantidade_disponivel",
            "ativo",
            "criado_em",

        ]
        read_only_fields = ["id", "categoria_nome", "criado_em"]
        extra_kwargs = {
            # Os limites mínimos (ano >= 1, quantidades >= 0) vêm dos validadores do
            # model; aqui só trocamos a mensagem padrão do DRF pela mesma do admin.
            "ano_publicacao": {
                "error_messages": {
                    "min_value": "O ano de publicação deve ser maior que zero."
                }
            },
            "quantidade_total": {
                "error_messages": {
                    "min_value": "A quantidade total não pode ser negativa."
                }
            },
            "quantidade_disponivel": {
                "error_messages": {
                    "min_value": "A quantidade disponível não pode ser negativa."
                }
            },
        }

    def validate_isbn(self, value):
        if not re.fullmatch(r"[0-9]{13}", value):
            raise serializers.ValidationError(
                "O ISBN deve conter exatamente 13 dígitos numéricos."
            )
        return value
        def validate_ano_publicacao(self, value):
            if value > timezone.now().year:
                raise serializers.ValidationError(
                    "0 ano de publicação não pode ser no futuro."
                )
            return value
    def validate(self, attrs):
        # Em atualizações parciais (PATCH), usa o valor já salvo para o campo ausente.
        total = attrs.get(
            "quantidade_total", getattr(self.instance, "quantidade_total", None)
        )
        disponivel = attrs.get(
            "quantidade_disponivel",
            getattr(self.instance, "quantidade_disponivel", None),
        )
        if total is not None and disponivel is not None and disponivel > total:
            raise serializers.ValidationError(
                {
                    "quantidade_disponivel": (
                        "A quantidade disponível não pode ser maior que a quantidade total."
                    )
                }
            )
        return attrs


class EmprestimoSerializer(serializers.ModelSerializer):
    livro = serializers.PrimaryKeyRelatedField(
        queryset=Livro.objects.all(), error_messages=mensagens_fk("Livro")
    )
    aluno = serializers.PrimaryKeyRelatedField(
        queryset=Aluno.objects.all(), error_messages=mensagens_fk("Aluno")
    )
    livro_titulo = serializers.CharField(source="livro.titulo", read_only=True)
    aluno_nome = serializers.CharField(source="aluno.nome", read_only=True)

    class Meta:
        model = Emprestimo
        fields = [
            "id",
            "livro",
            "livro_titulo",
            "aluno",
            "aluno_nome",
            "data_emprestimo",
            "data_prevista_devolucao",
            "data_devolucao",
            "status",
        ]
        # data_devolucao só é preenchida pela ação /devolver/, que também
        # devolve o exemplar ao estoque do livro.
        read_only_fields = [
            "id",
            "livro_titulo",
            "aluno_nome",
            "data_emprestimo",
            "data_devolucao",
        ]

    def validate_status(self, value):
        if value == Emprestimo.STATUS_DEVOLVIDO:
            raise serializers.ValidationError(
                "Para devolver o livro use POST /api/emprestimos/<id>/devolver/."
            )
        if self.instance and self.instance.status == Emprestimo.STATUS_DEVOLVIDO:
            raise serializers.ValidationError(
                "Este empréstimo já foi devolvido e não pode mudar de status."
            )
        return value

    def validate(self, attrs):
        livro = attrs.get("livro")
        aluno = attrs.get("aluno")

        if self.instance is None:
            # Regras de quem pode pegar o quê, só na criação.
            if not aluno.ativo:
                raise serializers.ValidationError(
                    {"aluno": "Este aluno está inativo e não pode pegar livros."}
                )
            if not livro.ativo:
                raise serializers.ValidationError(
                    {"livro": "Este livro está inativo e não pode ser emprestado."}
                )
            prevista = attrs.get("data_prevista_devolucao")
            if prevista and prevista < timezone.localdate():
                raise serializers.ValidationError(
                    {
                        "data_prevista_devolucao": (
                            "A data prevista de devolução não pode estar no passado."
                        )
                    }
                )
        else:
            # Trocar o livro ou o aluno de um empréstimo já feito bagunçaria o
            # estoque: o certo é devolver e abrir um novo empréstimo.
            if livro is not None and livro != self.instance.livro:
                raise serializers.ValidationError(
                    {"livro": "O livro de um empréstimo não pode ser alterado."}
                )
            if aluno is not None and aluno != self.instance.aluno:
                raise serializers.ValidationError(
                    {"aluno": "O aluno de um empréstimo não pode ser alterado."}
                )
            prevista = attrs.get("data_prevista_devolucao")
            if prevista and prevista < self.instance.data_emprestimo:
                raise serializers.ValidationError(
                    {
                        "data_prevista_devolucao": (
                            "A data prevista de devolução não pode ser anterior "
                            "à data do empréstimo."
                        )
                    }
                )
        return attrs
