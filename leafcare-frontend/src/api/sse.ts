import type { StreamEvent } from "./types";

export async function* parseEventStream(stream: ReadableStream<Uint8Array>): AsyncGenerator<StreamEvent> {
  const reader = stream.getReader();
  const decoder = new TextDecoder();
  let buffer = "";
  try {
    while (true) {
      const { value, done } = await reader.read();
      buffer += decoder.decode(value, { stream: !done });
      const frames = buffer.split(/\r?\n\r?\n/);
      buffer = frames.pop() ?? "";
      for (const frame of frames) {
        const event = frame.match(/^event:\s*(.+)$/m)?.[1]?.trim() ?? "message";
        const data = frame.match(/^data:\s*(.*)$/m)?.[1] ?? "{}";
        let parsed: unknown;
        try { parsed = JSON.parse(data); } catch { parsed = data; }
        yield { event, data: parsed };
      }
      if (done) break;
    }
  } finally {
    reader.releaseLock();
  }
}