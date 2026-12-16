
import { describe, expect, it } from 'vitest'
import { render } from '@testing-library/react'
import { Badge } from './Badge'

describe('Badge component', () => {
    it.each([
        'neutral',
        'info',
        'success',
        'warning',
        'danger',
    ] as const)('renders the %s tone correctly', (tone) => {
        const { container } = render(
            <Badge tone={tone}>Test Badge</Badge>,
        )

        expect(container.firstChild).toMatchSnapshot()
    })
})
