
import type { ReactNode } from 'react'

interface CardProps {
    title?: string
    actions?: ReactNode
    children: ReactNode
}

export function Card({
    title,
    actions,
    children,
}: CardProps) {
    return (
        <section className="rounded-card border border-border bg-surface p-4 shadow-sm">
            {(title || actions) && (
                <div className="mb-4 flex items-center justify-between gap-3">
                    {title && (
                        <h2 className="text-base font-semibold text-ink">
                            {title}
                        </h2>
                    )}

                    {actions && (
                        <div className="flex items-center gap-2">
                            {actions}
                        </div>
                    )}
                </div>
            )}

            <div>{children}</div>
        </section>
    )
}
