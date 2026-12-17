from datetime import timedelta

from django.test import TestCase
from django.utils import timezone
from rest_framework import status
from rest_framework.test import APITestCase

from .models import Aluno, Categoria, Emprestimo, Livro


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


class Entrega2BaseTestCase(APITestCase):
    """Dados comuns aos testes das novas entidades."""

    def setUp(self):
        self.ficcao = Categoria.objects.create(nome="Ficção")
        self.historia = Categoria.objects.create(nome="História")
        self.livro = Livro.objects.create(
            categoria=self.ficcao,
            titulo="Dom Casmurro",
            autor="Machado de Assis",
            isbn="9788535914849",
            ano_publicacao=1899,
            quantidade_total=2,
            quantidade_disponivel=1,
        )
        self.aluno = Aluno.objects.create(
            nome="Ana Souza",
            matricula="2026001",
            email="ana@escola.com",
            turma="9A",
        )
        self.amanha = (timezone.localdate() + timedelta(days=7)).isoformat()


class LivroCategoriaAPITestCase(Entrega2BaseTestCase):
    def test_livro_devolve_categoria(self):
        response = self.client.get(f"/api/livros/{self.livro.id}/")
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data["categoria"], self.ficcao.id)
        self.assertEqual(response.data["categoria_nome"], "Ficção")

    def test_criar_livro_com_categoria_inexistente_devolve_400(self):
        payload = {
            "categoria": 999,
            "titulo": "Livro",
            "autor": "Autor",
            "isbn": "9788535914111",
            "ano_publicacao": 2020,
            "quantidade_total": 1,
            "quantidade_disponivel": 1,
        }
        response = self.client.post("/api/livros/", payload, format="json")
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertEqual(response.data["categoria"][0], "Categoria com id 999 não existe.")

    def test_criar_livro_sem_categoria_devolve_400(self):
        payload = {
            "titulo": "Livro",
            "autor": "Autor",
            "isbn": "9788535914111",
            "ano_publicacao": 2020,
            "quantidade_total": 1,
            "quantidade_disponivel": 1,
        }
        response = self.client.post("/api/livros/", payload, format="json")
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("categoria", response.data)

    def test_trocar_categoria_com_patch(self):
        response = self.client.patch(
            f"/api/livros/{self.livro.id}/", {"categoria": self.historia.id}, format="json"
        )
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.livro.refresh_from_db()
        self.assertEqual(self.livro.categoria, self.historia)

    def test_filtro_por_categoria(self):
        Livro.objects.create(
            categoria=self.historia,
            titulo="Os Sertões",
            autor="Euclides da Cunha",
            isbn="9788572326972",
            ano_publicacao=1902,
            quantidade_total=1,
            quantidade_disponivel=1,
        )
        response = self.client.get(f"/api/livros/?categoria={self.historia.id}")
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data["count"], 1)
        self.assertEqual(response.data["results"][0]["titulo"], "Os Sertões")

        invalido = self.client.get("/api/livros/?categoria=abc")
        self.assertEqual(invalido.status_code, status.HTTP_400_BAD_REQUEST)

    def test_apagar_categoria_em_uso_devolve_409(self):
        response = self.client.delete(f"/api/categorias/{self.ficcao.id}/")
        self.assertEqual(response.status_code, status.HTTP_409_CONFLICT)
        self.assertIn("em uso", response.data["detail"])
        self.assertTrue(Categoria.objects.filter(pk=self.ficcao.pk).exists())

    def test_apagar_categoria_sem_livros_devolve_204(self):
        response = self.client.delete(f"/api/categorias/{self.historia.id}/")
        self.assertEqual(response.status_code, status.HTTP_204_NO_CONTENT)

    def test_resumo_por_categoria(self):
        response = self.client.get("/api/livros/resumo/")
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        por_nome = {c["nome"]: c for c in response.data["por_categoria"]}
        self.assertEqual(por_nome["Ficção"]["total_titulos"], 1)
        self.assertEqual(por_nome["Ficção"]["total_exemplares"], 2)
        self.assertEqual(por_nome["História"]["total_exemplares"], 0)


