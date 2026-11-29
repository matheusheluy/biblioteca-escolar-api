import re

from rest_framework import serializers

from .models import Livro


class LivroSerializer(serializers.ModelSerializer):
    class Meta:
        model = Livro
        fields = [
            "id",
            "titulo",
            "autor",
            "isbn",
            "ano_publicacao",
            "quantidade_total",
            "quantidade_disponivel",
            "criado_em",
        ]
        read_only_fields = ["id", "criado_em"]
        extra_kwargs = {
            "quantidade_total": {"min_value": 0},
            "quantidade_disponivel": {"min_value": 0},
        }

    def validate_isbn(self, value):
        if not re.fullmatch(r"[0-9]{13}", value):
            raise serializers.ValidationError(
                "O ISBN deve conter exatamente 13 dígitos numéricos."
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
