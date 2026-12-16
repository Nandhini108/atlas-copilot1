
import { describe, expect, it } from 'vitest'
import { render } from '@testing-library/react'
import { Button } from './Button'

describe('Button component', () => {
    it.each(['primary', 'secondary', 'ghost'] as const)(
        'renders the %s variant',
        (variant) => {
            const { container } = render(
                <Button variant={variant}>Submit</Button>,
            )

            expect(container.firstChild).toMatchSnapshot()
        },
    )

    it.each(['small', 'medium', 'large'] as const)(
        'renders the %s size',
        (size) => {
            const { container } = render(
                <Button size={size}>Submit</Button>,
            )

            expect(container.firstChild).toMatchSnapshot()
        },
    )

    it('supports the disabled state', () => {
        const { getByRole } = render(
            <Button disabled>Submit</Button>,
        )

        expect(getByRole('button')).toBeDisabled()
    })
})

