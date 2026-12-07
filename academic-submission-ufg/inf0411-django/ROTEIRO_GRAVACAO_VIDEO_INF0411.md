# Roteiro de Gravação do Vídeo — INF0411 (5 a 7 Minutos)

> **Curso:** Especialização em Sistemas e Agentes Inteligentes — UFG (INF)  
> **Disciplina:** `INF0411` — Framework de Desenvolvimento Web para Consumo de Modelos Treinados de IA  
> **Docente:** Prof. Ronaldo Martins da Costa  
> **Apresentador:** Diego William Pereira dos Santos  
> **Tempo Recomendado:** 5m30s a 6m30s  

---

## Checklist Antes de Iniciar no OBS

1. **Terminal / Servidor Web:** executar `start_web_server.bat` (portal rodando em `http://127.0.0.1:8888/`).
2. **Navegador — Aba 1:** `academic-submission-ufg/inf0411-django/slides/index.html` em tela cheia (`F11`).
3. **Navegador — Aba 2:** `http://127.0.0.1:8888/login/` (deslogado, para demonstrar o controle de acesso).
4. **Navegador — Aba 3:** Repositório GitHub (`https://github.com/diegowilliam38/diegoclaw`).
5. **IDE / Editor:** aberto em `projects/diegoclaw/web/core/` (`views.py`, `models.py`, `services/rag_service.py`) e `docker-compose.yml`.
6. **OBS Studio:** iniciar gravação (`F9` para iniciar, `F10` para encerrar).

---

## Roteiro Minuto a Minuto

### [00:00 – 01:00] Bloco 1: Abertura e Estratégia Incremental (Slides 1 e 2)
- **Tela:** Slides MIRA (`slides/index.html` — Slide 1 e Slide 2).
- **Pontos-chave:**
  - Apresentação pessoal e contextualização da disciplina `INF0411` (Framework Web — Prof. Ronaldo Martins da Costa).
  - Estratégia do curso: o **DiegoClaw** nasceu na disciplina `EPROMPT` como bot Telegram com RAG, e agora recebe a camada Web em **Django 5.2** para consumo de modelos treinados, preparando a base para a disciplina de `API` e o `Projeto Aplicado (PA)`.

### [01:00 – 02:15] Bloco 2: Controle de Acesso, Arquitetura e Isolamento (Slide 3 e Aba Login)
- **Tela:** Slide 3/4 + Aba 2 (`http://127.0.0.1:8888/login/`).
- **Demonstração:**
  - Mostrar que qualquer tentativa de acesso anônimo a `/` redireciona para `/login/`.
  - Fazer login com o usuário comum (`diegoclaw1985`).
  - Explicar brevemente o `BotDatabaseRouter`: `data/django.sqlite` guarda usuários, sessões e `WebQueryLog`, enquanto `data/db.sqlite` do bot Telegram é lido em modo somente leitura sem risco de conflito de schema.

### [02:15 – 04:15] Bloco 3: Live Demo — Dashboard, RAG-Fusion e Voz Multimodal
- **Tela:** Navegador em `http://127.0.0.1:8888/`.
- **Demonstração:**
  1. **Visão Geral (`/`):** apontar os **25.545 chunks** no ChromaDB (93 livros), **8 personas**, **180 mensagens do Telegram**, gráfico **Chart.js** de cobertura RAG e contador de **tokens e custo estimado**.
  2. **Consultor RAG & Voz (`/chat/`):**
     - Selecionar uma persona (ex.: `ia-engineer`) e enviar uma pergunta técnica (ex.: *"O que é Spec-Driven Development?"*).
     - Mostrar a resposta renderizada em Markdown, os badges de **cobertura (`full`)**, **modelo (`gpt-4o-mini`)**, **tokens/custo** e abrir **"Evidências e Fontes RAG-Fusion"** para mostrar os trechos recuperados da base vetorial.
     - Fazer uma **pergunta de acompanhamento** curta para mostrar a **memória multi-turno** da sessão.
     - Clicar em **"Ouvir Resposta (MP3)"** (Edge-TTS) e mostrar a opção de **gravação por microfone** (Whisper STT).

### [04:15 – 05:15] Bloco 4: Base de Conhecimento, Telegram e Admin
- **Tela:** Navegador em `/knowledge/`, `/conversations/` e `/admin/`.
- **Demonstração:**
  - Em **Base & Lacunas (`/knowledge/`)**: mostrar o formulário de ingestão (`.pdf`, `.txt`, `.docx`) e a tabela de lacunas (`knowledge/GAPS.md`) com o botão **Resolver**.
  - Em **Histórico Telegram (`/conversations/`)**: mostrar as mensagens reais do bot Telegram lidas de `data/db.sqlite`.
  - Em **Administração (`/admin/`)**: mostrar que o usuário comum é barrado e entrar brevemente com `admin` para exibir `Grupos`, `Usuários` e `Consultas Web` (isoladas por usuário).

### [05:15 – 06:00] Bloco 5: Engenharia, Testes, Docker e Encerramento (Slide 6 + IDE/GitHub)
- **Tela:** IDE (`tests.py`, `Dockerfile`, `docker-compose.yml`) e Slide 6.
- **Pontos-chave:**
  - Mostrar a governança SDD (`ADR-008`, `ADR-009`, `ADR-010`, Stories/Specs).
  - Citar a suíte de **18 testes automatizados** (`python web/manage.py test core`) cobrindo autenticação, isolamento por usuário, RAG-Fusion, fallback DeepSeek e voz STT/TTS.
  - Mostrar `docker-compose.yml` pronto para subir o portal em container e finalizar agradecendo ao professor e colegas.
