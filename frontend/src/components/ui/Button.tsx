
import type { ComponentProps } from "react";

const VARIANTS = {
    primary: "bg-accent text-white hover:bg-accent-hover",
    secondary: "border border-border bg-white text-ink hover:bg-active",
    ghost: "bg-transparent text-muted hover:bg-active hover:text-ink",
} as const;

const SIZES = {
    small: "px-3 py-1.5 text-sm",
    medium: "px-4 py-2 text-sm",
    large: "px-5 py-3 text-base",
} as const;

type ButtonProps = ComponentProps<"button"> & {
    variant?: keyof typeof VARIANTS;
    size?: keyof typeof SIZES;
};

export function Button({
    variant = "primary",
    size = "medium",
    className = "",
    children,
    ...rest
}: ButtonProps) {
    const styles = [
        "inline-flex items-center justify-center gap-2 rounded-control font-medium transition-colors",
        "focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-accent",
        "disabled:cursor-not-allowed disabled:opacity-50",
        VARIANTS[variant],
        SIZES[size],
        className,
    ].join(" ");

    return (
        <button className={styles} {...rest}>
            {children}
        </button>
    );
}