class CategoriaAlunoAPITestCase(Entrega2BaseTestCase):
    def test_crud_categoria(self):
        criar = self.client.post(
            "/api/categorias/", {"nome": "Ciências", "descricao": "Física e química"}, format="json"
        )
        self.assertEqual(criar.status_code, status.HTTP_201_CREATED)
        self.assertTrue(criar.data["ativa"])

        lista = self.client.get("/api/categorias/")
        self.assertEqual(lista.data["count"], 3)

        patch = self.client.patch(
            f"/api/categorias/{criar.data['id']}/", {"ativa": False}, format="json"
        )
        self.assertEqual(patch.status_code, status.HTTP_200_OK)
        self.assertEqual(self.client.get("/api/categorias/?ativa=false").data["count"], 1)

    def test_categoria_nome_duplicado_devolve_400(self):
        response = self.client.post("/api/categorias/", {"nome": "Ficção"}, format="json")
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("nome", response.data)

    def test_crud_aluno_e_matricula_unica(self):
        payload = {
            "nome": "Bruno Lima",
            "matricula": "2026002",
            "email": "bruno@escola.com",
            "turma": "9B",
        }
        criar = self.client.post("/api/alunos/", payload, format="json")
        self.assertEqual(criar.status_code, status.HTTP_201_CREATED)

        repetido = self.client.post("/api/alunos/", payload, format="json")
        self.assertEqual(repetido.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("matricula", repetido.data)

        self.assertEqual(self.client.get("/api/alunos/?turma=9b").data["count"], 1)

    def test_erros_404_e_405_das_novas_rotas(self):
        r404 = self.client.get("/api/alunos/999/")
        self.assertEqual(r404.status_code, status.HTTP_404_NOT_FOUND)
        self.assertEqual(r404.data["detail"], "Aluno não encontrado.")

        r405 = self.client.delete("/api/categorias/")
        self.assertEqual(r405.status_code, status.HTTP_405_METHOD_NOT_ALLOWED)


class EmprestimoAPITestCase(Entrega2BaseTestCase):
    def criar_emprestimo(self, **extra):
        payload = {
            "livro": self.livro.id,
            "aluno": self.aluno.id,
            "data_prevista_devolucao": self.amanha,
        }
        payload.update(extra)
        return self.client.post("/api/emprestimos/", payload, format="json")

    def test_criar_emprestimo_baixa_estoque(self):
        response = self.criar_emprestimo()
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertEqual(response.data["status"], "aberto")
        self.assertEqual(response.data["livro_titulo"], "Dom Casmurro")
        self.assertEqual(response.data["data_emprestimo"], timezone.localdate().isoformat())
        self.livro.refresh_from_db()
        self.assertEqual(self.livro.quantidade_disponivel, 0)

    def test_emprestimo_sem_estoque_devolve_409(self):
        self.criar_emprestimo()
        response = self.criar_emprestimo()
        self.assertEqual(response.status_code, status.HTTP_409_CONFLICT)
        self.assertEqual(Emprestimo.objects.count(), 1)

    def test_emprestimo_com_ids_inexistentes_devolve_400(self):
        response = self.criar_emprestimo(livro=999, aluno=888)
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertEqual(response.data["livro"][0], "Livro com id 999 não existe.")
        self.assertEqual(response.data["aluno"][0], "Aluno com id 888 não existe.")

    def test_emprestimo_regras_de_validacao(self):
        ontem = (timezone.localdate() - timedelta(days=1)).isoformat()
        passado = self.criar_emprestimo(data_prevista_devolucao=ontem)
        self.assertEqual(passado.status_code, status.HTTP_400_BAD_REQUEST)

        self.aluno.ativo = False
        self.aluno.save()
        inativo = self.criar_emprestimo()
        self.assertEqual(inativo.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("aluno", inativo.data)

    def test_devolver_emprestimo(self):
        emprestimo_id = self.criar_emprestimo().data["id"]
        response = self.client.post(f"/api/emprestimos/{emprestimo_id}/devolver/")
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data["status"], "devolvido")
        self.assertIsNotNone(response.data["data_devolucao"])
        self.livro.refresh_from_db()
        self.assertEqual(self.livro.quantidade_disponivel, 1)

        de_novo = self.client.post(f"/api/emprestimos/{emprestimo_id}/devolver/")
        self.assertEqual(de_novo.status_code, status.HTTP_409_CONFLICT)

    def test_status_devolvido_so_pela_acao(self):
        emprestimo_id = self.criar_emprestimo().data["id"]
        response = self.client.patch(
            f"/api/emprestimos/{emprestimo_id}/", {"status": "devolvido"}, format="json"
        )
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

        atrasado = self.client.patch(
            f"/api/emprestimos/{emprestimo_id}/", {"status": "atrasado"}, format="json"
        )
        self.assertEqual(atrasado.status_code, status.HTTP_200_OK)
        self.assertEqual(self.client.get("/api/emprestimos/?status=atrasado").data["count"], 1)

    def test_apagar_livro_e_aluno_com_emprestimo_devolve_409(self):
        self.criar_emprestimo()
        r_livro = self.client.delete(f"/api/livros/{self.livro.id}/")
        self.assertEqual(r_livro.status_code, status.HTTP_409_CONFLICT)
        self.assertEqual(
            r_livro.data["detail"],
            "Não é possível apagar este registro porque ele está em uso. "
            "Registros vinculados: 1 empréstimo.",
        )
        r_aluno = self.client.delete(f"/api/alunos/{self.aluno.id}/")
        self.assertEqual(r_aluno.status_code, status.HTTP_409_CONFLICT)

    def test_apagar_emprestimo_aberto_devolve_exemplar(self):
        emprestimo_id = self.criar_emprestimo().data["id"]
        response = self.client.delete(f"/api/emprestimos/{emprestimo_id}/")
        self.assertEqual(response.status_code, status.HTTP_204_NO_CONTENT)
        self.livro.refresh_from_db()
        self.assertEqual(self.livro.quantidade_disponivel, 1)


class ValidacaoLivroAPITestCase(Entrega2BaseTestCase):
    def test_livro_inativo_nao_pode_ser_emprestado(self):
        self.livro.ativo = False
        self.livro.save()
        response = self.client.post(f"/api/livros/{self.livro.id}/emprestar/")
        self.assertEqual(response.status_code, status.HTTP_409_CONFLICT)
        self.assertIn("inativo", response.data["detail"])

    def test_campo_ativo_aparece_na_api(self):
        response = self.client.get(f"/api/livros/{self.livro.id}/")
        self.assertIn("ativo", response.data)

    def test_filtro_disponivel_invalido_devolve_400(self):
        response = self.client.get("/api/livros/?disponivel=xyz")
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

    def test_ano_de_publicacao_no_futuro_e_recusado(self):
        response = self.client.patch(
            f"/api/livros/{self.livro.id}/",
            {"ano_publicacao": 2999},
            format="json",
        )
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
