
import { describe, expect, it, vi } from 'vitest'
import { render, fireEvent } from '@testing-library/react'
import { Modal } from './Modal'

describe('Modal component', () => {
    it('renders when open', () => {
        const { container } = render(
            <Modal open title="Confirm Action" onClose={() => { }}>
                Are you sure?
            </Modal>,
        )

        expect(container.firstChild).toMatchSnapshot()
    })

    it('does not render when closed', () => {
        const { queryByRole } = render(
            <Modal open={false} title="Confirm Action" onClose={() => { }}>
                Are you sure?
            </Modal>,
        )

        expect(queryByRole('dialog')).not.toBeInTheDocument()
    })

    it('calls onClose when Close is clicked', () => {
        const onClose = vi.fn()

        const { getByRole } = render(
            <Modal open title="Confirm Action" onClose={onClose}>
                Are you sure?
            </Modal>,
        )

        fireEvent.click(getByRole('button', { name: 'Close dialog' }))

        expect(onClose).toHaveBeenCalledOnce()
    })
})
