
import type { Message } from "./chatReducer";

export type Transport = (
    history: Message[]
) => Promise<Message>;

export const fakeTransport: Transport = async (history) => {
    await new Promise((resolve) => setTimeout(resolve, 800));

    const lastMessage = history[history.length - 1];

    if (!lastMessage) {
        throw new Error("No message provided.");
    }

    // Simulate occasional transport failure.
    if (Math.random() < 0.2) {
        throw new Error("Unable to send message. Please try again.");
    }

    return {
        id: crypto.randomUUID(),
        role: "assistant",
        content: `I received your message: "${lastMessage.content}". How can I help you further?`,
        status: "sent",
    };
};
