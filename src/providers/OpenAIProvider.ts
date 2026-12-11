import OpenAI from 'openai';
import type { ChatCompletionMessageParam } from 'openai/resources/chat/completions';
import { observability } from '../utils/observability';
import {
  IProvider,
  ChatMessage,
  ToolDefinition,
  ProviderResponse,
} from './IProvider';

/**
 * Converte nosso ChatMessage para o tipo discriminado exigido pelo OpenAI SDK.
 */
function toOpenAIMessage(m: ChatMessage): ChatCompletionMessageParam {
  switch (m.role) {
    case 'system':
      return { role: 'system', content: m.content || '' };
    case 'user':
      return { role: 'user', content: m.content || '' };
    case 'assistant':
      return { 
        role: 'assistant', 
        content: m.content || null,
        ...(m.tool_calls ? { tool_calls: m.tool_calls } : {})
      } as any;
    case 'tool':
      return {
        role: 'tool',
        content: m.content || '',
        tool_call_id: m.tool_call_id ?? 'unknown',
      };
  }
}

/**
 * Provider OpenAI — GPT-4o-mini (principal)
 * Suporte nativo a function calling para o ReAct loop.
 */
export class OpenAIProvider implements IProvider {
  private client: OpenAI;
  private model: string;

  constructor() {
    this.client = new OpenAI({ apiKey: process.env.OPENAI_API_KEY! });
    this.model = process.env.OPENAI_MODEL ?? 'gpt-4o-mini';

    console.log(`[OpenAIProvider] Inicializado com modelo: ${this.model}`);
  }

  async complete(
    messages: ChatMessage[],
    tools?: ToolDefinition[]
  ): Promise<ProviderResponse> {
    const openaiMessages = messages.map(toOpenAIMessage);

    const openaiTools = tools?.map((t) => ({
      type: 'function' as const,
      function: {
        name: t.name,
        description: t.description,
        parameters: t.parameters,
      },
    }));

    const startTime = new Date();
    const startMs = Date.now();
    const generation = observability.createGeneration({
      name: 'llm-completion',
      model: this.model,
      input: openaiMessages,
      startTime,
      metadata: {
        provider: 'openai',
        toolsCount: openaiTools?.length ?? 0,
      },
    });

    try {
      const response = await this.client.chat.completions.create({
        model: this.model,
        messages: openaiMessages,
        ...(openaiTools?.length ? { tools: openaiTools } : {}),
      });

      const choice = response.choices[0];
      const latencyMs = Date.now() - startMs;

      generation.end({
        output: choice.message,
        usage: response.usage
          ? {
              promptTokens: response.usage.prompt_tokens,
              completionTokens: response.usage.completion_tokens,
              totalTokens: response.usage.total_tokens,
            }
          : undefined,
        metadata: {
          provider: 'openai',
          latencyMs,
          finishReason: choice.finish_reason,
        },
      });

      if (choice.message.tool_calls?.length) {
        const toolCall = choice.message.tool_calls[0];
        return {
          type: 'tool_call',
          toolName: toolCall.function.name,
          toolArgs: JSON.parse(toolCall.function.arguments),
          toolCallId: toolCall.id,
        };
      }

      return {
        type: 'text',
        content: choice.message.content ?? '',
      };
    } catch (err: any) {
      generation.end({
        level: 'ERROR',
        statusMessage: err?.message ?? String(err),
        metadata: {
          provider: 'openai',
          latencyMs: Date.now() - startMs,
        },
      });
      throw err;
    }
  }
}
