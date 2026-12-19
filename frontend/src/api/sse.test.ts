
import { describe, it, expect } from "vitest";
import { readSSE } from "./sse";

describe("readSSE", () => {
    it("parses an SSE event split across network chunks", async () => {
        const encoder = new TextEncoder();

        const chunks = [
            "event: token\ndata: {\"text\":\"Hello",
            " world\"}\n\n",
            "event: done\ndata: {}\n\n",
        ];

        const body = new ReadableStream<Uint8Array>({
            start(controller) {
                for (const chunk of chunks) {
                    controller.enqueue(encoder.encode(chunk));
                }
                controller.close();
            },
        });

        const response = new Response(body, {
            status: 200,
            headers: {
                "Content-Type": "text/event-stream",
            },
        });

        const events = [];

        for await (const event of readSSE(response)) {
            events.push(event);
        }

        expect(events).toEqual([
            {
                event: "token",
                data: '{"text":"Hello world"}',
            },
            {
                event: "done",
                data: "{}",
            },
        ]);
    });

    it("rejects unsuccessful HTTP responses", async () => {
        const response = new Response("Server error", {
            status: 502,
            statusText: "Bad Gateway",
        });

        await expect(async () => {
            for await (const _event of readSSE(response)) {
                // Consume the stream.
            }
        }).rejects.toThrow("HTTP 502");
    });
});

