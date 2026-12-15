from django.test import TestCase
from rest_framework import status
from rest_framework.test import APITestCase

from .models import Categoria, Livro


class LivroModelTestCase(TestCase):
    def setUp(self):
        self.categoria = Categoria.objects.create(nome="Ficção")
        self.livro = Livro.objects.create(
            categoria=self.categoria,
            titulo="Dom Casmurro",
            autor="Machado de Assis",
            isbn="9788535914849",
            ano_publicacao=1899,
            quantidade_total=2,
            quantidade_disponivel=1,
        )

    def test_str_e_ordenacao_do_model(self):
        Livro.objects.create(
            categoria=self.categoria,
            titulo="A Hora da Estrela",
            autor="Clarice Lispector",
            isbn="9788520925683",
            ano_publicacao=1977,
            quantidade_total=1,
            quantidade_disponivel=1,
        )
        self.assertEqual(str(self.livro), "Dom Casmurro (Machado de Assis)")
        titulos = list(Livro.objects.values_list("titulo", flat=True))
        self.assertEqual(titulos, ["A Hora da Estrela", "Dom Casmurro"])

    def test_esta_disponivel(self):
        self.assertTrue(self.livro.esta_disponivel)

        self.livro.quantidade_disponivel = 0
        self.assertFalse(self.livro.esta_disponivel)


