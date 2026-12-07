import json
from django.contrib import messages
from django.contrib.auth import login, logout
from django.contrib.auth.decorators import login_required
from django.contrib.auth.forms import AuthenticationForm, UserCreationForm
from django.db.models import Sum
from django.http import HttpRequest, HttpResponse
from django.shortcuts import get_object_or_404, redirect, render

from .models import BotConversation, BotMessage, WebQueryLog
from .services.gaps_service import load_gaps, resolve_gap
from .services.ingest_service import ingest_uploaded_file
from .services.rag_service import ask_diegoclaw, get_knowledge_stats
from .services.skills_service import list_skills
from .services.voice_service import synthesize_speech, transcribe_audio


def _safe_bot_counts() -> tuple[int, int]:
    try:
        return BotConversation.objects.count(), BotMessage.objects.count()
    except Exception:
        return 0, 0


def _ensure_session_key(request: HttpRequest) -> str:
    if not request.session.session_key:
        request.session.create()
    return request.session.session_key or ''


def login_view(request: HttpRequest) -> HttpResponse:
    if request.user.is_authenticated:
        return redirect('core:dashboard')
    form = AuthenticationForm(request, data=request.POST or None)
    if request.method == 'POST' and form.is_valid():
        login(request, form.get_user())
        next_url = request.GET.get('next') or 'core:dashboard'
        return redirect(next_url)
    return render(request, 'core/login.html', {'form': form})


def register_view(request: HttpRequest) -> HttpResponse:
    if request.user.is_authenticated:
        return redirect('core:dashboard')
    form = UserCreationForm(request.POST or None)
    if request.method == 'POST' and form.is_valid():
        user = form.save()
        login(request, user)
        messages.success(request, 'Conta criada com sucesso.')
        return redirect('core:dashboard')
    return render(request, 'core/register.html', {'form': form})


def logout_view(request: HttpRequest) -> HttpResponse:
    if request.method == 'POST':
        logout(request)
    return redirect('core:login')


@login_required(login_url='core:login')
def dashboard_view(request: HttpRequest) -> HttpResponse:
    stats = get_knowledge_stats()
    skills = list_skills()
    gaps = load_gaps()
    conv_count, msg_count = _safe_bot_counts()

    user_logs = WebQueryLog.objects.filter(user=request.user)
    recent_logs = user_logs[:8]
    coverage_stats = {
        'full': user_logs.filter(coverage='full').count(),
        'partial': user_logs.filter(coverage='partial').count(),
        'blind_spot': user_logs.filter(coverage='blind_spot').count(),
    }
    agg = user_logs.aggregate(
        total_prompt=Sum('prompt_tokens'),
        total_completion=Sum('completion_tokens'),
        total_cost=Sum('estimated_cost_usd'),
    )
    total_tokens = (agg.get('total_prompt') or 0) + (agg.get('total_completion') or 0)
    total_cost_usd = agg.get('total_cost') or 0.0

    return render(request, 'core/dashboard.html', {
        'stats': stats,
        'skills': skills,
        'gaps': gaps,
        'conv_count': conv_count,
        'msg_count': msg_count,
        'recent_logs': recent_logs,
        'coverage_stats': coverage_stats,
        'total_tokens': total_tokens,
        'total_cost_usd': total_cost_usd,
    })


def _run_and_log_query(request: HttpRequest, question: str, skill_name: str, input_mode: str) -> WebQueryLog:
    session_key = _ensure_session_key(request)
    past_turns = list(
        WebQueryLog.objects.filter(user=request.user, session_key=session_key)
        .order_by('-created_at')[:4]
        .values('question', 'answer')
    )
    past_turns.reverse()

    result = ask_diegoclaw(question=question, skill_name=skill_name, history=past_turns)
    return WebQueryLog.objects.create(
        user=request.user,
        session_key=session_key,
        question=question,
        skill_name=skill_name,
        input_mode=input_mode,
        coverage=result['coverage'],
        model_used=result['model_used'],
        answer=result['answer'],
        sources_json=json.dumps(result['sources'], ensure_ascii=False),
        evidences_json=json.dumps(result.get('evidences', []), ensure_ascii=False),
        prompt_tokens=result.get('prompt_tokens', 0),
        completion_tokens=result.get('completion_tokens', 0),
        estimated_cost_usd=result.get('estimated_cost_usd', 0.0),
        latency_ms=result['latency_ms'],
    )


