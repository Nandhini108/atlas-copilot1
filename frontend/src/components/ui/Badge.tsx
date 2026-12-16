
import type { ReactNode } from 'react'

const TONES = {
    neutral: 'bg-slate-100 text-slate-700',
    info: 'bg-blue-100 text-blue-700',
    success: 'bg-green-100 text-green-700',
    warning: 'bg-amber-100 text-amber-700',
    danger: 'bg-red-100 text-red-700',
} as const

type BadgeProps = {
    tone?: keyof typeof TONES
    children: ReactNode
}

export function Badge({
    tone = 'neutral',
    children,
}: BadgeProps) {
    return (
        <span
            className={`inline-flex items-center rounded-full px-2.5 py-1 text-xs font-medium ${TONES[tone]}`}
        >
            {children}
        </span>
    )
}
