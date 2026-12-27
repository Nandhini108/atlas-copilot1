import { useState } from "react";
import { apiBaseUrl } from "../api/client";
import { useChat } from "./useChat";
import { agentTransport } from "./agentTransport";
import type { StreamTransport } from "./streamTransport";
import ChatInput from "./ChatInput";
import ReactMarkdown from "react-markdown";
import remarkGfm from "remark-gfm";
interface ChatPanelProps {
    conversationTitle?: string;
    transport?: StreamTransport;
}

export default function ChatPanel({
    conversationTitle = "Atlas Copilot",
    transport = agentTransport,
}: ChatPanelProps) {
    const [input, setInput] = useState("");

    const {
        messages,
        isLoading,
        error,
        status,
        send,
        stop,
        retry,
        resumeAgent,
        clearError,
    } = useChat(transport);

    async function handleSend() {
        const message = input.trim();

        if (!message || isLoading) return;

        setInput("");

        const success = await send(message);

        if (!success && !isLoading) {
            setInput(message);
        }
    }

    async function handleRetry() {
        await retry();
    }

    return (
        <main className="chat-workspace">
            <div className="welcome-section">
                <h1>{conversationTitle}</h1>
                <p>
                    Your AI assistant for exploring documents,
                    understanding information, and getting work done.
                </p>
            </div>

            <div className="message-list" aria-live="polite">
                {messages.length === 0 && !isLoading && (
                    <div className="empty-state">
                        <p>Start a conversation with Atlas Copilot.</p>
                    </div>
                )}

                {messages.map((message) => (
                    <div
                        key={message.id}
                        className={`message ${message.role}-message`}
                    >
                        <strong>
                            {message.role === "user"
                                ? "You"
                                : "Atlas Copilot"}
                        </strong>

                        <div className="message-content">
                            {message.content ? (
                                <ReactMarkdown
                                    remarkPlugins={[remarkGfm]}
                                    components={{
                                        a: ({ ...props }) => (
                                            <a
                                                {...props}
                                                target="_blank"
                                                rel="noopener noreferrer"
                                            />
                                        ),
                                    }}
                                >
                                    {message.citations?.length
                                        ? message.content.replace(
                                            /\[(\d+)\]/g,
                                            (marker, number: string) => {
                                                const citation =
                                                    message.citations?.find(
                                                        (item) =>
                                                            item.number ===
                                                            Number(number),
                                                    );

                                                return citation
                                                    ? `[${number}](${apiBaseUrl}/documents/${encodeURIComponent(citation.document_id)})`
                                                    : marker;
                                            },
                                        )
                                        : message.content}
                                </ReactMarkdown>
                            ) : message.status === "streaming" ? (
                                <span className="typing-indicator">
                                    Atlas Copilot is thinking...
                                </span>
                            ) : null}
                        </div>

                        {message.agentTrace?.length ? (
                            <ol
                                className="agent-trace"
                                aria-label="Agent decision log"
                            >
                                {message.agentTrace.map((step) => (
                                    <li key={`${step.step}-${step.action}`}>
                                        <strong>
                                            Step {step.step}: {step.summary}
                                        </strong>
                                        {step.tool_input && (
                                            <p>Input: {step.tool_input}</p>
                                        )}
                                        <p>{step.observation}</p>
                                    </li>
                                ))}
                            </ol>
                        ) : null}

                        {message.citations?.length ? (
                            <ol className="citation-list" aria-label="Sources">
                                {message.citations.map((citation) => (
                                    <li key={citation.number}>
                                        <a
                                            href={`${apiBaseUrl}/documents/${encodeURIComponent(citation.document_id)}`}
                                            target="_blank"
                                            rel="noopener noreferrer"
                                        >
                                            [{citation.number}] {citation.title}
                                        </a>
                                        <span> · {citation.source}</span>
                                        <p>{citation.excerpt}</p>
                                    </li>
                                ))}
                            </ol>
                        ) : null}
                        {message.role === "assistant" &&
                            (message.status === "stopped" ||
                                message.status === "failed") &&
                            message.agentRunId && (
                                <button
                                    type="button"
                                    onClick={() => {
                                        if (message.agentRunId) {
                                            void resumeAgent(message.agentRunId);
                                        }
                                    }}
                                >
                                    Resume
                                </button>
                            )}
                    </div>
                ))}
            </div>

            {isLoading && (
                <div className="chat-stream-controls">
                    {status && (
                        <p className="chat-status" role="status">
                            {status}
                        </p>
                    )}

                    <button type="button" onClick={stop}>
                        Stop
                    </button>
                </div>
            )}

            {error && (
                <div role="alert" className="chat-error">
                    <span>{error}</span>

                    <button type="button" onClick={handleRetry}>
                        Retry
                    </button>

                    <button type="button" onClick={clearError}>
                        Dismiss
                    </button>
                </div>
            )}

            <ChatInput
                value={input}
                isLoading={isLoading}
                onChange={setInput}
                onSubmit={handleSend}
            />
        </main>
    );
}