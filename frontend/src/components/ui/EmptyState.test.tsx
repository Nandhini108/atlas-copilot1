
import { describe, expect, it } from 'vitest'
import { render } from '@testing-library/react'
import { EmptyState } from './EmptyState'

describe('EmptyState component', () => {
    it('renders title and description', () => {
        const { container } = render(
            <EmptyState
                title="No conversations"
                description="Start a new conversation."
            />,
        )

        expect(container.firstChild).toMatchSnapshot()
    })

    it('renders an optional action', () => {
        const { container } = render(
            <EmptyState
                title="No conversations"
                description="Start a new conversation."
                action={<button>Start Chat</button>}
            />,
        )

        expect(container.firstChild).toMatchSnapshot()
    })
})
