
interface SkeletonProps {
    lines?: number
}

export function Skeleton({ lines = 3 }: SkeletonProps) {
    return (
        <div
            className="flex flex-col gap-3"
            role="status"
            aria-label="Loading content"
        >
            {Array.from({ length: lines }, (_, index) => (
                <div
                    key={index}
                    className={`h-4 animate-pulse rounded bg-slate-200 ${index === lines - 1 ? 'w-2/3' : 'w-full'
                        }`}
                />
            ))}

            <span className="sr-only">Loading...</span>
        </div>
    )
}
