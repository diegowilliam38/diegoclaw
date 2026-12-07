from pathlib import Path
import tempfile
from unittest.mock import MagicMock, patch

from django.contrib.auth import get_user_model
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import TestCase
from django.urls import reverse

from diegoclaw_web.db_router import BotDatabaseRouter
from core.models import WebQueryLog
from core.services.gaps_service import load_gaps, resolve_gap
from core.services.rag_service import (
    ask_diegoclaw,
    compute_coverage,
    estimate_cost,
    search_knowledge_fusion,
)
from core.services.skills_service import list_skills


class DatabaseRouterTests(TestCase):
    def test_bot_db_never_receives_migrations(self):
        router = BotDatabaseRouter()
        self.assertFalse(router.allow_migrate('bot_db', 'core', 'webquerylog'))
        self.assertFalse(router.allow_migrate('default', 'core', 'botconversation'))
        self.assertFalse(router.allow_migrate('default', 'core', 'botmessage'))


class RagAndServicesTests(TestCase):
    def test_compute_coverage_levels(self):
        self.assertEqual(compute_coverage(0), 'blind_spot')
        self.assertEqual(compute_coverage(1), 'partial')
        self.assertEqual(compute_coverage(4), 'partial')
        self.assertEqual(compute_coverage(5), 'full')
        self.assertEqual(compute_coverage(12), 'full')

    def test_skills_and_gaps_loaders(self):
        skills = list_skills()
        self.assertGreaterEqual(len(skills), 1)
        gaps = load_gaps()
        self.assertIsInstance(gaps, list)

    @patch('core.services.rag_service.expand_queries', return_value=['O que é SDD?'])
    @patch('core.services.rag_service.OpenAI')
    @patch('core.services.rag_service.search_knowledge')
    def test_ask_diegoclaw_falls_back_to_deepseek(self, mock_search, mock_openai, _mock_expand):
        mock_search.return_value = {
            'results': [{'text': 'Evidência SDD', 'metadata': {'source': 'SDD.pdf'}}],
            'coverage': 'partial',
            'mode': 'local',
        }
        primary_client = MagicMock()
        primary_client.chat.completions.create.side_effect = RuntimeError('OpenAI timeout')

        fallback_resp = MagicMock()
        fallback_resp.choices = [MagicMock(message=MagicMock(content='Resposta via DeepSeek'))]
        fallback_client = MagicMock()
        fallback_client.chat.completions.create.return_value = fallback_resp

        mock_openai.side_effect = [primary_client, fallback_client]

        with patch.dict('os.environ', {'OPENAI_API_KEY': 'sk-test', 'DEEPSEEK_API_KEY': 'ds-test'}):
            result = ask_diegoclaw('O que é SDD?', skill_name='ia-engineer')

        self.assertEqual(result['model_used'], 'deepseek-chat')
        self.assertEqual(result['coverage'], 'partial')
        self.assertEqual(result['answer'], 'Resposta via DeepSeek')
        self.assertEqual(result['sources'], ['SDD.pdf'])


class ViewsTests(TestCase):
    def setUp(self):
        User = get_user_model()
        self.user = User.objects.create_user(username='diego', password='StrongPassword123!')
        self.client.force_login(self.user)

    @patch('core.views.get_knowledge_stats', return_value={'total_chunks': 25545, 'mode': 'local'})
    @patch('core.views._safe_bot_counts', return_value=(3, 12))
    def test_dashboard_view(self, _mock_counts, _mock_stats):
        resp = self.client.get(reverse('core:dashboard'))
        self.assertEqual(resp.status_code, 200)
        self.assertContains(resp, '25545')

    @patch('core.views.ask_diegoclaw')
    def test_chat_post_creates_log(self, mock_ask):
        mock_ask.return_value = {
            'answer': 'SDD usa specs binárias.',
            'coverage': 'full',
            'model_used': 'gpt-4o-mini',
            'sources': ['SPEC DRIVEN DEVELOPMENT.pdf'],
            'evidences': [],
            'latency_ms': 120,
        }
        resp = self.client.post(
            reverse('core:chat'),
            {'question': 'Explique SDD', 'skill_name': 'ia-engineer'},
        )
        self.assertEqual(resp.status_code, 200)
        self.assertEqual(WebQueryLog.objects.count(), 1)
        log = WebQueryLog.objects.first()
        self.assertEqual(log.coverage, 'full')
        self.assertEqual(log.model_used, 'gpt-4o-mini')

    @patch('core.views.ask_diegoclaw')
    @patch('core.views.transcribe_audio', return_value='Pergunta por voz')
    def test_chat_audio_post_transcribes_and_logs(self, _mock_stt, mock_ask):
        mock_ask.return_value = {
            'answer': 'Resposta em áudio.',
            'coverage': 'partial',
            'model_used': 'gpt-4o-mini',
            'sources': [],
            'evidences': [],
            'latency_ms': 95,
        }
        audio = SimpleUploadedFile('voz.mp3', b'fake-mp3-bytes', content_type='audio/mpeg')
        resp = self.client.post(
            reverse('core:chat_audio'),
            {'audio': audio, 'skill_name': 'diegoclaw-assistant'},
        )
        self.assertEqual(resp.status_code, 200)
        log = WebQueryLog.objects.first()
        self.assertEqual(log.input_mode, 'audio')
        self.assertEqual(log.question, 'Pergunta por voz')

    @patch('core.views.synthesize_speech', return_value=b'ID3-mp3-bytes')
    def test_chat_tts_returns_mp3(self, _mock_tts):
        log = WebQueryLog.objects.create(
            user=self.user,
            question='Teste',
            skill_name='diegoclaw-assistant',
            coverage='full',
            model_used='gpt-4o-mini',
            answer='Olá mundo',
        )
        resp = self.client.get(reverse('core:chat_tts', args=[log.id]))
        self.assertEqual(resp.status_code, 200)
        self.assertEqual(resp['Content-Type'], 'audio/mpeg')
        self.assertEqual(resp.content, b'ID3-mp3-bytes')

    @patch('core.views.get_knowledge_stats', return_value={'total_chunks': 10, 'mode': 'local'})
    def test_knowledge_and_conversations_views(self, _mock_stats):
        self.assertEqual(self.client.get(reverse('core:knowledge')).status_code, 200)
        self.assertEqual(self.client.get(reverse('core:conversations')).status_code, 200)

    def test_chat_clear_redirects(self):
        resp = self.client.get(reverse('core:chat_clear'))
        self.assertEqual(resp.status_code, 302)

    @patch('core.views.resolve_gap', return_value=True)
    def test_resolve_gap_view(self, mock_resolve):
        resp = self.client.post(reverse('core:resolve_gap'), {'topic': 'Loop', 'book_name': 'Livro'})
        self.assertEqual(resp.status_code, 302)
        mock_resolve.assert_called_once_with('Loop', 'Livro')


