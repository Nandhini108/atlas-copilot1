
export interface Message {
    id: string;
    role: "user" | "assistant";
    content: string;
    status?: "sending" | "sent" | "streaming" | "stopped" | "failed";
    citations?: Citation[];
    agentTrace?: AgentTraceStep[];
    agentRunId?: string;
}

export interface Citation {
    number: number;
    document_id: string;
    title: string;
    source: "markdown" | "csv" | "api";
    excerpt: string;
    score: number;
}

export interface AgentTraceStep {
    step: number;
    action:
        | "knowledge_search"
        | "ticket_lookup"
        | "calculator"
        | "final"
        | "guard";
    summary: string;
    tool_input: string;
    observation: string;
    citations: Citation[];
}

export interface ChatState {
    messages: Message[];
    isLoading: boolean;
    error: string | null;
    status: string | null;
}

export type ChatAction =
    | { type: "MESSAGE_SENT"; payload: Message }
    | { type: "STREAM_STARTED"; payload: Message }
    | { type: "TOKEN_RECEIVED"; payload: string }
    | { type: "CITATIONS_RECEIVED"; payload: Citation[] }
    | { type: "AGENT_STEP_RECEIVED"; payload: AgentTraceStep }
    | { type: "AGENT_RUN_ID_RECEIVED"; payload: string }
    | { type: "STREAM_COMPLETED" }
    | { type: "STREAM_STOPPED" }
    | { type: "STREAM_FAILED"; payload: string }
    | { type: "STATUS_UPDATED"; payload: string }
    | { type: "CLEAR_ERROR" };

export const initialChatState: ChatState = {
    messages: [],
    isLoading: false,
    error: null,
    status: null,
};

export function chatReducer(
    state: ChatState,
    action: ChatAction,
): ChatState {
    switch (action.type) {
        case "MESSAGE_SENT":
            return {
                ...state,
                messages: [...state.messages, action.payload],
                isLoading: true,
                error: null,
                status: "Sending message...",
            };

        case "STREAM_STARTED":
            return {
                ...state,
                messages: [...state.messages, action.payload],
            };

        case "TOKEN_RECEIVED": {
            const messages = [...state.messages];
            const lastIndex = messages.length - 1;
            const lastMessage = messages[lastIndex];

            if (!lastMessage || lastMessage.role !== "assistant") {
                return state;
            }

            messages[lastIndex] = {
                ...lastMessage,
                content: lastMessage.content + action.payload,
            };

            return { ...state, messages };
        }

        case "AGENT_STEP_RECEIVED": {
            const messages = [...state.messages];
            const lastIndex = messages.length - 1;
            const lastMessage = messages[lastIndex];

            if (!lastMessage || lastMessage.role !== "assistant") {
                return state;
            }

            messages[lastIndex] = {
                ...lastMessage,
                agentTrace: [
                    ...(lastMessage.agentTrace ?? []),
                    action.payload,
                ],
            };
            return { ...state, messages };
        }

        case "AGENT_RUN_ID_RECEIVED": {
            const messages = [...state.messages];
            const lastIndex = messages.length - 1;
            const lastMessage = messages[lastIndex];

            if (!lastMessage || lastMessage.role !== "assistant") {
                return state;
            }

            messages[lastIndex] = {
                ...lastMessage,
                agentRunId: action.payload,
            };
            return { ...state, messages };
        }

        case "CITATIONS_RECEIVED": {
            const messages = [...state.messages];
            const lastIndex = messages.length - 1;
            const lastMessage = messages[lastIndex];

            if (!lastMessage || lastMessage.role !== "assistant") {
                return state;
            }

            messages[lastIndex] = {
                ...lastMessage,
                citations: action.payload,
            };

            return { ...state, messages };
        }

        case "STREAM_COMPLETED":
            return {
                ...state,
                messages: state.messages.map((message) =>
                    message.status === "streaming"
                        ? { ...message, status: "sent" }
                        : message.status === "sending"
                            ? { ...message, status: "sent" }
                            : message,
                ),
                isLoading: false,
                error: null,
                status: null,
            };

        case "STREAM_STOPPED":
            return {
                ...state,
                messages: state.messages.map((message) =>
                    message.status === "streaming"
                        ? { ...message, status: "stopped" }
                        : message.status === "sending"
                            ? { ...message, status: "sent" }
                            : message,
                ),
                isLoading: false,
                error: null,
                status: "Response stopped.",
            };

        case "STREAM_FAILED":
            return {
                ...state,
                messages: state.messages.map((message) =>
                    message.status === "streaming"
                        ? { ...message, status: "failed" }
                        : message.status === "sending"
                            ? { ...message, status: "sent" }
                            : message,
                ),
                isLoading: false,
                error: action.payload,
                status: null,
            };

        case "STATUS_UPDATED":
            return {
                ...state,
                status: action.payload,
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
