import { apiBaseUrl } from "../api/client";
import type { Citation, Message } from "./chatReducer";
import type { StreamTransport } from "./streamTransport";

interface AskResponse {
    answer: string;
    citations: Citation[];
    no_answer: boolean;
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

function isAskResponse(value: unknown): value is AskResponse {
    if (typeof value !== "object" || value === null) return false;

    const response = value as Record<string, unknown>;

    return (
        typeof response.answer === "string" &&
        Array.isArray(response.citations) &&
        response.citations.every(isCitation) &&
        typeof response.no_answer === "boolean"
    );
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

    options.onStatus?.("Searching Atlas documents...");

    const response = await fetch(`${apiBaseUrl}/ask`, {
        method: "POST",
        headers: {
            "Content-Type": "application/json",
            Accept: "application/json",
        },
        body: JSON.stringify({ question: lastMessage.content }),
        signal: options.signal,
    });

    if (!response.ok) {
        const detail = await response.text();
        throw new Error(
            detail || `Document search failed with HTTP ${response.status}.`,
        );
    }

    const payload: unknown = await response.json();

    if (!isAskResponse(payload)) {
        throw new Error("Invalid response received from document search.");
    }

    if (options.signal.aborted) {
        throw new DOMException("Request stopped.", "AbortError");
    }

    options.onSources?.(payload.citations);
    options.onToken(payload.answer);

    return {
        id: crypto.randomUUID(),
        role: "assistant",
        content: payload.answer,
        citations: payload.citations,
        status: "sent",
    };
};