def _load_log_context(log: WebQueryLog | None) -> tuple[list[str], list[dict[str, str]]]:
    if not log:
        return [], []
    try:
        sources = json.loads(log.sources_json)
    except Exception:
        sources = []
    try:
        evidences = json.loads(log.evidences_json)
    except Exception:
        evidences = []
    return sources, evidences


@login_required(login_url='core:login')
def chat_view(request: HttpRequest) -> HttpResponse:
    skills = list_skills()
    latest_log = None
    sources: list[str] = []
    evidences: list[dict[str, str]] = []
    enable_tts = False

    if request.method == 'POST':
        question = (request.POST.get('question') or '').strip()
        skill_name = (request.POST.get('skill_name') or 'diegoclaw-assistant').strip()
        enable_tts = request.POST.get('enable_tts') == 'on'

        if not question:
            messages.error(request, 'Digite uma pergunta antes de enviar.')
        else:
            try:
                latest_log = _run_and_log_query(request, question, skill_name, input_mode='text')
                sources, evidences = _load_log_context(latest_log)
            except Exception as exc:
                messages.error(request, f'Erro ao consultar modelos de IA: {exc}')

    session_key = _ensure_session_key(request)
    user_logs = WebQueryLog.objects.filter(user=request.user)
    session_turns = user_logs.filter(session_key=session_key).count()
    history = user_logs[:10]
    return render(request, 'core/chat.html', {
        'skills': skills,
        'latest_log': latest_log,
        'sources': sources,
        'evidences': evidences,
        'enable_tts': enable_tts,
        'history': history,
        'session_turns': session_turns,
    })


@login_required(login_url='core:login')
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
    evidences: list[dict[str, str]] = []
    try:
        transcript = transcribe_audio(audio_file, filename=audio_file.name)
        if not transcript:
            messages.error(request, 'Não foi possível identificar fala no áudio enviado.')
        else:
            latest_log = _run_and_log_query(request, transcript, skill_name, input_mode='audio')
            sources, evidences = _load_log_context(latest_log)
    except Exception as exc:
        messages.error(request, f'Erro no processamento de áudio: {exc}')

    session_key = _ensure_session_key(request)
    user_logs = WebQueryLog.objects.filter(user=request.user)
    session_turns = user_logs.filter(session_key=session_key).count()
    history = user_logs[:10]
    return render(request, 'core/chat.html', {
        'skills': skills,
        'latest_log': latest_log,
        'sources': sources,
        'evidences': evidences,
        'enable_tts': True,
        'history': history,
        'session_turns': session_turns,
    })


@login_required(login_url='core:login')
def chat_clear_view(request: HttpRequest) -> HttpResponse:
    request.session.cycle_key()
    messages.success(request, 'Nova sessão de conversa iniciada (memória limpa).')
    return redirect('core:chat')


@login_required(login_url='core:login')
def chat_tts_view(request: HttpRequest, log_id: int) -> HttpResponse:
    log = get_object_or_404(WebQueryLog, pk=log_id, user=request.user)
    try:
        audio_bytes = synthesize_speech(log.answer)
    except Exception as exc:
        return HttpResponse(f'Erro ao sintetizar voz: {exc}', status=500, content_type='text/plain')

    response = HttpResponse(audio_bytes, content_type='audio/mpeg')
    response['Content-Disposition'] = f'inline; filename="diegoclaw_{log.id}.mp3"'
    return response


@login_required(login_url='core:login')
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


@login_required(login_url='core:login')
def resolve_gap_view(request: HttpRequest) -> HttpResponse:
    if request.method == 'POST':
        topic = (request.POST.get('topic') or '').strip()
        book_name = (request.POST.get('book_name') or 'Obra adicionada via Web').strip()
        if topic and resolve_gap(topic, book_name):
            messages.success(request, f'Gap "{topic}" marcado como resolvido em GAPS.md.')
        else:
            messages.error(request, 'Não foi possível localizar o gap informado.')
    return redirect('core:knowledge')


@login_required(login_url='core:login')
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
