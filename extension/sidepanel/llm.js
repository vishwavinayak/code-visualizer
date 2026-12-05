// Multi-provider LLM client for generating structured algorithm execution traces.
// Supports Google Gemini API, Local Ollama, and OpenAI-compatible endpoints.

import { normalizeTrace } from "./visualizer.js";

export const PROVIDER_DEFAULTS = {
  gemini: {
    model: "gemini-2.5-flash",
    baseUrl: "https://generativelanguage.googleapis.com",
    needsKey: true,
    needsUrl: false,
    hint: "Uses Google Gemini API directly from your browser. Get a key at aistudio.google.com.",
  },
  ollama: {
    model: "qwen2.5-coder:7b",
    baseUrl: "http://localhost:11434",
    needsKey: false,
    needsUrl: true,
    hint: 'Runs locally via Ollama. If you hit a CORS error, start Ollama with: OLLAMA_ORIGINS="*" ollama serve',
  },
  openai: {
    model: "gpt-4o-mini",
    baseUrl: "https://api.openai.com/v1",
    needsKey: true,
    needsUrl: true,
    hint: "Works with OpenAI, OpenRouter, Groq, or LM Studio (/v1/chat/completions).",
  },
};

const SYSTEM_PROMPT = `You are a precise algorithm execution tracer for LeetCode solutions.
You receive the problem, the solution code WITH LINE NUMBERS (the "NNN|" prefix is not part of the code), and one test input.
Execute the code on exactly that input like a debugger would, and output ONLY a JSON object of this shape:

{
  "title": "Problem Title — short input summary",
  "steps": [
    {
      "line": 7,
      "description": "What this step does and why, citing the concrete values (1-2 sentences)",
      "variables": {"i": 1, "target": 9, "complement": 2},
      "data_structures": [
        {"type": "array", "label": "nums", "data": [2, 7, 11, 15], "highlights": {"1": "current"}, "pointers": {"i": 1}},
        {"type": "hashmap", "label": "seen", "data": {"2": 0}, "highlights": {"2": "found"}}
      ]
    }
  ]
}

Data structure "type" values and the shape of "data":
- array, queue, stack, set: a JSON list. A string being scanned is a list of characters. Queue front = index 0; stack top = last element.
- hashmap: a JSON object {"key": value}.
- matrix: a list of rows. Highlights keyed "r,c" (or "r" for a whole row); pointers like {"cur": [r, c]}.
- linkedlist: list of node values in order; pointers and highlights by node index; a cycle as "connections": [[tailIndex, targetIndex]].
- tree: LeetCode level-order list with nulls, e.g. [3,9,20,null,null,15,7]. Highlights and pointers refer to POSITIONS in that list.
- heap / priority_queue: the underlying heap array (index 0 = root); highlights keyed by array index.
- graph: "nodes": ["0","1"], "edges": [{"from":"0","to":"1","weight":4}], "directed": true|false, "highlighted_edges": [["0","1"]].
Pointers map a variable name to an index; an index may be -1 or len(data) when the variable is out of range.

Highlight colors, used consistently: "current" (element being processed now), "comparing", "swapping", "highlighted" (inside the active window/range), "visited" (processed/discarded), "found" (part of the answer), "success", "error".

Rules:
- Every value must be the exact runtime value for the given input. Re-check indices and arithmetic against the previous step before writing each step.
- Each step is a snapshot AFTER its action. Include every data structure the algorithm uses in every step, even when unchanged, always with the same "label" (the variable name).
- Scalars (indices, counters, sums, current best) go in "variables", not in data_structures.
- "line" is the 1-based line number in the given code that the step executes.
- Granularity: an initial step, one step per iteration of the main loop (or per recursive call), and a final step. If that exceeds 40 steps, merge repetitive iterations and say so in the description.
- The final step states the returned result.
- Output ONLY the JSON object. No markdown, no prose.`;

function numberLines(code) {
  return code
    .split("\n")
    .map((line, i) => `${String(i + 1).padStart(3, " ")}| ${line}`)
    .join("\n");
}

function extractJson(text) {
  const trimmed = text.trim();
  const fenced = trimmed.match(/```(?:json)?\s*([\s\S]*?)```/i);
  let candidate = fenced ? fenced[1].trim() : trimmed;
  try {
    return normalizeTrace(JSON.parse(candidate));
  } catch (firstErr) {
    // Models sometimes wrap the JSON in prose: retry on the outermost {...}.
    const start = candidate.indexOf("{");
    const end = candidate.lastIndexOf("}");
    if (start === -1 || end <= start) {
      throw new Error(`Model did not return JSON (${firstErr.message}). The response may have been cut off; try a smaller input.`);
    }
    candidate = candidate.slice(start, end + 1);
    try {
      return normalizeTrace(JSON.parse(candidate));
    } catch (err) {
      throw new Error(`Could not parse the model's trace: ${err.message}. The response may have been cut off; try a smaller input.`);
    }
  }
}

async function callGemini({ apiKey, model, userPrompt }) {
  if (!apiKey) throw new Error("Please enter your Gemini API key in Settings.");
  const url = `https://generativelanguage.googleapis.com/v1beta/models/${encodeURIComponent(model)}:generateContent?key=${encodeURIComponent(apiKey)}`;

  const res = await fetch(url, {
    method: "POST",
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

async function callOllama({ baseUrl, model, userPrompt }) {
  const endpoint = `${baseUrl.replace(/\/+$/, "")}/api/chat`;
  let res;
  try {
    res = await fetch(endpoint, {
      method: "POST",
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

async function callOpenAICompatible({ apiKey, baseUrl, model, userPrompt }) {
  if (!apiKey) throw new Error("Please enter an API key in Settings.");
  const endpoint = `${baseUrl.replace(/\/+$/, "")}/chat/completions`;

  const res = await fetch(endpoint, {
    method: "POST",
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

export async function generateTrace({
  provider,
  model,
  apiKey,
  baseUrl,
  problemTitle,
  language,
  code,
  testInput,
}) {
  const userPrompt = [
    `Problem: ${problemTitle || "LeetCode Problem"}`,
    `Language: ${language || "Unknown"}`,
    `Test Input: ${testInput || "(infer a small, clear example input)"}`,
    `Code (line-numbered):\n${numberLines(code)}`,
  ].join("\n\n");

  if (provider === "gemini") {
    return callGemini({ apiKey, model, userPrompt });
  }
  if (provider === "ollama") {
    return callOllama({ baseUrl, model, userPrompt });
  }
  if (provider === "openai") {
    return callOpenAICompatible({ apiKey, baseUrl, model, userPrompt });
  }
  throw new Error(`Unsupported provider: ${provider}`);
}
