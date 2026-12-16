
import type { ReactNode } from 'react'

interface EmptyStateProps {
    title: string
    description: string
    action?: ReactNode
}

export function EmptyState({
    title,
    description,
    action,
}: EmptyStateProps) {
    return (
        <div className="flex flex-col items-center justify-center gap-3 rounded-card border border-dashed border-border bg-surface p-8 text-center">
            <h2 className="text-lg font-semibold text-ink">
                {title}
            </h2>

            <p className="max-w-md text-sm text-muted">
                {description}
            </p>

            {action && <div>{action}</div>}
        </div>
    )
}
