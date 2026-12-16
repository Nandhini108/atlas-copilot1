
import { describe, expect, it, vi } from 'vitest'
import { render, fireEvent } from '@testing-library/react'
import { Toast } from './Toast'

describe('Toast component', () => {
    it.each(['info', 'success', 'danger'] as const)(
        'renders the %s notification',
        (tone) => {
            const { container } = render(
                <Toast tone={tone} title="Operation completed" onClose={() => { }} />,
            )

            expect(container.firstChild).toMatchSnapshot()
        },
    )

    it('calls onClose when Close is clicked', () => {
        const onClose = vi.fn()

        const { getByRole } = render(
            <Toast tone="success" title="Saved" onClose={onClose} />,
        )

        fireEvent.click(getByRole('button', { name: 'Close notification' }))

        expect(onClose).toHaveBeenCalledOnce()
    })
})
