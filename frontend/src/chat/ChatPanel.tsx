
import { useState } from "react";
import { useChat } from "./useChat";
import { fakeTransport } from "./fakeTransport";
import type { Transport } from "./fakeTransport";
import ChatInput from "./ChatInput";

interface ChatPanelProps {
    conversationTitle?: string;
    transport?: Transport;
}

export default function ChatPanel({
    conversationTitle = "Atlas Copilot",
    transport = fakeTransport,
}: ChatPanelProps) {
    const [input, setInput] = useState("");

    const {
        messages,
        isLoading,
        error,
        send,
        clearError,
    } = useChat(transport);

    async function handleSend() {
        const message = input.trim();

        if (!message || isLoading) return;

        setInput("");

        const success = await send(message);

        if (!success) {
            setInput(message);
        }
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
                            {message.role === "user" ? "You" : "Atlas Copilot"}
                        </strong>

                        <p>{message.content}</p>
                    </div>
                ))}

                {isLoading && (
                    <div className="message assistant-message">
                        <strong>Atlas Copilot</strong>
                        <p>Thinking...</p>
                    </div>
                )}
            </div>

            {error && (
                <div role="alert" className="chat-error">
                    <span>{error}</span>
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
