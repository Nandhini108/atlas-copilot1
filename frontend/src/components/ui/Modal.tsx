
import type { ReactNode } from 'react'
import { Button } from './Button'

interface ModalProps {
    open: boolean
    title: string
    onClose: () => void
    children: ReactNode
}

export function Modal({
    open,
    title,
    onClose,
    children,
}: ModalProps) {
    if (!open) {
        return null
    }

    return (
        <div
            className="fixed inset-0 z-50 flex items-center justify-center bg-black/40 p-4"
            onClick={onClose}
        >
            <div
                role="dialog"
                aria-modal="true"
                aria-labelledby="modal-title"
                className="w-full max-w-lg rounded-card bg-surface p-6 shadow-xl"
                onClick={(event) => event.stopPropagation()}
            >
                <div className="mb-4 flex items-center justify-between gap-4">
                    <h2
                        id="modal-title"
                        className="text-lg font-semibold text-ink"
                    >
                        {title}
                    </h2>

                    <Button
                        variant="ghost"
                        size="small"
                        onClick={onClose}
                        aria-label="Close dialog"
                    >
                        Close
                    </Button>
                </div>

                <div>{children}</div>
            </div>
        </div>
    )
}