class LivroAPITestCase(APITestCase):
    def setUp(self):
        self.categoria = Categoria.objects.create(nome="Ficção")
        self.livro = Livro.objects.create(
            categoria=self.categoria,
            titulo="Dom Casmurro",
            autor="Machado de Assis",
            isbn="9788535914849",
            ano_publicacao=1899,
            quantidade_total=2,
            quantidade_disponivel=1,
        )

    # --- CRUD (GET, POST, PUT, PATCH, DELETE) ---

    def test_listar_livros(self):
        response = self.client.get("/api/livros/")
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data["count"], 1)
        self.assertEqual(response.data["results"][0]["titulo"], "Dom Casmurro")

    def test_criar_livro_sucesso(self):
        payload = {
            "titulo": "Memórias Póstumas",
            "autor": "Machado de Assis",
            "isbn": "9788535914856",
            "ano_publicacao": 1881,
            "quantidade_total": 3,
            "quantidade_disponivel": 3,
            "categoria": self.categoria.id,
        }
        response = self.client.post("/api/livros/", payload, format="json")
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertEqual(Livro.objects.count(), 2)

    def test_detalhar_livro(self):
        response = self.client.get(f"/api/livros/{self.livro.id}/")
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data["isbn"], "9788535914849")

    def test_atualizar_livro_put(self):
        payload = {
            "titulo": "Dom Casmurro (Editado)",
            "autor": "Machado de Assis",
            "isbn": "9788535914849",
            "ano_publicacao": 1900,
            "quantidade_total": 4,
            "quantidade_disponivel": 2,
           "categoria": self.categoria.id,
        }
        response = self.client.put(
            f"/api/livros/{self.livro.id}/", payload, format="json"
        )
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.livro.refresh_from_db()
        self.assertEqual(self.livro.titulo, "Dom Casmurro (Editado)")
        self.assertEqual(self.livro.quantidade_total, 4)

    def test_atualizar_parcial_patch(self):
        response = self.client.patch(
            f"/api/livros/{self.livro.id}/",
            {"quantidade_total": 5},
            format="json",
        )
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.livro.refresh_from_db()
        self.assertEqual(self.livro.quantidade_total, 5)
        self.assertEqual(self.livro.autor, "Machado de Assis")

    def test_deletar_livro(self):
        response = self.client.delete(f"/api/livros/{self.livro.id}/")
        self.assertEqual(response.status_code, status.HTTP_204_NO_CONTENT)
        self.assertEqual(Livro.objects.count(), 0)

    # --- Validações (400 Bad Request) ---

    def test_validacao_isbn_invalido(self):
        payload = {
            "titulo": "Livro Ruim",
            "autor": "Autor",
            "isbn": "123",
            "ano_publicacao": 2024,
            "quantidade_total": 1,
            "quantidade_disponivel": 1,
           "categoria": self.categoria.id,
        }
        response = self.client.post("/api/livros/", payload, format="json")
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("isbn", response.data)

    def test_validacao_disponivel_maior_que_total(self):
        payload = {
            "titulo": "Livro Ruim",
            "autor": "Autor",
            "isbn": "9788535914111",
            "ano_publicacao": 2024,
            "quantidade_total": 1,
            "quantidade_disponivel": 5,
         "categoria": self.categoria.id,
        }
        response = self.client.post("/api/livros/", payload, format="json")
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("quantidade_disponivel", response.data)

        # Também testa PATCH enviando apenas quantidade_disponivel maior que total salvo
        patch_resp = self.client.patch(
            f"/api/livros/{self.livro.id}/",
            {"quantidade_disponivel": 5},
            format="json",
        )
        self.assertEqual(patch_resp.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("quantidade_disponivel", patch_resp.data)

    # --- Filtros, Ação Extra e Rota Auxiliar ---

    def test_filtros_por_autor_e_disponivel(self):
        Livro.objects.create(
            categoria=self.categoria,
            titulo="Vidas Secas",
            autor="Graciliano Ramos",
            isbn="9788501012345",
            ano_publicacao=1938,
            quantidade_total=2,
            quantidade_disponivel=0,
        )

        resp_autor = self.client.get("/api/livros/?autor=machado")
        self.assertEqual(resp_autor.status_code, status.HTTP_200_OK)
        self.assertEqual(resp_autor.data["count"], 1)
        self.assertEqual(resp_autor.data["results"][0]["titulo"], "Dom Casmurro")

        resp_disp = self.client.get("/api/livros/?disponivel=true")
        self.assertEqual(resp_disp.status_code, status.HTTP_200_OK)
        self.assertEqual(resp_disp.data["count"], 1)

        resp_indisp = self.client.get("/api/livros/?disponivel=false")
        self.assertEqual(resp_indisp.status_code, status.HTTP_200_OK)
        self.assertEqual(resp_indisp.data["count"], 1)
        self.assertEqual(resp_indisp.data["results"][0]["titulo"], "Vidas Secas")

    def test_emprestar_sucesso_e_sem_estoque(self):
        # Com estoque -> 200 OK e diminui 1
        resp_ok = self.client.post(f"/api/livros/{self.livro.id}/emprestar/")
        self.assertEqual(resp_ok.status_code, status.HTTP_200_OK)
        self.livro.refresh_from_db()
        self.assertEqual(self.livro.quantidade_disponivel, 0)

        # Sem estoque -> 409 Conflict
        resp_erro = self.client.post(f"/api/livros/{self.livro.id}/emprestar/")
        self.assertEqual(resp_erro.status_code, status.HTTP_409_CONFLICT)
        self.assertIn("detail", resp_erro.data)

    def test_resumo_biblioteca(self):
        resp = self.client.get("/api/livros/resumo/")
        self.assertEqual(resp.status_code, status.HTTP_200_OK)
        self.assertEqual(resp.data["total_titulos"], 1)
        self.assertEqual(resp.data["total_exemplares"], 2)
        self.assertEqual(resp.data["exemplares_disponiveis"], 1)
        self.assertEqual(resp.data["exemplares_emprestados"], 1)

        # Quando não há livros cadastrados, deve devolver 0 e não None
        Livro.objects.all().delete()
        resp_vazio = self.client.get("/api/livros/resumo/")
        self.assertEqual(resp_vazio.status_code, status.HTTP_200_OK)
        self.assertEqual(resp_vazio.data["total_exemplares"], 0)

    # --- Erros 404 e 405 ---

    def test_erro_404_livro_inexistente(self):
        response = self.client.get("/api/livros/999/")
        self.assertEqual(response.status_code, status.HTTP_404_NOT_FOUND)
        self.assertEqual(response.data["detail"], "Livro não encontrado.")

    def test_erro_405_verbo_nao_permitido(self):
        resp_lista = self.client.delete("/api/livros/")
        self.assertEqual(resp_lista.status_code, status.HTTP_405_METHOD_NOT_ALLOWED)

        resp_resumo = self.client.post("/api/livros/resumo/")
        self.assertEqual(resp_resumo.status_code, status.HTTP_405_METHOD_NOT_ALLOWED)