class EnhancementsTests(TestCase):
    def test_estimate_cost(self):
        cost = estimate_cost('gpt-4o-mini', 1000, 500)
        self.assertGreater(cost, 0.0)

    @patch('core.services.rag_service.expand_queries', return_value=['q1', 'q2'])
    @patch('core.services.rag_service.search_knowledge')
    def test_rag_fusion_deduplicates_results(self, mock_search, _mock_expand):
        mock_search.side_effect = [
            {'results': [{'text': 'Mesmo trecho', 'metadata': {'source': 'A.pdf'}}], 'mode': 'local'},
            {
                'results': [
                    {'text': 'Mesmo trecho', 'metadata': {'source': 'A.pdf'}},
                    {'text': 'Novo trecho', 'metadata': {'source': 'B.pdf'}},
                ],
                'mode': 'local',
            },
        ]
        res = search_knowledge_fusion('teste')
        self.assertEqual(len(res['results']), 2)
        self.assertEqual(res['coverage'], 'partial')

    @patch('core.services.rag_service._call_llm', return_value=('Resposta com contexto', 'gpt-4o-mini', 120, 40))
    @patch('core.services.rag_service.search_knowledge_fusion', return_value={'results': [], 'coverage': 'blind_spot', 'mode': 'local'})
    def test_ask_diegoclaw_injects_history(self, _mock_rag, mock_llm):
        res = ask_diegoclaw('E o próximo passo?', history=[{'question': 'Oi', 'answer': 'Olá'}])
        sent_messages = mock_llm.call_args[0][0]
        self.assertEqual(sent_messages[1]['content'], 'Oi')
        self.assertEqual(sent_messages[2]['content'], 'Olá')
        self.assertEqual(res['prompt_tokens'], 120)
        self.assertEqual(res['completion_tokens'], 40)

    def test_resolve_gap_moves_row_to_resolved(self):
        sample = (
            '## Gaps Pendentes\n\n'
            '| Data | Tópico | Severidade | Recurso Sugerido | Contexto |\n'
            '|------|--------|-----------|-----------------|---------|\n'
            '| 2026-10-29 | Graph-RAG | high | GraphRAG.pdf | Teste |\n\n'
            '## Gaps Resolvidos (obras adicionadas)\n\n'
            '| Data resolução | Tópico | Obra adicionada |\n'
            '|----------------|--------|----------------|\n'
        )
        with tempfile.TemporaryDirectory() as tmp:
            p = Path(tmp) / 'GAPS.md'
            p.write_text(sample, encoding='utf-8')
            self.assertTrue(resolve_gap('Graph-RAG', 'GraphRAG.pdf', gaps_path=p))
            self.assertEqual(len(load_gaps(gaps_path=p)), 0)
            self.assertIn('GraphRAG.pdf', p.read_text(encoding='utf-8'))


class AuthAndIsolationTests(TestCase):
    def test_anonymous_redirects_to_login(self):
        for name in ('core:dashboard', 'core:chat', 'core:knowledge', 'core:conversations'):
            resp = self.client.get(reverse(name))
            self.assertEqual(resp.status_code, 302)
            self.assertIn('/login/', resp.url)

    def test_register_login_and_logout(self):
        resp = self.client.post(
            reverse('core:register'),
            {
                'username': 'novo_usuario',
                'password1': 'ComplexPass987!',
                'password2': 'ComplexPass987!',
            },
        )
        self.assertEqual(resp.status_code, 302)
        self.assertTrue(get_user_model().objects.filter(username='novo_usuario').exists())

        self.client.post(reverse('core:logout'))
        resp_anon = self.client.get(reverse('core:dashboard'))
        self.assertEqual(resp_anon.status_code, 302)

        login_resp = self.client.post(
            reverse('core:login'),
            {'username': 'novo_usuario', 'password': 'ComplexPass987!'},
        )
        self.assertEqual(login_resp.status_code, 302)

    @patch('core.views.get_knowledge_stats', return_value={'total_chunks': 10, 'mode': 'local'})
    @patch('core.views._safe_bot_counts', return_value=(0, 0))
    def test_user_query_isolation(self, _mock_counts, _mock_stats):
        User = get_user_model()
        user_a = User.objects.create_user(username='user_a', password='PassUserA123!')
        user_b = User.objects.create_user(username='user_b', password='PassUserB123!')
        WebQueryLog.objects.create(
            user=user_a,
            question='Pergunta secreta de A',
            answer='Resposta A',
        )
        self.client.force_login(user_b)
        resp = self.client.get(reverse('core:dashboard'))
        self.assertNotContains(resp, 'Pergunta secreta de A')
