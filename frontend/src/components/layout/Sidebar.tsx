
import type { Conversation } from '../../types/chat'

interface SidebarProps {
    conversations: Conversation[]
    activeConversationId: string
    onSelectConversation: (id: string) => void
    onNewChat: () => void
}

function Sidebar({
    conversations,
    activeConversationId,
    onSelectConversation,
    onNewChat,
}: SidebarProps) {
    return (
        <div className="flex h-full min-h-0 flex-col bg-sidebar p-4">
            <button
                className="mb-6 w-full rounded-control bg-accent px-4 py-3 text-sm font-semibold text-white transition-colors hover:bg-accent-hover"
                type="button"
                onClick={onNewChat}
            >
                + New Chat
            </button>

            <div className="min-h-0 flex-1 overflow-y-auto">
                <h3 className="mb-3 px-2 text-xs font-semibold uppercase tracking-wider text-muted">
                    Recent Conversations
                </h3>

                <div className="flex flex-col gap-1">
                    {conversations.map((conversation) => (
                        <button
                            key={conversation.id}
                            type="button"
                            className={`w-full rounded-control px-3 py-3 text-left text-sm transition-colors ${activeConversationId === conversation.id
                                    ? 'bg-active font-semibold text-accent'
                                    : 'text-ink hover:bg-white'
                                }`}
                            onClick={() => onSelectConversation(conversation.id)}
                        >
                            <span className="block truncate">
                                {conversation.title}
                            </span>
                        </button>
                    ))}
                </div>
            </div>

            <div className="mt-4 border-t border-border pt-4 text-xs text-muted">
                Atlas Copilot · Day 6
            </div>
        </div>
    )
}

export default Sidebar
