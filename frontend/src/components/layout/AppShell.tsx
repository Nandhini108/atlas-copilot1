
import type { ReactNode } from 'react'
import Header from './Header'

interface AppShellProps {
    sidebar: ReactNode
    children: ReactNode
}

export function AppShell({ sidebar, children }: AppShellProps) {
    return (
        <div className="grid min-h-dvh grid-rows-[auto_1fr]">
            <Header />

            <div className="grid min-h-0 md:grid-cols-[270px_1fr]">
                <aside className="hidden border-r border-border md:block">
                    {sidebar}
                </aside>

                <main className="min-w-0 overflow-y-auto">
                    {children}
                </main>
            </div>
        </div>
    )
}
