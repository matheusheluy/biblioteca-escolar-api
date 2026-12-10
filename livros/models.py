from django.core.exceptions import ValidationError
from django.core.validators import MinValueValidator, RegexValidator
from django.db import models
from django.db.models import Q, F, CheckConstraint
from django.db.models.fields.files import default_storage
from django.utils import choices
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
        return f"{self.nome} ({self.matricula})"


class Emprestimo(models.Model):
    STATUS_ABERTO = "aberto"
    STATUS_DEVOLVIDO = "devolvido"
    STATUS_ATRASADO = "atrasado"
    STATUS_CHOICES = [
        (STATUS_ABERTO, "Aberto"),
        (STATUS_DEVOLVIDO, "Devolvido"),
        (STATUS_ATRASADO, "Atrasado"),
    ]

    livro = models.ForeignKey(
        Livro,
        on_delete=models.PROTECT,
        related_name="emprestimo"
    )
    aluno = models.ForeignKey(
        Aluno,
        on_delete=models.PROTECT,
        related_name="emprestimo"
    )
    

    data_emprestimo = models.DateField(auto_now_add=True)
    data_prevista_devolucao = models.DateField()
    data_devolucao = models.DateField(null=True, blank=True)

    status = models.CharField(
        max_length=15,
        choices=STATUS_CHOICES,
        default=STATUS_ABERTO,
    )

    class Meta:
        ordering = ["-data_emprestimo", "-id"]
        verbose_name = "Emprestimo"
        verbose_name_plural = "Emprestimos"
    def __str__(self):
        return f"{self.livro.titulo} - {self.aluno.nome} ({self.status})"

        def clean(self):
            if self.data_devolucao and self.data_emprestimo:
                data_dev = self.data_devolucao
                data_emp = self.data_emprestimo

            # Se for datetime, extrai apenas a data (ignora a hora)
                if hasattr(data_dev, 'date') and callable(data_dev.date):
                    data_dev = data_dev.date()
                if hasattr(data_emp, 'date') and callable(data_emp.date):
                    data_emp = data_emp.date()

                if data_dev < data_emp:
                    raise ValidationError(
                        {
                            "data_devolucao": (
                                "A data de devolução não pode ser anterior à data do empréstimo."
                            )
                        }
                    )
