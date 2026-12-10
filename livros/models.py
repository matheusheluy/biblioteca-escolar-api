from django.core.exceptions import ValidationError
from django.core.validators import MinValueValidator, RegexValidator
from django.db import models
from django.db.models import Q, F, CheckConstraint
from django.utils.http import MAX_URL_LENGTH 

class Categoria(models.Model):
    nome = models.CharField(max_length=80, unique=True)
    descricao = models.TextField(blank=True)
    ativa = models.BooleanField(default=True)
    criado_em = models.DateTimeField(auto_now_add=True)

    class Meta:
            ordering = ["nome"]
            verbose_name = "Categoria"
            verbose_name_plural = "Categorias"

    def __str__(self):
        return self.nome

class Livro(models.Model):
    categoria = models.ForeignKey(
        Categoria,
        on_delete=models.PROTECT,
        related_name="livros",
    )
    titulo = models.CharField(max_length=200)
    autor = models.CharField(max_length=150)
    isbn = models.CharField(
        max_length=13,
        unique=True,
        validators=[
            RegexValidator(
                r"^[0-9]{13}$",
                message="O ISBN deve conter exatamente 13 dígitos numéricos.",
            )
        ],
    )
    ano_publicacao = models.IntegerField(
        validators=[
            MinValueValidator(1, message="O ano de publicação deve ser maior que zero.")
        ]
    )
    quantidade_total = models.IntegerField(
        validators=[MinValueValidator(0, message="A quantidade total não pode ser negativa.")]
    )
    quantidade_disponivel = models.IntegerField(
        validators=[MinValueValidator(0, message="A quantidade disponível não pode ser negativa.")]
    )
    ativo = models.BooleanField(default=True)
    criado_em = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["titulo"]
        verbose_name = "Livro"
        verbose_name_plural = "Livros"
        constraints = [
            CheckConstraint(
                condition=Q(ano_publicacao__gte=1),
                name="livro_ano_publicacao_positivo",
            ),
            CheckConstraint(
                condition=Q(quantidade_total__gte=0),
                name="livro_quantidade_total_nao_negativa",
            ),
            CheckConstraint(
                condition=Q(quantidade_disponivel__gte=0),
                name="livro_quantidade_disponivel_nao_negativa",
            ),
            CheckConstraint(
                condition=Q(quantidade_disponivel__lte=F("quantidade_total")),
                name="livro_disponivel_menor_ou_igual_total",
            ),
        ]

    def __str__(self):
        return f"{self.titulo} ({self.autor})"

    def clean(self):
        # Chamado pelo admin (full_clean) antes de salvar.
        # Na API a mesma regra fica no validate() do serializer.
        if (
            self.quantidade_total is not None
            and self.quantidade_disponivel is not None
            and self.quantidade_disponivel > self.quantidade_total
        ):
            raise ValidationError(
                {
                    "quantidade_disponivel": (
                        "A quantidade disponível não pode ser maior que a quantidade total."
                    )
                }
            )

    @property
    def esta_disponivel(self):
        return self.ativo and self.quantidade_disponivel > 0

class Aluno(models.Model):
    nome = models.CharField(max_length=120)
    matricula = models.CharField(max_length=20, unique=True)
    email = models.EmailField()
    turma = models.CharField(max_length=30)
    ativo = models.BooleanField(default=True)

    class Meta:
        ordering = ["nome"]
        verbose_name = "Aluno"
        verbose_name_plural = "Alunos"

    def __str__(self):
        return f"{self.nome}({self.matricula})"

