
import { useCallback, useReducer } from "react";
import {
    chatReducer,
    initialChatState,
    type Message,
} from "./chatReducer";
import type { Transport } from "./fakeTransport";

export function useChat(transport: Transport) {
    const [state, dispatch] = useReducer(chatReducer, initialChatState);

    const send = useCallback(
        async (content: string): Promise<boolean> => {
            const trimmedContent = content.trim();

            if (!trimmedContent || state.isLoading) {
                return false;
            }

            const userMessage: Message = {
                id: crypto.randomUUID(),
                role: "user",
                content: trimmedContent,
                status: "sending",
            };

            const history = [...state.messages, userMessage];

            dispatch({
                type: "MESSAGE_SENT",
                payload: userMessage,
            });

            try {
                const response = await transport(history);

                dispatch({
                    type: "REPLY_RECEIVED",
                    payload: response,
                });

                return true;
            } catch (error) {
                dispatch({
                    type: "SEND_FAILED",
                    payload:
                        error instanceof Error
                            ? error.message
                            : "Message could not be sent.",
                });

                return false;
            }
        },
        [state.messages, state.isLoading, transport]
    );

    const clearError = useCallback(() => {
        dispatch({ type: "CLEAR_ERROR" });
    }, []);

    return {
        messages: state.messages,
        isLoading: state.isLoading,
        error: state.error,
        send,
        clearError,
    };
}
