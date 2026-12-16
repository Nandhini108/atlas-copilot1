
import { useState } from 'react'
import { AppShell } from './components/layout/AppShell'
import Sidebar from './components/layout/Sidebar'
import ChatWorkspace from './components/chat/ChatWorkspace'
import type { Conversation } from './types/chat'


const initialConversations: Conversation[] = [
  {
    id: 'chat-001',
    title: 'Atlas Copilot Introduction',
    updatedAt: '2026-12-15',
    isActive: true,
  },
  {
    id: 'chat-002',
    title: 'Python Learning',
    updatedAt: '2026-12-14',
    isActive: false,
  },
  {
    id: 'chat-003',
    title: 'Agentic AI Concepts',
    updatedAt: '2026-12-13',
    isActive: false,
  },
]

function App() {
  const [conversations, setConversations] =
    useState<Conversation[]>(initialConversations)

  const [activeConversationId, setActiveConversationId] =
    useState<string>('chat-001')

  const activeConversation = conversations.find(
    (conversation) => conversation.id === activeConversationId,
  )

  function handleNewChat() {
    const newConversation: Conversation = {
      id: `chat-${Date.now()}`,
      title: 'New Conversation',
      updatedAt: new Date().toISOString().slice(0, 10),
      isActive: true,
    }

    setConversations((previous) => [
      newConversation,
      ...previous,
    ])

    setActiveConversationId(newConversation.id)
  }

  return (
    <AppShell
      sidebar={
        <Sidebar
          conversations={conversations}
          activeConversationId={activeConversationId}
          onSelectConversation={setActiveConversationId}
          onNewChat={handleNewChat}
        />
      }
    >
      <ChatWorkspace
        conversationTitle={
          activeConversation?.title ?? 'Welcome to Atlas Copilot'
        }
      />
    </AppShell>
  )
}

export default App
