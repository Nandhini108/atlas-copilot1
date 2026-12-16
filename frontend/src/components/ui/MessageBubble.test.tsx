
import { describe, expect, it } from 'vitest'
import { render } from '@testing-library/react'
import { MessageBubble } from './MessageBubble'

describe('MessageBubble component', () => {
    it.each(['user', 'assistant', 'error'] as const)(
        'renders the %s message correctly',
        (role) => {
            const { container } = render(
                <MessageBubble role={role}>
                    Test message content
                </MessageBubble>,
            )

            expect(container.firstChild).toMatchSnapshot()
        },
    )
})
