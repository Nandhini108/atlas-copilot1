
function Header() {
    return (
        <header className="flex h-16 items-center justify-between border-b border-border bg-surface px-6">
            <div className="flex items-center gap-3">
                <div className="flex h-9 w-9 items-center justify-center rounded-control bg-accent font-bold text-white">
                    A
                </div>
                <span className="text-lg font-semibold text-ink">
                    Atlas Copilot
                </span>
            </div>

            <div className="flex items-center gap-3">
                <span className="text-sm text-muted">
                    Developer Workspace
                </span>
                <div className="flex h-9 w-9 items-center justify-center rounded-full bg-active font-semibold text-accent">
                    D
                </div>
            </div>
        </header>
    )
}

export default Header
