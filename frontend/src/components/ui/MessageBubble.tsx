
import type { ReactNode } from 'react'

type MessageRole = 'user' | 'assistant' | 'error'

interface MessageBubbleProps {
    role: MessageRole
    children: ReactNode
}

const ROLE_STYLES: Record<MessageRole, string> = {
    user: 'bg-blue-50 text-blue-900',
    assistant: 'bg-slate-100 text-slate-800',
    error: 'bg-red-50 text-red-800 border border-red-200',
}

const ROLE_LABELS: Record<MessageRole, string> = {
    user: 'You',
    assistant: 'Atlas Copilot',
    error: 'Error',
}

export function MessageBubble({
    role,
    children,
}: MessageBubbleProps) {
    return (
        <div
            className={`rounded-control p-4 text-sm leading-relaxed ${ROLE_STYLES[role]}`}
        >
            <strong className="mb-1 block text-xs">
                {ROLE_LABELS[role]}
            </strong>

            <div>{children}</div>
        </div>
    )
}
