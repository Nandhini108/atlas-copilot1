
import { afterEach, describe, expect, it, vi } from "vitest";
import { streamTransport } from "./streamTransport";
import type { Message } from "./chatReducer";

function createSSEResponse(events: string[], status = 200) {
    const encoder = new TextEncoder();

    const body = new ReadableStream<Uint8Array>({
        start(controller) {
            for (const event of events) {
                controller.enqueue(encoder.encode(event));
            }
            controller.close();
        },
    });

    return new Response(body, {
        status,
        headers: { "Content-Type": "text/event-stream" },
    });
}

const successResponse = () =>
    createSSEResponse([
        'event: token\ndata: {"text":"Hello"}\n\n',
        'event: done\ndata: {}\n\n',
    ]);

const userMessage: Message = {
    id: "user-1",
    role: "user",
    content: "Explain microservices",
    status: "sent",
};

const options = (signal = new AbortController().signal) => ({
    signal,
    conversationId: "conversation-1",
    onToken: vi.fn(),
    onStatus: vi.fn(),
});

describe("streamTransport", () => {
    afterEach(() => {
        vi.restoreAllMocks();
        vi.useRealTimers();
    });

    it("sends the user message and receives streamed tokens", async () => {
        const fetchMock = vi.spyOn(globalThis, "fetch")
            .mockResolvedValue(
                createSSEResponse([
                    'event: status\ndata: {"message":"Generating..."}\n\n',
                    'event: token\ndata: {"text":"Hello "}\n\n',
                    'event: token\ndata: {"text":"World"}\n\n',
                    'event: done\ndata: {}\n\n',
                ]),
            );

        const streamOptions = options();

        const result = await streamTransport(
            [userMessage],
            streamOptions,
        );

        expect(fetchMock).toHaveBeenCalledTimes(1);
        expect(fetchMock).toHaveBeenCalledWith(
            "/api/chat/stream",
            expect.objectContaining({
                method: "POST",
                body: JSON.stringify({
                    message: "Explain microservices",
                }),
            }),
        );

        expect(streamOptions.onToken).toHaveBeenNthCalledWith(1, "Hello ");
        expect(streamOptions.onToken).toHaveBeenNthCalledWith(2, "World");
        expect(streamOptions.onStatus).toHaveBeenCalledWith("Generating...");
        expect(result.content).toBe("Hello World");
        expect(result.role).toBe("assistant");
        expect(result.status).toBe("sent");
    });

    it("retries HTTP 503 and succeeds on the next attempt", async () => {
        const fetchMock = vi.spyOn(globalThis, "fetch")
            .mockResolvedValueOnce(
                new Response("Service unavailable", { status: 503 }),
            )
            .mockResolvedValueOnce(successResponse());

        const resultPromise = streamTransport(
            [userMessage],
            options(),
        );

        await vi.waitFor(() => {
            expect(fetchMock).toHaveBeenCalledTimes(2);
        });

        const result = await resultPromise;

        expect(result.content).toBe("Hello");
    });

    it("does not retry HTTP 400", async () => {
        const fetchMock = vi.spyOn(globalThis, "fetch")
            .mockResolvedValue(
                new Response("Bad request", { status: 400 }),
            );

        await expect(
            streamTransport([userMessage], options()),
        ).rejects.toThrow("HTTP 400");

        expect(fetchMock).toHaveBeenCalledTimes(1);
    });

    it("retries a network failure", async () => {
        const fetchMock = vi.spyOn(globalThis, "fetch")
            .mockRejectedValueOnce(new TypeError("Network failure"))
            .mockResolvedValueOnce(successResponse());

        const resultPromise = streamTransport(
            [userMessage],
            options(),
        );

        await vi.waitFor(() => {
            expect(fetchMock).toHaveBeenCalledTimes(2);
        });

        const result = await resultPromise;

        expect(result.content).toBe("Hello");
    });

    it("stops after three failed attempts", async () => {
        const fetchMock = vi.spyOn(globalThis, "fetch")
            .mockResolvedValue(
                new Response("Server error", { status: 503 }),
            );

        await expect(
            streamTransport([userMessage], options()),
        ).rejects.toThrow("HTTP 503");

        expect(fetchMock).toHaveBeenCalledTimes(3);
    });

    it("does not retry after receiving the first token", async () => {
        const fetchMock = vi.spyOn(globalThis, "fetch")
            .mockResolvedValue(
                createSSEResponse([
                    'event: token\ndata: {"text":"Partial answer"}\n\n',
                    'event: error\ndata: {"message":"Generation failed"}\n\n',
                ]),
            );

        const streamOptions = options();

        await expect(
            streamTransport([userMessage], streamOptions),
        ).rejects.toThrow("Generation failed");

        expect(streamOptions.onToken).toHaveBeenCalledWith("Partial answer");
        expect(fetchMock).toHaveBeenCalledTimes(1);
    });

    it("does not retry when the user cancels", async () => {
        const controller = new AbortController();

        const fetchMock = vi.spyOn(globalThis, "fetch")
            .mockImplementation(async (_input, init) => {
                init?.signal?.addEventListener("abort", () => {
                    // The transport should stop when its signal is aborted.
                });

                controller.abort();

                throw new DOMException("Aborted", "AbortError");
            });

        await expect(
            streamTransport(
                [userMessage],
                options(controller.signal),
            ),
        ).rejects.toThrow("Stream stopped.");

        expect(fetchMock).toHaveBeenCalledTimes(1);
    });

    it("aborts a timed-out request and retries", async () => {
        vi.useFakeTimers();

        const fetchMock = vi.spyOn(globalThis, "fetch")
            .mockImplementationOnce(
                (_input, init) =>
                    new Promise<Response>((_resolve, reject) => {
                        init?.signal?.addEventListener("abort", () => {
                            reject(new DOMException("Aborted", "AbortError"));
                        });
                    }),
            )
            .mockResolvedValueOnce(successResponse());

        const resultPromise = streamTransport(
            [userMessage],
            options(),
        );

        // Allow the first fetch attempt to start.
        await Promise.resolve();

        // Advance beyond the 8-second request timeout.
        await vi.advanceTimersByTimeAsync(8_000);

        // Allow the retry to start.
        await vi.advanceTimersByTimeAsync(2_000);

        const result = await resultPromise;

        expect(fetchMock).toHaveBeenCalledTimes(2);
        expect(result.content).toBe("Hello");
    });

});
