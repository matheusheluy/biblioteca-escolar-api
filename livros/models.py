from django.db import models

# Create your models here.
class Livro(models.Model):
    titulo = models.CharField(max_length= 200)
    autor = models.CharField(max_length = 150)
    isbn = models.CharField(max_length = 13, unique = True)
    ano_publicacao = models.IntegerField()
    quantidade_total = models.IntegerField()
    quantidade_disponivel = models.IntegerField()
    ativo = models.BooleanField(default = True)
    criado_em = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["titulo"]
        verbose_name = "Livro"
        verbose_name_plural = "Livros"

    def __str__(self):
        return f"{self.titulo} ({self.autor})"
    
    @property
    def esta_disponiveli(self):
        return self.ativo and self.quantidade_disponivel > 0
        
