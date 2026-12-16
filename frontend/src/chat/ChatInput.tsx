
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
    function handleSubmit(event: FormEvent<HTMLFormElement>) {
        event.preventDefault();

        if (!value.trim() || isLoading) return;

        onSubmit();
    }

    return (
        <form className="chat-input-container" onSubmit={handleSubmit}>
            <textarea
                placeholder="Ask Atlas Copilot anything..."
                rows={3}
                value={value}
                onChange={(event) => onChange(event.target.value)}
                disabled={isLoading}
                aria-label="Message"
            />

            <div className="chat-input-footer">
                <span>AI responses may need verification.</span>

                <button
                    type="submit"
                    disabled={!value.trim() || isLoading}
                >
                    {isLoading ? "Sending..." : "Send ↑"}
                </button>
            </div>
        </form>
    );
}
