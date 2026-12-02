import json
from django.contrib import messages
from django.http import HttpRequest, HttpResponse
from django.shortcuts import get_object_or_404, redirect, render

from .models import BotConversation, BotMessage, WebQueryLog
from .services.gaps_service import load_gaps
from .services.ingest_service import ingest_uploaded_file
from .services.rag_service import ask_diegoclaw, get_knowledge_stats
from .services.skills_service import list_skills
from .services.voice_service import synthesize_speech, transcribe_audio


def _safe_bot_counts() -> tuple[int, int]:
    try:
        return BotConversation.objects.count(), BotMessage.objects.count()
    except Exception:
        return 0, 0


def dashboard_view(request: HttpRequest) -> HttpResponse:
    stats = get_knowledge_stats()
    skills = list_skills()
    gaps = load_gaps()
    conv_count, msg_count = _safe_bot_counts()
    recent_logs = WebQueryLog.objects.all()[:8]
    coverage_stats = {
        'full': WebQueryLog.objects.filter(coverage='full').count(),
        'partial': WebQueryLog.objects.filter(coverage='partial').count(),
        'blind_spot': WebQueryLog.objects.filter(coverage='blind_spot').count(),
    }

    return render(request, 'core/dashboard.html', {
        'stats': stats,
        'skills': skills,
        'gaps': gaps,
        'conv_count': conv_count,
        'msg_count': msg_count,
        'recent_logs': recent_logs,
        'coverage_stats': coverage_stats,
    })


def _run_and_log_query(question: str, skill_name: str, input_mode: str) -> WebQueryLog:
    result = ask_diegoclaw(question=question, skill_name=skill_name)
    return WebQueryLog.objects.create(
        question=question,
        skill_name=skill_name,
        input_mode=input_mode,
        coverage=result['coverage'],
        model_used=result['model_used'],
        answer=result['answer'],
        sources_json=json.dumps(result['sources'], ensure_ascii=False),
        latency_ms=result['latency_ms'],
    )


def chat_view(request: HttpRequest) -> HttpResponse:
    skills = list_skills()
    latest_log = None
    sources: list[str] = []
    enable_tts = False

    if request.method == 'POST':
        question = (request.POST.get('question') or '').strip()
        skill_name = (request.POST.get('skill_name') or 'diegoclaw-assistant').strip()
        enable_tts = request.POST.get('enable_tts') == 'on'

        if not question:
            messages.error(request, 'Digite uma pergunta antes de enviar.')
        else:
            try:
                latest_log = _run_and_log_query(question, skill_name, input_mode='text')
                sources = json.loads(latest_log.sources_json)
            except Exception as exc:
                messages.error(request, f'Erro ao consultar modelos de IA: {exc}')

    history = WebQueryLog.objects.all()[:10]
    return render(request, 'core/chat.html', {
        'skills': skills,
        'latest_log': latest_log,
        'sources': sources,
        'enable_tts': enable_tts,
        'history': history,
    })


def chat_audio_view(request: HttpRequest) -> HttpResponse:
    if request.method != 'POST':
        return redirect('core:chat')

    audio_file = request.FILES.get('audio')
    skill_name = (request.POST.get('skill_name') or 'diegoclaw-assistant').strip()
    if not audio_file:
        messages.error(request, 'Selecione ou grave um arquivo de áudio.')
        return redirect('core:chat')

    skills = list_skills()
    latest_log = None
    sources: list[str] = []
    try:
        transcript = transcribe_audio(audio_file, filename=audio_file.name)
        if not transcript:
            messages.error(request, 'Não foi possível identificar fala no áudio enviado.')
        else:
            latest_log = _run_and_log_query(transcript, skill_name, input_mode='audio')
            sources = json.loads(latest_log.sources_json)
    except Exception as exc:
        messages.error(request, f'Erro no processamento de áudio: {exc}')

    history = WebQueryLog.objects.all()[:10]
    return render(request, 'core/chat.html', {
        'skills': skills,
        'latest_log': latest_log,
        'sources': sources,
        'enable_tts': True,
        'history': history,
    })


def chat_tts_view(request: HttpRequest, log_id: int) -> HttpResponse:
    log = get_object_or_404(WebQueryLog, pk=log_id)
    try:
        audio_bytes = synthesize_speech(log.answer)
    except Exception as exc:
        return HttpResponse(f'Erro ao sintetizar voz: {exc}', status=500, content_type='text/plain')

    response = HttpResponse(audio_bytes, content_type='audio/mpeg')
    response['Content-Disposition'] = f'inline; filename="diegoclaw_{log.id}.mp3"'
    return response


def knowledge_view(request: HttpRequest) -> HttpResponse:
    if request.method == 'POST':
        uploaded = request.FILES.get('document')
        if not uploaded:
            messages.error(request, 'Selecione um arquivo .pdf, .txt ou .docx.')
        else:
            try:
                res = ingest_uploaded_file(uploaded)
                messages.success(
                    request,
                    f'"{res["filename"]}" indexado com sucesso ({res["chunks_indexed"]} chunks via {res["chroma_mode"]}).',
                )
            except Exception as exc:
                messages.error(request, f'Erro na ingestão: {exc}')
        return redirect('core:knowledge')

    stats = get_knowledge_stats()
    gaps = load_gaps()
    return render(request, 'core/knowledge.html', {'stats': stats, 'gaps': gaps})


def conversations_view(request: HttpRequest, conv_id: str | None = None) -> HttpResponse:
    conversations = []
    selected_messages = []
    try:
        conversations = list(BotConversation.objects.all()[:30])
        if conv_id:
            selected_messages = list(BotMessage.objects.filter(conversation_id=conv_id))
        elif conversations:
            conv_id = conversations[0].id
            selected_messages = list(BotMessage.objects.filter(conversation_id=conv_id))
    except Exception as exc:
        messages.warning(request, f'Banco do bot Telegram indisponível: {exc}')

    return render(request, 'core/conversations.html', {
        'conversations': conversations,
        'selected_conv_id': conv_id,
        'selected_messages': selected_messages,
    })
