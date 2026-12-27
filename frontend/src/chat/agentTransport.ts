import { apiBaseUrl } from "../api/client";
import { readSSE } from "../api/sse";
import type {
    AgentTraceStep,
    Citation,
    Message,
} from "./chatReducer";
import type { StreamTransport } from "./streamTransport";

function isCitation(value: unknown): value is Citation {
    if (typeof value !== "object" || value === null) return false;
    const citation = value as Record<string, unknown>;

    return (
        Number.isInteger(citation.number) &&
        typeof citation.document_id === "string" &&
        typeof citation.title === "string" &&
        (citation.source === "markdown" ||
            citation.source === "csv" ||
            citation.source === "api") &&
        typeof citation.excerpt === "string" &&
        typeof citation.score === "number" &&
        Number.isFinite(citation.score) &&
        citation.score >= 0 &&
        citation.score <= 1
    );
}

function isRecord(value: unknown): value is Record<string, unknown> {
    return (
        typeof value === "object" &&
        value !== null &&
        !Array.isArray(value)
    );
}

function isAction(value: unknown): value is AgentTraceStep["action"] {
    return (
        value === "knowledge_search" ||
        value === "ticket_lookup" ||
        value === "calculator" ||
        value === "final" ||
        value === "guard"
    );
}

function parsePayload(data: string): Record<string, unknown> {
    try {
        const payload: unknown = JSON.parse(data);
        if (!isRecord(payload)) {
            throw new Error("Invalid response received from the agent.");
        }
        return payload;
    } catch (error) {
        if (error instanceof SyntaxError) {
            throw new Error("Invalid response received from the agent.");
        }
        throw error;
    }
}

function parseStep(payload: Record<string, unknown>): AgentTraceStep {
    const {
        step,
        action,
        summary,
        tool_input: toolInput,
        observation,
        citations,
    } = payload;
    if (
        typeof step !== "number" ||
        !Number.isInteger(step) ||
        !isAction(action) ||
        typeof summary !== "string" ||
        typeof toolInput !== "string" ||
        typeof observation !== "string" ||
        !Array.isArray(citations) ||
        !citations.every(isCitation)
    ) {
        throw new Error("Invalid decision-log entry received from the agent.");
    }

    return {
        step,
        action,
        summary,
        tool_input: toolInput,
        observation,
        citations,
    };
}

export const agentTransport: StreamTransport = async (
    history,
    options,
): Promise<Message> => {
    const lastMessage = [...history]
        .reverse()
        .find((message) => message.role === "user");
    if (
        !options.resumeRunId &&
        (!lastMessage || !lastMessage.content.trim())
    ) {
        throw new Error("No user message provided.");
    }

    const response = await fetch(`${apiBaseUrl}/agent/stream`, {
        method: "POST",
        headers: {
            "Content-Type": "application/json",
            Accept: "text/event-stream",
        },
        body: JSON.stringify(
            options.resumeRunId
                ? { run_id: options.resumeRunId, resume: true }
                : { question: lastMessage?.content },
        ),
        signal: options.signal,
    });
    if (!response.ok) {
        const detail = await response.text();
        throw new Error(detail || `Agent request failed with HTTP ${response.status}.`);
    }

    let content = "";
    const trace: AgentTraceStep[] = [];
    const citations = new Map<string, Citation>();

    for await (const event of readSSE(response)) {
        if (options.signal.aborted) {
            throw new DOMException("Request stopped.", "AbortError");
        }
        const payload = parsePayload(event.data);

        switch (event.event) {
            case "status":
                if (typeof payload.run_id === "string") {
                    options.onAgentRunId?.(payload.run_id);
                }
                options.onStatus?.(
                    typeof payload.message === "string"
                        ? payload.message
                        : "Running the bounded agent...",
                );
                break;

            case "step": {
                const step = parseStep(payload);
                trace.push(step);
                options.onAgentStep?.(step);

                for (const citation of step.citations) {
                    citations.set(citation.document_id, citation);
                }
                if (step.citations.length > 0) {
                    options.onSources?.([...citations.values()]);
                }
                break;
            }

            case "token":
                if (typeof payload.text !== "string") {
                    throw new Error("Invalid answer received from the agent.");
                }
                content += payload.text;
                options.onToken(payload.text);
                break;

            case "done":
                if (typeof payload.run_id === "string") {
                    options.onAgentRunId?.(payload.run_id);
                }
                if (payload.citations !== undefined) {
                    if (
                        !Array.isArray(payload.citations) ||
                        !payload.citations.every(isCitation)
                    ) {
                        throw new Error(
                            "Invalid final sources received from the agent.",
                        );
                    }
                    for (const citation of payload.citations) {
                        citations.set(citation.document_id, citation);
                    }
                }
                return {
                    id: crypto.randomUUID(),
                    role: "assistant",
                    content,
                    citations: [...citations.values()],
                    agentTrace: trace,
                    status: "sent",
                };

            case "error":
                throw new Error(
                    typeof payload.message === "string"
                        ? payload.message
                        : "Unable to complete the agent run.",
                );
        }
    }

    throw new Error("Agent stream ended before completion.");
};
