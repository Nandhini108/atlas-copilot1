
export interface ThreadMessage {
    id: string
    role: 'user' | 'assistant'
    content: string
}

export interface Thread {
    id: string
    title: string
    messages: ThreadMessage[]
}

export const sampleThread: Thread = {
    id: 'thread-001',
    title: 'Atlas Copilot Introduction',
    messages: [
        {
            id: 'message-001',
            role: 'user',
            content: 'What can Atlas Copilot help me with?',
        },
        {
            id: 'message-002',
            role: 'assistant',
            content:
                'Atlas Copilot helps you explore documents, understand information, and get work done using AI.',
        },
        {
            id: 'message-003',
            role: 'user',
            content: 'Can I use it to understand technical documents?',
        },
        {
            id: 'message-004',
            role: 'assistant',
            content:
                'Yes. You can use Atlas Copilot to summarize technical documents, explain concepts, and answer questions based on document content.',
        },
    ],
}
