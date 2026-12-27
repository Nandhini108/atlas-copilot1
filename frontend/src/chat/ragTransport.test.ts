import { afterEach, describe, expect, it, vi } from "vitest";
import { ragTransport } from "./ragTransport";
import type { Message } from "./chatReducer";

const userMessage: Message = {
    id: "user-1",
    role: "user",
    content: "Where is the VPN guide?",
    status: "sent",
};

const citation = {
    number: 1,
    document_id: "kb:vpn#1",
    title: "VPN guide",
    source: "markdown",
    excerpt: "Use the company VPN client.",
    score: 0.91,
};

const options = () => ({
    signal: new AbortController().signal,
    conversationId: "conversation-1",
    onToken: vi.fn(),
    onSources: vi.fn(),
    onStatus: vi.fn(),
});

describe("ragTransport", () => {
    afterEach(() => {
        vi.restoreAllMocks();
    });

    it("streams a grounded response, citations, and conversation id", async () => {
        const fetchMock = vi.spyOn(globalThis, "fetch").mockResolvedValue(
            new Response(
                [
                    'event: status\ndata: {"message":"Searching Atlas documents..."}\n\n',
                    `event: sources\ndata: ${JSON.stringify({ citations: [citation] })}\n\n`,
                    'event: token\ndata: {"text":"Use the VPN "}\n\n',
                    'event: token\ndata: {"text":"guide. [1]"}\n\n',
                    'event: done\ndata: {"message":"Completed","no_answer":false}\n\n',
                ].join(""),
                { status: 200 },
            ),
        );
        const streamOptions = options();

        const result = await ragTransport([userMessage], streamOptions);

        expect(fetchMock).toHaveBeenCalledWith(
            "/api/ask/stream",
            expect.objectContaining({
                method: "POST",
                body: JSON.stringify({
                    question: "Where is the VPN guide?",
                    conversation_id: "conversation-1",
                }),
            }),
        );
        expect(streamOptions.onStatus).toHaveBeenCalledWith(
            "Searching Atlas documents...",
        );
        expect(streamOptions.onToken).toHaveBeenNthCalledWith(
            1,
            "Use the VPN ",
        );
        expect(streamOptions.onSources).toHaveBeenCalledWith([
            expect.objectContaining({ document_id: "kb:vpn#1" }),
        ]);
        expect(result.content).toBe("Use the VPN guide. [1]");
        expect(result.citations).toHaveLength(1);
    });

    it("surfaces server errors from the stream", async () => {
        vi.spyOn(globalThis, "fetch").mockResolvedValue(
            new Response(
                'event: error\ndata: {"message":"Embedding provider is unavailable."}\n\n',
                { status: 200 },
            ),
        );

        await expect(
            ragTransport([userMessage], options()),
        ).rejects.toThrow("Embedding provider is unavailable.");
    });
});
