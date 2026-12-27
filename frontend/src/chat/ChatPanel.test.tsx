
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

    it('renders citations as clickable sources', async () => {
        const transport = vi.fn(async (_history, options) => {
            const citation = {
                number: 1,
                document_id: 'kb:vpn#1',
                title: 'VPN guide',
                source: 'markdown' as const,
                excerpt: 'Use the company VPN client.',
                score: 0.91,
            }

            options.onSources?.([citation])
            options.onToken('Use the VPN guide. [1]')

            return {
                id: 'assistant-1',
                role: 'assistant' as const,
                content: 'Use the VPN guide. [1]',
                citations: [citation],
                status: 'sent' as const,
            }
        })

        render(<ChatPanel transport={transport} />)

        fireEvent.change(
            screen.getByRole('textbox', { name: /message/i }),
            { target: { value: 'How do I connect to VPN?' } },
        )
        fireEvent.click(screen.getByRole('button', { name: /send/i }))

        const sourceLink = await screen.findByRole('link', {
            name: /vpn guide/i,
        })
        expect(sourceLink).toHaveAttribute(
            'href',
            '/api/documents/kb%3Avpn%231',
        )
        expect(
            screen.getByRole('link', { name: '1' }),
        ).toHaveAttribute('href', '/api/documents/kb%3Avpn%231')
        expect(
            screen.getByText('Use the company VPN client.'),
        ).toBeInTheDocument()
    })

    it('renders the agent decision log as it arrives', async () => {
        const transport = vi.fn(async (_history, options) => {
            options.onAgentStep?.({
                step: 1,
                action: 'calculator',
                summary: 'Calculating the requested expression.',
                tool_input: '6 * 7',
                observation: 'Result: 42',
                citations: [],
            })
            options.onToken('42')
            return {
                id: 'assistant-1',
                role: 'assistant' as const,
                content: '42',
                status: 'sent' as const,
            }
        })

        render(<ChatPanel transport={transport} />)

        fireEvent.change(
            screen.getByRole('textbox', { name: /message/i }),
            { target: { value: 'What is 6 times 7?' } },
        )
        fireEvent.click(screen.getByRole('button', { name: /send/i }))

        expect(
            await screen.findByRole('list', { name: /agent decision log/i }),
        ).toHaveTextContent('Step 1: Calculating the requested expression.')
        expect(screen.getByText('Result: 42')).toBeInTheDocument()
    })
})
