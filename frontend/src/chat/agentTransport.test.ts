import { afterEach, describe, expect, it, vi } from "vitest";
import { agentTransport } from "./agentTransport";
import type { Message } from "./chatReducer";

const userMessage: Message = {
    id: "user-1",
    role: "user",
    content: "What is 6 times 7?",
    status: "sent",
};

const step = {
    step: 1,
    action: "calculator",
    summary: "Calculating the requested expression.",
    tool_input: "6 * 7",
    observation: "Result: 42",
    citations: [],
};

function sse(events: string[]) {
    return new Response(events.join(""), {
        status: 200,
        headers: { "Content-Type": "text/event-stream" },
    });
}

describe("agentTransport", () => {
    afterEach(() => {
        vi.restoreAllMocks();
    });

    it("renders streamed decisions and the final answer", async () => {
        const fetchMock = vi.spyOn(globalThis, "fetch").mockResolvedValue(
            sse([
                'event: status\ndata: {"message":"Planning stateful agent run...","run_id":"run-1"}\n\n',
                `event: step\ndata: ${JSON.stringify(step)}\n\n`,
                'event: token\ndata: {"text":"42"}\n\n',
                'event: done\ndata: {"run_id":"run-1","steps":1,"cost_usd":0.001,"stop_reason":"final","citations":[]}\n\n',
            ]),
        );
        const options = {
            signal: new AbortController().signal,
            conversationId: "conversation-1",
            onToken: vi.fn(),
            onStatus: vi.fn(),
            onAgentStep: vi.fn(),
            onAgentRunId: vi.fn(),
        };

        const result = await agentTransport([userMessage], options);

        expect(fetchMock).toHaveBeenCalledWith(
            "/api/agent/stream",
            expect.objectContaining({
                body: JSON.stringify({ question: "What is 6 times 7?" }),
            }),
        );
        expect(options.onStatus).toHaveBeenCalledWith(
            "Planning stateful agent run...",
        );
        expect(options.onAgentRunId).toHaveBeenCalledWith("run-1");
        expect(options.onAgentStep).toHaveBeenCalledWith(step);
        expect(options.onToken).toHaveBeenCalledWith("42");
        expect(result.content).toBe("42");
        expect(result.agentTrace).toHaveLength(1);
    });

    it("resumes a run using its checkpoint ID", async () => {
        const fetchMock = vi.spyOn(globalThis, "fetch").mockResolvedValue(
            sse([
                'event: status\ndata: {"message":"Resuming agent run...","run_id":"run-1"}\n\n',
                'event: token\ndata: {"text":"Resumed"}\n\n',
                'event: done\ndata: {"run_id":"run-1","steps":2,"cost_usd":0.002,"stop_reason":"final","citations":[]}\n\n',
            ]),
        );

        const result = await agentTransport([], {
            signal: new AbortController().signal,
            conversationId: "conversation-1",
            resumeRunId: "run-1",
            onToken: vi.fn(),
        });

        expect(fetchMock).toHaveBeenCalledWith(
            "/api/agent/stream",
            expect.objectContaining({
                body: JSON.stringify({ run_id: "run-1", resume: true }),
            }),
        );
        expect(result.content).toBe("Resumed");
    });

    it("surfaces agent error events", async () => {
        vi.spyOn(globalThis, "fetch").mockResolvedValue(
            sse([
                'event: error\ndata: {"message":"Unable to complete the agent run."}\n\n',
            ]),
        );

        await expect(
            agentTransport(
                [userMessage],
                {
                    signal: new AbortController().signal,
                    conversationId: "conversation-1",
                    onToken: vi.fn(),
                },
            ),
        ).rejects.toThrow("Unable to complete the agent run.");
    });
});
