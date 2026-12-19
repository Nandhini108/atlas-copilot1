
import { describe, expect, it, vi } from 'vitest'
import { render, screen, fireEvent } from '@testing-library/react'
import ChatPanel from './ChatPanel'

describe('ChatPanel', () => {
    it('renders the chat interface', () => {
        render(<ChatPanel />)

        expect(
            screen.getByRole('textbox', { name: /message/i }),
        ).toBeInTheDocument()
    })

    it('renders an accessible live message region', () => {
        const { container } = render(<ChatPanel />)

        expect(
            container.querySelector('[aria-live="polite"]'),
        ).not.toBeNull()
    })

    it('renders status and Stop button while streaming', async () => {
        const transport = vi.fn(
            async (_history, options) => {
                options.onStatus?.('Generating response...')
                await new Promise(() => { })
                return {
                    id: 'assistant-1',
                    role: 'assistant' as const,
                    content: 'Response',
                    status: 'sent' as const,
                }
            },
        )

        render(<ChatPanel transport={transport} />)

        fireEvent.change(
            screen.getByRole('textbox', { name: /message/i }),
            { target: { value: 'Test question' } },
        )

        fireEvent.click(screen.getByRole('button', { name: /send/i }))

        expect(await screen.findByRole('status')).toHaveTextContent(
            'Generating response...',
        )

        expect(
            screen.getByRole('button', { name: /stop/i }),
        ).toBeInTheDocument()
    })

    it('allows the user to submit a message', () => {
        render(<ChatPanel />)

        fireEvent.change(
            screen.getByRole('textbox', { name: /message/i }),
            { target: { value: 'Test question' } },
        )

        fireEvent.submit(
            screen.getByRole('textbox', { name: /message/i }).closest('form')!,
        )

        expect(screen.getByText('Test question')).toBeInTheDocument()
    })
})
