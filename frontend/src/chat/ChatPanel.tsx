import { useState } from "react";
import { useChat } from "./useChat";
import { streamTransport } from "./streamTransport";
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
    transport = streamTransport,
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
                                    {message.content}
                                </ReactMarkdown>
                            ) : message.status === "streaming" ? (
                                <span className="typing-indicator">
                                    Atlas Copilot is thinking...
                                </span>
                            ) : null}
                        </div>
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