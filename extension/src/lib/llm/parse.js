// Recover a trace from a model response that may be fenced, wrapped in prose or cut off.

import { normalizeTrace } from "../../visualizer/renderer.js";

/** Parse and normalize the trace JSON in `text`. Throws a user-facing error if impossible. */
export function extractJson(text) {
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
