
import { useState, type FormEvent } from 'react'
import { sampleThread } from '../../fixtures/thread'

interface ChatWorkspaceProps {
    conversationTitle: string
}

interface ChatMessage {
    id: string
    role: 'user' | 'assistant'
    content: string
}

function ChatWorkspace({ conversationTitle }: ChatWorkspaceProps) {
    const [input, setInput] = useState('')
    const [messages, setMessages] = useState<ChatMessage[]>(
        sampleThread.messages
    )
    const [isLoading, setIsLoading] = useState(false)

    async function handleSubmit(event: FormEvent<HTMLFormElement>) {
        event.preventDefault()

        const message = input.trim()

        if (!message || isLoading) return

        const userMessage: ChatMessage = {
            id: `message-${Date.now()}`,
            role: 'user',
            content: message,
        }

        setMessages((previous) => [...previous, userMessage])
        setInput('')
        setIsLoading(true)

        // Simulate an AI response. Backend integration will be added later.
        await new Promise((resolve) => setTimeout(resolve, 1500))

        const assistantMessage: ChatMessage = {
            id: `message-${Date.now() + 1}`,
            role: 'assistant',
            content: `This is a simulated response to: "${message}". Backend integration will be added later.`,
        }

        setMessages((previous) => [...previous, assistantMessage])
        setIsLoading(false)
    }

    return (
        <main className="flex min-h-full flex-col gap-6 p-6 md:p-8">
            {/* Conversation heading */}
            <div className="mx-auto w-full max-w-3xl pt-8 md:pt-12">
                <h1 className="text-2xl font-semibold text-ink">
                    {conversationTitle}
                </h1>

                <p className="mt-2 text-sm leading-6 text-muted">
                    Your AI assistant for exploring documents, understanding
                    information, and getting work done.
                </p>
            </div>

            {/* Message list */}
            <div className="mx-auto flex w-full max-w-3xl flex-1 flex-col gap-4 overflow-y-auto py-4">
                {messages.map((message) => (
                    <div
                        key={message.id}
                        className={`max-w-[85%] rounded-card px-4 py-3 text-sm leading-6 ${message.role === 'user'
                                ? 'self-end bg-active text-blue-900'
                                : 'self-start bg-slate-100 text-slate-700'
                            }`}
                    >
                        <strong className="mb-1 block">
                            {message.role === 'user' ? 'You' : 'Atlas Copilot'}
                        </strong>

                        <p>{message.content}</p>
                    </div>
                ))}

                {/* Loading indicator */}
                {isLoading && (
                    <div className="max-w-[85%] self-start rounded-card bg-slate-100 px-4 py-3 text-sm text-muted">
                        <strong className="mb-1 block">Atlas Copilot</strong>
                        <p>Thinking...</p>
                    </div>
                )}
            </div>

            {/* Chat input */}
            <form
                className="mx-auto w-full max-w-3xl rounded-card border border-border bg-surface p-4 shadow-sm"
                onSubmit={handleSubmit}
            >
                <textarea
                    className="w-full resize-none border-0 bg-transparent text-sm text-ink outline-none placeholder:text-muted"
                    placeholder="Ask Atlas Copilot anything..."
                    rows={3}
                    value={input}
                    onChange={(event) => setInput(event.target.value)}
                />

                <div className="mt-3 flex items-center justify-between border-t border-border pt-3">
                    <span className="text-xs text-muted">
                        AI responses may need verification.
                    </span>

                    <button
                        className="rounded-control bg-accent px-5 py-2 text-sm font-semibold text-white transition-colors hover:bg-accent-hover disabled:cursor-not-allowed disabled:opacity-50"
                        type="submit"
                        disabled={!input.trim() || isLoading}
                    >
                        {isLoading ? 'Waiting...' : 'Send ↑'}
                    </button>
                </div>
            </form>
        </main>
    )
}

export default ChatWorkspace
