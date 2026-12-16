
import { Button } from './Button'

type ToastTone = 'info' | 'success' | 'danger'

interface ToastProps {
    tone: ToastTone
    title: string
    onClose: () => void
}

const TONE_STYLES: Record<ToastTone, string> = {
    info: 'border-blue-200 bg-blue-50 text-blue-800',
    success: 'border-green-200 bg-green-50 text-green-800',
    danger: 'border-red-200 bg-red-50 text-red-800',
}

export function Toast({ tone, title, onClose }: ToastProps) {
    return (
        <div
            role={tone === 'danger' ? 'alert' : 'status'}
            className={`flex items-center justify-between gap-4 rounded-control border p-4 ${TONE_STYLES[tone]}`}
        >
            <p className="text-sm font-medium">{title}</p>

            <Button
                variant="ghost"
                size="small"
                onClick={onClose}
                aria-label="Close notification"
            >
                Close
            </Button>
        </div>
    )
}
