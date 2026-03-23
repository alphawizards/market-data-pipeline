import type { Market, PredictionResult } from '@/types/api'
import { TradingError, ErrorType } from '@/types/api'

interface OpenRouterMessage {
  role: 'user' | 'assistant' | 'system'
  content: string
}

interface OpenRouterResponse {
  choices: Array<{
    message: { content: string }
    finish_reason: string
  }>
  usage?: {
    prompt_tokens: number
    completion_tokens: number
    total_tokens: number
  }
}

// Approximate cost per token for claude-3.5-sonnet via OpenRouter
const COST_PER_INPUT_TOKEN = 0.000003
const COST_PER_OUTPUT_TOKEN = 0.000015

export class OpenRouterService {
  private readonly apiKey: string
  private readonly model = 'anthropic/claude-3.5-sonnet'
  private readonly temperature = 0.3
  private readonly maxTokens = 1500
  private totalCost = 0

  constructor(apiKey: string) {
    this.apiKey = apiKey
  }

  async analyzeMarket(market: Market): Promise<PredictionResult> {
    const prompt = this.buildPrompt(market)
    const messages: OpenRouterMessage[] = [{ role: 'user', content: prompt }]

    const response = await fetch('https://openrouter.ai/api/v1/chat/completions', {
      method: 'POST',
      headers: {
        Authorization: `Bearer ${this.apiKey}`,
        'Content-Type': 'application/json',
        'HTTP-Referer': 'https://polymarket-bot.netlify.app',
        'X-Title': 'Polymarket LLM Bot',
      },
      body: JSON.stringify({
        model: this.model,
        messages,
        temperature: this.temperature,
        max_tokens: this.maxTokens,
      }),
    })

    if (!response.ok) {
      throw new TradingError(
        `OpenRouter API error: ${response.status} ${response.statusText}`,
        ErrorType.LLM,
        response.status,
      )
    }

    const data: OpenRouterResponse = await response.json() as OpenRouterResponse
    const content = data.choices[0]?.message.content
    if (!content) {
      throw new TradingError('Empty response from LLM', ErrorType.LLM)
    }

    if (data.usage) {
      const callCost =
        data.usage.prompt_tokens * COST_PER_INPUT_TOKEN +
        data.usage.completion_tokens * COST_PER_OUTPUT_TOKEN
      this.totalCost += callCost
    }

    return this.parsePrediction(content)
  }

  private buildPrompt(market: Market): string {
    const oddsDisplay = market.outcomes
      .map((o, i) => `${o}: ${((market.outcomePrices[i] ?? 0) * 100).toFixed(1)}%`)
      .join(' | ')

    return `You are an expert prediction market analyst. Analyze this market and predict the most likely outcome.

Market Question: "${market.question}"
Current Odds: ${oddsDisplay}
Category: ${market.category ?? 'Unknown'}
Volume: $${market.volume.toLocaleString()}

Search for any relevant recent news, events, or data that could inform this prediction.

Respond with ONLY valid JSON in this exact format:
{
  "prediction": "yes" or "no",
  "confidence": <number between 0.0 and 1.0>,
  "reasoning": "<brief explanation of your prediction>",
  "sources": ["<source 1>", "<source 2>"]
}`
  }

  private parsePrediction(content: string): PredictionResult {
    // Extract JSON from potential markdown code blocks
    const jsonMatch = content.match(/```(?:json)?\s*([\s\S]*?)```/) ??
                      content.match(/(\{[\s\S]*\})/)
    const jsonStr = jsonMatch?.[1] ?? content

    try {
      const parsed = JSON.parse(jsonStr.trim()) as {
        prediction: string
        confidence: number
        reasoning: string
        sources?: string[]
      }

      const confidence = Math.max(0, Math.min(1, Number(parsed.confidence)))
      const predictedOutcome = parsed.prediction?.toLowerCase() === 'yes' ? 'yes' : 'no'

      return {
        predictedOutcome,
        confidence,
        reasoning: parsed.reasoning ?? 'No reasoning provided',
        sources: Array.isArray(parsed.sources) ? parsed.sources : [],
      }
    } catch {
      throw new TradingError(
        `Failed to parse LLM response: ${content.slice(0, 100)}`,
        ErrorType.LLM,
      )
    }
  }

  getTotalCost(): number {
    return this.totalCost
  }
}
