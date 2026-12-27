import { apiBaseUrl } from "../api/client";
import { readSSE } from "../api/sse";
import type { Citation, Message } from "./chatReducer";
import type { StreamTransport } from "./streamTransport";

interface StreamPayload {
    text?: string;
    message?: string;
    citations?: unknown;
}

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

function parseEventData(data: string): StreamPayload {
    try {
        const payload: unknown = JSON.parse(data);
        if (typeof payload !== "object" || payload === null) {
            throw new Error("Invalid response received from document search.");
        }
        return payload as StreamPayload;
    } catch (error) {
        if (error instanceof SyntaxError) {
            throw new Error("Invalid response received from document search.");
        }
        throw error;
    }
}

export const ragTransport: StreamTransport = async (
    history,
    options,
): Promise<Message> => {
    const lastMessage = [...history]
        .reverse()
        .find((message) => message.role === "user");

    if (!lastMessage || !lastMessage.content.trim()) {
        throw new Error("No user message provided.");
    }

    const response = await fetch(`${apiBaseUrl}/ask/stream`, {
        method: "POST",
        headers: {
            "Content-Type": "application/json",
            Accept: "text/event-stream",
        },
        body: JSON.stringify({
            question: lastMessage.content,
            conversation_id: options.conversationId,
        }),
        signal: options.signal,
    });

    if (!response.ok) {
        const detail = await response.text();
        throw new Error(
            detail || `Document search failed with HTTP ${response.status}.`,
        );
    }

    let content = "";
    let citations: Citation[] = [];

    for await (const event of readSSE(response)) {
        if (options.signal.aborted) {
            throw new DOMException("Request stopped.", "AbortError");
        }

        const payload = parseEventData(event.data);
        switch (event.event) {
            case "status":
                options.onStatus?.(
                    payload.message ?? "Searching Atlas documents...",
                );
                break;

            case "sources":
                if (
                    !Array.isArray(payload.citations) ||
                    !payload.citations.every(isCitation)
                ) {
                    throw new Error(
                        "Invalid sources received from document search.",
                    );
                }
                citations = payload.citations;
                options.onSources?.(citations);
                break;

            case "token":
                if (typeof payload.text !== "string") {
                    throw new Error(
                        "Invalid response received from document search.",
                    );
                }
                content += payload.text;
                options.onToken(payload.text);
                break;

            case "error":
                throw new Error(
                    payload.message ??
                        "Unable to generate a document-grounded answer.",
                );

            case "done":
                return {
                    id: crypto.randomUUID(),
                    role: "assistant",
                    content,
                    citations,
                    status: "sent",
                };
        }
    }

    throw new Error("Document search stream ended before completion.");
};
