from django.db.models import ProtectedError
from rest_framework import status
from rest_framework.response import Response
from rest_framework.views import exception_handler


def tratar_excecoes(exc, context):
    """Handler de exceções do DRF (configurado em REST_FRAMEWORK no settings).

    O ProtectedError é uma exceção do Django, não do DRF: sem este tratamento,
    apagar um registro protegido por on_delete=PROTECT viraria erro 500.
    Aqui ele vira 409 Conflict, com uma mensagem dizendo o que impede a exclusão.
    """
    if isinstance(exc, ProtectedError):
        # protected_objects traz os registros que ainda apontam para o que se
        # tentou apagar, por exemplo os livros de uma categoria.
        contagem = {}
        for obj in exc.protected_objects:
            contagem[obj._meta] = contagem.get(obj._meta, 0) + 1
        vinculados = ", ".join(
            f"{qtd} {meta.verbose_name if qtd == 1 else meta.verbose_name_plural}".lower()
            for meta, qtd in contagem.items()
        )
        return Response(
            {
                "detail": (
                    "Não é possível apagar este registro porque ele está em uso. "
                    f"Registros vinculados: {vinculados}."
                )
            },
            status=status.HTTP_409_CONFLICT,
        )

    # Para todo o resto, mantém o comportamento padrão do DRF (400, 404, 405...).
    return exception_handler(exc, context)
