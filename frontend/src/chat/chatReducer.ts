
export interface Message {
    id: string;
    role: "user" | "assistant";
    content: string;
    status?: "sending" | "sent";
}

export interface ChatState {
    messages: Message[];
    isLoading: boolean;
    error: string | null;
}

export type ChatAction =
    | { type: "MESSAGE_SENT"; payload: Message }
    | { type: "REPLY_RECEIVED"; payload: Message }
    | { type: "SEND_FAILED"; payload: string }
    | { type: "CLEAR_ERROR" };

export const initialChatState: ChatState = {
    messages: [],
    isLoading: false,
    error: null,
};

export function chatReducer(
    state: ChatState,
    action: ChatAction
): ChatState {
    switch (action.type) {
        case "MESSAGE_SENT":
            return {
                ...state,
                messages: [...state.messages, action.payload],
                isLoading: true,
                error: null,
            };

        case "REPLY_RECEIVED":
            return {
                ...state,
                messages: [
                    ...state.messages.map((message) =>
                        message.status === "sending"
                            ? { ...message, status: "sent" as const }
                            : message
                    ),
                    action.payload,
                ],
                isLoading: false,
                error: null,
            };

        case "SEND_FAILED":
            return {
                ...state,
                messages: state.messages.filter(
                    (message) => message.status !== "sending"
                ),
                isLoading: false,
                error: action.payload,
            };

        case "CLEAR_ERROR":
            return {
                ...state,
                error: null,
            };

        default:
            return state;
    }
}
