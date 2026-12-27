import { afterEach, describe, expect, it, vi } from "vitest";
import { ragTransport } from "./ragTransport";
import type { Message } from "./chatReducer";

const userMessage: Message = {
    id: "user-1",
    role: "user",
    content: "Where is the VPN guide?",
    status: "sent",
};

describe("ragTransport", () => {
    afterEach(() => {
        vi.restoreAllMocks();
    });

    it("sends a question and returns grounded citations", async () => {
        const fetchMock = vi.spyOn(globalThis, "fetch").mockResolvedValue(
            new Response(
                JSON.stringify({
                    answer: "Use the VPN guide. [1]",
                    no_answer: false,
                    citations: [
                        {
                            number: 1,
                            document_id: "kb:vpn#1",
                            title: "VPN guide",
                            source: "markdown",
                            excerpt: "Use the company VPN client.",
                            score: 0.91,
                        },
                    ],
                }),
                { status: 200 },
            ),
        );
        const onToken = vi.fn();
        const onSources = vi.fn();
        const onStatus = vi.fn();
        const options = {
            signal: new AbortController().signal,
            onToken,
            onSources,
            onStatus,
        };

        const result = await ragTransport([userMessage], options);

        expect(fetchMock).toHaveBeenCalledWith(
            "/api/ask",
            expect.objectContaining({
                method: "POST",
                body: JSON.stringify({
                    question: "Where is the VPN guide?",
                }),
            }),
        );
        expect(onStatus).toHaveBeenCalledWith(
            "Searching Atlas documents...",
        );
        expect(onToken).toHaveBeenCalledWith("Use the VPN guide. [1]");
        expect(onSources).toHaveBeenCalledWith([
            expect.objectContaining({ document_id: "kb:vpn#1" }),
        ]);
        expect(result.citations).toHaveLength(1);
    });

    it("surfaces HTTP errors", async () => {
        vi.spyOn(globalThis, "fetch").mockResolvedValue(
            new Response("Embedding provider is unavailable.", {
                status: 503,
            }),
        );

        await expect(
            ragTransport(
                [userMessage],
                {
                    signal: new AbortController().signal,
                    onToken: vi.fn(),
                },
            ),
        ).rejects.toThrow("Embedding provider is unavailable.");
    });
});
