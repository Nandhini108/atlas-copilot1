
import { useCallback, useEffect, useReducer, useRef } from "react";
import {
    chatReducer,
    initialChatState,
    type Message,
} from "./chatReducer";
import type { StreamTransport } from "./streamTransport";

export function useChat(transport: StreamTransport) {
    const [state, dispatch] = useReducer(chatReducer, initialChatState);

    const controllerRef = useRef<AbortController | null>(null);
    const conversationIdRef = useRef(crypto.randomUUID());
    const mountedRef = useRef(true);

    const runStream = useCallback(
        async (
            history: Message[],
            resumeRunId?: string,
        ): Promise<boolean> => {
            if (controllerRef.current || !mountedRef.current) {
                return false;
            }

            const controller = new AbortController();
            controllerRef.current = controller;

            const assistantMessage: Message = {
                id: crypto.randomUUID(),
                role: "assistant",
                content: "",
                status: "streaming",
                agentRunId: resumeRunId,
            };

            dispatch({ type: "CLEAR_ERROR" });
            dispatch({
                type: "STREAM_STARTED",
                payload: assistantMessage,
            });

            try {
                await transport(history, {
                    signal: controller.signal,
                    conversationId: conversationIdRef.current,
                    resumeRunId,

                    onToken: (token) => {
                        if (!mountedRef.current) return;

                        dispatch({
                            type: "TOKEN_RECEIVED",
                            payload: token,
                        });
                    },

                    onStatus: (status) => {
                        if (!mountedRef.current) return;

                        dispatch({
                            type: "STATUS_UPDATED",
                            payload: status,
                        });
                    },

                    onSources: (sources) => {
                        if (!mountedRef.current) return;

                        dispatch({
                            type: "CITATIONS_RECEIVED",
                            payload: sources,
                        });
                    },

                    onAgentStep: (step) => {
                        if (!mountedRef.current) return;

                        dispatch({
                            type: "AGENT_STEP_RECEIVED",
                            payload: step,
                        });
                    },

                    onAgentRunId: (runId) => {
                        if (!mountedRef.current) return;

                        dispatch({
                            type: "AGENT_RUN_ID_RECEIVED",
                            payload: runId,
                        });
                    },
                });

                if (!mountedRef.current) {
                    return false;
                }

                if (controller.signal.aborted) {
                    dispatch({ type: "STREAM_STOPPED" });
                    return false;
                }

                dispatch({ type: "STREAM_COMPLETED" });
                return true;
            } catch (error) {
                if (!mountedRef.current) {
                    return false;
                }

                if (controller.signal.aborted) {
                    dispatch({ type: "STREAM_STOPPED" });
                } else {
                    dispatch({
                        type: "STREAM_FAILED",
                        payload:
                            error instanceof Error
                                ? error.message
                                : "The response could not be generated.",
                    });
                }

                return false;
            } finally {
                if (controllerRef.current === controller) {
                    controllerRef.current = null;
                }
            }
        },
        [transport],
    );

    const send = useCallback(
        async (content: string): Promise<boolean> => {
            const trimmedContent = content.trim();

            if (
                !trimmedContent ||
                state.isLoading ||
                controllerRef.current ||
                !mountedRef.current
            ) {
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

            return runStream(history);
        },
        [state.messages, state.isLoading, runStream],
    );

    const stop = useCallback(() => {
        const controller = controllerRef.current;

        if (controller) {
            controller.abort();
        }
    }, []);

    const retry = useCallback(async (): Promise<boolean> => {
        if (
            state.isLoading ||
            controllerRef.current ||
            !mountedRef.current
        ) {
            return false;
        }

        const lastUserMessage = [...state.messages]
            .reverse()
            .find((message) => message.role === "user");

        if (!lastUserMessage) {
            return false;
        }

        return runStream(state.messages);
    }, [state.messages, state.isLoading, runStream]);

    const resumeAgent = useCallback(
        async (runId: string): Promise<boolean> => {
            if (
                state.isLoading ||
                controllerRef.current ||
                !mountedRef.current
            ) {
                return false;
            }

            return runStream(state.messages, runId);
        },
        [state.messages, state.isLoading, runStream],
    );

    const clearError = useCallback(() => {
        if (mountedRef.current) {
            dispatch({ type: "CLEAR_ERROR" });
        }
    }, []);

    useEffect(() => {
        mountedRef.current = true;

        return () => {
            mountedRef.current = false;
            controllerRef.current?.abort();
            controllerRef.current = null;
        };
    }, []);

    return {
        messages: state.messages,
        isLoading: state.isLoading,
        error: state.error,
        status: state.status,
        send,
        stop,
        retry,
        resumeAgent,
        clearError,
    };
}
