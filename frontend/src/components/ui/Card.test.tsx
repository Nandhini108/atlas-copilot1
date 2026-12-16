
import { describe, expect, it } from 'vitest'
import { render } from '@testing-library/react'
import { Card } from './Card'

describe('Card component', () => {
    it('renders with title and children', () => {
        const { container } = render(
            <Card title="Ticket Details">
                <p>Payment issue reported</p>
            </Card>,
        )

        expect(container.firstChild).toMatchSnapshot()
    })

    it('renders with actions', () => {
        const { container } = render(
            <Card
                title="Ticket Details"
                actions={<button>Open</button>}
            >
                <p>Payment issue reported</p>
            </Card>,
        )

        expect(container.firstChild).toMatchSnapshot()
    })
})
