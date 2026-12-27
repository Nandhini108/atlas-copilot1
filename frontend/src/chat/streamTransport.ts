
import type { AgentTraceStep, Citation, Message } from "./chatReducer";
import { readSSE } from "../api/sse";

const REQUEST_TIMEOUT_MS = 8_000;
const MAX_ATTEMPTS = 3;
const BACKOFF_BASE_MS = 500;
const BACKOFF_MAX_MS = 4_000;

export class StreamError extends Error {
    readonly status?: number;
    readonly retryable: boolean;

    constructor(
        message: string,
        status?: number,
        retryable = false,
    ) {
        super(message);
        this.name = "StreamError";
        this.status = status;
        this.retryable = retryable;
    }
}

export interface StreamOptions {
    signal: AbortSignal;
    conversationId: string;
    onToken: (token: string) => void;
    onStatus?: (status: string) => void;
    onSources?: (sources: Citation[]) => void;
    onAgentStep?: (step: AgentTraceStep) => void;
    onAgentRunId?: (runId: string) => void;
    resumeRunId?: string;
}

export type StreamTransport = (
    history: Message[],
    options: StreamOptions,
) => Promise<Message>;

function delay(ms: number, signal: AbortSignal): Promise<void> {
    return new Promise((resolve, reject) => {
        if (signal.aborted) {
            reject(new DOMException("Stream stopped.", "AbortError"));
            return;
        }

        const timer = setTimeout(() => {
            signal.removeEventListener("abort", onAbort);
            resolve();
        }, ms);

        function onAbort() {
            clearTimeout(timer);
            reject(new DOMException("Stream stopped.", "AbortError"));
        }

        signal.addEventListener("abort", onAbort, { once: true });
    });
}

export const streamTransport: StreamTransport = async (
    history,
    options,
) => {
    const lastMessage = [...history]
        .reverse()
        .find((message) => message.role === "user");

    if (!lastMessage || !lastMessage.content.trim()) {
        throw new Error("No user message provided.");
    }

    let receivedFirstToken = false;
    let lastError: unknown;

    for (let attempt = 0; attempt < MAX_ATTEMPTS; attempt++) {
        if (options.signal.aborted) {
            throw new DOMException("Stream stopped.", "AbortError");
        }

        const timeoutController = new AbortController();
        let timedOut = false;

        const timeoutId = setTimeout(() => {
            timedOut = true;
            timeoutController.abort();
        }, REQUEST_TIMEOUT_MS);

        const onExternalAbort = () => {
            timeoutController.abort();
        };

        options.signal.addEventListener("abort", onExternalAbort, {
            once: true,
        });

        const signal = timeoutController.signal;
        let content = "";

        try {
            const response = await fetch("/api/chat/stream", {
                method: "POST",
                headers: {
                    "Content-Type": "application/json",
                    Accept: "text/event-stream",
                },
                body: JSON.stringify({
                    message: lastMessage.content,
                }),
                signal,
            });

            if (!response.ok) {
                throw new StreamError(
                    `Request failed with HTTP ${response.status}.`,
                    response.status,
                    response.status >= 500,
                );
            }

            for await (const event of readSSE(response)) {
                if (options.signal.aborted) {
                    throw new DOMException("Stream stopped.", "AbortError");
                }

                let data: {
                    text?: string;
                    message?: string;
                };

                try {
                    data = JSON.parse(event.data);
                } catch {
                    throw new StreamError(
                        "Invalid response received from the server.",
                    );
                }

                switch (event.event) {
                    case "status":
                        options.onStatus?.(
                            data.message ?? "Generating response...",
                        );
                        break;

                    case "token":
                        if (data.text) {
                            receivedFirstToken = true;
                            content += data.text;
                            options.onToken(data.text);
                        }
                        break;

                    case "done":
                        return {
                            id: crypto.randomUUID(),
                            role: "assistant",
                            content,
                            status: "sent",
                        };

                    case "error":
                        throw new StreamError(
                            data.message ?? "Unable to generate response.",
                        );
                }
            }

            throw new StreamError(
                "Stream ended before completion.",
                undefined,
                true,
            );
        } catch (error) {
            if (options.signal.aborted) {
                throw new DOMException("Stream stopped.", "AbortError");
            }

            if (timedOut) {
                lastError = new StreamError(
                    "The request timed out. Please try again.",
                    undefined,
                    true,
                );
            } else if (error instanceof StreamError) {
                lastError = error;
            } else {
                lastError = new StreamError(
                    "The streaming connection was interrupted.",
                    undefined,
                    true,
                );
            }
        } finally {
            clearTimeout(timeoutId);
            options.signal.removeEventListener(
                "abort",
                onExternalAbort,
            );
        }

        const streamError = lastError as StreamError;

        // Never restart a response after any token has reached the UI.
        if (!streamError.retryable || receivedFirstToken) {
            throw streamError;
        }

        if (attempt < MAX_ATTEMPTS - 1) {
            const backoff = Math.min(
                BACKOFF_BASE_MS * 2 ** attempt,
                BACKOFF_MAX_MS,
            );

            const jitteredDelay =
                backoff * (0.5 + Math.random());

            await delay(jitteredDelay, options.signal);
        }
    }

    throw lastError instanceof Error
        ? lastError
        : new StreamError("Unable to generate a response.");
};
