import { AsyncLocalStorage } from 'node:async_hooks';
import {
  Langfuse,
  LangfuseGenerationClient,
  LangfuseSpanClient,
  LangfuseTraceClient,
} from 'langfuse';

export type ObservationLevel = 'DEBUG' | 'DEFAULT' | 'WARNING' | 'ERROR';

export interface TokenUsage {
  promptTokens?: number;
  completionTokens?: number;
  totalTokens?: number;
}

export interface TraceParams {
  name: string;
  userId?: string;
  sessionId?: string;
  input?: unknown;
  metadata?: Record<string, unknown>;
  tags?: string[];
}

export interface TraceUpdateParams {
  output?: unknown;
  metadata?: Record<string, unknown>;
  tags?: string[];
}

export interface GenerationParams {
  name: string;
  model?: string;
  input?: unknown;
  metadata?: Record<string, unknown>;
  startTime?: Date;
}

export interface GenerationEndParams {
  output?: unknown;
  usage?: TokenUsage;
  level?: ObservationLevel;
  statusMessage?: string;
  metadata?: Record<string, unknown>;
}

export interface SpanParams {
  name: string;
  input?: unknown;
  metadata?: Record<string, unknown>;
  startTime?: Date;
}

export interface SpanEndParams {
  output?: unknown;
  level?: ObservationLevel;
  statusMessage?: string;
  metadata?: Record<string, unknown>;
}

export interface GenerationHandle {
  end(params?: GenerationEndParams): void;
}

export interface SpanHandle {
  end(params?: SpanEndParams): void;
}

export interface TraceHandle {
  readonly id: string | null;
  generation(params: GenerationParams): GenerationHandle;
  span(params: SpanParams): SpanHandle;
  update(params: TraceUpdateParams): void;
}

const NOOP_GENERATION: GenerationHandle = {
  end: () => {},
};

const NOOP_SPAN: SpanHandle = {
  end: () => {},
};

const NOOP_TRACE: TraceHandle = {
  id: null,
  generation: () => NOOP_GENERATION,
  span: () => NOOP_SPAN,
  update: () => {},
};

function wrapGeneration(client: LangfuseGenerationClient): GenerationHandle {
  return {
    end(params?: GenerationEndParams): void {
      try {
        client.end(params as any);
      } catch (err) {
        console.warn('[Observability] Falha ao finalizar generation:', err);
      }
    },
  };
}

function wrapSpan(client: LangfuseSpanClient): SpanHandle {
  return {
    end(params?: SpanEndParams): void {
      try {
        client.end(params as any);
      } catch (err) {
        console.warn('[Observability] Falha ao finalizar span:', err);
      }
    },
  };
}

function wrapTrace(client: LangfuseTraceClient): TraceHandle {
  return {
    id: client.traceId,
    generation(params: GenerationParams): GenerationHandle {
      try {
        return wrapGeneration(client.generation(params as any));
      } catch (err) {
        console.warn('[Observability] Falha ao criar generation no trace:', err);
        return NOOP_GENERATION;
      }
    },
    span(params: SpanParams): SpanHandle {
      try {
        return wrapSpan(client.span(params as any));
      } catch (err) {
        console.warn('[Observability] Falha ao criar span no trace:', err);
        return NOOP_SPAN;
      }
    },
    update(params: TraceUpdateParams): void {
      try {
        client.update(params as any);
      } catch (err) {
        console.warn('[Observability] Falha ao atualizar trace:', err);
      }
    },
  };
}

/**
 * Gerenciador central de observabilidade (ADR-009).
 *
 * Inicializa o cliente Langfuse apenas quando LANGFUSE_PUBLIC_KEY e
 * LANGFUSE_SECRET_KEY estão definidos no ambiente. Caso contrário, opera
 * em modo no-op silencioso sem afetar a execução local.
 */
class ObservabilityManager {
  private client: Langfuse | null = null;
  private traceContext = new AsyncLocalStorage<TraceHandle>();

  constructor() {
    const publicKey = process.env.LANGFUSE_PUBLIC_KEY;
    const secretKey = process.env.LANGFUSE_SECRET_KEY;

    if (publicKey && secretKey) {
      this.client = new Langfuse({
        publicKey,
        secretKey,
        ...(process.env.LANGFUSE_BASEURL ? { baseUrl: process.env.LANGFUSE_BASEURL } : {}),
      });
      console.log('[Observability] Langfuse habilitado (ADR-009).');
    }
  }

  isEnabled(): boolean {
    return this.client !== null;
  }

  createTrace(params: TraceParams): TraceHandle {
    if (!this.client) return NOOP_TRACE;
    try {
      const trace = this.client.trace(params as any);
      return wrapTrace(trace);
    } catch (err) {
      console.warn('[Observability] Falha ao criar trace:', err);
      return NOOP_TRACE;
    }
  }

  runWithTrace<T>(trace: TraceHandle, fn: () => Promise<T>): Promise<T> {
    return this.traceContext.run(trace, fn);
  }

  getActiveTrace(): TraceHandle | undefined {
    return this.traceContext.getStore();
  }

  createGeneration(params: GenerationParams): GenerationHandle {
    const activeTrace = this.traceContext.getStore();
    if (activeTrace && activeTrace.id !== null) {
      return activeTrace.generation(params);
    }

    if (!this.client) return NOOP_GENERATION;
    try {
      const generation = this.client.generation(params as any);
      return wrapGeneration(generation);
    } catch (err) {
      console.warn('[Observability] Falha ao criar generation:', err);
      return NOOP_GENERATION;
    }
  }

  async flushAsync(): Promise<void> {
    if (!this.client) return;
    try {
      await this.client.flushAsync();
    } catch (err) {
      console.warn('[Observability] Falha ao enviar eventos (flushAsync):', err);
    }
  }

  async shutdownAsync(): Promise<void> {
    if (!this.client) return;
    try {
      await this.client.shutdownAsync();
    } catch (err) {
      console.warn('[Observability] Falha ao encerrar Langfuse (shutdownAsync):', err);
    }
  }
}

export const observability = new ObservabilityManager();
