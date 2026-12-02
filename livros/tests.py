from rest_framework.test import APITestCase
from rest_framework import status
from .models import Livro


class QualidadeAPITestCase(APITestCase):
    
    def setUp(self):
        self.livro = Livro.objects.create(
            titulo="Dom Casmurro",
            autor="Machado de Assis",
            isbn="9788535914849",
            ano_publicacao=1899,
            quantidade_total=2,
            quantidade_disponivel=1
        )

    def test_criar_livro_sucesso(self):
        # (201 Created)
        payload = {
            "titulo": "Memórias Póstumas",
            "autor": "Machado de Assis",
            "isbn": "9788535914856",
            "ano_publicacao": 1881,
            "quantidade_total": 3,
            "quantidade_disponivel": 3
        }
        response = self.client.post("/api/livros/", payload)
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertEqual(Livro.objects.count(), 2) 

    def test_validacao_isbn_invalido(self):
        # (400 Bad Request)
        payload = {
            "titulo": "Livro Ruim", "autor": "Autor", "isbn": "123", 
            "ano_publicacao": 2024, "quantidade_total": 1, "quantidade_disponivel": 1
        }
        response = self.client.post("/api/livros/", payload)
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("isbn", response.data) 

    def test_validacao_disponivel_maior_que_total(self):
        # (400 Bad Request)
        payload = {
            "titulo": "Livro Ruim", "autor": "Autor", "isbn": "9788535914111",
            "ano_publicacao": 2024, "quantidade_total": 1, "quantidade_disponivel": 5 
        }
        response = self.client.post("/api/livros/", payload)
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("quantidade_disponivel", response.data)

    def test_emprestar_livro_com_sucesso(self):
        # (200 OK)
        response = self.client.post(f"/api/livros/{self.livro.id}/emprestar/")
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.livro.refresh_from_db()
        self.assertEqual(self.livro.quantidade_disponivel, 0)

    def test_emprestar_livro_sem_estoque(self):
        # (409 Conflict)
        self.livro.quantidade_disponivel = 0
        self.livro.save()
        
        response = self.client.post(f"/api/livros/{self.livro.id}/emprestar/")
        self.assertEqual(response.status_code, status.HTTP_409_CONFLICT)
        self.assertIn("detail", response.data)

    def test_filtro_por_autor(self):
        #(200 OK)
        response = self.client.get("/api/livros/?autor=Machado")
        self.assertEqual(response.status_code, status.HTTP_200_OK)
