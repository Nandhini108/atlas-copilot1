
import type { FormEvent } from "react";

interface ChatInputProps {
    value: string;
    isLoading: boolean;
    onChange: (value: string) => void;
    onSubmit: () => void;
}

export default function ChatInput({
    value,
    isLoading,
    onChange,
    onSubmit,
}: ChatInputProps) {
    const handleSubmit = (event: FormEvent<HTMLFormElement>) => {
        event.preventDefault();

        if (isLoading || !value.trim()) {
            return;
        }

        onSubmit();
    };

    return (
        <form
            onSubmit={handleSubmit}
            className="w-full rounded-xl border border-gray-200 bg-white p-3 shadow-sm"
        >
            <textarea
                aria-label="Message"
                placeholder="Ask Atlas Copilot anything..."
                rows={3}
                value={value}
                disabled={isLoading}
                onChange={(event) => onChange(event.target.value)}
                className="w-full resize-none border-0 bg-transparent p-2 text-sm text-gray-800 outline-none placeholder:text-gray-400 focus:ring-0 disabled:cursor-not-allowed disabled:opacity-50"
            />

            <div className="flex items-center justify-between border-t border-gray-100 pt-3">
                <span className="text-xs text-gray-500">
                    AI responses may need verification.
                </span>

                <button
                    type="submit"
                    disabled={!value.trim() || isLoading}
                    className="rounded-lg bg-blue-600 px-5 py-2 text-sm font-medium text-white transition-colors hover:bg-blue-700 disabled:cursor-not-allowed disabled:opacity-50"
                >
                    {isLoading ? "Sending..." : "Send ↑"}
                </button>
            </div>
        </form>
    );
}
