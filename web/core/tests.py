from unittest.mock import MagicMock, patch

from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import TestCase
from django.urls import reverse

from diegoclaw_web.db_router import BotDatabaseRouter
from core.models import WebQueryLog
from core.services.gaps_service import load_gaps
from core.services.rag_service import ask_diegoclaw, compute_coverage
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

    @patch('core.services.rag_service.OpenAI')
    @patch('core.services.rag_service.search_knowledge')
    def test_ask_diegoclaw_falls_back_to_deepseek(self, mock_search, mock_openai):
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
