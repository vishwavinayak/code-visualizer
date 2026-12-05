// Multi-provider LLM client: Google Gemini, local Ollama, and OpenAI-compatible APIs.
// Each call returns a normalized trace ready for the visualizer.

import { extractJson } from "./parse.js";
import { SYSTEM_PROMPT, buildUserPrompt } from "./prompt.js";

export const PROVIDER_DEFAULTS = {
  gemini: {
    model: "gemini-2.5-flash",
    baseUrl: "https://generativelanguage.googleapis.com",
    needsKey: true,
    needsUrl: false,
    label: "Gemini",
    hint: "Calls the Gemini API directly from your browser. Get a free key at aistudio.google.com.",
  },
  ollama: {
    model: "qwen2.5-coder:7b",
    baseUrl: "http://localhost:11434",
    needsKey: false,
    needsUrl: true,
    label: "Ollama",
    hint: 'Runs locally via Ollama. If you hit a CORS error, start Ollama with: OLLAMA_ORIGINS="*" ollama serve',
  },
  openai: {
    model: "gpt-4o-mini",
    baseUrl: "https://api.openai.com/v1",
    needsKey: true,
    needsUrl: true,
    label: "OpenAI-compatible",
    hint: "Works with OpenAI, OpenRouter, Groq, or LM Studio (/v1/chat/completions).",
  },
};

async function callGemini({ apiKey, model, userPrompt, signal }) {
  if (!apiKey) throw new Error("Please enter your Gemini API key in Settings.");
  const url = `https://generativelanguage.googleapis.com/v1beta/models/${encodeURIComponent(model)}:generateContent?key=${encodeURIComponent(apiKey)}`;

  const res = await fetch(url, {
    method: "POST",
    signal,
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({
      systemInstruction: { parts: [{ text: SYSTEM_PROMPT }] },
      contents: [{ role: "user", parts: [{ text: userPrompt }] }],
      generationConfig: {
        temperature: 0.2,
        responseMimeType: "application/json",
      },
    }),
  });

  if (!res.ok) {
    const errText = await res.text();
    throw new Error(`Gemini API error (${res.status}): ${errText.slice(0, 200)}`);
  }

  const data = await res.json();
  const text = data?.candidates?.[0]?.content?.parts?.[0]?.text;
  if (!text) throw new Error("Gemini returned an empty response.");
  return extractJson(text);
}

async function callOllama({ baseUrl, model, userPrompt, signal }) {
  const endpoint = `${baseUrl.replace(/\/+$/, "")}/api/chat`;
  let res;
  try {
    res = await fetch(endpoint, {
      method: "POST",
      signal,
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        model,
        stream: false,
        format: "json",
        // The default context (2-4k tokens) silently truncates long traces into invalid JSON.
        options: { temperature: 0.2, num_ctx: 16384 },
        messages: [
          { role: "system", content: SYSTEM_PROMPT },
          { role: "user", content: userPrompt },
        ],
      }),
    });
  } catch (err) {
    if (err?.name === "AbortError") throw err;
    throw new Error(
      `Could not reach Ollama at ${endpoint}. Is Ollama running with OLLAMA_ORIGINS="*"? (${err.message})`
    );
  }

  if (!res.ok) {
    const errText = await res.text();
    if (res.status === 403) {
      throw new Error(
        'Ollama blocked the request (403 Forbidden) due to Origin check. ' +
        'On macOS, run: launchctl setenv OLLAMA_ORIGINS "*" and restart Ollama, ' +
        'or run: OLLAMA_ORIGINS="*" ollama serve'
      );
    }
    throw new Error(`Ollama error (${res.status}): ${errText.slice(0, 200)}`);
  }

  const data = await res.json();
  const text = data?.message?.content;
  if (!text) throw new Error("Ollama returned an empty response.");
  return extractJson(text);
}

async function callOpenAICompatible({ apiKey, baseUrl, model, userPrompt, signal }) {
  if (!apiKey) throw new Error("Please enter an API key in Settings.");
  const endpoint = `${baseUrl.replace(/\/+$/, "")}/chat/completions`;

  const res = await fetch(endpoint, {
    method: "POST",
    signal,
    headers: {
      "Content-Type": "application/json",
      Authorization: `Bearer ${apiKey}`,
    },
    body: JSON.stringify({
      model,
      temperature: 0.2,
      response_format: { type: "json_object" },
      messages: [
        { role: "system", content: SYSTEM_PROMPT },
        { role: "user", content: userPrompt },
      ],
    }),
  });

  if (!res.ok) {
    const errText = await res.text();
    throw new Error(`API error (${res.status}): ${errText.slice(0, 200)}`);
  }

  const data = await res.json();
  const text = data?.choices?.[0]?.message?.content;
  if (!text) throw new Error("Model returned an empty response.");
  return extractJson(text);
}

/**
 * Generate a normalized trace for `code` run on `testInput`.
 * Pass an AbortSignal as `signal` to cancel the request.
 */
export async function generateTrace({ provider, model, apiKey, baseUrl, signal, ...problem }) {
  const userPrompt = buildUserPrompt(problem);
  const args = { apiKey, baseUrl, model, userPrompt, signal };
  try {
    if (provider === "gemini") return await callGemini(args);
    if (provider === "ollama") return await callOllama(args);
    if (provider === "openai") return await callOpenAICompatible(args);
  } catch (err) {
    if (err?.name === "AbortError") throw new Error("Cancelled.");
    throw err;
  }
  throw new Error(`Unsupported provider: ${provider}`);
}
